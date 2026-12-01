-- Versioned, source-backed SaaS recommendations for one specific company.
-- Repository-only until separately reviewed and explicitly applied.
BEGIN;

CREATE TABLE IF NOT EXISTS public.company_saas_recommendations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lead_id uuid NOT NULL REFERENCES public.leads(id) ON DELETE RESTRICT,
  recommendation_version text NOT NULL CHECK (recommendation_version = '1.0'),
  input_fingerprint text NOT NULL CHECK (input_fingerprint ~ '^[a-f0-9]{64}$'),
  recommendation jsonb NOT NULL CHECK (jsonb_typeof(recommendation) = 'object'),
  status text NOT NULL CHECK (status IN ('provisional','insufficient_evidence')),
  created_by uuid NOT NULL DEFAULT auth.uid(),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (pg_column_size(recommendation) <= 262144),
  CHECK (jsonb_typeof(recommendation->'alternatives') = 'array'),
  CHECK (jsonb_array_length(recommendation->'alternatives') BETWEEN 0 AND 20),
  CHECK (
    (status = 'provisional' AND nullif(recommendation->>'winner_id','') IS NOT NULL)
    OR
    (status = 'insufficient_evidence' AND nullif(recommendation->>'winner_id','') IS NULL)
  )
);

CREATE INDEX IF NOT EXISTS company_saas_recommendations_lead_created_idx
  ON public.company_saas_recommendations(lead_id, created_at DESC, id DESC);

ALTER TABLE public.company_saas_recommendations ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.company_saas_recommendations FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON TABLE public.company_saas_recommendations TO authenticated, service_role;

DROP POLICY IF EXISTS company_saas_recommendations_shared_read
  ON public.company_saas_recommendations;
CREATE POLICY company_saas_recommendations_shared_read
  ON public.company_saas_recommendations
  FOR SELECT TO authenticated
  USING ((SELECT auth.jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

CREATE OR REPLACE FUNCTION public.reject_company_saas_recommendation_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $immutable$
BEGIN
  RAISE EXCEPTION USING ERRCODE = '55000',
    MESSAGE = 'company_saas_recommendations_are_append_only';
END;
$immutable$;

DROP TRIGGER IF EXISTS company_saas_recommendations_immutable_guard
  ON public.company_saas_recommendations;
CREATE TRIGGER company_saas_recommendations_immutable_guard
BEFORE UPDATE OR DELETE ON public.company_saas_recommendations
FOR EACH ROW EXECUTE FUNCTION public.reject_company_saas_recommendation_mutation();

CREATE OR REPLACE FUNCTION public.record_company_saas_recommendation(
  p_lead_id uuid,
  p_recommendation jsonb,
  p_input_fingerprint text
)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $record$
DECLARE
  v_role text;
  v_id uuid;
  v_status text;
BEGIN
  v_role := auth.jwt() -> 'app_metadata' ->> 'role';
  IF auth.uid() IS NULL OR COALESCE(v_role,'') NOT IN ('admin','operator') THEN
    RAISE EXCEPTION USING ERRCODE = '42501',
      MESSAGE = 'company_saas_recommendation_requires_admin_or_operator';
  END IF;
  IF p_lead_id IS NULL OR NOT EXISTS (
    SELECT 1 FROM public.leads WHERE id = p_lead_id
  ) THEN
    RAISE EXCEPTION USING ERRCODE = '23503',
      MESSAGE = 'company_saas_recommendation_lead_not_found';
  END IF;
  IF p_recommendation IS NULL OR jsonb_typeof(p_recommendation) <> 'object'
    OR pg_column_size(p_recommendation) > 262144
    OR p_recommendation->>'version' <> '1.0'
    OR jsonb_typeof(p_recommendation->'alternatives') <> 'array'
    OR jsonb_array_length(p_recommendation->'alternatives') > 20 THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_recommendation_payload_invalid';
  END IF;
  IF p_input_fingerprint IS NULL OR p_input_fingerprint !~ '^[a-f0-9]{64}$' THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_recommendation_fingerprint_invalid';
  END IF;
  v_status := p_recommendation->>'status';
  IF v_status NOT IN ('provisional','insufficient_evidence')
    OR (v_status = 'provisional' AND nullif(p_recommendation->>'winner_id','') IS NULL)
    OR (v_status = 'insufficient_evidence' AND nullif(p_recommendation->>'winner_id','') IS NOT NULL) THEN
    RAISE EXCEPTION USING ERRCODE = '22023',
      MESSAGE = 'company_saas_recommendation_status_invalid';
  END IF;

  INSERT INTO public.company_saas_recommendations(
    lead_id,recommendation_version,input_fingerprint,recommendation,status,created_by
  ) VALUES (
    p_lead_id,'1.0',p_input_fingerprint,p_recommendation,v_status,auth.uid()
  ) RETURNING id INTO v_id;
  RETURN v_id;
END;
$record$;

REVOKE ALL ON FUNCTION public.reject_company_saas_recommendation_mutation() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.record_company_saas_recommendation(uuid,jsonb,text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.record_company_saas_recommendation(uuid,jsonb,text) TO authenticated;

COMMENT ON TABLE public.company_saas_recommendations IS
  'Append-only, versioned, company-specific SaaS recommendation snapshots with alternatives, evidence, uncertainty and prior-company precedent references.';
COMMENT ON FUNCTION public.record_company_saas_recommendation(uuid,jsonb,text) IS
  'Admin/operator-only RPC to persist a validated company-specific SaaS recommendation snapshot; does not approve outreach or prove willingness to pay.';

COMMIT;
