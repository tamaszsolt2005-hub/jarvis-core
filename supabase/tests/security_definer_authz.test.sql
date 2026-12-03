-- Behavioral authorization tests for the eight public SECURITY DEFINER RPCs
-- flagged by the Supabase Security Advisor. Isolated PostgreSQL only.
-- No worker is started and no email is sent; eligibility only writes a test queue row.
BEGIN;
SELECT plan(28);

SELECT ok(
  (SELECT count(*) = 8
          AND bool_and(prosecdef)
          AND bool_and(proconfig @> ARRAY['search_path=""'])
     FROM pg_proc p
     JOIN pg_namespace n ON n.oid=p.pronamespace
    WHERE n.nspname='public'
      AND p.proname = ANY(ARRAY[
        'company_research_worker_control_state',
        'company_research_worker_set_paused',
        'evaluate_lead_email_send_eligibility',
        'record_lead_customer_lifecycle_event',
        'record_lead_email_contact_permission',
        'record_lead_email_event',
        'record_lead_review_event',
        'suppress_lead_email_recipient'
      ])),
  'all eight reviewed RPCs are SECURITY DEFINER with an empty fixed search_path'
);

SELECT ok(
  NOT has_function_privilege('anon','public.company_research_worker_control_state()','EXECUTE')
  AND NOT has_function_privilege('anon','public.company_research_worker_set_paused(boolean,text)','EXECUTE')
  AND NOT has_function_privilege('anon','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE')
  AND NOT has_function_privilege('anon','public.record_lead_customer_lifecycle_event(uuid,text,text,text,text,text,date)','EXECUTE')
  AND NOT has_function_privilege('anon','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE')
  AND NOT has_function_privilege('anon','public.record_lead_email_event(uuid,text,text,text)','EXECUTE')
  AND NOT has_function_privilege('anon','public.record_lead_review_event(uuid,text,text,text,text,text)','EXECUTE')
  AND NOT has_function_privilege('anon','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE'),
  'anon cannot EXECUTE any of the eight reviewed SECURITY DEFINER RPCs'
);

SELECT ok(
  has_function_privilege('authenticated','public.company_research_worker_control_state()','EXECUTE')
  AND has_function_privilege('authenticated','public.company_research_worker_set_paused(boolean,text)','EXECUTE')
  AND has_function_privilege('authenticated','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE')
  AND has_function_privilege('authenticated','public.record_lead_customer_lifecycle_event(uuid,text,text,text,text,text,date)','EXECUTE')
  AND has_function_privilege('authenticated','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE')
  AND has_function_privilege('authenticated','public.record_lead_email_event(uuid,text,text,text)','EXECUTE')
  AND has_function_privilege('authenticated','public.record_lead_review_event(uuid,text,text,text,text,text)','EXECUTE')
  AND has_function_privilege('authenticated','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE'),
  'authenticated EXECUTE grants are present; function bodies require a verified Auth identity and retain business invariants'
);

INSERT INTO public.leads(id,company_name) VALUES
 ('a0000000-0000-4000-8000-000000000101','SECURITY DEFINER authorization fixture'),
 ('a0000000-0000-4000-8000-000000000102','SECURITY DEFINER review fixture');

INSERT INTO public.lead_review_states(lead_id,review_status)
VALUES ('a0000000-0000-4000-8000-000000000101','approved');

INSERT INTO public.lead_email_drafts(
 id,lead_id,subject,body,recipient_email,recipient_source_url,status
) VALUES (
 'b0000000-0000-4000-8000-000000000101',
 'a0000000-0000-4000-8000-000000000101',
 'Authorization fixture',
 'A sufficiently long isolated test body that is never delivered.',
 'security-definer-test@example.invalid',
 'https://example.invalid/evidence',
 'draft'
);

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims',
 '{"role":"authenticated"}',true);
SELECT throws_ok(
 $$SELECT public.company_research_worker_control_state()$$,
 '42501', NULL, 'worker control state rejects a privileged role claim without an authenticated user id'
);
SELECT throws_ok(
 $$SELECT public.company_research_worker_set_paused(true,'Missing user id must not pause worker')$$,
 '42501', NULL, 'worker pause rejects a privileged role claim without an authenticated user id'
);

-- Authenticated user one: every JARVIS business RPC is available without an application role.
SELECT set_config('request.jwt.claims',
 '{"sub":"10000000-0000-0000-0000-000000000002","role":"authenticated"}',true);
