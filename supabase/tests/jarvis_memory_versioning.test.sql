-- Run only against an isolated PostgreSQL/Supabase test database.
BEGIN;
SELECT plan(11);

SELECT ok(
  EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema='public' AND table_name='jarvis_memory'
      AND column_name='supersedes_id'
  ),
  'memory version link column exists'
);
SELECT ok(
  EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='public.jarvis_memory'::regclass
      AND contype='f'
      AND conname='jarvis_memory_supersedes_id_fkey'
  ),
  'memory version link is a self-referencing foreign key'
);
SELECT ok(
  NOT (SELECT prosecdef FROM pg_proc WHERE oid='public.replace_jarvis_memory(uuid,text)'::regprocedure),
  'replacement RPC is SECURITY INVOKER'
);
SELECT ok(
  NOT has_function_privilege('anon','public.replace_jarvis_memory(uuid,text)','EXECUTE'),
  'anon cannot execute memory replacement'
);
SELECT ok(
  has_function_privilege('authenticated','public.replace_jarvis_memory(uuid,text)','EXECUTE'),
  'authenticated role can execute guarded memory replacement'
);

INSERT INTO public.jarvis_memory(id,category,content,source,active)
VALUES (
  'c0000000-0000-4000-8000-000000000001',
  'business_preference',
  'A régi célpiac Ausztria',
  'explicit_user_instruction',
  true
);

SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000002","role":"authenticated","app_metadata":{"role":"reader"}}',
  true
);
SELECT throws_ok(
  $reader$SELECT public.replace_jarvis_memory('c0000000-0000-4000-8000-000000000001','Az új célpiac Németország')$reader$,
  '42501', NULL, 'reader cannot replace memory'
);

SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000002","role":"authenticated","app_metadata":{"role":"operator"}}',
  true
);
SELECT throws_ok(
  $sensitive$SELECT public.replace_jarvis_memory('c0000000-0000-4000-8000-000000000001','A jelszó: supersecret123')$sensitive$,
  '22023', NULL, 'database RPC rejects sensitive replacement content'
);
SELECT lives_ok(
  $operator$SELECT public.replace_jarvis_memory('c0000000-0000-4000-8000-000000000001','Az új célpiac Németország')$operator$,
  'operator can atomically replace an active memory'
);
RESET ROLE;

SELECT is(
  (SELECT count(*) FROM public.jarvis_memory
   WHERE id='c0000000-0000-4000-8000-000000000001' AND active=false),
  1::bigint,
  'previous memory remains in history but is inactive'
);
SELECT is(
  (SELECT count(*) FROM public.jarvis_memory
   WHERE supersedes_id='c0000000-0000-4000-8000-000000000001'
     AND content='Az új célpiac Németország'
     AND category='business_preference'
     AND active=true),
  1::bigint,
  'replacement is active, linked to prior version, and retains category'
);
SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000002","role":"authenticated","app_metadata":{"role":"operator"}}',
  true
);
SELECT throws_ok(
  $replay$SELECT public.replace_jarvis_memory('c0000000-0000-4000-8000-000000000001','A harmadik célpiac')$replay$,
  'P0002', NULL, 'superseded source cannot be replaced twice'
);

SELECT * FROM finish();
ROLLBACK;
