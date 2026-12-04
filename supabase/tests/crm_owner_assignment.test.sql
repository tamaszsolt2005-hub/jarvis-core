BEGIN;
SELECT plan(12);

SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid='public.lead_customer_lifecycle'::regclass),
  'CRM lifecycle table keeps RLS enabled'
);
SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid='public.lead_customer_lifecycle_events'::regclass),
  'CRM lifecycle event table keeps RLS enabled'
);
SELECT has_column('public','lead_customer_lifecycle','stage','CRM lifecycle stores its stage');
SELECT has_column('public','lead_customer_lifecycle','next_action','CRM lifecycle stores the next action');
SELECT has_column('public','lead_customer_lifecycle','next_action_due','CRM lifecycle stores the next-action due date');
SELECT has_column('public','lead_customer_lifecycle_events','event_type','CRM event history stores event types');
SELECT ok(
  (SELECT count(*) = 2
     FROM information_schema.columns
    WHERE table_schema='public'
      AND table_name='lead_customer_lifecycle_events'
      AND column_name IN ('summary','actor_id')),
  'CRM event history stores an audit summary and authenticated actor'
);

SELECT ok(
  to_regprocedure('public.list_crm_assignable_users()') IS NULL,
  'single-workspace CRM does not expose a multi-account user directory'
);
SELECT ok(
  to_regprocedure('public.assign_lead_customer_owner(uuid,uuid,text)') IS NULL,
  'single-workspace CRM does not expose owner assignment'
);
SELECT ok(
  EXISTS (
    SELECT 1 FROM pg_proc p
    JOIN pg_namespace n ON n.oid=p.pronamespace
    WHERE n.nspname='public' AND p.proname='record_lead_customer_lifecycle_event'
      AND has_function_privilege('authenticated',p.oid,'EXECUTE')
  ),
  'authenticated callers can record CRM lifecycle events'
);
SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM pg_proc p
    JOIN pg_namespace n ON n.oid=p.pronamespace
    WHERE n.nspname='public' AND p.proname='record_lead_customer_lifecycle_event'
      AND has_function_privilege('anon',p.oid,'EXECUTE')
  ),
  'anonymous callers cannot record CRM lifecycle events'
);
SELECT ok(
  NOT EXISTS (
    SELECT 1 FROM pg_policy p
    JOIN pg_class c ON c.oid=p.polrelid
    JOIN pg_namespace n ON n.oid=c.relnamespace
    WHERE n.nspname='public'
      AND c.relname IN ('lead_customer_lifecycle','lead_customer_lifecycle_events')
      AND (
        COALESCE(pg_get_expr(p.polqual,p.polrelid),'') ILIKE '%app_metadata%'
        OR COALESCE(pg_get_expr(p.polwithcheck,p.polrelid),'') ILIKE '%app_metadata%'
      )
  ),
  'CRM RLS policies do not depend on application roles'
);
SELECT * FROM finish();
ROLLBACK;
