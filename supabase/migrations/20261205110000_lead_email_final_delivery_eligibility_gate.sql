-- Final, service-only eligibility gate immediately before lead-email delivery.
-- This does not enable delivery; the Python provider kill switch remains hard-disabled.
BEGIN;

CREATE OR REPLACE FUNCTION public.get_approved_lead_email_for_delivery(
  p_draft_id uuid
)
RETURNS TABLE (
  draft_id uuid,
  lead_id uuid,
  recipient_email text,
  subject text,
  body text,
  recipient_source_url text,
  approved_at timestamptz
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $function$
DECLARE
  v_draft public.lead_email_drafts%ROWTYPE;
  v_email text;
BEGIN
  IF auth.role() IS DISTINCT FROM 'service_role' THEN
    RAISE EXCEPTION USING ERRCODE = '42501',
      MESSAGE = 'lead_email_delivery_gate_requires_service_role';
  END IF;

  SELECT d.* INTO v_draft
  FROM public.lead_email_drafts d
  WHERE d.id = p_draft_id
  FOR UPDATE;
  IF NOT FOUND THEN
    RAISE EXCEPTION USING ERRCODE = '23503', MESSAGE = 'lead_email_draft_not_found';
  END IF;

  v_email := lower(btrim(COALESCE(v_draft.recipient_email,'')));

  IF v_draft.status IS DISTINCT FROM 'approved'
     OR v_draft.approved_at IS NULL
     OR length(btrim(COALESCE(v_draft.subject,''))) = 0
     OR length(btrim(COALESCE(v_draft.body,''))) < 20
     OR v_draft.recipient_source_url IS NULL
     OR v_draft.recipient_source_url !~* '^https://'
     OR NOT EXISTS (
       SELECT 1 FROM public.lead_review_states s
       WHERE s.lead_id = v_draft.lead_id AND s.review_status = 'approved'
     ) THEN
    RAISE EXCEPTION USING ERRCODE = '23514',
      MESSAGE = 'lead_email_draft_not_eligible_for_delivery';
  END IF;

  IF EXISTS (
    SELECT 1 FROM public.email_suppression_list s
    WHERE s.email_normalized = v_email
  ) THEN
    RAISE EXCEPTION USING ERRCODE = '23514',
      MESSAGE = 'lead_email_recipient_suppressed';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.lead_email_contact_permissions p
    WHERE p.lead_id = v_draft.lead_id
      AND p.email_normalized = v_email
      AND p.status = 'authorized'
      AND (p.valid_until IS NULL OR p.valid_until > now())
  ) THEN
    RAISE EXCEPTION USING ERRCODE = '23514',
      MESSAGE = 'lead_email_contact_permission_missing_or_expired';
  END IF;

  RETURN QUERY SELECT v_draft.id, v_draft.lead_id, v_email,
    v_draft.subject, v_draft.body, v_draft.recipient_source_url,
    v_draft.approved_at;
END;
$function$;

REVOKE ALL ON FUNCTION public.get_approved_lead_email_for_delivery(uuid)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.get_approved_lead_email_for_delivery(uuid)
  TO service_role;

COMMENT ON FUNCTION public.get_approved_lead_email_for_delivery(uuid) IS
  'Final server-only lead approval, recipient permission, expiry and global suppression gate before outbound delivery. Does not itself send email.';

COMMIT;
