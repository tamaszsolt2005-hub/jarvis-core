BEGIN;

GRANT SELECT ON TABLE public.company_research_snapshots TO authenticated;
DROP POLICY IF EXISTS company_research_snapshots_shared_read ON public.company_research_snapshots;
CREATE POLICY company_research_snapshots_shared_read
  ON public.company_research_snapshots
  FOR SELECT
  TO authenticated
  USING ((SELECT auth.jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

COMMIT;
