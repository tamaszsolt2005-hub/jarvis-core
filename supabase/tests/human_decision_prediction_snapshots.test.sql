BEGIN;
SELECT plan(10);

SELECT has_column('public','lead_review_events','prediction_snapshot',
  'lead review events have an additive prediction snapshot');
SELECT has_column('public','market_pattern_review_events','prediction_snapshot',
  'market pattern review events have a prediction snapshot');
SELECT has_column('public','saas_opportunity_review_events','prediction_snapshot',
  'SaaS opportunity review events have a prediction snapshot');

INSERT INTO public.leads (company_name, website)
VALUES ('Prediction snapshot lead','https://prediction-snapshot.invalid')
RETURNING id \gset prediction_lead_

INSERT INTO public.company_research_snapshots (
  snapshot_id,lead_id,company_domain,schema_version,researched_at,content_sha256,dossier
) VALUES (
  '20000000-0000-0000-0000-000000000001',
  :'prediction_lead_id',
  'prediction-snapshot.invalid',
  1,
  '2026-11-30T12:00:00Z',
  repeat('a',64),
  '{
    "lead_fit_assessment": {
      "status":"assessed",
      "assessment_version":"1.0",
      "fit_score":80,
      "confidence":0.8,
      "evidence":[
        {"claim":"Documented operational problem","source_url":"https://prediction-snapshot.invalid/report"}
      ]
    }
  }'::jsonb
);

INSERT INTO public.market_problem_patterns (title,description,confidence,status)
VALUES ('Prediction snapshot pattern','A test pattern',0.63,'candidate')
RETURNING id \gset prediction_pattern_

INSERT INTO public.saas_opportunities (market_pattern_id,name,summary)
VALUES (:'prediction_pattern_id','Prediction snapshot opportunity','A test opportunity')
RETURNING id \gset prediction_opportunity_

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims',
  '{"sub":"20000000-0000-0000-0000-000000000099","role":"authenticated","app_metadata":{"role":"operator"}}',true);

SELECT public.record_lead_review_event(:'prediction_lead_id','approved');

SELECT is(
  (SELECT (prediction_snapshot->>'score')::numeric
   FROM public.lead_review_events WHERE lead_id=:'prediction_lead_id' AND event_type='approved'),
  80::numeric,
  'lead review captures the exact point-in-time business fit score'
);
SELECT is(
  (SELECT prediction_snapshot->>'research_snapshot_id'
   FROM public.lead_review_events WHERE lead_id=:'prediction_lead_id' AND event_type='approved'),
  '20000000-0000-0000-0000-000000000001',
  'lead review snapshot references the exact research snapshot'
);
SELECT ok(
  (SELECT prediction_snapshot->>'captured_at' IS NOT NULL
      AND prediction_snapshot->>'score_kind' = 'business_fit_score'
   FROM public.lead_review_events WHERE lead_id=:'prediction_lead_id' AND event_type='approved'),
  'lead snapshot has a capture timestamp and explicit score semantics'
);

SELECT public.review_market_pattern(
  :'prediction_pattern_id','rejected','The test pattern is not sufficiently supported.'
);
SELECT is(
  (SELECT (prediction_snapshot->>'score')::numeric
   FROM public.market_pattern_review_events WHERE market_pattern_id=:'prediction_pattern_id'),
  0.63::numeric,
  'market pattern review captures confidence at decision time'
);

SELECT public.review_market_pattern(
  :'prediction_pattern_id','under_review','The pattern requires another evidence review.'
);
SELECT is(
  (SELECT prediction_snapshot FROM public.market_pattern_review_events
   WHERE market_pattern_id=:'prediction_pattern_id' AND decision='under_review'),
  NULL::jsonb,
  'nonterminal review events do not receive a prediction snapshot'
);

SELECT public.review_saas_opportunity(
  :'prediction_opportunity_id','rejected','The test opportunity is not sufficiently supported.'
);
SELECT ok(
  (SELECT prediction_snapshot->>'score_kind' = 'weighted_opportunity_score'
      AND prediction_snapshot->>'captured_at' IS NOT NULL
      AND prediction_snapshot->>'scoring_status' = 'insufficient_evidence'
   FROM public.saas_opportunity_review_events WHERE opportunity_id=:'prediction_opportunity_id'),
  'SaaS review captures score type, timestamp and scoring state even when unscored'
);

RESET ROLE;
SELECT ok(
  has_function_privilege('authenticated','private.capture_human_decision_prediction_snapshot()','EXECUTE') = false
  AND has_function_privilege('anon','private.capture_human_decision_prediction_snapshot()','EXECUTE') = false,
  'internal snapshot trigger function is not directly executable by API roles'
);

SELECT * FROM finish();
ROLLBACK;
