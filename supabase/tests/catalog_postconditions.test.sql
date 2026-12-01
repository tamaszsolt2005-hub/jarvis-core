-- Catalog-level postconditions for the complete audit + shared-workspace RBAC chain.
-- Run only after all repository migrations against the isolated PostgreSQL 17 fixture.
-- This file is intentionally read-only: it verifies the resulting catalog and ACLs.

DO $catalog_postconditions$
DECLARE
  object_count integer;
  bad_count integer;
  bad_names text;
  expected_tables text[] := ARRAY[
    'leads', 'tasks', 'email_drafts', 'settings', 'logs',
    'jarvis_memory', 'jarvis_proactive_state', 'posts', 'audit_chain_state',
    'jarvis_automation_controls', 'jarvis_automation_control_events',
    'lead_company_aliases', 'lead_contact_candidates'
  ];
BEGIN
  IF to_regclass('public.opportunity_assessments_market_pattern_idx') IS NULL THEN
    RAISE EXCEPTION 'missing market_pattern_id foreign-key covering index on opportunity_assessments';
  END IF;

  -- All expected application relations exist, are owned by the fixture owner,
  -- and have RLS enabled.
  SELECT count(*) INTO object_count
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public'
     AND c.relname = ANY(expected_tables)
     AND c.relkind = 'r'
     AND c.relowner = 'postgres'::regrole;
  IF object_count <> cardinality(expected_tables) THEN
    RAISE EXCEPTION 'expected % postgres-owned public tables, found %',
      cardinality(expected_tables), object_count;
  END IF;

  SELECT count(*) INTO object_count
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public'
     AND c.relname = ANY(expected_tables)
     AND c.relrowsecurity;
  IF object_count <> cardinality(expected_tables) THEN
    RAISE EXCEPTION 'RLS is not enabled on every expected public table';
  END IF;

  -- Global public-schema guardrails. These catch newly introduced tables,
  -- sequences, or RPCs even when they are not yet in expected_tables.
  -- The fixture models repository migrations owned by postgres; Supabase's
  -- platform-managed supabase_admin default ACL is audited separately.
  SELECT count(*) INTO bad_count
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public'
     AND c.relkind IN ('r', 'p')
     AND NOT c.relrowsecurity;
  IF bad_count <> 0 THEN
    RAISE EXCEPTION '% public tables have RLS disabled', bad_count;
  END IF;

  SELECT string_agg(format('%I (relkind=%s)', c.relname, c.relkind), ', ' ORDER BY c.relname)
    INTO bad_names
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public'
     -- Include base/partitioned tables plus views, materialized views,
     -- and foreign tables exposed in the public API schema.
     AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
     -- Ignore relations installed as members of extensions (e.g. pgTAP
     -- diagnostic views); application-created relations remain in scope.
     AND NOT EXISTS (
       SELECT 1
         FROM pg_depend d
        WHERE d.classid = 'pg_class'::regclass
          AND d.objid = c.oid
          AND d.refclassid = 'pg_extension'::regclass
          AND d.deptype = 'e'
     )
     AND (
       has_table_privilege('anon', c.oid, 'SELECT')
       OR has_table_privilege('anon', c.oid, 'INSERT')
       OR has_table_privilege('anon', c.oid, 'UPDATE')
       OR has_table_privilege('anon', c.oid, 'DELETE')
     );
  IF bad_names IS NOT NULL THEN
    RAISE EXCEPTION 'public relations grant direct privileges to anon: %', bad_names;
  END IF;

  SELECT count(*) INTO bad_count
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public'
     AND c.relkind = 'S'
     AND (
       has_sequence_privilege('anon', c.oid, 'USAGE')
       OR has_sequence_privilege('anon', c.oid, 'SELECT')
       OR has_sequence_privilege('anon', c.oid, 'UPDATE')
     );
  IF bad_count <> 0 THEN
    RAISE EXCEPTION '% public sequences grant direct privileges to anon', bad_count;
  END IF;

  SELECT count(*) INTO bad_count
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
   WHERE n.nspname = 'public'
     AND p.prokind IN ('f', 'p')
     AND p.prorettype <> 'trigger'::regtype
     -- Ignore extension-owned helpers (for example pgTAP, installed in
     -- public by this CI fixture); only application RPCs are API surface.
     AND NOT EXISTS (
       SELECT 1
         FROM pg_depend d
        WHERE d.classid = 'pg_proc'::regclass
          AND d.objid = p.oid
          AND d.refclassid = 'pg_extension'::regclass
          AND d.deptype = 'e'
     )
     AND has_function_privilege('anon', p.oid, 'EXECUTE');
  IF bad_count <> 0 THEN
    RAISE EXCEPTION '% public non-trigger functions are executable by anon', bad_count;
  END IF;

  -- The later RLS optimization splits broad ALL policies into command-
  -- specific INSERT/UPDATE/DELETE policies. Preserve the baseline minimum
  -- while asserting the full command-specific policy set below.
  SELECT count(*) INTO object_count
    FROM pg_policies
   WHERE schemaname = 'public'
     AND tablename = ANY(expected_tables);
  IF object_count < 15 THEN
    RAISE EXCEPTION 'expected at least 15 public RBAC policies, found %', object_count;
  END IF;

  SELECT count(*) INTO object_count
    FROM pg_policies
   WHERE schemaname = 'public'
     AND policyname = ANY(ARRAY[
       'email_drafts_admin_operator_insert',
       'email_drafts_admin_operator_update',
       'email_drafts_admin_operator_delete',
       'jarvis_memory_admin_operator_insert',
       'jarvis_memory_admin_operator_update',
       'jarvis_memory_admin_operator_delete',
       'leads_admin_operator_update',
       'posts_admin_operator_insert',
       'posts_admin_operator_update',
       'posts_admin_operator_delete',
       'tasks_admin_operator_insert',
       'tasks_admin_operator_update',
       'tasks_admin_operator_delete',
       'settings_role_read',
       'settings_admin_insert',
       'settings_admin_update',
       'settings_admin_delete'
     ]);
  IF object_count <> 17 THEN
    RAISE EXCEPTION 'expected 17 command-specific RLS policies after lead-write lockdown, found %', object_count;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_policies
     WHERE schemaname = 'public'
       AND tablename = 'tasks'
       AND policyname = 'tasks_shared_read'
       AND cmd = 'SELECT'
       AND roles @> ARRAY['authenticated']::name[]
  ) THEN
    RAISE EXCEPTION 'authenticated shared-workspace task read policy is missing';
  END IF;

  SELECT count(*) INTO bad_count
    FROM pg_policies
   WHERE schemaname = 'public'
     AND tablename = ANY(expected_tables)
     AND (coalesce(qual, '') || ' ' || coalesce(with_check, '')) ILIKE '%user_metadata%';
  IF bad_count <> 0 THEN
    RAISE EXCEPTION 'an RLS policy trusts user_metadata for authorization';
  END IF;

  -- No API role may access public tables anonymously. Authenticated grants
  -- are deliberately narrower on the audit chain and machine-owned state.
  SELECT count(*) INTO bad_count
    FROM unnest(expected_tables) AS t(table_name)
   WHERE has_table_privilege('anon', format('public.%I', table_name), 'SELECT')
      OR has_table_privilege('anon', format('public.%I', table_name), 'INSERT')
      OR has_table_privilege('anon', format('public.%I', table_name), 'UPDATE')
      OR has_table_privilege('anon', format('public.%I', table_name), 'DELETE');
  IF bad_count <> 0 THEN
    RAISE EXCEPTION 'anon has unexpected privileges on a public application table';
  END IF;

  IF NOT has_table_privilege('authenticated', 'public.tasks', 'SELECT')
     OR has_table_privilege('authenticated', 'public.tasks', 'INSERT')
     OR has_table_privilege('authenticated', 'public.tasks', 'UPDATE')
     OR has_table_privilege('authenticated', 'public.tasks', 'DELETE')
     OR NOT has_table_privilege('service_role', 'public.tasks', 'SELECT')
     OR has_table_privilege('service_role', 'public.tasks', 'INSERT')
     OR has_table_privilege('service_role', 'public.tasks', 'UPDATE')
     OR has_table_privilege('service_role', 'public.tasks', 'DELETE') THEN
    RAISE EXCEPTION 'task table grants bypass atomic approval RPC';
  END IF;

  -- Lead identity/consent writes are RPC-only for both authenticated and service roles.
  IF has_table_privilege('authenticated', 'public.leads', 'INSERT')
     OR has_table_privilege('authenticated', 'public.leads', 'UPDATE')
     OR has_table_privilege('authenticated', 'public.leads', 'DELETE')
     OR has_table_privilege('authenticated', 'public.leads', 'TRUNCATE')
     OR has_table_privilege('service_role', 'public.leads', 'INSERT')
     OR has_table_privilege('service_role', 'public.leads', 'UPDATE')
     OR has_table_privilege('service_role', 'public.leads', 'DELETE')
     OR has_table_privilege('service_role', 'public.leads', 'TRUNCATE')
     OR has_column_privilege('authenticated', 'public.leads', 'company_name', 'UPDATE')
     OR has_column_privilege('authenticated', 'public.leads', 'website', 'UPDATE')
     OR has_column_privilege('authenticated', 'public.leads', 'email', 'UPDATE')
     OR has_column_privilege('authenticated', 'public.leads', 'consent_basis', 'UPDATE')
     OR has_column_privilege('authenticated', 'public.leads', 'approved_to_contact', 'UPDATE')
     OR has_column_privilege('authenticated', 'public.leads', 'consent_confirmed_at', 'UPDATE')
     OR has_column_privilege('authenticated', 'public.leads', 'created_at', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'company_name', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'website', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'email', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'consent_basis', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'approved_to_contact', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'consent_confirmed_at', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'created_at', 'UPDATE')
     OR NOT has_column_privilege('authenticated', 'public.leads', 'research_evidence', 'UPDATE')
     OR NOT has_column_privilege('authenticated', 'public.leads', 'status', 'UPDATE')
     OR NOT has_column_privilege('service_role', 'public.leads', 'research_evidence', 'UPDATE')
     OR NOT has_column_privilege('service_role', 'public.leads', 'status', 'UPDATE')
     OR has_function_privilege('authenticated',
        'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamptz)', 'EXECUTE')
     OR NOT has_function_privilege('service_role',
        'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamptz)', 'EXECUTE') THEN
    RAISE EXCEPTION
       'lead ACL mismatch (auth_table_iud=%, auth_status_update=%, auth_research_update=%, auth_identity_update=%, auth_rpc_exec=%, service_table_iud=%, service_status_update=%, service_research_update=%, service_identity_update=%, service_rpc_exec=%, aliases_select=%, candidates_select=%)',
       has_table_privilege('authenticated', 'public.leads', 'INSERT')
         OR has_table_privilege('authenticated', 'public.leads', 'UPDATE')
         OR has_table_privilege('authenticated', 'public.leads', 'DELETE')
         OR has_table_privilege('authenticated', 'public.leads', 'TRUNCATE'),
       has_column_privilege('authenticated', 'public.leads', 'status', 'UPDATE'),
       has_column_privilege('authenticated', 'public.leads', 'research_evidence', 'UPDATE'),
       has_column_privilege('authenticated', 'public.leads', 'company_name', 'UPDATE'),
       has_function_privilege('authenticated', 'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamptz)', 'EXECUTE'),
       has_table_privilege('service_role', 'public.leads', 'INSERT')
         OR has_table_privilege('service_role', 'public.leads', 'UPDATE')
         OR has_table_privilege('service_role', 'public.leads', 'DELETE')
         OR has_table_privilege('service_role', 'public.leads', 'TRUNCATE'),
       has_column_privilege('service_role', 'public.leads', 'status', 'UPDATE'),
       has_column_privilege('service_role', 'public.leads', 'research_evidence', 'UPDATE'),
       has_column_privilege('service_role', 'public.leads', 'company_name', 'UPDATE'),
       has_function_privilege('service_role', 'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamptz)', 'EXECUTE'),
       has_table_privilege('service_role', 'public.lead_company_aliases', 'SELECT'),
       has_table_privilege('service_role', 'public.lead_contact_candidates', 'SELECT');
  END IF;

  IF EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public' AND tablename = 'leads'
      AND policyname IN ('leads_admin_operator_insert', 'leads_admin_operator_delete')
  ) THEN
    RAISE EXCEPTION 'obsolete direct lead INSERT/DELETE policies remain';
  END IF;

  IF NOT has_table_privilege('authenticated', 'public.logs', 'SELECT')
     OR NOT has_table_privilege('authenticated', 'public.logs', 'INSERT')
     OR has_table_privilege('authenticated', 'public.logs', 'UPDATE')
     OR has_table_privilege('authenticated', 'public.logs', 'DELETE')
     OR has_table_privilege('authenticated', 'public.logs', 'TRUNCATE') THEN
    RAISE EXCEPTION 'authenticated logs grants do not match append/read-only design';
  END IF;

  IF NOT has_table_privilege('authenticated', 'public.audit_chain_state', 'SELECT')
     OR has_table_privilege('authenticated', 'public.audit_chain_state', 'INSERT')
     OR has_table_privilege('authenticated', 'public.audit_chain_state', 'UPDATE')
     OR has_table_privilege('authenticated', 'public.audit_chain_state', 'DELETE')
     OR has_table_privilege('authenticated', 'public.jarvis_proactive_state', 'SELECT') THEN
    RAISE EXCEPTION 'chain-state or proactive-state grants are broader than intended';
  END IF;

  IF NOT has_sequence_privilege('authenticated', 'public.settings_id_seq', 'USAGE')
     OR NOT has_sequence_privilege('authenticated', 'public.settings_id_seq', 'SELECT') THEN
    RAISE EXCEPTION 'authenticated settings sequence grants are missing';
  END IF;

  -- Verify function ownership, SECURITY DEFINER boundary and EXECUTE ACLs.
  SELECT count(*) INTO object_count
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
   WHERE n.nspname = 'public'
     AND p.proname IN (
       'verify_logs_audit_chain',
       'set_logs_audit_hash_chain',
       'reject_logs_audit_mutation'
     )
     AND p.proowner = 'postgres'::regrole;
  IF object_count <> 3 THEN
    RAISE EXCEPTION 'expected three postgres-owned audit functions, found %', object_count;
  END IF;

  IF NOT (SELECT prosecdef FROM pg_proc
           WHERE oid = 'public.set_logs_audit_hash_chain()'::regprocedure)
     OR (SELECT prosecdef FROM pg_proc
           WHERE oid = 'public.verify_logs_audit_chain()'::regprocedure) THEN
    RAISE EXCEPTION 'audit function SECURITY DEFINER / INVOKER boundary is incorrect';
  END IF;

  IF has_function_privilege('anon', 'public.set_logs_audit_hash_chain()', 'EXECUTE')
     OR has_function_privilege('authenticated', 'public.set_logs_audit_hash_chain()', 'EXECUTE')
     OR has_function_privilege('anon', 'public.verify_logs_audit_chain()', 'EXECUTE')
     OR NOT has_function_privilege('authenticated', 'public.verify_logs_audit_chain()', 'EXECUTE')
     OR NOT has_function_privilege('service_role', 'public.verify_logs_audit_chain()', 'EXECUTE') THEN
    RAISE EXCEPTION 'audit function EXECUTE ACLs do not match the intended boundary';
  END IF;

  -- Trigger inventory and validity: insert hashing, update/delete rejection,
  -- and truncate rejection must all be installed and enabled.
  SELECT count(*) INTO object_count
    FROM pg_trigger t
    WHERE t.tgrelid = 'public.logs'::regclass
      AND NOT t.tgisinternal
      AND t.tgname IN (
        'logs_audit_hash_chain',
        'logs_audit_no_update_delete',
        'logs_audit_no_truncate'
      )
      AND t.tgenabled = 'O';
  IF object_count <> 3 THEN
    RAISE EXCEPTION 'expected three enabled audit triggers, found %', object_count;
  END IF;

  -- All structured-audit indexes must exist and be valid.
  SELECT count(*) INTO object_count
    FROM pg_index i
    JOIN pg_class idx ON idx.oid = i.indexrelid
   WHERE i.indrelid = 'public.logs'::regclass
     AND idx.relname = ANY(ARRAY[
       'logs_created_at_desc_idx',
       'logs_operation_id_idx',
       'logs_module_action_created_idx',
       'logs_status_created_idx'
     ])
     AND i.indisvalid
     AND i.indisready;
  IF object_count <> 4 THEN
    RAISE EXCEPTION 'expected four valid structured-audit indexes, found %', object_count;
  END IF;

  -- Owner-specific default ACLs must not reintroduce API-role grants.
  SELECT count(*) INTO bad_count
    FROM pg_default_acl d
    JOIN pg_namespace n ON n.oid = d.defaclnamespace
    CROSS JOIN LATERAL aclexplode(d.defaclacl) a
   WHERE n.nspname = 'public'
     AND d.defaclrole = 'postgres'::regrole
     AND a.grantee IN ('anon'::regrole, 'authenticated'::regrole);
  IF bad_count <> 0 THEN
    RAISE EXCEPTION 'postgres public-schema default ACLs grant privileges to API roles';
  END IF;

  -- Company identity/contact candidate tables are inaccessible directly;
  -- the service role can use only the narrow SECURITY DEFINER RPC.
  IF has_table_privilege('service_role', 'public.lead_company_aliases', 'SELECT')
     OR has_table_privilege('service_role', 'public.lead_company_aliases', 'INSERT')
     OR has_table_privilege('service_role', 'public.lead_contact_candidates', 'SELECT')
     OR has_table_privilege('service_role', 'public.lead_contact_candidates', 'INSERT')
     OR has_table_privilege('service_role', 'public.leads', 'INSERT')
     OR has_table_privilege('service_role', 'public.leads', 'DELETE')
     OR NOT has_table_privilege('service_role', 'public.leads', 'SELECT')
     OR has_table_privilege('service_role', 'public.leads', 'UPDATE')
     OR NOT has_column_privilege('service_role', 'public.leads', 'status', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'company_name', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'website', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'email', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'consent_basis', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'approved_to_contact', 'UPDATE')
     OR has_column_privilege('service_role', 'public.leads', 'consent_confirmed_at', 'UPDATE')
     OR has_table_privilege('anon', 'public.lead_company_aliases', 'SELECT')
     OR has_table_privilege('authenticated', 'public.lead_company_aliases', 'SELECT')
     OR has_table_privilege('anon', 'public.lead_contact_candidates', 'SELECT')
     OR has_table_privilege('authenticated', 'public.lead_contact_candidates', 'SELECT') THEN
    RAISE EXCEPTION 'lead creation bypasses the atomic company RPC or private candidate registry';
  END IF;

  IF NOT (SELECT prosecdef FROM pg_proc
       WHERE oid = 'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)'::regprocedure)
     OR NOT (SELECT proconfig @> ARRAY['search_path=pg_catalog']
       FROM pg_proc
       WHERE oid = 'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)'::regprocedure)
     OR NOT has_function_privilege(
       'service_role',
       'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)',
       'EXECUTE'
     )
     OR has_function_privilege(
       'anon',
       'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)',
       'EXECUTE'
     )
     OR has_function_privilege(
       'authenticated',
       'public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)',
       'EXECUTE'
     ) THEN
    RAISE EXCEPTION 'company identity RPC execution boundary is incorrect';
  END IF;

  -- The private schema also contains SECURITY INVOKER JWT helpers used by
  -- optimized RLS policies. Authenticated therefore needs schema USAGE and
  -- EXECUTE on those two helpers, but must never receive table DML access.
  IF has_schema_privilege('anon', 'private', 'USAGE')
     OR NOT has_schema_privilege('authenticated', 'private', 'USAGE')
     OR has_schema_privilege('service_role', 'private', 'USAGE') THEN
    RAISE EXCEPTION 'private schema USAGE grants do not match the RLS-helper boundary';
  END IF;

  IF has_function_privilege('anon', 'private.current_user_jwt()', 'EXECUTE')
     OR has_function_privilege('service_role', 'private.current_user_jwt()', 'EXECUTE')
     OR NOT has_function_privilege('authenticated', 'private.current_user_jwt()', 'EXECUTE')
     OR has_function_privilege('anon', 'private.current_user_id()', 'EXECUTE')
     OR has_function_privilege('service_role', 'private.current_user_id()', 'EXECUTE')
     OR NOT has_function_privilege('authenticated', 'private.current_user_id()', 'EXECUTE') THEN
    RAISE EXCEPTION 'private JWT/UID helper EXECUTE grants are incorrect';
  END IF;

  IF has_table_privilege('anon', 'private.task_approvals', 'SELECT')
     OR has_table_privilege('authenticated', 'private.task_approvals', 'SELECT')
     OR has_table_privilege('service_role', 'private.task_approvals', 'SELECT')
     OR has_table_privilege('anon', 'private.task_action_operations', 'INSERT')
     OR has_table_privilege('authenticated', 'private.task_action_operations', 'INSERT')
     OR has_table_privilege('service_role', 'private.task_action_operations', 'INSERT') THEN
    RAISE EXCEPTION 'an API role has direct access to private approval/idempotency tables';
  END IF;

  SELECT count(*) INTO object_count
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
   WHERE n.nspname = 'public'
     AND p.proname IN (
       'issue_pending_approval',
       'consume_pending_approval',
       'revoke_pending_approval',
       'execute_approved_task_action'
     )
     AND p.prosecdef
     AND p.proconfig @> ARRAY['search_path=pg_catalog'];
  IF object_count <> 4 THEN
    RAISE EXCEPTION 'expected four SECURITY DEFINER approval RPCs with fixed search_path, found %', object_count;
  END IF;

  IF has_function_privilege('anon', 'public.issue_pending_approval(text,text,jsonb,integer)', 'EXECUTE')
     OR has_function_privilege('anon', 'public.consume_pending_approval(text,text,jsonb)', 'EXECUTE')
     OR has_function_privilege('anon', 'public.revoke_pending_approval(text,text)', 'EXECUTE')
     OR has_function_privilege('anon', 'public.execute_approved_task_action(text,text,uuid,jsonb)', 'EXECUTE')
     OR has_function_privilege('authenticated', 'public.issue_pending_approval(text,text,jsonb,integer)', 'EXECUTE')
     OR NOT has_function_privilege('service_role', 'public.issue_pending_approval(text,text,jsonb,integer)', 'EXECUTE')
     OR NOT has_function_privilege('authenticated', 'public.consume_pending_approval(text,text,jsonb)', 'EXECUTE')
     OR NOT has_function_privilege('authenticated', 'public.revoke_pending_approval(text,text)', 'EXECUTE')
     OR NOT has_function_privilege('authenticated', 'public.execute_approved_task_action(text,text,uuid,jsonb)', 'EXECUTE')
     OR NOT has_function_privilege('service_role', 'public.consume_pending_approval(text,text,jsonb)', 'EXECUTE')
     OR NOT has_function_privilege('service_role', 'public.revoke_pending_approval(text,text)', 'EXECUTE')
     OR NOT has_function_privilege('service_role', 'public.execute_approved_task_action(text,text,uuid,jsonb)', 'EXECUTE') THEN
    RAISE EXCEPTION 'approval RPC EXECUTE grants do not match the user/service trust boundary';
  END IF;

  IF has_function_privilege('anon', 'private.assert_task_approval_principal(text,boolean)', 'EXECUTE')
     OR has_function_privilege('authenticated', 'private.assert_task_approval_principal(text,boolean)', 'EXECUTE')
     OR has_function_privilege('service_role', 'private.assert_task_approval_principal(text,boolean)', 'EXECUTE') THEN
    RAISE EXCEPTION 'internal approval principal validator is executable by an API role';
  END IF;

  -- Repository-wide JWT policy scan: user-editable metadata must never
  -- participate in authorization on any public-schema RLS policy.
  SELECT count(*) INTO bad_count
    FROM pg_policies
   WHERE schemaname = 'public'
     AND (coalesce(qual, '') || ' ' || coalesce(with_check, '')) ILIKE '%user_metadata%';
  IF bad_count <> 0 THEN
    RAISE EXCEPTION 'a public RLS policy trusts user_metadata for authorization (% policies)', bad_count;
  END IF;

  -- Every SECURITY DEFINER function in exposed/internal application schemas
  -- must pin search_path. This prevents caller-controlled object shadowing.
  SELECT count(*) INTO bad_count
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
   WHERE n.nspname IN ('public','private')
     AND p.prosecdef
     AND NOT EXISTS (
       SELECT 1
         FROM unnest(coalesce(p.proconfig, ARRAY[]::text[])) AS setting
        WHERE setting LIKE 'search_path=%'
     );
  IF bad_count <> 0 THEN
    RAISE EXCEPTION '% SECURITY DEFINER functions have no fixed search_path', bad_count;
  END IF;

  -- SECURITY DEFINER RPCs in public must not be callable anonymously.
  -- Trigger-returning functions are excluded because PostgreSQL only invokes
  -- them through their owning trigger, not as ordinary RPCs.
  SELECT count(*) INTO bad_count
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
   WHERE n.nspname = 'public'
     AND p.prosecdef
     AND p.prorettype <> 'trigger'::regtype
     AND has_function_privilege('anon', p.oid, 'EXECUTE');
  IF bad_count <> 0 THEN
    RAISE EXCEPTION '% public SECURITY DEFINER RPCs are executable by anon/PUBLIC', bad_count;
  END IF;

  -- Confirm service_role is a backend-only BYPASSRLS principal, not a
  -- browser/JWT role, and that anon has no API table privileges on the
  -- core shared-workspace relations.
  IF NOT (SELECT rolbypassrls FROM pg_roles WHERE rolname='service_role')
     OR (SELECT rolcanlogin FROM pg_roles WHERE rolname='service_role') THEN
    RAISE EXCEPTION 'service_role must be NOLOGIN and BYPASSRLS';
  END IF;
  IF EXISTS (
    SELECT 1
      FROM unnest(ARRAY['leads','tasks','settings','logs','company_research_snapshots']) AS t(table_name)
     WHERE has_table_privilege('anon', format('public.%I', table_name), 'SELECT')
        OR has_table_privilege('anon', format('public.%I', table_name), 'INSERT')
        OR has_table_privilege('anon', format('public.%I', table_name), 'UPDATE')
        OR has_table_privilege('anon', format('public.%I', table_name), 'DELETE')
  ) THEN
    RAISE EXCEPTION 'anon has direct CRUD privileges on a core shared-workspace table';
  END IF;

  -- Explicit per-role EXECUTE matrix for SECURITY DEFINER business RPCs.
  -- Each entry reflects the intended API boundary after all migrations.
  IF has_function_privilege('anon','public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)','EXECUTE')
     OR has_function_privilege('authenticated','public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)','EXECUTE')
     OR NOT has_function_privilege('service_role','public.upsert_company_lead(text,text,text,text,text,text,boolean,timestamp with time zone)','EXECUTE') THEN
    RAISE EXCEPTION 'upsert_company_lead EXECUTE matrix must be service_role-only';
  END IF;

  IF has_function_privilege('anon','public.record_lead_customer_lifecycle_event(uuid,text,text,text,text,text,date)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.record_lead_customer_lifecycle_event(uuid,text,text,text,text,text,date)','EXECUTE')
     OR has_function_privilege('service_role','public.record_lead_customer_lifecycle_event(uuid,text,text,text,text,text,date)','EXECUTE') THEN
    RAISE EXCEPTION 'CRM lifecycle RPC EXECUTE matrix must be authenticated-only';
  END IF;

  IF has_function_privilege('anon','public.assign_lead_customer_owner(uuid,uuid,text)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.assign_lead_customer_owner(uuid,uuid,text)','EXECUTE')
     OR has_function_privilege('service_role','public.assign_lead_customer_owner(uuid,uuid,text)','EXECUTE') THEN
    RAISE EXCEPTION 'CRM owner assignment EXECUTE matrix must be authenticated-only';
  END IF;

  IF has_function_privilege('anon','public.record_crm_inbound_reply(uuid,text,text,text)','EXECUTE')
     OR has_function_privilege('authenticated','public.record_crm_inbound_reply(uuid,text,text,text)','EXECUTE')
     OR NOT has_function_privilege('service_role','public.record_crm_inbound_reply(uuid,text,text,text)','EXECUTE') THEN
    RAISE EXCEPTION 'CRM inbound reply EXECUTE matrix must be service_role-only';
  END IF;

  IF has_function_privilege('anon','public.review_market_pattern(uuid,text,text)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.review_market_pattern(uuid,text,text)','EXECUTE')
     OR NOT has_function_privilege('service_role','public.review_market_pattern(uuid,text,text)','EXECUTE') THEN
    RAISE EXCEPTION 'market pattern review EXECUTE matrix is incorrect';
  END IF;

  IF has_function_privilege('anon','public.review_saas_opportunity(uuid,text,text)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.review_saas_opportunity(uuid,text,text)','EXECUTE')
     OR NOT has_function_privilege('service_role','public.review_saas_opportunity(uuid,text,text)','EXECUTE') THEN
    RAISE EXCEPTION 'SaaS opportunity review EXECUTE matrix is incorrect';
  END IF;

  IF has_function_privilege('anon','public.list_crm_assignable_users()','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.list_crm_assignable_users()','EXECUTE')
     OR has_function_privilege('service_role','public.list_crm_assignable_users()','EXECUTE') THEN
    RAISE EXCEPTION 'CRM assignable-user directory EXECUTE matrix must be authenticated-only';
  END IF;

  IF has_function_privilege('anon','public.record_lead_email_event(uuid,text,text,text)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.record_lead_email_event(uuid,text,text,text)','EXECUTE')
     OR has_function_privilege('service_role','public.record_lead_email_event(uuid,text,text,text)','EXECUTE')
     OR has_function_privilege('anon','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE')
     OR has_function_privilege('service_role','public.record_lead_email_contact_permission(uuid,text,text,text,text,text,timestamp with time zone)','EXECUTE')
     OR has_function_privilege('anon','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE')
     OR has_function_privilege('service_role','public.suppress_lead_email_recipient(text,text,text,text)','EXECUTE')
     OR has_function_privilege('anon','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE')
     OR NOT has_function_privilege('authenticated','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE')
     OR has_function_privilege('service_role','public.evaluate_lead_email_send_eligibility(uuid)','EXECUTE') THEN
    RAISE EXCEPTION 'lead email history/contact-control RPC EXECUTE matrix is incorrect';
  END IF;

  -- Forward-only hardening: worker-control RPCs must bind to a real Auth UID,
  -- and the opportunity assessment FK must have its supporting index.
  IF NOT EXISTS (
    SELECT 1
      FROM pg_proc p
      JOIN pg_namespace n ON n.oid = p.pronamespace
     WHERE n.nspname = 'public'
       AND p.proname = 'company_research_worker_control_state'
       AND p.prosrc ILIKE '%auth.uid() IS NULL%'
  ) THEN
    RAISE EXCEPTION 'worker-control read RPC does not reject a missing auth.uid()';
  END IF;

  IF NOT EXISTS (
    SELECT 1
      FROM pg_proc p
      JOIN pg_namespace n ON n.oid = p.pronamespace
     WHERE n.nspname = 'public'
       AND p.proname = 'company_research_worker_set_paused'
       AND p.prosrc ILIKE '%v_actor uuid := auth.uid()%'
       AND p.prosrc NOT ILIKE '%->> ''sub''%'
  ) THEN
    RAISE EXCEPTION 'worker-control write RPC does not derive its actor from auth.uid()';
  END IF;

  IF NOT EXISTS (
    SELECT 1
      FROM pg_index i
      JOIN pg_class idx ON idx.oid = i.indexrelid
     WHERE i.indrelid = 'public.opportunity_assessments'::regclass
       AND idx.relname = 'opportunity_assessments_market_pattern_idx'
       AND i.indisvalid
       AND i.indisready
  ) THEN
    RAISE EXCEPTION 'opportunity_assessments.market_pattern_id index is missing or invalid';
  END IF;

  RAISE NOTICE 'Catalog postconditions passed: ownership, RLS, task read policy, 15+ baseline and 17 command-specific policies, API grants, audit triggers and private atomic-approval RPC ACLs.';
END
$catalog_postconditions$;
