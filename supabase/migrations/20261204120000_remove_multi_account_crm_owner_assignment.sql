-- JARVIS has one shared CRM workspace, not a multi-account owner directory.
-- Retire the optional multi-user CRM RPCs without changing lifecycle history or data.
-- IF EXISTS keeps this safe when the legacy owner-assignment migration was never applied.
BEGIN;

DROP FUNCTION IF EXISTS public.assign_lead_customer_owner(uuid,uuid,text);
DROP FUNCTION IF EXISTS public.list_crm_assignable_users();

DO $verification$
BEGIN
  IF to_regprocedure('public.assign_lead_customer_owner(uuid,uuid,text)') IS NOT NULL
     OR to_regprocedure('public.list_crm_assignable_users()') IS NOT NULL THEN
    RAISE EXCEPTION 'Multi-account CRM owner RPCs remain after retirement';
  END IF;
END;
$verification$;

COMMIT;
