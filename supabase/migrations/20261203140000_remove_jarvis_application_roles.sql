-- Remove JARVIS application-role authorization.
-- Every signed-in Supabase Auth user now has the same JARVIS application access.
-- Database identity checks, business invariants, approval tokens, grants and RLS remain.

DO $migration$
DECLARE
  policy_row record;
  v_qual text;
  v_check text;
  v_roles text;
  v_command text;
  v_mode text;
  v_sql text;
BEGIN
  FOR policy_row IN
    SELECT p.oid, p.polname, p.polrelid, p.polcmd, p.polpermissive,
           n.nspname, c.relname, p.polroles, p.polqual, p.polwithcheck
    FROM pg_policy p
    JOIN pg_class c ON c.oid = p.polrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND (
        COALESCE(pg_get_expr(p.polqual, p.polrelid), '') ILIKE '%app_metadata%'
        OR COALESCE(pg_get_expr(p.polwithcheck, p.polrelid), '') ILIKE '%app_metadata%'
      )
  LOOP
    v_qual := pg_get_expr(policy_row.polqual, policy_row.polrelid);
    v_check := pg_get_expr(policy_row.polwithcheck, policy_row.polrelid);

    -- Replace only the JARVIS role predicate; preserve additional row/business
    -- conditions such as approved-lead and draft-status requirements.
    IF v_qual IS NOT NULL THEN
      v_qual := regexp_replace(
        v_qual,
        E'\\(\\( SELECT \\(\\(private\\.current_user_jwt\\(\\) -> ''app_metadata''::text\\) ->> ''role''::text\\)\\) = ANY \\(ARRAY\\[[^]]+\\]\\)\\)',
        '(auth.uid() IS NOT NULL)', 'g'
      );
      v_qual := regexp_replace(
        v_qual,
        E'\\(\\( SELECT \\(\\(private\\.current_user_jwt\\(\\) -> ''app_metadata''::text\\) ->> ''role''::text\\)\\) = ''[^'']+''::text\\)',
        '(auth.uid() IS NOT NULL)', 'g'
      );
    END IF;
    IF v_check IS NOT NULL THEN
      v_check := regexp_replace(
        v_check,
        E'\\(\\( SELECT \\(\\(private\\.current_user_jwt\\(\\) -> ''app_metadata''::text\\) ->> ''role''::text\\)\\) = ANY \\(ARRAY\\[[^]]+\\]\\)\\)',
        '(auth.uid() IS NOT NULL)', 'g'
      );
      v_check := regexp_replace(
        v_check,
        E'\\(\\( SELECT \\(\\(private\\.current_user_jwt\\(\\) -> ''app_metadata''::text\\) ->> ''role''::text\\)\\) = ''[^'']+''::text\\)',
        '(auth.uid() IS NOT NULL)', 'g'
      );
    END IF;

    IF COALESCE(v_qual, '') ILIKE '%app_metadata%'
       OR COALESCE(v_check, '') ILIKE '%app_metadata%' THEN
      RAISE EXCEPTION 'Could not safely remove role predicate from policy % on %.%',
        policy_row.polname, policy_row.nspname, policy_row.relname;
    END IF;

    SELECT string_agg(quote_ident(r.rolname), ', ' ORDER BY r.rolname)
      INTO v_roles
    FROM unnest(policy_row.polroles) AS role_row(role_oid)
    JOIN pg_roles r ON r.oid = role_row.role_oid;

    v_command := CASE policy_row.polcmd
      WHEN 'r' THEN 'SELECT'
      WHEN 'a' THEN 'INSERT'
      WHEN 'w' THEN 'UPDATE'
      WHEN 'd' THEN 'DELETE'
      WHEN '*' THEN 'ALL'
      ELSE NULL
    END;
    IF v_command IS NULL OR v_roles IS NULL THEN
      RAISE EXCEPTION 'Unsupported policy metadata for %', policy_row.polname;
    END IF;
    v_mode := CASE WHEN policy_row.polpermissive THEN 'PERMISSIVE' ELSE 'RESTRICTIVE' END;

    EXECUTE format('DROP POLICY %I ON %I.%I',
      policy_row.polname, policy_row.nspname, policy_row.relname);

    v_sql := format(
      'CREATE POLICY %I ON %I.%I AS %s FOR %s TO %s',
      policy_row.polname, policy_row.nspname, policy_row.relname,
      v_mode, v_command, v_roles
    );
    IF v_qual IS NOT NULL THEN
      v_sql := v_sql || format(' USING (%s)', v_qual);
    END IF;
    IF v_check IS NOT NULL THEN
      v_sql := v_sql || format(' WITH CHECK (%s)', v_check);
    END IF;
    EXECUTE v_sql;
  END LOOP;
END;
$migration$;

-- Replace role gates in existing SECURITY DEFINER / trigger functions while
-- preserving auth.uid() identity checks and all business validation.
DO $migration$
DECLARE
  function_row record;
  v_definition text;
