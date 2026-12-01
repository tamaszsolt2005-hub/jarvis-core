BEGIN;
SELECT plan(10);

SELECT ok(to_regclass('public.company_saas_recommendations') IS NOT NULL,
  'company-specific recommendation history table exists');
SELECT ok(to_regprocedure('public.record_company_saas_recommendation(uuid,jsonb,text)') IS NOT NULL,
  'admin/operator recommendation RPC exists');
SELECT ok(EXISTS (
  SELECT 1 FROM pg_trigger
  WHERE tgrelid = 'public.company_saas_recommendations'::regclass
    AND tgname = 'company_saas_recommendations_immutable_guard'
    AND NOT tgisinternal
), 'recommendation snapshots are protected by an immutable trigger');
SELECT ok((
  SELECT relrowsecurity FROM pg_class
  WHERE oid = 'public.company_saas_recommendations'::regclass
), 'recommendation history has RLS enabled');
SELECT ok(has_table_privilege('authenticated','public.company_saas_recommendations','SELECT'),
  'authenticated users have table SELECT privilege');
SELECT ok(NOT has_table_privilege('authenticated','public.company_saas_recommendations','INSERT'),
  'authenticated users cannot directly insert recommendation snapshots');
SELECT ok(NOT has_function_privilege('anon','public.record_company_saas_recommendation(uuid,jsonb,text)','EXECUTE'),
  'anonymous users cannot execute recommendation RPC');
SELECT ok(has_function_privilege('authenticated','public.record_company_saas_recommendation(uuid,jsonb,text)','EXECUTE'),
  'authenticated users can invoke the role-checked recommendation RPC');

INSERT INTO public.leads (company_name, website)
VALUES ('Company SaaS recommendation test','https://company-saas-recommendation.invalid')
RETURNING id \gset company_saas_lead_

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims',
  '{"sub":"20000000-0000-0000-0000-000000000099","role":"authenticated","app_metadata":{"role":"operator"}}',true);
SELECT public.record_company_saas_recommendation(
  :'company_saas_lead_id',
  '{
    "version":"1.0",
    "status":"provisional",
    "winner_id":"vendor-1",
    "alternatives":[{"id":"vendor-1","name":"Verified inventory SaaS"}]
  }'::jsonb,
  repeat('a',64)
) AS recommendation_id \gset company_saas_recommendation_

RESET ROLE;
SELECT ok(
  EXISTS (
    SELECT 1 FROM public.company_saas_recommendations
    WHERE id = :'company_saas_recommendation_recommendation_id'::uuid
      AND lead_id = :'company_saas_lead_id'::uuid
      AND status = 'provisional'
  ),
  'recommendation RPC persists a versioned company-scoped snapshot'
);
SELECT throws_ok(
  format(
    'UPDATE public.company_saas_recommendations SET status = %L WHERE id = %L',
    'insufficient_evidence', :'company_saas_recommendation_recommendation_id'
  ),
  '55000',
  'company_saas_recommendations_are_append_only',
  'recommendation snapshots cannot be updated'
);

SELECT * FROM finish();
ROLLBACK;
