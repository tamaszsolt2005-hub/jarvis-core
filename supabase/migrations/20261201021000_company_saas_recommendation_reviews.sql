-- Append-only human validation and company-specific pricing signals for SaaS recommendations.
-- Repository-only until separately reviewed and explicitly applied.
BEGIN;

CREATE TABLE IF NOT EXISTS public.company_saas_recommendation_reviews (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  recommendation_id uuid NOT NULL REFERENCES public.company_saas_recommendations(id) ON DELETE RESTRICT,
  lead_id uuid NOT NULL REFERENCES public.leads(id) ON DELETE RESTRICT,
  decision text NOT NULL CHECK (decision IN ('accepted','rejected','needs_research','alternative')),
  decision_note text CHECK (decision_note IS NULL OR length(decision_note) <= 2000),
  pricing_signal text NOT NULL DEFAULT 'unverified'
    CHECK (pricing_signal IN ('unverified','verbal_interest','budget_confirmed','price_accepted','paid_pilot','paid_customer','price_rejected')),
  evidence_summary text CHECK (evidence_summary IS NULL OR length(evidence_summary) BETWEEN 5 AND 2000),
  evidence_source_url text CHECK (
    evidence_source_url IS NULL OR
    (evidence_source_url ~* '^https?://' AND length(evidence_source_url) <= 2048)
  ),
  price_amount numeric(14,2) CHECK (price_amount IS NULL OR price_amount >= 0),
  price_currency text CHECK (price_currency IS NULL OR price_currency ~ '^[A-Z]{3}$'),
  price_period text CHECK (price_period IS NULL OR price_period IN ('one_time','monthly','annual','per_seat_month','unknown')),
  reviewed_by uuid NOT NULL DEFAULT auth.uid(),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (
    pricing_signal NOT IN ('verbal_interest','budget_confirmed','price_accepted','paid_pilot','paid_customer','price_rejected')
    OR evidence_summary IS NOT NULL
  ),
  CHECK (
    pricing_signal NOT IN ('price_accepted','paid_pilot','paid_customer')
    OR (price_amount IS NOT NULL AND price_currency IS NOT NULL AND price_period IS NOT NULL)
  )
);

CREATE INDEX IF NOT EXISTS company_saas_recommendation_reviews_rec_created_idx
  ON public.company_saas_recommendation_reviews(recommendation_id, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS company_saas_recommendation_reviews_lead_created_idx
  ON public.company_saas_recommendation_reviews(lead_id, created_at DESC, id DESC);

ALTER TABLE public.company_saas_recommendation_reviews ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.company_saas_recommendation_reviews FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON TABLE public.company_saas_recommendation_reviews TO authenticated, service_role;

DROP POLICY IF EXISTS company_saas_recommendation_reviews_shared_read
  ON public.company_saas_recommendation_reviews;
CREATE POLICY company_saas_recommendation_reviews_shared_read
  ON public.company_saas_recommendation_reviews
  FOR SELECT TO authenticated
  USING ((SELECT auth.jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

CREATE OR REPLACE FUNCTION public.reject_company_saas_recommendation_review_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $immutable$
BEGIN
  RAISE EXCEPTION USING ERRCODE = '55000',
    MESSAGE = 'company_saas_recommendation_reviews_are_append_only';
END;
$immutable$;

DROP TRIGGER IF EXISTS company_saas_recommendation_reviews_immutable_guard
  ON public.company_saas_recommendation_reviews;
CREATE TRIGGER company_saas_recommendation_reviews_immutable_guard
BEFORE UPDATE OR DELETE ON public.company_saas_recommendation_reviews
FOR EACH ROW EXECUTE FUNCTION public.reject_company_saas_recommendation_review_mutation();

CREATE OR REPLACE FUNCTION public.record_company_saas_recommendation_review(
  p_recommendation_id uuid,
  p_decision text,
  p_decision_note text DEFAULT NULL,
  p_pricing_signal text DEFAULT 'unverified',
  p_evidence_summary text DEFAULT NULL,
  p_evidence_source_url text DEFAULT NULL,
  p_price_amount numeric DEFAULT NULL,
  p_price_currency text DEFAULT NULL,
  p_price_period text DEFAULT NULL
)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $record$
DECLARE
  v_role text;
  v_lead_id uuid;
  v_id uuid;
  v_note text := NULLIF(btrim(p_decision_note),'');
  v_evidence text := NULLIF(btrim(p_evidence_summary),'');
  v_currency text := NULLIF(upper(btrim(p_price_currency)),'');
BEGIN
  v_role := auth.jwt() -> 'app_metadata' ->> 'role';
  IF auth.uid() IS NULL OR COALESCE(v_role,'') NOT IN ('admin','operator') THEN
    RAISE EXCEPTION USING ERRCODE = '42501',
      MESSAGE = 'company_saas_recommendation_review_requires_admin_or_operator';
  END IF;
  SELECT lead_id INTO v_lead_id
  FROM public.company_saas_recommendations
  WHERE id = p_recommendation_id
    AND status = 'provisional'
    AND nullif(recommendation->>'winner_id','') IS NOT NULL;
  IF v_lead_id IS NULL THEN
    RAISE EXCEPTION USING ERRCODE = '23503',
      MESSAGE = 'company_saas_recommendation_with_provisional_winner_not_found';
  END IF;
  IF p_decision NOT IN ('accepted','rejected','needs_research','alternative')
    OR p_pricing_signal NOT IN ('unverified','verbal_interest','budget_confirmed','price_accepted','paid_pilot','paid_customer','price_rejected') THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_recommendation_review_value_invalid';
  END IF;
  IF v_note IS NOT NULL AND length(v_note) > 2000 THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_recommendation_review_note_too_long';
  END IF;
  IF p_pricing_signal IN ('verbal_interest','budget_confirmed','price_accepted','paid_pilot','paid_customer','price_rejected')
    AND (v_evidence IS NULL OR length(v_evidence) < 5 OR length(v_evidence) > 2000) THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_pricing_evidence_required';
  END IF;
  IF p_pricing_signal IN ('price_accepted','paid_pilot','paid_customer')
    AND (p_price_amount IS NULL OR p_price_amount <= 0 OR v_currency !~ '^[A-Z]{3}$'
      OR p_price_period NOT IN ('one_time','monthly','annual','per_seat_month','unknown')) THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_price_terms_required';
  END IF;
  IF p_evidence_source_url IS NOT NULL
    AND (p_evidence_source_url !~* '^https?://' OR length(p_evidence_source_url) > 2048) THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_review_source_url_invalid';
  END IF;

  INSERT INTO public.company_saas_recommendation_reviews(
    recommendation_id,lead_id,decision,decision_note,pricing_signal,evidence_summary,
    evidence_source_url,price_amount,price_currency,price_period,reviewed_by
  ) VALUES (
    p_recommendation_id,v_lead_id,p_decision,v_note,p_pricing_signal,v_evidence,
    p_evidence_source_url,p_price_amount,v_currency,p_price_period,auth.uid()
  ) RETURNING id INTO v_id;
  RETURN v_id;
END;
$record$;

REVOKE ALL ON FUNCTION public.reject_company_saas_recommendation_review_mutation() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.record_company_saas_recommendation_review(uuid,text,text,text,text,text,numeric,text,text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.record_company_saas_recommendation_review(uuid,text,text,text,text,text,numeric,text,text) TO authenticated;

COMMENT ON TABLE public.company_saas_recommendation_reviews IS
  'Append-only human decisions and explicit company-specific buying/pricing evidence for a recommendation; public pricing is not customer willingness-to-pay.';
COMMIT;
