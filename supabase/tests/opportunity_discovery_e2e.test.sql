-- Integrated isolated-PostgreSQL path: two source-backed companies -> human
-- pattern validation -> SaaS review/shortlist -> evidence-backed assessment.
-- Discovery clustering/provider scoring are separately exercised in Python with fakes.
BEGIN;
SELECT plan(18);

SELECT has_table('public','market_pattern_review_events',
  'market pattern human review history exists');
SELECT has_table('public','saas_opportunity_review_events',
  'SaaS candidate human review history exists');
SELECT has_table('public','opportunity_assessments',
  'approved opportunity assessment history exists');

INSERT INTO public.leads (company_name, website)
VALUES ('Opportunity E2E company one','https://opportunity-e2e-one.invalid')
RETURNING id \gset opportunity_e2e_lead_one_
INSERT INTO public.leads (company_name, website)
VALUES ('Opportunity E2E company two','https://opportunity-e2e-two.invalid')
RETURNING id \gset opportunity_e2e_lead_two_

INSERT INTO public.business_pain_hypotheses
  (lead_id,statement,category,confidence,status,evidence)
VALUES
  (:'opportunity_e2e_lead_one_id',
   'Manual invoice reconciliation consumes several hours each week',
   'finance',0.72,'supported',
   '[{"source_url":"https://opportunity-e2e-one.invalid/report","excerpt":"Finance staff manually reconcile invoices for several hours each week.","evidence_type":"supporting"}]'::jsonb)
RETURNING id \gset opportunity_e2e_pain_one_
INSERT INTO public.business_pain_hypotheses
  (lead_id,statement,category,confidence,status,evidence)
VALUES
  (:'opportunity_e2e_lead_two_id',
   'Manual invoice reconciliation requires repeated weekly work',
   'finance',0.69,'hypothesis',
   '[{"source_url":"https://opportunity-e2e-two.invalid/report","excerpt":"The team repeats manual invoice reconciliation every week.","evidence_type":"supporting"}]'::jsonb)
RETURNING id \gset opportunity_e2e_pain_two_

INSERT INTO public.market_problem_patterns (title,description,confidence,status)
VALUES (
  'Cross-company invoice reconciliation',
  'Two independent source-backed company pain hypotheses',
  0.705,'candidate'
)
RETURNING id \gset opportunity_e2e_pattern_
INSERT INTO public.market_pattern_pains (market_pattern_id,company_pain_id)
VALUES
  (:'opportunity_e2e_pattern_id',:'opportunity_e2e_pain_one_id'),
  (:'opportunity_e2e_pattern_id',:'opportunity_e2e_pain_two_id');

-- One deterministic mock assessment payload is reused for negative and
-- positive database-gate checks; no provider/network call occurs in SQL.
CREATE TEMP TABLE opportunity_e2e_assessment_payload AS
SELECT
  '10000000-0000-0000-0000-000000000203'::uuid AS idempotency_key,
  80::numeric AS score_problem_evidence,
  70::numeric AS score_business_value,
  60::numeric AS score_willingness_to_pay,
  90::numeric AS score_feasibility,
  80::numeric AS score_reusability,
  20::numeric AS score_risk,
  0.82::numeric AS assessment_confidence,
  '{"problem_evidence":"Two source-backed company records","business_value":"Repeated manual work","willingness_to_pay":"No confirmed WTP; further validation required","feasibility":"Workflow appears technically tractable","reusability":"The same category of workflow appears at two companies","risk":"Demand and willingness to pay remain unproven"}'::jsonb AS score_rationale,
  jsonb_build_object(
    'problem_evidence',jsonb_build_array(
      jsonb_build_object('pain_hypothesis_id',:'opportunity_e2e_pain_one_id','source_url','https://opportunity-e2e-one.invalid/report','excerpt','Finance staff manually reconcile invoices for several hours each week.','observed_at','undated','evidence_type','supporting')),
    'business_value',jsonb_build_array(
      jsonb_build_object('pain_hypothesis_id',:'opportunity_e2e_pain_two_id','source_url','https://opportunity-e2e-two.invalid/report','excerpt','The team repeats manual invoice reconciliation every week.','observed_at','undated','evidence_type','supporting')),
    'willingness_to_pay',jsonb_build_array(
      jsonb_build_object('pain_hypothesis_id',:'opportunity_e2e_pain_one_id','source_url','https://opportunity-e2e-one.invalid/report','excerpt','Finance staff manually reconcile invoices for several hours each week.','observed_at','undated','evidence_type','context')),
    'feasibility',jsonb_build_array(
      jsonb_build_object('pain_hypothesis_id',:'opportunity_e2e_pain_two_id','source_url','https://opportunity-e2e-two.invalid/report','excerpt','The team repeats manual invoice reconciliation every week.','observed_at','undated','evidence_type','supporting')),
    'reusability',jsonb_build_array(
      jsonb_build_object('pain_hypothesis_id',:'opportunity_e2e_pain_one_id','source_url','https://opportunity-e2e-one.invalid/report','excerpt','Finance staff manually reconcile invoices for several hours each week.','observed_at','undated','evidence_type','supporting')),
    'risk',jsonb_build_array(
      jsonb_build_object('pain_hypothesis_id',:'opportunity_e2e_pain_two_id','source_url','https://opportunity-e2e-two.invalid/report','excerpt','The team repeats manual invoice reconciliation every week.','observed_at','undated','evidence_type','context'))
  ) AS score_evidence,
  'mock-provider'::text AS evaluator_model,
  'opportunity-evaluator-e2e-v1'::text AS evaluator_version;
