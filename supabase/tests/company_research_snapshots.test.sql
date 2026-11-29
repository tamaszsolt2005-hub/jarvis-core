BEGIN;

DO $snapshot_schema_test$
DECLARE
  test_lead_id uuid;
  test_snapshot_id uuid := gen_random_uuid();
  stored_count integer;
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND c.relname = 'company_research_snapshots'
      AND c.relrowsecurity
  ) THEN
    RAISE EXCEPTION 'company research snapshots must have RLS enabled';
  END IF;

  IF has_table_privilege('anon', 'public.company_research_snapshots', 'SELECT')
     OR has_table_privilege('anon', 'public.company_research_snapshots', 'INSERT')
     OR has_table_privilege('authenticated', 'public.company_research_snapshots', 'INSERT')
     OR NOT has_table_privilege('authenticated', 'public.company_research_snapshots', 'SELECT') THEN
    RAISE EXCEPTION 'snapshots must be authenticated read-only and never anon-accessible';
  END IF;

  IF NOT has_table_privilege('service_role', 'public.company_research_snapshots', 'SELECT')
     OR NOT has_table_privilege('service_role', 'public.company_research_snapshots', 'INSERT') THEN
    RAISE EXCEPTION 'service_role requires backend-only read and insert access';
  END IF;

  INSERT INTO public.leads (company_name, website)
  VALUES ('Snapshot test company', 'https://snapshot-test.invalid')
  RETURNING id INTO test_lead_id;

  INSERT INTO public.company_research_snapshots (
    snapshot_id, lead_id, company_domain, schema_version, researched_at,
    content_sha256, dossier
  ) VALUES (
    test_snapshot_id, test_lead_id, 'snapshot-test.invalid', 1, now(),
    repeat('a', 64), '{"facts":[{"category":"business_model","fact":"B2B"}]}'::jsonb
  );

  SELECT count(*) INTO stored_count
  FROM public.company_research_snapshots
  WHERE lead_id = test_lead_id AND snapshot_id = test_snapshot_id
    AND dossier->'facts'->0->>'fact' = 'B2B';

  IF stored_count <> 1 THEN
    RAISE EXCEPTION 'full dossier snapshot was not persisted';
  END IF;

  BEGIN
    INSERT INTO public.company_research_snapshots (
      snapshot_id, lead_id, company_domain, schema_version, researched_at,
      content_sha256, dossier
    ) VALUES (
      test_snapshot_id, test_lead_id, 'snapshot-test.invalid', 1, now(),
      repeat('a', 64), '{}'::jsonb
    );
    RAISE EXCEPTION 'duplicate snapshot ID unexpectedly accepted';
  EXCEPTION WHEN unique_violation THEN
    NULL;
  END;
END
$snapshot_schema_test$;


-- Exercise the complete snapshot-table API role boundary under real SQL roles.
-- The surrounding test transaction keeps all fixture rows isolated.
DO $snapshot_anon_denied$
BEGIN
  SET LOCAL ROLE anon;
  BEGIN
    PERFORM count(*) FROM public.company_research_snapshots;
    RAISE EXCEPTION 'anon unexpectedly read company research snapshots';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;
  RESET ROLE;
END
$snapshot_anon_denied$;

SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000003","role":"authenticated","app_metadata":{"role":"reader"}}',
  true
);
DO $snapshot_reader$
BEGIN
  IF (SELECT count(*) FROM public.company_research_snapshots) <> 1 THEN
    RAISE EXCEPTION 'reader must read the shared snapshot';
  END IF;
  BEGIN
    INSERT INTO public.company_research_snapshots (
      snapshot_id, lead_id, company_domain, schema_version, researched_at,
      content_sha256, dossier
    ) SELECT gen_random_uuid(), id, 'snapshot-test.invalid', 1, now(),
      repeat('b',64), '{}'::jsonb
      FROM public.leads WHERE company_name='Snapshot test company';
    RAISE EXCEPTION 'reader unexpectedly inserted a snapshot';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;
END
$snapshot_reader$;

SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000002","role":"authenticated","app_metadata":{"role":"operator"}}',
  true
);
DO $snapshot_operator$
BEGIN
  IF (SELECT count(*) FROM public.company_research_snapshots) <> 1 THEN
    RAISE EXCEPTION 'operator must read the shared snapshot';
  END IF;
END
$snapshot_operator$;

SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000001","role":"authenticated","app_metadata":{"role":"admin"}}',
  true
);
DO $snapshot_admin$
BEGIN
  IF (SELECT count(*) FROM public.company_research_snapshots) <> 1 THEN
    RAISE EXCEPTION 'admin must read the shared snapshot';
  END IF;
END
$snapshot_admin$;

-- A user-editable user_metadata claim must never grant snapshot access.
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000003","role":"authenticated","user_metadata":{"role":"admin"}}',
  true
);
DO $snapshot_untrusted_claim$
BEGIN
  IF (SELECT count(*) FROM public.company_research_snapshots) <> 0 THEN
    RAISE EXCEPTION 'user_metadata role claim unexpectedly granted snapshot access';
  END IF;
END
$snapshot_untrusted_claim$;
RESET ROLE;

-- service_role is a backend-only BYPASSRLS role and may read/write snapshots.
SET LOCAL ROLE service_role;
DO $snapshot_service_role$
DECLARE
  target_lead uuid;
BEGIN
  SELECT id INTO target_lead FROM public.leads
   WHERE company_name='Snapshot test company' LIMIT 1;
  IF (SELECT count(*) FROM public.company_research_snapshots) <> 1 THEN
    RAISE EXCEPTION 'service_role must read snapshots';
  END IF;
  INSERT INTO public.company_research_snapshots (
    snapshot_id, lead_id, company_domain, schema_version, researched_at,
    content_sha256, dossier
  ) VALUES (
    gen_random_uuid(), target_lead, 'snapshot-test.invalid', 1, now(),
    repeat('c',64), '{"backend":true}'::jsonb
  );
END
$snapshot_service_role$;
RESET ROLE;

ROLLBACK;
