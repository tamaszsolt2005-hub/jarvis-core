-- Capture immutable, point-in-time model inputs alongside human review decisions.
-- Additive only: legacy events remain NULL and existing RPC signatures are unchanged.
BEGIN;

ALTER TABLE public.lead_review_events
  ADD COLUMN IF NOT EXISTS prediction_snapshot jsonb;
ALTER TABLE public.market_pattern_review_events
  ADD COLUMN IF NOT EXISTS prediction_snapshot jsonb;
ALTER TABLE public.saas_opportunity_review_events
  ADD COLUMN IF NOT EXISTS prediction_snapshot jsonb;

CREATE OR REPLACE FUNCTION private.capture_human_decision_prediction_snapshot()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $human_prediction_snapshot$
DECLARE
  v_captured_at timestamptz;
  v_snapshot_id uuid;
  v_researched_at timestamptz;
  v_dossier jsonb;
  v_assessment jsonb;
  v_fit numeric;
  v_confidence numeric;
  v_evidence_count integer := 0;
  v_priority numeric;
  v_pattern_confidence numeric;
  v_pattern_status text;
  v_company_count integer := 0;
  v_source_evidence_count integer := 0;
  v_opportunity record;
BEGIN
  -- Always overwrite caller-supplied JSON. The snapshot is derived from the
  -- database state inside the trusted review transaction, never client input.
  IF TG_TABLE_NAME = 'lead_review_events' THEN
    IF NEW.event_type NOT IN ('approved','rejected') THEN
      NEW.prediction_snapshot := NULL;
      RETURN NEW;
    END IF;
    v_captured_at := COALESCE(NEW.created_at, clock_timestamp());

    SELECT snapshot.snapshot_id, snapshot.researched_at, snapshot.dossier
      INTO v_snapshot_id, v_researched_at, v_dossier
    FROM public.company_research_snapshots AS snapshot
    WHERE snapshot.lead_id = NEW.lead_id
    ORDER BY snapshot.researched_at DESC, snapshot.snapshot_id DESC
    LIMIT 1;

    v_assessment := CASE
      WHEN jsonb_typeof(v_dossier) = 'object'
        AND jsonb_typeof(v_dossier -> 'lead_fit_assessment') = 'object'
      THEN v_dossier -> 'lead_fit_assessment'
      ELSE '{}'::jsonb
    END;

    IF COALESCE(v_assessment ->> 'fit_score','') ~ '^-?[0-9]+([.][0-9]+)?$' THEN
      v_fit := (v_assessment ->> 'fit_score')::numeric;
    ELSE
      v_fit := NULL;
    END IF;
    IF COALESCE(v_assessment ->> 'confidence','') ~ '^-?[0-9]+([.][0-9]+)?$' THEN
      v_confidence := (v_assessment ->> 'confidence')::numeric;
    ELSE
      v_confidence := NULL;
    END IF;

    SELECT count(*)::integer INTO v_evidence_count
    FROM jsonb_array_elements(
      CASE WHEN jsonb_typeof(v_assessment -> 'evidence') = 'array'
        THEN v_assessment -> 'evidence' ELSE '[]'::jsonb END
    ) AS item(value)
    WHERE jsonb_typeof(item.value) = 'object'
      AND length(btrim(COALESCE(item.value ->> 'claim',''))) > 0
      AND COALESCE(item.value ->> 'source_url','') ~ '^https?://';

    IF COALESCE(v_assessment ->> 'status','') = 'assessed'
      AND COALESCE(v_assessment ->> 'assessment_version','') = '1.0'
      AND v_fit BETWEEN 0 AND 100
      AND v_confidence BETWEEN 0 AND 1
      AND v_evidence_count > 0
    THEN
      v_priority := round(
        0.60 * v_fit
        + 0.25 * (v_confidence * 100)
        + 0.15 * LEAST(100, v_evidence_count * 25)
      );
    ELSE
      v_priority := NULL;
    END IF;

    NEW.prediction_snapshot := jsonb_build_object(
      'schema_version', 1,
      'entity_type', 'lead',
      'entity_id', NEW.lead_id,
      'captured_at', v_captured_at,
      'score_kind', 'business_fit_score',
      'score_scale', '0_to_100',
      'score', CASE WHEN v_priority IS NOT NULL THEN v_fit ELSE NULL END,
      'assessment_status', COALESCE(v_assessment ->> 'status','missing_assessment'),
      'assessment_version', v_assessment ->> 'assessment_version',
      'fit_score', v_fit,
      'research_confidence', v_confidence,
      'valid_evidence_count', v_evidence_count,
      'research_snapshot_id', v_snapshot_id,
      'research_researched_at', v_researched_at
    );
    RETURN NEW;
  END IF;

  IF TG_TABLE_NAME = 'market_pattern_review_events' THEN
    IF NEW.decision NOT IN ('validated','rejected') THEN
      NEW.prediction_snapshot := NULL;
      RETURN NEW;
    END IF;
    v_captured_at := COALESCE(NEW.reviewed_at, clock_timestamp());

    SELECT pattern.confidence, pattern.status
      INTO v_pattern_confidence, v_pattern_status
    FROM public.market_problem_patterns AS pattern
    WHERE pattern.id = NEW.market_pattern_id;

    SELECT count(DISTINCT pain.lead_id)::integer,
           count(evidence.value)::integer
      INTO v_company_count, v_source_evidence_count
    FROM public.market_pattern_pains AS link
    JOIN public.business_pain_hypotheses AS pain
      ON pain.id = link.company_pain_id
    CROSS JOIN LATERAL jsonb_array_elements(
      CASE WHEN jsonb_typeof(pain.evidence) = 'array'
        THEN pain.evidence ELSE '[]'::jsonb END
    ) AS evidence(value)
    WHERE link.market_pattern_id = NEW.market_pattern_id
      AND pain.status <> 'rejected'
      AND COALESCE(evidence.value ->> 'source_url','') ~ '^https?://'
      AND length(btrim(COALESCE(evidence.value ->> 'excerpt',''))) > 0;

    NEW.prediction_snapshot := jsonb_build_object(
      'schema_version', 1,
      'entity_type', 'market_pattern',
      'entity_id', NEW.market_pattern_id,
      'captured_at', v_captured_at,
      'score_kind', 'pattern_confidence',
      'score_scale', '0_to_1',
      'score', v_pattern_confidence,
      'status_at_capture', v_pattern_status,
      'source_backed_company_count', v_company_count,
      'source_evidence_count', v_source_evidence_count
    );
    RETURN NEW;
  END IF;

  IF TG_TABLE_NAME = 'saas_opportunity_review_events' THEN
    IF NEW.decision NOT IN ('shortlisted','rejected') THEN
      NEW.prediction_snapshot := NULL;
      RETURN NEW;
    END IF;
    v_captured_at := COALESCE(NEW.reviewed_at, clock_timestamp());

    SELECT candidate.id, candidate.market_pattern_id, candidate.status,
           candidate.scoring_status, candidate.score_problem_evidence,
           candidate.score_business_value, candidate.score_willingness_to_pay,
           candidate.score_feasibility, candidate.score_reusability,
           candidate.score_risk, candidate.assessment_confidence,
           candidate.weighted_score, candidate.score_rationale, candidate.score_evidence
      INTO v_opportunity
    FROM public.saas_opportunities AS candidate
    WHERE candidate.id = NEW.opportunity_id;

    SELECT pattern.confidence, pattern.status
      INTO v_pattern_confidence, v_pattern_status
    FROM public.market_problem_patterns AS pattern
    WHERE pattern.id = v_opportunity.market_pattern_id;

    NEW.prediction_snapshot := jsonb_build_object(
      'schema_version', 1,
      'entity_type', 'saas_opportunity',
      'entity_id', NEW.opportunity_id,
      'captured_at', v_captured_at,
      'score_kind', 'weighted_opportunity_score',
      'score_scale', '0_to_100',
      'score', v_opportunity.weighted_score,
      'scoring_status', v_opportunity.scoring_status,
      'score_problem_evidence', v_opportunity.score_problem_evidence,
      'score_business_value', v_opportunity.score_business_value,
      'score_willingness_to_pay', v_opportunity.score_willingness_to_pay,
      'score_feasibility', v_opportunity.score_feasibility,
      'score_reusability', v_opportunity.score_reusability,
      'score_risk', v_opportunity.score_risk,
      'assessment_confidence', v_opportunity.assessment_confidence,
      'score_rationale', v_opportunity.score_rationale,
      'score_evidence', v_opportunity.score_evidence,
      'market_pattern_id', v_opportunity.market_pattern_id,
      'market_pattern_confidence', v_pattern_confidence,
      'market_pattern_status', v_pattern_status,
      'status_at_capture', v_opportunity.status
    );
    RETURN NEW;
  END IF;

  RETURN NEW;
