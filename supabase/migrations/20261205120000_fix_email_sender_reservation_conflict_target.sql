-- Fix PL/pgSQL output-column ambiguity in sender daily-stat upsert.
-- Safe to apply after 20261205100000_multi_sender_email_accounts_and_daily_limits.sql.
BEGIN;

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

COMMIT;