GRANT SELECT ON opportunity_e2e_assessment_payload TO authenticated;


-- A user-editable user_metadata role must not authorize pattern review.
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000201","role":"authenticated","user_metadata":{"role":"admin"}}',true);
SELECT throws_ok(
  'SELECT public.review_market_pattern(' || quote_literal(:'opportunity_e2e_pattern_id') ||
  '::uuid,''validated'',''Spoofed admin role must not authorize this review.'')',
  '42501','market_pattern_review_requires_admin_or_operator',
  'user_metadata role spoof cannot validate a market pattern'
);

SELECT set_config('request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000202","role":"authenticated","app_metadata":{"role":"operator"}}',true);
SELECT ok(
  public.review_market_pattern(
    :'opportunity_e2e_pattern_id','validated',
    'Two independent companies have source-backed evidence.'
  ) IS NOT NULL,
  'operator validates a pattern only after the two-company evidence gate'
);
SELECT is(
  (SELECT status FROM public.market_problem_patterns WHERE id=:'opportunity_e2e_pattern_id'),
  'validated','validated pattern status is persisted'
);
SELECT is(
  (SELECT count(*)::integer FROM public.market_pattern_review_events
   WHERE market_pattern_id=:'opportunity_e2e_pattern_id'),
  1,'pattern decision and rationale are recorded once'
);

RESET ROLE;
INSERT INTO public.saas_opportunities (market_pattern_id,name,summary,status)
VALUES (
  :'opportunity_e2e_pattern_id',
  'Invoice reconciliation assistant',
  'A candidate workflow product requiring further customer validation',
  'draft'
)
RETURNING id \gset opportunity_e2e_candidate_

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000202","role":"authenticated","app_metadata":{"role":"operator"}}',true);


SELECT throws_ok(
  'INSERT INTO public.opportunity_assessments (opportunity_id,market_pattern_id,idempotency_key,score_problem_evidence,score_business_value,score_willingness_to_pay,score_feasibility,score_reusability,score_risk,assessment_confidence,score_rationale,score_evidence,evaluator_model,evaluator_version) SELECT ' ||
  quote_literal(:'opportunity_e2e_candidate_id') || '::uuid,' ||
  quote_literal(:'opportunity_e2e_pattern_id') || '::uuid,idempotency_key,score_problem_evidence,score_business_value,score_willingness_to_pay,score_feasibility,score_reusability,score_risk,assessment_confidence,score_rationale,score_evidence,evaluator_model,evaluator_version FROM pg_temp.opportunity_e2e_assessment_payload',
  '23514','opportunity_must_be_shortlisted_before_assessment',
  'draft candidate cannot receive an assessment'
);

