-- JARVIS-P1-002-E2E-001
-- Cross-module proof: a grounded lead gets an approval-gated linked task,
-- the human records the CRM stage/interaction, and the task outcome is
-- persisted and remains discoverable after task completion.
-- Run only in the isolated PostgreSQL CI fixture after task + CRM migrations.
BEGIN;

INSERT INTO public.leads (id, company_name, website, status)
VALUES (
  '73000000-0000-4000-8000-000000000011',
  'Lead-Task-CRM-Outcome E2E fixture',
  'https://lead-task-crm-outcome.invalid',
  'research'
);
INSERT INTO public.lead_review_states (lead_id, review_status)
VALUES ('73000000-0000-4000-8000-000000000011', 'approved');

CREATE TEMP TABLE jarvis_lead_task_crm_e2e_result (
  task_id uuid NOT NULL,
  create_result jsonb NOT NULL,
  outcome_result jsonb NOT NULL,
  close_result jsonb NOT NULL
) ON COMMIT DROP;
GRANT ALL ON jarvis_lead_task_crm_e2e_result TO service_role;
GRANT SELECT ON jarvis_lead_task_crm_e2e_result TO authenticated;

SET LOCAL ROLE service_role;
SET LOCAL request.jwt.claims = '{"role":"service_role"}';

DO $lead_task_create_and_outcome$
DECLARE
  v_lead uuid := '73000000-0000-4000-8000-000000000011';
  v_principal text := 'legacy:73000000-0000-4000-8000-000000000012';
  v_create_op uuid := '73000000-0000-4000-8000-000000000013';
  v_outcome_op uuid := '73000000-0000-4000-8000-000000000014';
  v_close_op uuid := '73000000-0000-4000-8000-000000000015';
  v_revision_op uuid := '73000000-0000-4000-8000-000000000016';
  v_create_hash text := encode(extensions.digest('jarvis:lead-task-crm-e2e:create', 'sha256'), 'hex');
  v_outcome_hash text := encode(extensions.digest('jarvis:lead-task-crm-e2e:outcome', 'sha256'), 'hex');
  v_close_hash text := encode(extensions.digest('jarvis:lead-task-crm-e2e:close', 'sha256'), 'hex');
  v_revision_hash text := encode(extensions.digest('jarvis:lead-task-crm-e2e:revision', 'sha256'), 'hex');
  v_action jsonb;
  v_created jsonb;
  v_outcome jsonb;
  v_closed jsonb;
  v_task_id uuid;
BEGIN
  v_action := jsonb_build_object(
    'type', 'create',
    'operation_id', v_create_op,
    'title', 'Outcome measurement – E2E fixture',
    'priority', 'normal',
    'due_at', NULL,
    'notes', '[JARVIS_STAGE:outcome_measurement] ' || repeat('research context ', 55),
    'lead_id', v_lead
  );
  IF NOT public.issue_pending_approval(v_create_hash, v_principal, v_action, 300) THEN
    RAISE EXCEPTION 'Could not issue the linked task approval';
  END IF;
  v_created := public.execute_approved_task_action(
    v_create_hash, v_principal, v_create_op, v_action
  );
  IF v_created ->> 'status' IS DISTINCT FROM 'success'
     OR (v_created ->> 'lead_id')::uuid IS DISTINCT FROM v_lead THEN
    RAISE EXCEPTION 'Lead-linked task creation failed: %', v_created;
  END IF;
  v_task_id := (v_created ->> 'task_id')::uuid;

  v_action := jsonb_build_object(
    'type', 'update',
    'operation_id', v_outcome_op,
    'id', v_task_id,
    'updates', jsonb_build_object(
      'outcome', 'negatív: az első értékelés még nem volt meggyőző'
    )
  );
  IF NOT public.issue_pending_approval(v_outcome_hash, v_principal, v_action, 300) THEN
    RAISE EXCEPTION 'Could not issue the task outcome approval';
  END IF;
  v_outcome := public.execute_approved_task_action(
    v_outcome_hash, v_principal, v_outcome_op, v_action
  );
  IF v_outcome ->> 'status' IS DISTINCT FROM 'success' THEN
    RAISE EXCEPTION 'Task outcome update failed: %', v_outcome;
  END IF;

  -- A későbbi, szintén jóváhagyott eredmény lecseréli az előző sort,
  -- nem duplikálja és nem hagyja elöl a régi besorolást.
  v_action := jsonb_build_object(
    'type', 'update',
    'operation_id', v_revision_op,
    'id', v_task_id,
    'updates', jsonb_build_object(
      'outcome', 'pozitív: a vevő validálta az igényt és pilot egyeztetést kért'
    )
  );
  IF NOT public.issue_pending_approval(v_revision_hash, v_principal, v_action, 300) THEN
    RAISE EXCEPTION 'Could not issue the revised task outcome approval';
  END IF;
  v_outcome := public.execute_approved_task_action(
    v_revision_hash, v_principal, v_revision_op, v_action
  );
  IF v_outcome ->> 'status' IS DISTINCT FROM 'success' THEN
    RAISE EXCEPTION 'Revised task outcome update failed: %', v_outcome;
  END IF;

  v_action := jsonb_build_object(
    'type', 'close',
    'operation_id', v_close_op,
    'id', v_task_id
  );
  IF NOT public.issue_pending_approval(v_close_hash, v_principal, v_action, 300) THEN
    RAISE EXCEPTION 'Could not issue the task close approval';
  END IF;
  v_closed := public.execute_approved_task_action(
    v_close_hash, v_principal, v_close_op, v_action
  );
  IF v_closed ->> 'status' IS DISTINCT FROM 'success' THEN
    RAISE EXCEPTION 'Task close failed: %', v_closed;
  END IF;

  INSERT INTO jarvis_lead_task_crm_e2e_result
    (task_id, create_result, outcome_result, close_result)
  VALUES (v_task_id, v_created, v_outcome, v_closed);
