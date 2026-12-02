-- Behavioral security and lifecycle tests for database-backed automation switches.
-- Runs only against the isolated PostgreSQL test database; all writes roll back.
BEGIN;
SELECT plan(26);

SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid='public.jarvis_automation_controls'::regclass),
  'automation control state has RLS enabled'
);
SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid='public.jarvis_automation_control_events'::regclass),
  'automation control audit events have RLS enabled'
);
SELECT ok(
  NOT has_table_privilege('anon','public.jarvis_automation_controls','SELECT')
  AND NOT has_table_privilege('anon','public.jarvis_automation_controls','INSERT')
  AND NOT has_table_privilege('anon','public.jarvis_automation_controls','UPDATE')
  AND NOT has_table_privilege('anon','public.jarvis_automation_controls','DELETE')
  AND NOT has_table_privilege('anon','public.jarvis_automation_control_events','SELECT')
  AND NOT has_table_privilege('anon','public.jarvis_automation_control_events','INSERT')
  AND NOT has_table_privilege('anon','public.jarvis_automation_control_events','UPDATE')
  AND NOT has_table_privilege('anon','public.jarvis_automation_control_events','DELETE'),
  'anon has no direct privileges on either automation table'
);
SELECT ok(
  NOT has_table_privilege('authenticated','public.jarvis_automation_controls','SELECT')
  AND NOT has_table_privilege('authenticated','public.jarvis_automation_controls','INSERT')
  AND NOT has_table_privilege('authenticated','public.jarvis_automation_controls','UPDATE')
  AND NOT has_table_privilege('authenticated','public.jarvis_automation_controls','DELETE')
  AND NOT has_table_privilege('authenticated','public.jarvis_automation_control_events','SELECT')
  AND NOT has_table_privilege('authenticated','public.jarvis_automation_control_events','INSERT')
  AND NOT has_table_privilege('authenticated','public.jarvis_automation_control_events','UPDATE')
  AND NOT has_table_privilege('authenticated','public.jarvis_automation_control_events','DELETE'),
  'authenticated users can access automation state only through guarded RPCs'
);
SELECT ok(
  has_table_privilege('service_role','public.jarvis_automation_controls','SELECT')
  AND NOT has_table_privilege('service_role','public.jarvis_automation_controls','INSERT')
  AND NOT has_table_privilege('service_role','public.jarvis_automation_controls','UPDATE')
  AND NOT has_table_privilege('service_role','public.jarvis_automation_controls','DELETE')
  AND NOT has_table_privilege('service_role','public.jarvis_automation_control_events','SELECT')
  AND NOT has_table_privilege('service_role','public.jarvis_automation_control_events','INSERT')
  AND NOT has_table_privilege('service_role','public.jarvis_automation_control_events','UPDATE')
  AND NOT has_table_privilege('service_role','public.jarvis_automation_control_events','DELETE'),
  'service_role has read-only access to switch state and no audit-table access'
);
SELECT ok(
  has_function_privilege('authenticated','public.jarvis_automation_controls_state()','EXECUTE')
  AND has_function_privilege('authenticated','public.jarvis_automation_controls_set(jsonb,text)','EXECUTE'),
  'authenticated role can call the guarded automation RPCs'
);
SELECT ok(
  NOT has_function_privilege('anon','public.jarvis_automation_controls_state()','EXECUTE')
  AND NOT has_function_privilege('anon','public.jarvis_automation_controls_set(jsonb,text)','EXECUTE')
  AND NOT has_function_privilege('service_role','public.jarvis_automation_controls_state()','EXECUTE')
  AND NOT has_function_privilege('service_role','public.jarvis_automation_controls_set(jsonb,text)','EXECUTE'),
  'anon and service_role cannot execute the user-facing automation RPCs'
);
SELECT ok(
  (SELECT count(*)=2 AND bool_and(prosecdef)
          AND bool_and(proconfig @> ARRAY['search_path=""'])
     FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
    WHERE n.nspname='public'
      AND p.proname IN ('jarvis_automation_controls_state','jarvis_automation_controls_set')),
  'both automation RPCs are SECURITY DEFINER with a fixed empty search_path'
);
SELECT is(
  (SELECT count(*) FROM public.jarvis_automation_controls),
  5::bigint,
  'exactly five allow-listed automation switches are provisioned'
);
SELECT ok(
  (SELECT bool_and(enabled IS FALSE) FROM public.jarvis_automation_controls),
  'all automation switches start disabled'
);
SELECT is(
  (SELECT count(*) FROM public.jarvis_automation_control_events),
  0::bigint,
  'new audit history starts empty'
);

SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000003","role":"authenticated","app_metadata":{"role":"reader"}}',
  true
);
SELECT throws_ok(
  $$SELECT public.jarvis_automation_controls_state()$$,
  '42501', NULL, 'reader cannot inspect automation switches'
);
SELECT throws_ok(
  $$SELECT public.jarvis_automation_controls_set('{"daily_briefing":true}'::jsonb,'Reader must not enable automation')$$,
  '42501', NULL, 'reader cannot change automation switches'
);

SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000001","role":"authenticated","app_metadata":{"role":"admin"}}',
  true
);
SELECT is(
  (SELECT count(*) FROM jsonb_object_keys(public.jarvis_automation_controls_state()->'automations')),
  5::bigint,
  'admin can read the complete switch state through the RPC'
);
SELECT is(
  public.jarvis_automation_controls_set('{"daily_briefing":true}'::jsonb,'Enable daily briefing for approved operations')
    ->'automations'->'daily_briefing'->>'enabled',
  'true',
  'admin can enable an allow-listed switch with a reason'
);
SELECT is(
  public.jarvis_automation_controls_set('{"daily_briefing":true}'::jsonb,'Repeat the same approved state')
    ->'automations'->'daily_briefing'->>'enabled',
  'true',
  'repeating the current state is idempotent'
);
SELECT is(
  public.jarvis_automation_controls_set('{"daily_briefing":false}'::jsonb,'Disable daily briefing after test')
    ->'automations'->'daily_briefing'->>'enabled',
  'false',
  'admin can disable an allow-listed switch'
);
SELECT throws_ok(
  $$SELECT public.jarvis_automation_controls_set('{"daily_briefing":true}'::jsonb,'no')$$,
  '22023', NULL, 'short audit reasons are rejected'
);
SELECT throws_ok(
  $$SELECT public.jarvis_automation_controls_set('{"unknown_job":true}'::jsonb,'Unknown key must be rejected')$$,
  '22023', NULL, 'unknown automation keys are rejected'
);
SELECT throws_ok(
  $$SELECT public.jarvis_automation_controls_set('{"daily_briefing":"true"}'::jsonb,'Non boolean value must be rejected')$$,
  '22023', NULL, 'non-boolean automation values are rejected'
);
RESET ROLE;

SELECT is(
  (SELECT count(*) FROM public.jarvis_automation_control_events),
  2::bigint,
  'only actual state changes append audit events; idempotent writes do not'
);
SELECT ok(
  (SELECT bool_and(actor_id='10000000-0000-0000-0000-000000000001'::uuid)
          AND bool_and(length(btrim(note)) BETWEEN 5 AND 500)
          AND bool_and(automation_key='daily_briefing')
     FROM public.jarvis_automation_control_events),
  'audit events preserve the authenticated actor, allow-listed key, and reason'
);
SELECT throws_ok(
  $$UPDATE public.jarvis_automation_control_events SET note='tampered'$$,
  '55000', NULL, 'audit event UPDATE is rejected'
);
SELECT throws_ok(
  $$DELETE FROM public.jarvis_automation_control_events$$,
  '55000', NULL, 'audit event DELETE is rejected'
);
SELECT throws_ok(
  $$TRUNCATE public.jarvis_automation_control_events$$,
  '55000', NULL, 'audit event TRUNCATE is rejected'
);
SELECT is(
  (SELECT count(*) FROM public.jarvis_automation_control_events),
  2::bigint,
  'failed audit mutation attempts leave both events intact'
);

SELECT * FROM finish();
ROLLBACK;
