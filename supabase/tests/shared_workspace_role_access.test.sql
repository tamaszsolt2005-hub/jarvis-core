-- Isolated PostgreSQL contract for the single authenticated JARVIS user model.
BEGIN;
SELECT plan(14);

SELECT ok(
  (SELECT bool_and(relrowsecurity) FROM pg_class
   WHERE oid = ANY(ARRAY[
     'public.leads'::regclass, 'public.tasks'::regclass,
     'public.email_drafts'::regclass, 'public.settings'::regclass,
     'public.jarvis_memory'::regclass, 'public.posts'::regclass,
     'public.logs'::regclass
   ])),
  'RLS remains enabled on all shared workspace tables'
);
SELECT ok(NOT has_table_privilege('anon','public.leads','SELECT'),
  'anonymous callers cannot read workspace data');
SELECT ok(has_table_privilege('authenticated','public.leads','SELECT'),
  'authenticated users receive workspace SELECT grants');
SELECT ok(NOT has_table_privilege('authenticated','public.leads','INSERT'),
  'lead creation remains restricted to the atomic company RPC');
SELECT ok(NOT has_table_privilege('authenticated','public.tasks','INSERT'),
  'task writes remain restricted to the atomic approval RPC');
SELECT ok(NOT has_table_privilege('authenticated','public.jarvis_proactive_state','SELECT'),
  'machine-owned proactive state remains inaccessible to users');

SELECT ok(NOT EXISTS (
  SELECT 1
  FROM pg_policy p
  JOIN pg_class c ON c.oid=p.polrelid
  JOIN pg_namespace n ON n.oid=c.relnamespace
  WHERE n.nspname='public'
    AND (
      COALESCE(pg_get_expr(p.polqual,p.polrelid),'') ILIKE '%app_metadata%'
      OR COALESCE(pg_get_expr(p.polwithcheck,p.polrelid),'') ILIKE '%app_metadata%'
    )
), 'no public RLS policy consults application metadata roles');

SELECT ok(NOT EXISTS (
  SELECT 1
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid=p.pronamespace
  WHERE p.prokind='f' AND n.nspname IN ('public','private')
    AND pg_get_functiondef(p.oid) ILIKE '%app_metadata%'
), 'no active public/private function consults application metadata roles');

INSERT INTO public.leads (id, company_name, status)
VALUES ('a0000000-0000-4000-8000-000000000001','Roleless shared fixture','new');
INSERT INTO public.settings (key,value)
VALUES ('roleless_workspace_fixture','{"enabled":true}'::jsonb);
INSERT INTO public.logs (module,message,level,action,status)
VALUES ('roleless_test','existing audit fixture','info','fixture','success');

SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000003","role":"authenticated"}',
  true
);

SELECT is(
  (SELECT count(*) FROM public.leads WHERE id='a0000000-0000-4000-8000-000000000001'),
  1::bigint,
  'a confirmed Auth user without app_metadata can read shared leads'
);
SELECT throws_ok(
  'INSERT INTO public.leads (company_name,status) VALUES (''Roleless insert'',''new'')',
  '42501', NULL,
  'roleless authentication does not bypass atomic lead creation'
);
SELECT is(
  (SELECT count(*) FROM public.settings WHERE key='roleless_workspace_fixture'),
  1::bigint,
  'the same authenticated user can read settings without an application role'
);
SELECT lives_ok(
  $$UPDATE public.settings SET value='{"enabled":false}'::jsonb WHERE key='roleless_workspace_fixture'$$,
  'the same authenticated user can manage settings without an application role'
);
SELECT is(
  (SELECT count(*) FROM public.logs WHERE module='roleless_test'),
  1::bigint,
  'the same authenticated user can read the audit history'
);
SELECT throws_ok(
  $$INSERT INTO public.tasks (title) VALUES ('Direct write must remain blocked')$$,
  '42501', NULL,
  'application-role removal does not bypass task approval gating'
);

ROLLBACK;
