-- Serialize assessment approval against SaaS/pattern review and require both human gates.
-- Additive guard: keeps the existing assessment insert and evidence guards intact.
BEGIN;

CREATE OR REPLACE FUNCTION public.reject_assessment_for_rejected_opportunity()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $rejected_opportunity_guard$
DECLARE
  v_status text;
  v_pattern_status text;
BEGIN
  SELECT candidate.status, pattern.status
    INTO v_status, v_pattern_status
  FROM public.saas_opportunities AS candidate
  JOIN public.market_problem_patterns AS pattern
    ON pattern.id = candidate.market_pattern_id
  WHERE candidate.id = NEW.opportunity_id
    AND candidate.market_pattern_id = NEW.market_pattern_id
  FOR SHARE OF candidate, pattern;

  IF NOT FOUND THEN
    RAISE EXCEPTION USING
      ERRCODE = '23514',
      MESSAGE = 'opportunity_pattern_mismatch';
  END IF;
  IF v_status = 'rejected' THEN
    RAISE EXCEPTION USING
      ERRCODE = '23514',
      MESSAGE = 'rejected_opportunity_cannot_be_assessed';
  END IF;
  IF v_status IS DISTINCT FROM 'shortlisted' THEN
    RAISE EXCEPTION USING
      ERRCODE = '23514',
      MESSAGE = 'opportunity_must_be_shortlisted_before_assessment';
  END IF;
  IF v_pattern_status IS DISTINCT FROM 'validated' THEN
    RAISE EXCEPTION USING
      ERRCODE = '23514',
      MESSAGE = 'opportunity_pattern_not_validated';
  END IF;

  RETURN NEW;
END;
$rejected_opportunity_guard$;

REVOKE ALL ON FUNCTION public.reject_assessment_for_rejected_opportunity()
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.reject_assessment_for_rejected_opportunity()
  TO service_role;

DROP TRIGGER IF EXISTS opportunity_assessment_rejected_candidate_guard
  ON public.opportunity_assessments;
CREATE TRIGGER opportunity_assessment_rejected_candidate_guard
BEFORE INSERT ON public.opportunity_assessments
FOR EACH ROW
EXECUTE FUNCTION public.reject_assessment_for_rejected_opportunity();

COMMIT;