END;
$lead_task_create_and_outcome$;

RESET ROLE;
SET LOCAL ROLE authenticated;
SET LOCAL request.jwt.claims =
  '{"sub":"10000000-0000-0000-0000-000000000004","role":"authenticated","app_metadata":{"role":"operator"}}';

-- CRM status and interaction are intentionally human-controlled. The CRM
-- event records the task identifier so the two append-only histories reconcile.
SELECT public.record_lead_customer_lifecycle_event(
  '73000000-0000-4000-8000-000000000011',
  'stage_changed',
  'qualified',
  NULL,
  'Human review confirmed the lead is qualified after the linked task.',
  NULL,
  NULL
);
SELECT public.record_lead_customer_lifecycle_event(
  '73000000-0000-4000-8000-000000000011',
  'interaction_logged',
  NULL,
  'note',
  'Task ' || (SELECT task_id::text FROM jarvis_lead_task_crm_e2e_result)
    || ' completed; outcome: pozitív: a vevő validálta az igényt és pilot egyeztetést kért.',
  NULL,
  NULL
);

RESET ROLE;

DO $lead_task_crm_outcome_assertions$
DECLARE
  v_task_id uuid;
  v_notes text;
BEGIN
  SELECT task_id INTO v_task_id FROM jarvis_lead_task_crm_e2e_result;
  SELECT notes INTO v_notes FROM public.tasks WHERE id = v_task_id;

  IF NOT EXISTS (
    SELECT 1 FROM public.tasks
    WHERE id = v_task_id
      AND lead_id = '73000000-0000-4000-8000-000000000011'
      AND status = 'done'
      AND completed_at IS NOT NULL
      AND notes LIKE '%[JARVIS_STAGE:outcome_measurement]%'
      AND notes LIKE '%Eredmény: pozitív: a vevő validálta az igényt és pilot egyeztetést kért%'
      AND notes NOT LIKE '%Eredmény: negatív:%'
  ) THEN
    RAISE EXCEPTION 'Completed task or structured workflow outcome is missing: %', v_notes;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.lead_customer_lifecycle
    WHERE lead_id = '73000000-0000-4000-8000-000000000011'
      AND stage = 'qualified'
  ) THEN
    RAISE EXCEPTION 'Human-approved CRM stage did not persist';
  END IF;

  IF (SELECT count(*) FROM public.lead_customer_lifecycle_events
      WHERE lead_id = '73000000-0000-4000-8000-000000000011'
        AND event_type IN ('stage_changed','interaction_logged')) <> 2 THEN
    RAISE EXCEPTION 'CRM stage and interaction events were not both recorded';
  END IF;

  IF length(v_notes) - length(replace(v_notes, 'Eredmény: ', '')) <> length('Eredmény: ') THEN
    RAISE EXCEPTION 'Task notes contain duplicate outcome markers: %', v_notes;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.lead_customer_lifecycle_events
    WHERE lead_id = '73000000-0000-4000-8000-000000000011'
      AND event_type = 'interaction_logged'
      AND summary LIKE '%' || v_task_id::text || '%'
      AND summary LIKE '%pozitív:%'
  ) THEN
    RAISE EXCEPTION 'CRM event does not reconcile to the completed task outcome';
  END IF;

  IF (SELECT count(*) FROM public.logs
      WHERE operation_id IN (
        '73000000-0000-4000-8000-000000000013'::uuid,
        '73000000-0000-4000-8000-000000000014'::uuid,
        '73000000-0000-4000-8000-000000000015'::uuid,
        '73000000-0000-4000-8000-000000000016'::uuid
      )
      AND status IN ('pending','success')) <> 8 THEN
    RAISE EXCEPTION 'Task create/outcome/close audit trail is incomplete';
  END IF;
END;
$lead_task_crm_outcome_assertions$;

ROLLBACK;
