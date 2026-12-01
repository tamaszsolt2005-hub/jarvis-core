BEGIN;
SELECT plan(10);

SELECT ok(to_regclass('public.company_saas_recommendation_reviews') IS NOT NULL,
  'company SaaS recommendation review history table exists');
SELECT ok(to_regprocedure('public.record_company_saas_recommendation_review(uuid,text,text,text,text,text,numeric,text,text)') IS NOT NULL,
  'human recommendation and pricing review RPC exists');
SELECT ok(EXISTS (
  SELECT 1 FROM pg_trigger
  WHERE tgrelid = 'public.company_saas_recommendation_reviews'::regclass
    AND tgname = 'company_saas_recommendation_reviews_immutable_guard'
    AND NOT tgisinternal
), 'recommendation reviews are append-only');
SELECT ok((
  SELECT relrowsecurity FROM pg_class
  WHERE oid = 'public.company_saas_recommendation_reviews'::regclass
), 'recommendation review history has RLS enabled');
SELECT ok(has_table_privilege('authenticated','public.company_saas_recommendation_reviews','SELECT'),
  'authenticated users can read review history');
SELECT ok(NOT has_table_privilege('authenticated','public.company_saas_recommendation_reviews','INSERT'),
  'authenticated users cannot directly insert review history');
SELECT ok(NOT has_function_privilege('anon','public.record_company_saas_recommendation_review(uuid,text,text,text,text,text,numeric,text,text)','EXECUTE'),
  'anonymous users cannot record SaaS recommendation reviews');
SELECT ok(has_function_privilege('authenticated','public.record_company_saas_recommendation_review(uuid,text,text,text,text,text,numeric,text,text)','EXECUTE'),
  'authenticated users can invoke the role-checked review RPC');

INSERT INTO public.leads (company_name, website)
VALUES ('Company SaaS review test','https://company-saas-review.invalid')
RETURNING id \gset company_saas_review_lead_
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims',
  '{"sub":"20000000-0000-0000-0000-000000000099","role":"authenticated","app_metadata":{"role":"operator"}}',true);
SELECT public.record_company_saas_recommendation(
  :'company_saas_review_lead_id',
  '{"version":"1.0","status":"provisional","winner_id":"vendor-1","alternatives":[{"id":"vendor-1","name":"Verified inventory SaaS"}]}'::jsonb,
  repeat('b',64)
) AS recommendation_id \gset company_saas_review_
SELECT public.record_company_saas_recommendation_review(
  :'company_saas_review_recommendation_id',
  'accepted',
  'A cég megerősítette a probléma prioritását.',
  'price_accepted',
  'A döntéshozó írásban elfogadta a havi 100 USD ajánlati árat.',
  'https://company-saas-review.invalid/offer',
  100,
  'USD',
  'monthly'
) AS review_id \gset company_saas_review_

RESET ROLE;
SELECT ok(
  EXISTS (
    SELECT 1 FROM public.company_saas_recommendation_reviews
    WHERE id = :'company_saas_review_review_id'::uuid
      AND recommendation_id = :'company_saas_review_recommendation_id'::uuid
      AND lead_id = :'company_saas_review_lead_id'::uuid
      AND pricing_signal = 'price_accepted'
      AND price_amount = 100
      AND price_currency = 'USD'
      AND price_period = 'monthly'
  ),
  'review RPC records explicit, company-specific pricing evidence'
);
SELECT throws_ok(
  format(
    'UPDATE public.company_saas_recommendation_reviews SET decision = %L WHERE id = %L',
    'rejected', :'company_saas_review_review_id'
  ),
  '55000',
  'company_saas_recommendation_reviews_are_append_only',
  'review history cannot be updated'
);

SELECT * FROM finish();
ROLLBACK;
