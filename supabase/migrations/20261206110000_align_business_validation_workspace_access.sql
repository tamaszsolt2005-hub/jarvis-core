-- Align validation storage with the existing Opportunity Center read model.
-- Authenticated access is shared-workspace access; no per-user roles or tenants.
BEGIN;

ALTER TABLE public.opportunity_validation_cycles
  RENAME COLUMN target_customer_segment TO target_segment;
ALTER TABLE public.opportunity_validation_cycles
  RENAME COLUMN validation_goal TO hypothesis;

ALTER TABLE public.opportunity_validation_pilots
  RENAME TO opportunity_pilot_proposals;
ALTER TABLE public.opportunity_pilot_proposals
  ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'proposed'
    CHECK (status IN ('proposed','approved','active','completed','stopped'));

-- The authenticated single-workspace session can create records. Evidence
-- records remain append-only; UPDATE/DELETE are blocked by immutable triggers.
DO $validation_insert$
DECLARE relation_name text;
BEGIN
  FOREACH relation_name IN ARRAY ARRAY[
    'opportunity_validation_cycles',
    'opportunity_customer_interviews',
    'opportunity_commercial_signals',
    'opportunity_pilot_proposals'
  ] LOOP
    EXECUTE format('GRANT INSERT ON TABLE public.%I TO authenticated', relation_name);
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', relation_name || '_shared_insert', relation_name);
    EXECUTE format(
      'CREATE POLICY %I ON public.%I FOR INSERT TO authenticated WITH CHECK (true)',
      relation_name || '_shared_insert', relation_name
    );
  END LOOP;
END;
$validation_insert$;

COMMIT;
