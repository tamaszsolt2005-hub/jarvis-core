BEGIN;
SELECT plan(3);

SELECT has_column('public','lead_email_drafts','company_saas_recommendation_id',
  'email drafts retain the accepted SaaS recommendation reference');
SELECT ok(EXISTS (
  SELECT 1
  FROM pg_constraint c
  WHERE c.conrelid = 'public.lead_email_drafts'::regclass
    AND c.confrelid = 'public.company_saas_recommendations'::regclass
    AND c.contype = 'f'
), 'email draft recommendation reference has a foreign key');
SELECT ok(EXISTS (
  SELECT 1 FROM pg_indexes
  WHERE schemaname = 'public'
    AND indexname = 'lead_email_drafts_company_saas_recommendation_idx'
), 'email draft recommendation reference has a lookup index');

SELECT * FROM finish();
ROLLBACK;