BEGIN
  FOR function_row IN
    SELECT p.oid, n.nspname, p.proname,
           pg_get_function_identity_arguments(p.oid) AS identity_args
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE p.prokind = 'f'
      AND n.nspname IN ('public', 'private')
      AND pg_get_functiondef(p.oid) ILIKE '%app_metadata%'
      AND NOT (n.nspname = 'public' AND p.proname = 'list_crm_assignable_users')
      AND NOT (n.nspname = 'private' AND p.proname = 'assert_task_approval_principal')
  LOOP
    SELECT pg_get_functiondef(function_row.oid) INTO v_definition;

    v_definition := regexp_replace(
      v_definition, E'(?m)^\\s*v_role\\s+text[^;]*;\\s*\\n', '', 'g'
    );
    v_definition := regexp_replace(
      v_definition, E'(?m)^\\s*trusted_role\\s+text[^;]*;\\s*\\n', '', 'g'
    );
    v_definition := regexp_replace(
      v_definition,
      E'(?m)^\\s*v_role\\s*:=\\s*auth\\.jwt\\(\\)\\s*->\\s*''app_metadata''\\s*->>\\s*''role'';\\s*\\n',
      '', 'g'
    );

    -- Authenticated identity is the only application access gate.
    v_definition := regexp_replace(
      v_definition,
      E'IF\\s+(auth\\.uid\\(\\)\\s+IS\\s+NULL\\s+OR\\s+COALESCE\\(v_role,\\s*''''\\s*\\)\\s+NOT IN\\s*\\([^)]*\\)|COALESCE\\(v_role,\\s*''''\\s*\\)\\s+NOT IN\\s*\\([^)]*\\)\\s+OR\\s+auth\\.uid\\(\\)\\s+IS\\s+NULL|v_actor\\s+IS\\s+NULL\\s+OR\\s+COALESCE\\(v_role,\\s*''''\\s*\\)\\s+NOT IN\\s*\\([^)]*\\))\\s+THEN',
      'IF auth.uid() IS NULL THEN', 'gi'
    );
    v_definition := regexp_replace(
      v_definition,
      E'IF\\s+COALESCE\\(v_role,\\s*''''\\s*\\)\\s+NOT IN\\s*\\([^)]*\\)\\s+OR\\s+auth\\.uid\\(\\)\\s+IS\\s+NULL\\s+THEN',
      'IF auth.uid() IS NULL THEN', 'gi'
    );
    v_definition := regexp_replace(
      v_definition,
      E'IF\\s+v_actor\\s+IS\\s+NULL\\s+OR\\s+COALESCE\\(v_role,\\s*''''\\s*\\)\\s+NOT IN\\s*\\([^)]*\\)\\s+THEN',
      'IF v_actor IS NULL THEN', 'gi'
    );

    -- A memory replacement and task approval principal also had inline role
    -- checks that do not use a v_role local variable.
    v_definition := regexp_replace(
      v_definition,
      E'IF auth\\.uid\\(\\) IS NULL\\s+OR coalesce\\(auth\\.jwt\\(\\) -> ''app_metadata'' ->> ''role'', ''''\\) NOT IN \\(''admin'', ''operator''\\) THEN',
      'IF auth.uid() IS NULL THEN', 'gi'
    );
    v_definition := regexp_replace(
      v_definition,
      E'\\s*IF p_require_writer AND trusted_role NOT IN \\(''admin'', ''operator''\\) THEN[\\s\\S]*?END IF;',
      '', 'gi'
    );

    -- CRM assignees are any confirmed Auth users; there is no role directory.
    v_definition := regexp_replace(
      v_definition,
      E'\\s+AND COALESCE\\(u\\.raw_app_meta_data ->> ''role'',\\s*''''\\) IN \\([^)]*\\)',
      '', 'gi'
    );
    v_definition := replace(v_definition, 'requires_admin_or_operator', 'requires_authenticated_user');
    v_definition := replace(v_definition, 'requires_admin_or_operator', 'requires_authenticated_user');
    v_definition := replace(v_definition, 'Only an authenticated admin or operator may replace memory',
                            'Only an authenticated user may replace memory');

    IF v_definition ILIKE '%app_metadata%' OR v_definition ILIKE '%trusted_role%' THEN
      RAISE EXCEPTION 'Could not safely remove role checks from function %.%(%)',
        function_row.nspname, function_row.proname, function_row.identity_args;
    END IF;

    EXECUTE v_definition;
  END LOOP;
END;
$migration$;

-- Task approvals remain bound to the exact authenticated principal. The legacy
-- p_require_writer parameter is retained for RPC compatibility but has no
-- role-dependent meaning in the single-user application model.
CREATE OR REPLACE FUNCTION private.assert_task_approval_principal(
  p_principal text,
  p_require_writer boolean DEFAULT true
)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog'
AS $function$
DECLARE
  caller_role text := COALESCE(auth.jwt() ->> 'role', '');
  caller_id uuid;
BEGIN
  IF p_principal IS NULL OR p_require_writer IS NULL THEN
    RAISE EXCEPTION 'Approval principal and permission mode are required'
      USING ERRCODE = '42501';
  END IF;

  IF caller_role = 'authenticated' THEN
    caller_id := auth.uid();
    IF caller_id IS NULL
       OR p_principal IS DISTINCT FROM ('auth:' || caller_id::text) THEN
      RAISE EXCEPTION 'Approval principal does not match the authenticated user'
        USING ERRCODE = '42501';
    END IF;
    RETURN caller_id;
  ELSIF caller_role = 'service_role' THEN
    IF p_principal !~* '^(legacy|auth):[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}
CREATE OR REPLACE FUNCTION public.list_crm_assignable_users()
RETURNS TABLE(user_id uuid, email text, display_name text)
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'crm_user_directory_requires_authenticated_user';
  END IF;

  RETURN QUERY
  SELECT u.id,
         u.email::text,
         COALESCE(
           NULLIF(btrim(u.raw_user_meta_data ->> 'full_name'), ''),
           NULLIF(btrim(u.raw_user_meta_data ->> 'name'), ''),
           u.email
         )::text
  FROM auth.users AS u
  WHERE u.confirmed_at IS NOT NULL
  ORDER BY COALESCE(
    NULLIF(btrim(u.raw_user_meta_data ->> 'full_name'), ''),
    NULLIF(btrim(u.raw_user_meta_data ->> 'name'), ''),
    u.email
  ), u.id;
END;
$function$;
REVOKE ALL ON FUNCTION public.list_crm_assignable_users() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.list_crm_assignable_users() TO authenticated;

-- Fail closed if any active public policy or application function still
-- consults an application-role claim.
DO $verification$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM pg_policy p
    JOIN pg_class c ON c.oid = p.polrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND (
        COALESCE(pg_get_expr(p.polqual, p.polrelid), '') ILIKE '%app_metadata%'
        OR COALESCE(pg_get_expr(p.polwithcheck, p.polrelid), '') ILIKE '%app_metadata%'
      )
  ) THEN
    RAISE EXCEPTION 'Application-role predicates remain in public RLS policies';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE p.prokind = 'f'
      AND n.nspname IN ('public', 'private')
      AND pg_get_functiondef(p.oid) ILIKE '%app_metadata%'
  ) THEN
    RAISE EXCEPTION 'Application-role predicates remain in public/private functions';
  END IF;
END;
$verification$;
 THEN
      RAISE EXCEPTION 'Invalid server-side approval principal'
        USING ERRCODE = '42501';
    END IF;
    RETURN NULL;
  END IF;

  RAISE EXCEPTION 'A verified user session or trusted service role is required'
    USING ERRCODE = '42501';
END;
$function$;

-- The user directory no longer exposes or filters by an application role.
CREATE OR REPLACE FUNCTION public.list_crm_assignable_users()
RETURNS TABLE(user_id uuid, email text, display_name text)
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path TO ''
AS $function$
BEGIN
  IF auth.uid() IS NULL THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'crm_user_directory_requires_authenticated_user';
  END IF;

  RETURN QUERY
  SELECT u.id,
         u.email::text,
         COALESCE(
           NULLIF(btrim(u.raw_user_meta_data ->> 'full_name'), ''),
           NULLIF(btrim(u.raw_user_meta_data ->> 'name'), ''),
           u.email
         )::text
  FROM auth.users AS u
  WHERE u.confirmed_at IS NOT NULL
  ORDER BY COALESCE(
    NULLIF(btrim(u.raw_user_meta_data ->> 'full_name'), ''),
    NULLIF(btrim(u.raw_user_meta_data ->> 'name'), ''),
    u.email
  ), u.id;
END;
$function$;
REVOKE ALL ON FUNCTION public.list_crm_assignable_users() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.list_crm_assignable_users() TO authenticated;

-- Fail closed if any active public policy or application function still
-- consults an application-role claim.
DO $verification$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM pg_policy p
    JOIN pg_class c ON c.oid = p.polrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND (
        COALESCE(pg_get_expr(p.polqual, p.polrelid), '') ILIKE '%app_metadata%'
        OR COALESCE(pg_get_expr(p.polwithcheck, p.polrelid), '') ILIKE '%app_metadata%'
      )
  ) THEN
    RAISE EXCEPTION 'Application-role predicates remain in public RLS policies';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE p.prokind = 'f'
      AND n.nspname IN ('public', 'private')
      AND pg_get_functiondef(p.oid) ILIKE '%app_metadata%'
  ) THEN
    RAISE EXCEPTION 'Application-role predicates remain in public/private functions';
  END IF;
END;
$verification$;