SELECT ok(public.company_research_worker_control_state() IS NOT NULL,'authenticated user may read worker control state');
SELECT ok(public.company_research_worker_set_paused(true,'Operator CI authorization test') IS NOT NULL,'operator may pause worker with an audit note');
SELECT ok(public.evaluate_lead_email_send_eligibility('b0000000-0000-4000-8000-000000000101') IS NOT NULL,'operator may evaluate email eligibility without sending');
SELECT ok(public.record_lead_customer_lifecycle_event(
 'a0000000-0000-4000-8000-000000000101','stage_changed','contacted',NULL,'Operator CI lifecycle authorization test',NULL,NULL
) IS NOT NULL,'operator may record CRM lifecycle changes');
SELECT ok(public.record_lead_email_contact_permission(
 'a0000000-0000-4000-8000-000000000101','security-definer-test@example.invalid',
 'authorized','explicit_consent','Operator CI authorization evidence',NULL,NULL
) IS NOT NULL,'operator may record contact permission');
SELECT ok(public.record_lead_email_event(
 'b0000000-0000-4000-8000-000000000101','generated','Operator CI authorization test',NULL
) IS NOT NULL,'operator may record lead-email history');
SELECT ok(public.record_lead_review_event(
 'a0000000-0000-4000-8000-000000000102','approved',NULL,NULL,NULL,NULL
) IS NOT NULL,'operator may approve a lead');
SELECT ok(public.suppress_lead_email_recipient(
 'security-definer-test@example.invalid','manual_suppression','Operator CI suppression authorization test',NULL
) IS NOT NULL,'operator may suppress an email recipient');

-- Authenticated user two: the same operations are available with identical access.
SELECT set_config('request.jwt.claims',
 '{"sub":"10000000-0000-0000-0000-000000000001","role":"authenticated"}',true);
SELECT ok(public.company_research_worker_control_state() IS NOT NULL,'authenticated user may read worker control state');
SELECT ok(public.company_research_worker_set_paused(false,'Admin CI authorization test') IS NOT NULL,'admin may resume worker with an audit note');
SELECT ok(public.evaluate_lead_email_send_eligibility('b0000000-0000-4000-8000-000000000101') IS NOT NULL,'admin may evaluate email eligibility without sending');
SELECT ok(public.record_lead_customer_lifecycle_event(
 'a0000000-0000-4000-8000-000000000101','stage_changed','qualified',NULL,'Admin CI lifecycle authorization test',NULL,NULL
) IS NOT NULL,'admin may record CRM lifecycle changes');
SELECT ok(public.record_lead_email_contact_permission(
 'a0000000-0000-4000-8000-000000000101','security-definer-test@example.invalid',
 'authorized','explicit_consent','Admin CI authorization evidence',NULL,NULL
) IS NOT NULL,'admin may record contact permission');
SELECT ok(public.record_lead_email_event(
 'b0000000-0000-4000-8000-000000000101','edited','Admin CI authorization test',NULL
) IS NOT NULL,'admin may record lead-email history');
SELECT ok(public.record_lead_review_event(
 'a0000000-0000-4000-8000-000000000102','rejected','Admin CI rejection authorization test',NULL,NULL,NULL
) IS NOT NULL,'admin may reject a lead with a reason');
SELECT ok(public.suppress_lead_email_recipient(
 'security-definer-test@example.invalid','manual_suppression','Admin CI suppression authorization test',NULL
) IS NOT NULL,'admin may suppress an email recipient');

