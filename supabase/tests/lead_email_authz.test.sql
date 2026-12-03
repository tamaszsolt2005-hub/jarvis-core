-- Isolated PostgreSQL role/ACL matrix for lead email review and contact-control RPCs.
-- This migration set records drafts and permissions only; it does not send email.
BEGIN;
SELECT plan(18);

SELECT ok(
  (SELECT count(*) = 10
          AND bool_and(c.relrowsecurity)
     FROM pg_class c
     JOIN pg_namespace n ON n.oid=c.relnamespace
    WHERE n.nspname='public'
      AND c.relname = ANY(ARRAY[
        'lead_email_drafts','lead_email_draft_revisions','lead_email_events',
        'email_style_feedback','email_style_preferences',
        'lead_email_contact_permissions','lead_email_contact_permission_events',
        'email_suppression_list','lead_email_send_queue','lead_email_send_queue_events'
      ])),
  'RLS is enabled on every lead-email and contact-control table'
);

SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM unnest(ARRAY[
      'lead_email_drafts','lead_email_draft_revisions','lead_email_events',
      'email_style_feedback','email_style_preferences',
      'lead_email_contact_permissions','lead_email_contact_permission_events',
      'email_suppression_list','lead_email_send_queue','lead_email_send_queue_events'
    ]) AS t(table_name)
    WHERE has_table_privilege('anon',format('public.%I',table_name),'SELECT')
       OR has_table_privilege('anon',format('public.%I',table_name),'INSERT')
       OR has_table_privilege('anon',format('public.%I',table_name),'UPDATE')
       OR has_table_privilege('anon',format('public.%I',table_name),'DELETE')
  ),
  'anon has no direct CRUD privileges on lead-email tables'
);

SELECT ok(
  (SELECT count(*) = 10
     FROM unnest(ARRAY[
       'lead_email_drafts','lead_email_draft_revisions','lead_email_events',
       'email_style_feedback','email_style_preferences',
       'lead_email_contact_permissions','lead_email_contact_permission_events',
       'email_suppression_list','lead_email_send_queue','lead_email_send_queue_events'
     ]) AS t(table_name)
    WHERE has_table_privilege('authenticated',format('public.%I',table_name),'SELECT')),
  'authenticated has SELECT grants on all lead-email tables'
);

SELECT ok(
  (SELECT count(*) = 10
     FROM unnest(ARRAY[
       'lead_email_drafts','lead_email_draft_revisions','lead_email_events',
       'email_style_feedback','email_style_preferences',
       'lead_email_contact_permissions','lead_email_contact_permission_events',
       'email_suppression_list','lead_email_send_queue','lead_email_send_queue_events'
     ]) AS t(table_name)
    WHERE has_table_privilege('service_role',format('public.%I',table_name),'SELECT')),
  'service_role has backend SELECT access to all lead-email tables'
);

SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM unnest(ARRAY[
      'lead_email_drafts','lead_email_draft_revisions','lead_email_events',
      'email_style_feedback','email_style_preferences',
      'lead_email_contact_permissions','lead_email_contact_permission_events',
      'email_suppression_list','lead_email_send_queue','lead_email_send_queue_events'
    ]) AS t(table_name)
    WHERE has_table_privilege('service_role',format('public.%I',table_name),'INSERT')
       OR has_table_privilege('service_role',format('public.%I',table_name),'UPDATE')
       OR has_table_privilege('service_role',format('public.%I',table_name),'DELETE')
  ),
  'service_role has no direct DML grants on lead-email tables'
);

SELECT ok(
  has_column_privilege('authenticated','public.lead_email_drafts','lead_id','INSERT')
  AND has_column_privilege('authenticated','public.lead_email_drafts','subject','INSERT')
  AND has_column_privilege('authenticated','public.lead_email_drafts','body','INSERT')
  AND has_column_privilege('authenticated','public.lead_email_drafts','recipient_email','INSERT')
  AND has_column_privilege('authenticated','public.lead_email_drafts','recipient_source_url','INSERT')
  AND has_column_privilege('authenticated','public.lead_email_drafts','subject','UPDATE')
  AND has_column_privilege('authenticated','public.lead_email_drafts','body','UPDATE')
  AND has_column_privilege('authenticated','public.lead_email_drafts','recipient_email','UPDATE')
  AND NOT has_table_privilege('authenticated','public.lead_email_drafts','DELETE'),
  'authenticated receives only the explicitly scoped draft INSERT/UPDATE columns, never DELETE'
);

SELECT ok(
  has_column_privilege('authenticated','public.lead_email_draft_revisions','draft_id','INSERT')
  AND has_column_privilege('authenticated','public.lead_email_draft_revisions','subject','INSERT')
  AND has_column_privilege('authenticated','public.lead_email_draft_revisions','body','INSERT')
  AND NOT has_table_privilege('authenticated','public.lead_email_draft_revisions','UPDATE')
  AND NOT has_table_privilege('authenticated','public.lead_email_draft_revisions','DELETE'),
  'authenticated may append draft revisions but cannot update or delete history'
);

SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM unnest(ARRAY[
      'lead_email_events','email_style_feedback','email_style_preferences',
      'lead_email_contact_permissions','lead_email_contact_permission_events',
      'email_suppression_list','lead_email_send_queue','lead_email_send_queue_events'
    ]) AS t(table_name)
    WHERE has_table_privilege('authenticated',format('public.%I',table_name),'INSERT')
       OR has_table_privilege('authenticated',format('public.%I',table_name),'UPDATE')
       OR has_table_privilege('authenticated',format('public.%I',table_name),'DELETE')
  ),
  'event, preference, permission, suppression and queue records cannot be directly mutated by authenticated users'
);

SELECT ok(
  has_function_privilege('authenticated','public.record_lead_email_event(uuid,text,text,text)','EXECUTE')
  AND NOT has_function_privilege('anon','public.record_lead_email_event(uuid,text,text,text)','EXECUTE')
  AND NOT has_function_privilege('service_role','public.record_lead_email_event(uuid,text,text,text)','EXECUTE'),
  'lead email event RPC is callable only through authenticated role and its authenticated identity check'
);

SELECT ok(
  has_function_privilege('authenticated','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE')
  AND NOT has_function_privilege('anon','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE')
  AND NOT has_function_privilege('service_role','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE'),
  'contact permission RPC is authenticated-only'
);

SELECT ok(
  has_function_privilege('authenticated','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE')
  AND NOT has_function_privilege('anon','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE')
  AND NOT has_function_privilege('service_role','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE'),
  'suppression RPC is authenticated-only'
);

SELECT ok(
  has_function_privilege('authenticated','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE')
  AND NOT has_function_privilege('anon','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE')
  AND NOT has_function_privilege('service_role','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE'),
  'eligibility queue RPC is authenticated-only and does not send messages'
);

SELECT ok(
  (SELECT prosecdef AND proconfig @> ARRAY['search_path=""']
     FROM pg_proc WHERE oid='public.record_lead_email_event(uuid,text,text,text)'::regprocedure)
  AND
  (SELECT prosecdef AND proconfig @> ARRAY['search_path=""']
     FROM pg_proc WHERE oid='public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)'::regprocedure)
  AND
  (SELECT prosecdef AND proconfig @> ARRAY['search_path=""']
     FROM pg_proc WHERE oid='public.suppress_lead_email_recipient(text,text,text,text)'::regprocedure)
  AND
  (SELECT prosecdef AND proconfig @> ARRAY['search_path=""']
     FROM pg_proc WHERE oid='public.evaluate_lead_email_send_eligibility(uuid)'::regprocedure),
  'all lead-email SECURITY DEFINER RPCs pin an empty search_path'
);

SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM pg_policies
     WHERE schemaname='public'
       AND tablename = ANY(ARRAY[
         'lead_email_drafts','lead_email_draft_revisions','lead_email_events',
         'email_style_feedback','email_style_preferences',
         'lead_email_contact_permissions','lead_email_contact_permission_events',
         'email_suppression_list','lead_email_send_queue','lead_email_send_queue_events'
       ])
       AND (coalesce(qual,'') || ' ' || coalesce(with_check,'')) ILIKE '%user_metadata%'
  ),
  'lead-email RLS policies never trust user_metadata'
);

SELECT ok(
  NOT has_function_privilege('anon','public.reject_lead_email_history_mutation()','EXECUTE')
  AND NOT has_function_privilege('anon','public.reject_lead_email_control_history_mutation()','EXECUTE'),
  'anonymous callers cannot execute append-only trigger guard functions'
);

SELECT ok(
  has_function_privilege('authenticated','public.reject_lead_email_history_mutation()','EXECUTE')
  AND has_function_privilege('authenticated','public.reject_lead_email_control_history_mutation()','EXECUTE'),
  'authenticated EXECUTE grants for trigger guards are scoped to the trigger-only functions'
);

SELECT ok(
  NOT has_function_privilege('service_role','public.reject_lead_email_history_mutation()','EXECUTE')
  AND NOT has_function_privilege('service_role','public.reject_lead_email_control_history_mutation()','EXECUTE'),
  'service_role cannot call lead-email trigger guard functions directly'
);

SELECT ok(
  (SELECT count(*) = 4
     FROM pg_proc
    WHERE proname = ANY(ARRAY[
      'record_lead_email_event','record_lead_email_contact_permission',
      'suppress_lead_email_recipient','evaluate_lead_email_send_eligibility'
    ])
      AND prosrc NOT ILIKE '%app_metadata%')
  AND NOT EXISTS (
    SELECT 1 FROM pg_proc
     WHERE proname = ANY(ARRAY[
       'record_lead_email_event','record_lead_email_contact_permission',
       'suppress_lead_email_recipient','evaluate_lead_email_send_eligibility'
     ])
       AND prosrc ILIKE '%user_metadata%'
  ),
  'email authorization RPCs do not consult application metadata roles'
);

SELECT * FROM finish();
ROLLBACK;
