-- Forward-only production repair for worker-control RPC authentication and the
-- opportunity assessment foreign-key index. The historical migrations are
-- already recorded as applied in production, so these changes must be
-- delivered under a new migration version.
BEGIN;

CREATE INDEX IF NOT EXISTS opportunity_assessments_market_pattern_idx
  ON public.opportunity_assessments (market_pattern_id);

CREATE OR REPLACE FUNCTION public.company_research_worker_control_state()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $worker_ops$
DECLARE
  v_role text := auth.jwt() -> 'app_metadata' ->> 'role';
  v_state public.company_research_runtime_control%ROWTYPE;
  v_counts jsonb;
  v_jobs jsonb;
  v_budget jsonb;
  v_events jsonb;
  v_job_events jsonb;
BEGIN
  IF auth.uid() IS NULL OR COALESCE(v_role, '') NOT IN ('admin', 'operator', 'reader') THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'research_control_read_forbidden';
  END IF;
  SELECT * INTO v_state
  FROM public.company_research_runtime_control
  WHERE singleton = true;
  IF NOT FOUND THEN
    RAISE EXCEPTION USING ERRCODE = '55000', MESSAGE = 'research_runtime_control_unavailable';
  END IF;
  SELECT COALESCE(jsonb_object_agg(status, total), '{}'::jsonb) INTO v_counts
  FROM (
    SELECT status, count(*)::integer AS total
    FROM public.company_research_jobs
    GROUP BY status
  ) counts;
  SELECT COALESCE(jsonb_agg(job ORDER BY job->>'created_at' DESC), '[]'::jsonb) INTO v_jobs
  FROM (
    SELECT jsonb_build_object(
      'operation_id', operation_id, 'lead_id', lead_id, 'status', status,
      'attempt_count', attempt_count, 'created_at', created_at,
      'updated_at', updated_at, 'available_at', available_at,
      'lease_expires_at', lease_expires_at, 'last_error_code', last_error_code
    ) AS job
    FROM (
      SELECT DISTINCT ON (lead_id)
        operation_id, lead_id, status, attempt_count, created_at,
        updated_at, available_at, lease_expires_at, last_error_code, job_id
      FROM public.company_research_jobs
      ORDER BY lead_id, created_at DESC, job_id DESC
    ) latest_per_lead
    ORDER BY created_at DESC, job_id DESC
    LIMIT 1000
  ) latest_jobs;
  SELECT jsonb_build_object(
    'reserved_microusd', COALESCE(sum(reserved_cost_microusd) FILTER (WHERE reservation_status = 'reserved'), 0),
    'committed_microusd', COALESCE(sum(reserved_cost_microusd), 0),
    'actual_microusd', COALESCE(sum(actual_cost_microusd), 0),
    'limit_microusd', COALESCE(min(daily_budget_microusd), 0),
    'over_budget', COALESCE(sum(reserved_cost_microusd), 0) > COALESCE(min(daily_budget_microusd), 0)
                   AND min(daily_budget_microusd) IS NOT NULL,
    'jobs_today', count(*)
  ) INTO v_budget
  FROM public.company_research_budget_reservations
  WHERE budget_date = (now() AT TIME ZONE 'UTC')::date;
  SELECT COALESCE(jsonb_agg(jsonb_build_object(
    'event_id', event_id, 'paused', paused, 'note', note,
    'created_at', created_at
  ) ORDER BY created_at DESC, event_id DESC), '[]'::jsonb) INTO v_events
  FROM (
    SELECT event_id, paused, note, created_at
    FROM public.company_research_runtime_control_events
    ORDER BY created_at DESC, event_id DESC
    LIMIT 20
  ) recent_events;
  SELECT COALESCE(jsonb_agg(job_event ORDER BY job_event->>'created_at' DESC), '[]'::jsonb)
  INTO v_job_events
  FROM (
    SELECT jsonb_build_object(
      'operation_id', operation_id, 'event_type', event_type,
      'worker_id', worker_id, 'metadata', metadata, 'created_at', created_at
    ) AS job_event
    FROM public.company_research_job_audit
    ORDER BY created_at DESC, event_id DESC
    LIMIT 50
  ) recent_job_events;
  RETURN jsonb_build_object(
    'paused', COALESCE(v_state.paused, false),
    'note', COALESCE(v_state.note, ''),
    'updated_at', v_state.updated_at,
    'counts', v_counts,
    'recent_jobs', v_jobs,
    'budget_today', v_budget,
    'recent_events', v_events,
    'recent_job_events', v_job_events
  );
END;
$worker_ops$;

CREATE OR REPLACE FUNCTION public.company_research_worker_set_paused(
  p_paused boolean, p_note text
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $worker_ops$
DECLARE
  v_role text := auth.jwt() -> 'app_metadata' ->> 'role';
  v_actor uuid := auth.uid();
BEGIN
  IF v_actor IS NULL OR COALESCE(v_role, '') NOT IN ('admin', 'operator') THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'research_control_write_forbidden';
  END IF;
  IF p_paused IS NULL OR p_note IS NULL
     OR length(btrim(p_note)) NOT BETWEEN 5 AND 500 THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'research_control_note_required';
  END IF;
  PERFORM pg_advisory_xact_lock(742026, 3);
  UPDATE public.company_research_runtime_control
  SET paused = p_paused, note = btrim(p_note), updated_at = now(), updated_by = v_actor
  WHERE singleton = true;
  INSERT INTO public.company_research_runtime_control_events(paused, note, actor_id)
  VALUES (p_paused, btrim(p_note), v_actor);
  RETURN public.company_research_worker_control_state();
END;
$worker_ops$;

-- Preserve existing service_role grants while ensuring these RPCs are not
-- executable through PUBLIC or anon. Authenticated access remains explicit.
REVOKE ALL ON FUNCTION public.company_research_worker_control_state() FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.company_research_worker_set_paused(boolean, text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.company_research_worker_control_state() TO authenticated;
GRANT EXECUTE ON FUNCTION public.company_research_worker_set_paused(boolean, text) TO authenticated;

COMMIT;
