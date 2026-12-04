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

  INSERT INTO public.leads (id, company_name, website)
  VALUES ('10000000-0000-0000-0000-000000000004', 'Snapshot test company', 'https://snapshot-test.invalid')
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
SET LOCAL ROLE anon;
DO $snapshot_anon_denied$
DECLARE
  denied boolean;
BEGIN
  denied := false;
  BEGIN
    PERFORM count(*) FROM public.company_research_snapshots;
  EXCEPTION WHEN insufficient_privilege THEN
    denied := true;
  END;
  IF NOT denied THEN RAISE EXCEPTION 'anon unexpectedly read company research snapshots'; END IF;

  denied := false;
  BEGIN
    INSERT INTO public.company_research_snapshots (
      snapshot_id, lead_id, company_domain, schema_version, researched_at,
      content_sha256, dossier
    ) VALUES (
      gen_random_uuid(), '10000000-0000-0000-0000-000000000004',
      'snapshot-test.invalid', 1, now(), repeat('d',64), '{}'::jsonb
    );
  EXCEPTION WHEN insufficient_privilege THEN
    denied := true;
  END;
  IF NOT denied THEN RAISE EXCEPTION 'anon unexpectedly inserted a snapshot'; END IF;

  denied := false;
  BEGIN
    UPDATE public.company_research_snapshots SET dossier='{"anon":true}'::jsonb;
  EXCEPTION WHEN insufficient_privilege THEN
    denied := true;
  END;
  IF NOT denied THEN RAISE EXCEPTION 'anon unexpectedly updated snapshots'; END IF;

  denied := false;
  BEGIN
    DELETE FROM public.company_research_snapshots;
  EXCEPTION WHEN insufficient_privilege THEN
    denied := true;
  END;
  IF NOT denied THEN RAISE EXCEPTION 'anon unexpectedly deleted snapshots'; END IF;
END
$snapshot_anon_denied$;
RESET ROLE;

SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000003","role":"authenticated","app_metadata":{"role":"reader"}}',
  true
);
DO $snapshot_authenticated$
BEGIN
  IF (SELECT count(*) FROM public.company_research_snapshots) <> 1 THEN
    RAISE EXCEPTION 'authenticated user must read the shared snapshot';
  END IF;
  BEGIN
    INSERT INTO public.company_research_snapshots (
      snapshot_id, lead_id, company_domain, schema_version, researched_at,
      content_sha256, dossier
    ) VALUES (
      gen_random_uuid(), '10000000-0000-0000-0000-000000000004',
      'snapshot-test.invalid', 1, now(), repeat('b',64), '{}'::jsonb
    );
    RAISE EXCEPTION 'authenticated user unexpectedly inserted a snapshot';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;
END
$snapshot_authenticated$;

RESET ROLE;

-- service_role is a backend-only BYPASSRLS role and may read/write snapshots.
SET LOCAL ROLE service_role;
DO $snapshot_service_role$
BEGIN
  IF (SELECT count(*) FROM public.company_research_snapshots) <> 1 THEN
    RAISE EXCEPTION 'service_role must read snapshots';
  END IF;
  INSERT INTO public.company_research_snapshots (
    snapshot_id, lead_id, company_domain, schema_version, researched_at,
    content_sha256, dossier
  ) VALUES (
    gen_random_uuid(), '10000000-0000-0000-0000-000000000004', 'snapshot-test.invalid', 1, now(),
    repeat('c',64), '{"backend":true}'::jsonb
  );
END
$snapshot_service_role$;
RESET ROLE;

