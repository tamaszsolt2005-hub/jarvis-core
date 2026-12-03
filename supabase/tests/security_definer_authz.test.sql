-- Roleless authorization contract for reviewed SECURITY DEFINER RPCs.
-- Isolated PostgreSQL only. No worker starts and no email is sent.
BEGIN;
SELECT plan(20);

SELECT ok(
  (SELECT count(*) = 8 AND bool_and(prosecdef)
          AND bool_and(proconfig @> ARRAY['search_path=""'])
     FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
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
  'all reviewed RPCs remain SECURITY DEFINER with a fixed empty search_path'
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
  'anonymous callers cannot execute reviewed SECURITY DEFINER RPCs'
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
  'authenticated users can invoke all reviewed RPCs without application roles'
);
SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
    WHERE p.prokind='f' AND n.nspname IN ('public','private')
      AND pg_get_functiondef(p.oid) ILIKE '%app_metadata%'
  ),
  'active public/private functions do not inspect application-role claims'
);
SELECT throws_ok(
  $$SELECT public.company_research_worker_control_state()$$,
  '42501', NULL,
  'RPCs reject requests without an authenticated user identity'
);

INSERT INTO public.leads(id,company_name) VALUES
 ('a0000000-0000-4000-8000-000000000101','Roleless SECURITY DEFINER fixture'),
 ('a0000000-0000-4000-8000-000000000102','Roleless review fixture');
INSERT INTO public.lead_review_states(lead_id,review_status)
VALUES ('a0000000-0000-4000-8000-000000000101','approved');
INSERT INTO public.lead_email_drafts(
 id,lead_id,subject,body,recipient_email,recipient_source_url,status
) VALUES (
 'b0000000-0000-4000-8000-000000000101',
 'a0000000-0000-4000-8000-000000000101',
 'Roleless authorization fixture',
 'A sufficiently long isolated test body that is never delivered.',
 'roleless-security-definer@example.invalid',
 'https://example.invalid/evidence',
 'draft'
);

SET LOCAL ROLE authenticated;
SELECT set_config(
  'request.jwt.claims',
  '{"sub":"10000000-0000-0000-0000-000000000003","role":"authenticated"}',
  true
);
SELECT ok(public.company_research_worker_control_state() IS NOT NULL,
  'a roleless authenticated user can read worker control state');
SELECT ok(public.company_research_worker_set_paused(true,'Roleless authenticated worker test') IS NOT NULL,
  'a roleless authenticated user can pause the worker with an audit note');
SELECT ok(public.evaluate_lead_email_send_eligibility('b0000000-0000-4000-8000-000000000101') IS NOT NULL,
  'a roleless authenticated user can evaluate email eligibility without sending');
SELECT ok(public.record_lead_customer_lifecycle_event(
 'a0000000-0000-4000-8000-000000000101','stage_changed','contacted',NULL,
 'Roleless authenticated lifecycle test',NULL,NULL
) IS NOT NULL,'a roleless authenticated user can record CRM lifecycle changes');
SELECT ok(public.record_lead_email_contact_permission(
 'a0000000-0000-4000-8000-000000000101','roleless-security-definer@example.invalid',
 'authorized','explicit_consent','Roleless authenticated contact permission evidence',NULL,NULL
) IS NOT NULL,'a roleless authenticated user can record contact permission');
SELECT ok(public.record_lead_email_event(
 'b0000000-0000-4000-8000-000000000101','generated','Roleless authenticated email event',NULL
) IS NOT NULL,'a roleless authenticated user can record lead-email history');
SELECT ok(public.record_lead_review_event(
 'a0000000-0000-4000-8000-000000000102','approved',NULL,NULL,NULL,NULL
) IS NOT NULL,'a roleless authenticated user can approve a lead');
SELECT ok(public.suppress_lead_email_recipient(
 'roleless-security-definer@example.invalid','manual_suppression',
 'Roleless authenticated suppression test',NULL
) IS NOT NULL,'a roleless authenticated user can suppress an email recipient');
RESET ROLE;

SELECT is((SELECT count(*) FROM public.company_research_runtime_control_events),1::bigint,
  'worker state change is audited');
SELECT is((SELECT count(*) FROM public.lead_customer_lifecycle_events WHERE lead_id='a0000000-0000-4000-8000-000000000101'),1::bigint,
  'CRM lifecycle event is audited');
SELECT is((SELECT count(*) FROM public.lead_email_contact_permission_events WHERE lead_id='a0000000-0000-4000-8000-000000000101'),1::bigint,
  'contact permission event is audited');
SELECT is((SELECT count(*) FROM public.lead_email_events WHERE draft_id='b0000000-0000-4000-8000-000000000101'),1::bigint,
  'lead-email event is audited');
SELECT is((SELECT count(*) FROM public.lead_review_events WHERE lead_id='a0000000-0000-4000-8000-000000000102'),1::bigint,
  'lead review event is audited');
SELECT is((SELECT count(*) FROM public.email_suppression_list WHERE email_normalized='roleless-security-definer@example.invalid'),1::bigint,
  'email suppression is persisted once');
SELECT is((SELECT count(*) FROM public.lead_email_send_queue_events),2::bigint,
  'eligibility and suppression append queue audit events without sending email');

SELECT * FROM finish();
ROLLBACK;
