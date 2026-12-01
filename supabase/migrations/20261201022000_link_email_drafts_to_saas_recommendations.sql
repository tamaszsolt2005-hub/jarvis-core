-- Bind every newly generated Email-to-SaaS draft to its accepted company-specific recommendation.
-- Some backup/restore fixtures intentionally omit the optional email workflow tables.
-- In production and the full application schema the table exists and receives the additive link.
BEGIN;

DO $migration$
BEGIN
  IF to_regclass('public.lead_email_drafts') IS NOT NULL THEN
    ALTER TABLE public.lead_email_drafts
      ADD COLUMN IF NOT EXISTS company_saas_recommendation_id uuid
      REFERENCES public.company_saas_recommendations(id) ON DELETE RESTRICT;

    CREATE INDEX IF NOT EXISTS lead_email_drafts_company_saas_recommendation_idx
      ON public.lead_email_drafts(company_saas_recommendation_id)
      WHERE company_saas_recommendation_id IS NOT NULL;

    COMMENT ON COLUMN public.lead_email_drafts.company_saas_recommendation_id IS
      'Accepted company-specific SaaS recommendation used as the source for this Email-to-SaaS draft.';
  END IF;
END;
$migration$;

COMMIT;