-- The SaaS review RPC is also protected from user_metadata role spoofing.
SELECT set_config('request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000204","role":"authenticated","user_metadata":{"role":"admin"}}',true);
SELECT throws_ok(
  'SELECT public.review_saas_opportunity(' || quote_literal(:'opportunity_e2e_candidate_id') ||
  '::uuid,''shortlisted'',''Spoofed admin role must not shortlist this candidate.'')',
  '42501','saas_opportunity_review_requires_admin_or_operator',
  'user_metadata role spoof cannot shortlist a SaaS candidate'
);

SELECT set_config('request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000202","role":"authenticated","app_metadata":{"role":"operator"}}',true);
SELECT ok(
  public.review_saas_opportunity(
    :'opportunity_e2e_candidate_id','under_review',
    'Verify customer demand and implementation requirements.'
  ) IS NOT NULL,
  'operator moves the generated draft into human review'
);
SELECT is(
  (SELECT status FROM public.saas_opportunities WHERE id=:'opportunity_e2e_candidate_id'),
  'under_review','candidate remains unscored while under review'
);
SELECT throws_ok(
  'INSERT INTO public.opportunity_assessments (opportunity_id,market_pattern_id,idempotency_key,score_problem_evidence,score_business_value,score_willingness_to_pay,score_feasibility,score_reusability,score_risk,assessment_confidence,score_rationale,score_evidence,evaluator_model,evaluator_version) SELECT ' ||
  quote_literal(:'opportunity_e2e_candidate_id') || '::uuid,' ||
  quote_literal(:'opportunity_e2e_pattern_id') || '::uuid,idempotency_key,score_problem_evidence,score_business_value,score_willingness_to_pay,score_feasibility,score_reusability,score_risk,assessment_confidence,score_rationale,score_evidence,evaluator_model,evaluator_version FROM pg_temp.opportunity_e2e_assessment_payload',
  '23514','opportunity_must_be_shortlisted_before_assessment',
  'under-review candidate cannot receive an assessment'
);
SELECT ok(
  public.review_saas_opportunity(
    :'opportunity_e2e_candidate_id','shortlisted',
    'Two-company pattern reviewed; proceed to evaluator preview.'
  ) IS NOT NULL,
  'operator explicitly shortlists the candidate after review'
);
SELECT is(
  (SELECT status FROM public.saas_opportunities WHERE id=:'opportunity_e2e_candidate_id'),
  'shortlisted','candidate reaches the evaluator gate only after explicit shortlist'
);

SELECT lives_ok(
  'INSERT INTO public.opportunity_assessments (opportunity_id,market_pattern_id,idempotency_key,score_problem_evidence,score_business_value,score_willingness_to_pay,score_feasibility,score_reusability,score_risk,assessment_confidence,score_rationale,score_evidence,evaluator_model,evaluator_version) SELECT ' ||
  quote_literal(:'opportunity_e2e_candidate_id') || '::uuid,' ||
  quote_literal(:'opportunity_e2e_pattern_id') || '::uuid,idempotency_key,score_problem_evidence,score_business_value,score_willingness_to_pay,score_feasibility,score_reusability,score_risk,assessment_confidence,score_rationale,score_evidence,evaluator_model,evaluator_version FROM pg_temp.opportunity_e2e_assessment_payload',
  'shortlisted candidate with exact linked source evidence can be explicitly approved'
);
SELECT is(
  (SELECT weighted_score FROM public.opportunity_assessments
   WHERE idempotency_key='10000000-0000-0000-0000-000000000203'),
  76.50::numeric,'database computes the final weighted score from the six dimensions'
);
SELECT is(
  (SELECT approved_by::text FROM public.opportunity_assessments
   WHERE idempotency_key='10000000-0000-0000-0000-000000000203'),
  '10000000-0000-0000-0000-000000000202',
  'assessment approval actor is the authenticated operator'
);
SELECT is(
  (SELECT count(*)::integer FROM public.saas_opportunity_review_events
   WHERE opportunity_id=:'opportunity_e2e_candidate_id'),
  2,'under-review and shortlist decisions both remain in append-only history'
);

RESET ROLE;
SELECT * FROM finish();
ROLLBACK;