-- Complete CRUD matrix for the snapshot relation. This is executed under
-- actual PostgreSQL roles, not only inferred from JWT claims or catalog grants.
DO $snapshot_crud_acl$
BEGIN
  IF has_table_privilege('anon','public.company_research_snapshots','SELECT')
     OR has_table_privilege('anon','public.company_research_snapshots','INSERT')
     OR has_table_privilege('anon','public.company_research_snapshots','UPDATE')
     OR has_table_privilege('anon','public.company_research_snapshots','DELETE') THEN
    RAISE EXCEPTION 'anon must have no snapshot table privileges';
  END IF;
  IF NOT has_table_privilege('authenticated','public.company_research_snapshots','SELECT')
     OR has_table_privilege('authenticated','public.company_research_snapshots','INSERT')
     OR has_table_privilege('authenticated','public.company_research_snapshots','UPDATE')
     OR has_table_privilege('authenticated','public.company_research_snapshots','DELETE') THEN
    RAISE EXCEPTION 'authenticated snapshot grants must be SELECT-only';
  END IF;
  IF NOT has_table_privilege('service_role','public.company_research_snapshots','SELECT')
     OR NOT has_table_privilege('service_role','public.company_research_snapshots','INSERT')
     OR has_table_privilege('service_role','public.company_research_snapshots','UPDATE')
     OR has_table_privilege('service_role','public.company_research_snapshots','DELETE') THEN
    RAISE EXCEPTION 'service_role snapshot grants must be SELECT/INSERT-only';
  END IF;
END
$snapshot_crud_acl$;

-- Verify actual UPDATE and DELETE attempts are rejected for the authenticated user.
SET LOCAL ROLE authenticated;
DO $snapshot_authenticated_crud_denied$
DECLARE
  auth_context text;
  claims jsonb;
  denied boolean;
BEGIN
  FOREACH auth_context IN ARRAY ARRAY['authenticated_user'] LOOP
    claims := jsonb_build_object(
      'sub','10000000-0000-0000-0000-000000000003',
      'role','authenticated',
      'app_metadata',jsonb_build_object('role','reader')
    );
    PERFORM set_config('request.jwt.claims',claims::text,true);

    denied := false;
    BEGIN
      INSERT INTO public.company_research_snapshots (
        snapshot_id, lead_id, company_domain, schema_version, researched_at,
        content_sha256, dossier
      ) VALUES (
        gen_random_uuid(), '10000000-0000-0000-0000-000000000004',
        'snapshot-test.invalid', 1, now(), repeat('e',64), '{}'::jsonb
      );
    EXCEPTION WHEN insufficient_privilege THEN
      denied := true;
    END;
    IF NOT denied THEN
      RAISE EXCEPTION '% unexpectedly inserted a snapshot', auth_context;
    END IF;

    denied := false;
    BEGIN
      UPDATE public.company_research_snapshots
         SET dossier='{"tampered":true}'::jsonb
       WHERE company_domain='snapshot-test.invalid';
    EXCEPTION WHEN insufficient_privilege THEN
      denied := true;
    END;
    IF NOT denied THEN
      RAISE EXCEPTION '% unexpectedly updated a snapshot', auth_context;
    END IF;

    denied := false;
    BEGIN
      DELETE FROM public.company_research_snapshots
       WHERE company_domain='snapshot-test.invalid';
    EXCEPTION WHEN insufficient_privilege THEN
      denied := true;
    END;
    IF NOT denied THEN
      RAISE EXCEPTION '% unexpectedly deleted a snapshot', auth_context;
    END IF;
  END LOOP;
END
$snapshot_authenticated_crud_denied$;
RESET ROLE;

-- service_role is backend-only and may append, but may not mutate history.
SET LOCAL ROLE service_role;
DO $snapshot_service_mutation_denied$
DECLARE
  denied boolean;
BEGIN
  denied := false;
  BEGIN
    UPDATE public.company_research_snapshots
       SET dossier='{"tampered":true}'::jsonb
     WHERE company_domain='snapshot-test.invalid';
  EXCEPTION WHEN insufficient_privilege THEN
    denied := true;
  END;
  IF NOT denied THEN RAISE EXCEPTION 'service_role unexpectedly updated a snapshot'; END IF;

  denied := false;
  BEGIN
    DELETE FROM public.company_research_snapshots
     WHERE company_domain='snapshot-test.invalid';
  EXCEPTION WHEN insufficient_privilege THEN
    denied := true;
  END;
  IF NOT denied THEN RAISE EXCEPTION 'service_role unexpectedly deleted a snapshot'; END IF;
END
$snapshot_service_mutation_denied$;
RESET ROLE;

ROLLBACK;
