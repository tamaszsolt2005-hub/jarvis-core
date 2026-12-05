-- Persistent, single-workspace business validation records.
-- Authenticated sessions may read; only the backend service_role may write.
-- No user/tenant ownership model and no automatic opportunity score mutation.
BEGIN;

CREATE TABLE IF NOT EXISTS public.opportunity_validation_cycles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  opportunity_id uuid NOT NULL REFERENCES public.saas_opportunities(id) ON DELETE RESTRICT,
  status text NOT NULL DEFAULT 'not_started'
    CHECK (status IN ('not_started','in_progress','commercially_unproven','validated','paused','rejected')),
  hypothesis text NOT NULL CHECK (length(btrim(hypothesis)) BETWEEN 1 AND 2000),
  target_customer_segment text NOT NULL DEFAULT '' CHECK (length(target_customer_segment) <= 1200),
  validation_goal text NOT NULL DEFAULT '' CHECK (length(validation_goal) <= 2000),
  minimum_interviews integer NOT NULL DEFAULT 5 CHECK (minimum_interviews BETWEEN 1 AND 100),
  minimum_distinct_companies integer NOT NULL DEFAULT 3 CHECK (minimum_distinct_companies BETWEEN 1 AND 100),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS opportunity_validation_cycles_opportunity_idx
  ON public.opportunity_validation_cycles(opportunity_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.opportunity_customer_interviews (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  validation_cycle_id uuid NOT NULL REFERENCES public.opportunity_validation_cycles(id) ON DELETE RESTRICT,
  company_id uuid NOT NULL REFERENCES public.leads(id) ON DELETE RESTRICT,
  occurred_on date NOT NULL,
  participant_role text NOT NULL CHECK (length(btrim(participant_role)) BETWEEN 1 AND 120),
  problem_summary text NOT NULL CHECK (length(btrim(problem_summary)) BETWEEN 1 AND 1200),
  recent_example text NOT NULL CHECK (length(btrim(recent_example)) BETWEEN 1 AND 2400),
  frequency text NOT NULL CHECK (length(btrim(frequency)) BETWEEN 1 AND 240),
  impact_summary text NOT NULL CHECK (length(btrim(impact_summary)) BETWEEN 1 AND 1200),
  workaround text NOT NULL CHECK (length(btrim(workaround)) BETWEEN 1 AND 1200),
  contradicting_evidence text NOT NULL DEFAULT '' CHECK (length(contradicting_evidence) <= 1200),
  consent_status text NOT NULL CHECK (consent_status IN ('notes_only','explicit_recording','not_required')),
  recording_stored boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (recording_stored = false OR consent_status = 'explicit_recording')
);
CREATE INDEX IF NOT EXISTS opportunity_customer_interviews_cycle_idx
  ON public.opportunity_customer_interviews(validation_cycle_id, occurred_on DESC);

CREATE TABLE IF NOT EXISTS public.opportunity_commercial_signals (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  validation_cycle_id uuid NOT NULL REFERENCES public.opportunity_validation_cycles(id) ON DELETE RESTRICT,
  company_id uuid NOT NULL REFERENCES public.leads(id) ON DELETE RESTRICT,
  offer_description text NOT NULL CHECK (length(btrim(offer_description)) BETWEEN 1 AND 1200),
  wtp_tier text NOT NULL CHECK (wtp_tier IN ('W0','W1','W2','W3','W4','W5')),
  budget_status text NOT NULL DEFAULT 'unknown'
    CHECK (budget_status IN ('unknown','none','planned','approved')),
  evidence_summary text NOT NULL CHECK (length(btrim(evidence_summary)) BETWEEN 1 AND 1600),
  amount numeric(14,2),
  currency text,
  billing_period text CHECK (billing_period IN ('one_time','monthly','quarterly','annual')),
  price_reaction text CHECK (price_reaction IN ('positive','negative','conditional')),
  written_evidence_ref text NOT NULL DEFAULT '' CHECK (length(written_evidence_ref) <= 500),
  payment_reference text NOT NULL DEFAULT '' CHECK (length(payment_reference) <= 500),
  procurement_step text NOT NULL DEFAULT '' CHECK (length(procurement_step) <= 500),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (wtp_tier NOT IN ('W2','W3','W4','W5') OR (amount > 0 AND currency ~ '^[A-Z]{3}$' AND billing_period IS NOT NULL)),
  CHECK (wtp_tier <> 'W2' OR price_reaction IS NOT NULL),
  CHECK (wtp_tier <> 'W3' OR (budget_status IN ('planned','approved') AND procurement_step <> '')),
  CHECK (wtp_tier <> 'W4' OR written_evidence_ref <> ''),
  CHECK (wtp_tier <> 'W5' OR (written_evidence_ref <> '' AND payment_reference <> ''))
);
CREATE INDEX IF NOT EXISTS opportunity_commercial_signals_cycle_idx
  ON public.opportunity_commercial_signals(validation_cycle_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.opportunity_validation_pilots (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  validation_cycle_id uuid NOT NULL REFERENCES public.opportunity_validation_cycles(id) ON DELETE RESTRICT,
  company_id uuid NOT NULL REFERENCES public.leads(id) ON DELETE RESTRICT,
  scope text NOT NULL CHECK (length(btrim(scope)) BETWEEN 1 AND 2400),
  exclusions text NOT NULL CHECK (length(btrim(exclusions)) BETWEEN 1 AND 2400),
  customer_owner_role text NOT NULL CHECK (length(btrim(customer_owner_role)) BETWEEN 1 AND 240),
  stop_conditions text NOT NULL CHECK (length(btrim(stop_conditions)) BETWEEN 1 AND 2400),
  starts_on date NOT NULL,
  ends_on date NOT NULL CHECK (ends_on > starts_on),
  commercial_type text NOT NULL CHECK (commercial_type IN ('free','paid')),
  amount numeric(14,2),
  currency text,
  kpis jsonb NOT NULL CHECK (
    jsonb_typeof(kpis) = 'array' AND jsonb_array_length(kpis) BETWEEN 1 AND 3
  ),
  internal_approved boolean NOT NULL DEFAULT false,
  customer_approved boolean NOT NULL DEFAULT false,
  actual_results jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(actual_results) = 'object'),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (commercial_type <> 'paid' OR (amount > 0 AND currency ~ '^[A-Z]{3}$'))
);
CREATE INDEX IF NOT EXISTS opportunity_validation_pilots_cycle_idx
  ON public.opportunity_validation_pilots(validation_cycle_id, created_at DESC);

DO $validation_security$
DECLARE relation_name text;
BEGIN
  FOREACH relation_name IN ARRAY ARRAY[
    'opportunity_validation_cycles',
    'opportunity_customer_interviews',
    'opportunity_commercial_signals',
    'opportunity_validation_pilots'
  ] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', relation_name);
    EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC, anon, authenticated', relation_name);
    EXECUTE format('GRANT SELECT ON TABLE public.%I TO authenticated', relation_name);
    EXECUTE format('GRANT ALL ON TABLE public.%I TO service_role', relation_name);
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', relation_name || '_shared_read', relation_name);
    EXECUTE format(
      'CREATE POLICY %I ON public.%I FOR SELECT TO authenticated USING (true)',
      relation_name || '_shared_read', relation_name
    );
  END LOOP;
END;
$validation_security$;

CREATE OR REPLACE FUNCTION public.reject_opportunity_validation_evidence_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $validation_immutable$
BEGIN
  RAISE EXCEPTION USING ERRCODE = '55000', MESSAGE = 'opportunity_validation_evidence_is_append_only';
END;
$validation_immutable$;

DROP TRIGGER IF EXISTS opportunity_customer_interviews_immutable ON public.opportunity_customer_interviews;
CREATE TRIGGER opportunity_customer_interviews_immutable
BEFORE UPDATE OR DELETE ON public.opportunity_customer_interviews
FOR EACH ROW EXECUTE FUNCTION public.reject_opportunity_validation_evidence_mutation();
DROP TRIGGER IF EXISTS opportunity_commercial_signals_immutable ON public.opportunity_commercial_signals;
CREATE TRIGGER opportunity_commercial_signals_immutable
BEFORE UPDATE OR DELETE ON public.opportunity_commercial_signals
FOR EACH ROW EXECUTE FUNCTION public.reject_opportunity_validation_evidence_mutation();
DROP TRIGGER IF EXISTS opportunity_validation_pilots_immutable ON public.opportunity_validation_pilots;
CREATE TRIGGER opportunity_validation_pilots_immutable
BEFORE UPDATE OR DELETE ON public.opportunity_validation_pilots
FOR EACH ROW EXECUTE FUNCTION public.reject_opportunity_validation_evidence_mutation();

REVOKE ALL ON FUNCTION public.reject_opportunity_validation_evidence_mutation() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.reject_opportunity_validation_evidence_mutation() TO service_role;

COMMIT;
