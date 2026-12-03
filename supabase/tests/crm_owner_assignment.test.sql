BEGIN;
SELECT plan(13);

SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid='public.lead_customer_lifecycle'::regclass)
  AND (SELECT relrowsecurity FROM pg_class WHERE oid='public.lead_customer_lifecycle_events'::regclass),
  'CRM lifecycle and event tables keep RLS enabled'
);
SELECT ok(
  EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='public.lead_customer_lifecycle'::regclass
      AND confrelid='auth.users'::regclass
      AND contype='f'
      AND pg_get_constraintdef(oid) LIKE '%assigned_to%'
      AND pg_get_constraintdef(oid) LIKE '%ON DELETE SET NULL%'
  ),
  'current owner references Auth user and clears on account deletion'
);
SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='public.lead_customer_lifecycle_events'::regclass
      AND pg_get_constraintdef(oid) LIKE '%assigned_to_user_id%'
  ),
  'append-only audit keeps historical assignee UUID without mutable FK'
);
SELECT ok(
  has_function_privilege('authenticated','public.list_crm_assignable_users()','EXECUTE')
  AND NOT has_function_privilege('anon','public.list_crm_assignable_users()','EXECUTE')
  AND has_function_privilege('authenticated','public.assign_lead_customer_owner(uuid,uuid,text)','EXECUTE')
  AND NOT has_function_privilege('anon','public.assign_lead_customer_owner(uuid,uuid,text)','EXECUTE'),
  'only authenticated callers receive RPC execute privileges'
);

INSERT INTO auth.users (id,email,confirmed_at,raw_user_meta_data,raw_app_meta_data) VALUES
 ('10000000-0000-0000-0000-000000000003','user-one@jarvis.invalid',now(),'{"full_name":"User One"}','{}'),
 ('10000000-0000-0000-0000-000000000004','user-two@jarvis.invalid',now(),'{"full_name":"User Two"}','{}'),
 ('10000000-0000-0000-0000-000000000005','user-three@jarvis.invalid',now(),'{"full_name":"User Three"}','{}'),
 ('10000000-0000-0000-0000-000000000006','unconfirmed@jarvis.invalid',NULL,'{}','{}');

INSERT INTO public.leads (company_name,website)
VALUES ('CRM owner fixture','https://crm-owner.invalid')
RETURNING id \gset owner_lead_
INSERT INTO public.lead_review_states (lead_id,review_status)
VALUES (:'owner_lead_id','approved');

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims',
 '{"sub":"10000000-0000-0000-0000-000000000003","role":"authenticated"}',true);

SELECT is(
 (SELECT count(*) FROM public.list_crm_assignable_users()),
 3::bigint,
 'directory lists every confirmed Auth user without returning application roles'
);
SELECT lives_ok(
 'SELECT public.assign_lead_customer_owner(' ||
 quote_literal(:'owner_lead_id') || '::uuid,' ||
 quote_literal('10000000-0000-0000-0000-000000000004') || '::uuid,' ||
 quote_literal('Assign account owner for follow-up') || ')',
 'authenticated user can assign any confirmed user to an approved lead'
);
SELECT is(
 (SELECT assigned_to FROM public.lead_customer_lifecycle WHERE lead_id=:'owner_lead_id'),
 '10000000-0000-0000-0000-000000000004'::uuid,
 'assignment updates the current lifecycle owner'
);
SELECT is(
 (SELECT count(*) FROM public.lead_customer_lifecycle_events
  WHERE lead_id=:'owner_lead_id' AND event_type='owner_assigned'
    AND summary='Assign account owner for follow-up'
    AND assigned_to_user_id='10000000-0000-0000-0000-000000000004'),
 1::bigint,
 'assignment appends a reasoned audit event'
);
SELECT lives_ok(
 'SELECT public.assign_lead_customer_owner(' ||
 quote_literal(:'owner_lead_id') || '::uuid,' ||
 quote_literal('10000000-0000-0000-0000-000000000005') || '::uuid,' ||
 quote_literal('Reassign account owner for follow-up') || ')',
 'the same authenticated user can reassign to another confirmed user'
);
SELECT is(
 (SELECT assigned_to FROM public.lead_customer_lifecycle WHERE lead_id=:'owner_lead_id'),
 '10000000-0000-0000-0000-000000000005'::uuid,
 'reassignment updates the current owner without role checks'
);
SELECT set_config('request.jwt.claims',
 '{"sub":"10000000-0000-0000-0000-000000000005","role":"authenticated"}',true);
SELECT is(
 (SELECT count(*) FROM public.list_crm_assignable_users()),
 3::bigint,
 'any confirmed authenticated user can read the role-free user directory'
);
SELECT lives_ok(
 'SELECT public.assign_lead_customer_owner(' ||
 quote_literal(:'owner_lead_id') || '::uuid,NULL,' ||
 quote_literal('Unassign owner after reassignment') || ')',
 'any authenticated user can explicitly remove an owner with an audit reason'
);

RESET ROLE;
SELECT throws_ok(
 'UPDATE public.lead_customer_lifecycle_events SET summary=summary WHERE lead_id=' ||
 quote_literal(:'owner_lead_id') || '::uuid',
 '55000','lead_customer_lifecycle_events_are_append_only',
 'owner assignment audit remains append-only'
);
SELECT * FROM finish();
ROLLBACK;