END;
$human_prediction_snapshot$;

REVOKE ALL ON FUNCTION private.capture_human_decision_prediction_snapshot()
  FROM PUBLIC, anon, authenticated, service_role;

DROP TRIGGER IF EXISTS lead_review_prediction_snapshot ON public.lead_review_events;
CREATE TRIGGER lead_review_prediction_snapshot
BEFORE INSERT ON public.lead_review_events
FOR EACH ROW EXECUTE FUNCTION private.capture_human_decision_prediction_snapshot();

DROP TRIGGER IF EXISTS market_pattern_review_prediction_snapshot ON public.market_pattern_review_events;
CREATE TRIGGER market_pattern_review_prediction_snapshot
BEFORE INSERT ON public.market_pattern_review_events
FOR EACH ROW EXECUTE FUNCTION private.capture_human_decision_prediction_snapshot();

DROP TRIGGER IF EXISTS saas_opportunity_review_prediction_snapshot ON public.saas_opportunity_review_events;
CREATE TRIGGER saas_opportunity_review_prediction_snapshot
BEFORE INSERT ON public.saas_opportunity_review_events
FOR EACH ROW EXECUTE FUNCTION private.capture_human_decision_prediction_snapshot();

COMMENT ON COLUMN public.lead_review_events.prediction_snapshot IS
  'Immutable database-captured research score and source snapshot at approval/rejection time; NULL for nonterminal/legacy events.';
COMMENT ON COLUMN public.market_pattern_review_events.prediction_snapshot IS
  'Immutable database-captured pattern confidence and evidence coverage at validation/rejection time.';
COMMENT ON COLUMN public.saas_opportunity_review_events.prediction_snapshot IS
  'Immutable database-captured opportunity dimensions, weighted score and evidence at shortlist/rejection time.';

COMMIT;
