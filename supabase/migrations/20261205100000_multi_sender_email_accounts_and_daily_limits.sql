-- Multi-sender email accounts with atomic daily quotas and append-only delivery accounting.
-- Credentials are NEVER stored in PostgreSQL; secret_prefix points to server-side secrets.
BEGIN;

CREATE TABLE IF NOT EXISTS public.email_sender_accounts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sender_email text NOT NULL UNIQUE,
  provider text NOT NULL CHECK (provider IN ('smtp','resend')),
  from_name text NOT NULL DEFAULT 'JARVIS' CHECK (length(from_name) BETWEEN 1 AND 120),
  secret_prefix text NOT NULL UNIQUE
    CHECK (secret_prefix ~ '^[A-Z][A-Z0-9_]{2,63}$'),
  smtp_host text,
  smtp_port integer NOT NULL DEFAULT 587 CHECK (smtp_port BETWEEN 1 AND 65535),
  daily_limit integer NOT NULL DEFAULT 30 CHECK (daily_limit BETWEEN 1 AND 10000),
  enabled boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (sender_email = lower(btrim(sender_email))),
  CHECK (sender_email ~ '^[^[:space:]@,;<>]+@[^[:space:]@,;<>]+[.][^[:space:]@,;<>]+$'),
  CHECK (provider <> 'smtp' OR (smtp_host IS NOT NULL AND length(btrim(smtp_host)) BETWEEN 1 AND 255))
);

CREATE TABLE IF NOT EXISTS public.email_sender_daily_stats (
  sender_account_id uuid NOT NULL REFERENCES public.email_sender_accounts(id) ON DELETE RESTRICT,
  local_day date NOT NULL,
  sent_count integer NOT NULL DEFAULT 0 CHECK (sent_count >= 0),
  reserved_count integer NOT NULL DEFAULT 0 CHECK (reserved_count >= 0),
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (sender_account_id, local_day)
);

CREATE TABLE IF NOT EXISTS public.email_sender_delivery_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sender_account_id uuid NOT NULL REFERENCES public.email_sender_accounts(id) ON DELETE RESTRICT,
  local_day date NOT NULL,
  recipient_email text NOT NULL,
  operation_id text NOT NULL UNIQUE,
  status text NOT NULL CHECK (status IN ('reserved','sent','failed','unknown')),
  provider_message_id text,
  error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz
);

CREATE INDEX IF NOT EXISTS email_sender_accounts_enabled_idx
  ON public.email_sender_accounts(enabled, daily_limit);
CREATE INDEX IF NOT EXISTS email_sender_events_day_idx
  ON public.email_sender_delivery_events(local_day, sender_account_id, status);

ALTER TABLE public.email_sender_accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.email_sender_daily_stats ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.email_sender_delivery_events ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.email_sender_accounts,
  public.email_sender_daily_stats, public.email_sender_delivery_events
  FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON TABLE public.email_sender_accounts TO authenticated;
GRANT SELECT ON TABLE public.email_sender_daily_stats,
  public.email_sender_delivery_events TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.email_sender_accounts,
  public.email_sender_daily_stats, public.email_sender_delivery_events TO service_role;

CREATE POLICY email_sender_accounts_authenticated_all
  ON public.email_sender_accounts FOR ALL TO authenticated
  USING (auth.uid() IS NOT NULL) WITH CHECK (auth.uid() IS NOT NULL);
CREATE POLICY email_sender_accounts_service_all
  ON public.email_sender_accounts FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY email_sender_stats_authenticated_read
  ON public.email_sender_daily_stats FOR SELECT TO authenticated USING (auth.uid() IS NOT NULL);
CREATE POLICY email_sender_stats_service_all
  ON public.email_sender_daily_stats FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY email_sender_events_authenticated_read
  ON public.email_sender_delivery_events FOR SELECT TO authenticated USING (auth.uid() IS NOT NULL);