RESET ROLE;
SELECT is((SELECT count(*) FROM public.company_research_runtime_control_events),2::bigint,'both authenticated users' worker changes were recorded');
SELECT is((SELECT count(*) FROM public.lead_customer_lifecycle_events WHERE lead_id='a0000000-0000-4000-8000-000000000101'),2::bigint,'both authenticated users' CRM lifecycle events were recorded');
SELECT is((SELECT count(*) FROM public.lead_email_contact_permission_events WHERE lead_id='a0000000-0000-4000-8000-000000000101'),2::bigint,'both authenticated users' contact permission events were recorded');
SELECT is((SELECT count(*) FROM public.lead_email_events WHERE draft_id='b0000000-0000-4000-8000-000000000101'),2::bigint,'both authenticated users' lead-email events were recorded');
SELECT is((SELECT count(*) FROM public.lead_review_events WHERE lead_id='a0000000-0000-4000-8000-000000000102'),2::bigint,'both authenticated users' lead review events were recorded');
SELECT is((SELECT count(*) FROM public.email_suppression_list WHERE email_normalized='security-definer-test@example.invalid'),1::bigint,'authenticated suppression writes are persisted once');
SELECT is((SELECT count(*) FROM public.lead_email_send_queue_events),4::bigint,'two eligibility and two suppression operations write only non-sending queue audit events');

SELECT * FROM finish();
ROLLBACK;-- Operator: the intended business write role for all eight operations.
SELECT set_config('request.jwt.claims',
 '{"sub":"10000000-0000-0000-0000-000000000002","role":"authenticated","app_metadata":{"role":"operator"}}',true);
SELECT ok(public.company_research_worker_control_state() IS NOT NULL,'operator may read worker control state');
SELECT ok(public.company_research_worker_set_paused(true,'Operator CI authorization test') IS NOT NULL,'operator may pause worker with an audit note');
SELECT ok(public.evaluate_lead_email_send_eligibility('b0000000-0000-4000-8000-000000000101') IS NOT NULL,'operator may evaluate email eligibility without sending');
SELECT ok(public.record_lead_customer_lifecycle_event(
 'a0000000-0000-4000-8000-000000000101','stage_changed','contacted',NULL,'Operator CI lifecycle authorization test',NULL,NULL
) IS NOT NULL,'operator may record CRM lifecycle changes');
SELECT ok(public.record_lead_email_contact_permission(
 'a0000000-0000-4000-8000-000000000101','security-definer-test@example.invalid',
 'authorized','explicit_consent','Operator CI authorization evidence',NULL,NULL
) IS NOT NULL,'operator may record contact permission');
SELECT ok(public.record_lead_email_event(
 'b0000000-0000-4000-8000-000000000101','generated','Operator CI authorization test',NULL
) IS NOT NULL,'operator may record lead-email history');
SELECT ok(public.record_lead_review_event(
 'a0000000-0000-4000-8000-000000000102','approved',NULL,NULL,NULL,NULL
) IS NOT NULL,'operator may approve a lead');
SELECT ok(public.suppress_lead_email_recipient(
 'security-definer-test@example.invalid','manual_suppression','Operator CI suppression authorization test',NULL
) IS NOT NULL,'operator may suppress an email recipient');

-- Admin: same approved operations; all effects remain inside this rolled-back fixture.
SELECT set_config('request.jwt.claims',
 '{"sub":"10000000-0000-0000-0000-000000000001","role":"authenticated","app_metadata":{"role":"admin"}}',true);
SELECT ok(public.company_research_worker_control_state() IS NOT NULL,'admin may read worker control state');
SELECT ok(public.company_research_worker_set_paused(false,'Admin CI authorization test') IS NOT NULL,'admin may resume worker with an audit note');
SELECT ok(public.evaluate_lead_email_send_eligibility('b0000000-0000-4000-8000-000000000101') IS NOT NULL,'admin may evaluate email eligibility without sending');
SELECT ok(public.record_lead_customer_lifecycle_event(
 'a0000000-0000-4000-8000-000000000101','stage_changed','qualified',NULL,'Admin CI lifecycle authorization test',NULL,NULL
) IS NOT NULL,'admin may record CRM lifecycle changes');
SELECT ok(public.record_lead_email_contact_permission(
 'a0000000-0000-4000-8000-000000000101','security-definer-test@example.invalid',
 'authorized','explicit_consent','Admin CI authorization evidence',NULL,NULL
) IS NOT NULL,'admin may record contact permission');
SELECT ok(public.record_lead_email_event(
 'b0000000-0000-4000-8000-000000000101','edited','Admin CI authorization test',NULL
) IS NOT NULL,'admin may record lead-email history');
SELECT ok(public.record_lead_review_event(
 'a0000000-0000-4000-8000-000000000102','rejected','Admin CI rejection authorization test',NULL,NULL,NULL
) IS NOT NULL,'admin may reject a lead with a reason');
SELECT ok(public.suppress_lead_email_recipient(
 'security-definer-test@example.invalid','manual_suppression','Admin CI suppression authorization test',NULL
) IS NOT NULL,'admin may suppress an email recipient');

RESET ROLE;
SELECT is((SELECT count(*) FROM public.company_research_runtime_control_events),2::bigint,'only operator/admin worker changes were recorded');
SELECT is((SELECT count(*) FROM public.lead_customer_lifecycle_events WHERE lead_id='a0000000-0000-4000-8000-000000000101'),2::bigint,'only operator/admin CRM lifecycle events were recorded');
SELECT is((SELECT count(*) FROM public.lead_email_contact_permission_events WHERE lead_id='a0000000-0000-4000-8000-000000000101'),2::bigint,'only operator/admin contact permission events were recorded');
SELECT is((SELECT count(*) FROM public.lead_email_events WHERE draft_id='b0000000-0000-4000-8000-000000000101'),2::bigint,'only operator/admin lead-email events were recorded');
SELECT is((SELECT count(*) FROM public.lead_review_events WHERE lead_id='a0000000-0000-4000-8000-000000000102'),2::bigint,'only operator/admin lead review events were recorded');
SELECT is((SELECT count(*) FROM public.email_suppression_list WHERE email_normalized='security-definer-test@example.invalid'),1::bigint,'operator/admin suppression writes are persisted once');
SELECT is((SELECT count(*) FROM public.lead_email_send_queue_events),4::bigint,'two eligibility and two suppression operations write only non-sending queue audit events');

SELECT * FROM finish();
ROLLBACK;
