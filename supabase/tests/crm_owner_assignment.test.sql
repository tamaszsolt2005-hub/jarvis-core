BEGIN;
SELECT plan(5);

SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid='public.lead_customer_lifecycle'::regclass)
  AND (SELECT relrowsecurity FROM pg_class WHERE oid='public.lead_customer_lifecycle_events'::regclass),
  'CRM lifecycle and event tables keep RLS enabled'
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
      AND NOT has_function_privilege('anon',p.oid,'EXECUTE')
  ),
  'lifecycle event writes remain authenticated-only'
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