CREATE POLICY email_sender_events_service_all
  ON public.email_sender_delivery_events FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE OR REPLACE FUNCTION public.reserve_email_sender(
  p_local_day date,
  p_recipient_email text,
  p_operation_id text
)
RETURNS TABLE (
  reservation_id uuid,
  sender_account_id uuid,
  sender_email text,
  provider text,
  from_name text,
  secret_prefix text,
  smtp_host text,
  smtp_port integer,
  local_day date
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $function$
DECLARE
  v_account public.email_sender_accounts%ROWTYPE;
  v_stats public.email_sender_daily_stats%ROWTYPE;
  v_reservation uuid;
BEGIN
  IF auth.role() IS DISTINCT FROM 'service_role' THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'email_sender_reservation_requires_service_role';
  END IF;
  IF p_local_day IS NULL OR p_operation_id IS NULL OR length(btrim(p_operation_id)) NOT BETWEEN 1 AND 256
     OR COALESCE(p_recipient_email,'') !~ '^[^[:space:]@,;<>]+@[^[:space:]@,;<>]+[.][^[:space:]@,;<>]+$' THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'email_sender_reservation_input_invalid';
  END IF;
  IF EXISTS (SELECT 1 FROM public.email_sender_delivery_events e WHERE e.operation_id = p_operation_id) THEN
    RAISE EXCEPTION USING ERRCODE = '23505', MESSAGE = 'email_sender_operation_already_reserved';
  END IF;

  SELECT a.* INTO v_account
  FROM public.email_sender_accounts a
  LEFT JOIN public.email_sender_daily_stats s
    ON s.sender_account_id = a.id AND s.local_day = p_local_day
  WHERE a.enabled
    AND COALESCE(s.sent_count,0) + COALESCE(s.reserved_count,0) < a.daily_limit
  ORDER BY COALESCE(s.sent_count,0) + COALESCE(s.reserved_count,0),
           s.updated_at NULLS FIRST, a.created_at, a.id
  FOR UPDATE OF a SKIP LOCKED
  LIMIT 1;

  IF NOT FOUND THEN
    RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'email_sender_daily_limits_exhausted';
  END IF;

  INSERT INTO public.email_sender_daily_stats(sender_account_id,local_day,sent_count,reserved_count)
  VALUES (v_account.id,p_local_day,0,1)
  ON CONFLICT ON CONSTRAINT email_sender_daily_stats_pkey DO UPDATE
    SET reserved_count = public.email_sender_daily_stats.reserved_count + 1,
        updated_at = now();

  INSERT INTO public.email_sender_delivery_events(
    sender_account_id,local_day,recipient_email,operation_id,status
  ) VALUES (v_account.id,p_local_day,lower(btrim(p_recipient_email)),p_operation_id,'reserved')
  RETURNING id INTO v_reservation;

  RETURN QUERY SELECT v_reservation,v_account.id,v_account.sender_email,
    v_account.provider,v_account.from_name,v_account.secret_prefix,
    v_account.smtp_host,v_account.smtp_port,p_local_day;
END;
$function$;

CREATE OR REPLACE FUNCTION public.complete_email_sender_reservation(
  p_reservation_id uuid,
  p_status text,
  p_provider_message_id text DEFAULT NULL,
  p_error_code text DEFAULT NULL
)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $function$
DECLARE
  v_event public.email_sender_delivery_events%ROWTYPE;
BEGIN
  IF auth.role() IS DISTINCT FROM 'service_role' THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'email_sender_completion_requires_service_role';
  END IF;
  IF p_status IS NULL OR p_status NOT IN ('sent','failed','unknown') THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'email_sender_completion_status_invalid';
  END IF;
  SELECT * INTO v_event FROM public.email_sender_delivery_events
    WHERE id = p_reservation_id FOR UPDATE;
  IF NOT FOUND OR v_event.status <> 'reserved' THEN
    RAISE EXCEPTION USING ERRCODE = '55000', MESSAGE = 'email_sender_reservation_not_pending';
  END IF;

  UPDATE public.email_sender_delivery_events
    SET status=p_status, provider_message_id=p_provider_message_id,
        error_code=left(p_error_code,120), completed_at=now()
    WHERE id=p_reservation_id;
  UPDATE public.email_sender_daily_stats
    SET reserved_count=GREATEST(0,reserved_count-1),
        sent_count=sent_count + CASE WHEN p_status IN ('sent','unknown') THEN 1 ELSE 0 END,
        updated_at=now()
    WHERE sender_account_id=v_event.sender_account_id AND local_day=v_event.local_day;
END;
$function$;

REVOKE ALL ON FUNCTION public.reserve_email_sender(date,text,text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.complete_email_sender_reservation(uuid,text,text,text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.reserve_email_sender(date,text,text) TO service_role;
GRANT EXECUTE ON FUNCTION public.complete_email_sender_reservation(uuid,text,text,text) TO service_role;

COMMENT ON TABLE public.email_sender_accounts IS
  'Single-workspace sender registry. Secret material is external and referenced by secret_prefix; never store SMTP/API credentials here.';
COMMENT ON TABLE public.email_sender_daily_stats IS
  'Per-sender daily sent and reserved counts. Unknown delivery outcomes count conservatively as sent.';
COMMENT ON TABLE public.email_sender_delivery_events IS
  'Append-only operational delivery ledger keyed by idempotent operation_id.';
COMMIT;
