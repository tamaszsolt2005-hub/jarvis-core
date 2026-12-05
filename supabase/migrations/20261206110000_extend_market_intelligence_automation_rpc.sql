-- Extend the audited automation RPC allowlist after the roleless single-workspace migration.
BEGIN;

CREATE OR REPLACE FUNCTION public.jarvis_automation_controls_set(
  p_controls jsonb,
  p_note text
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $automation_control$
DECLARE
  v_actor uuid := auth.uid();
  v_item record;
  v_enabled boolean;
  v_control_count integer;
BEGIN
  IF v_actor IS NULL THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'automation_control_requires_authenticated_user';
  END IF;
  IF p_note IS NULL OR length(btrim(p_note)) NOT BETWEEN 5 AND 500 THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'automation_control_note_required';
  END IF;
  IF p_controls IS NULL OR jsonb_typeof(p_controls) <> 'object' THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'automation_control_payload_invalid';
  END IF;
  SELECT count(*) INTO v_control_count FROM jsonb_object_keys(p_controls);
  IF v_control_count = 0 OR v_control_count > 6 THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'automation_control_payload_invalid';
  END IF;

  PERFORM pg_advisory_xact_lock(742026, 5);
  FOR v_item IN SELECT key, value FROM jsonb_each(p_controls)
  LOOP
    IF v_item.key NOT IN (
      'company_research_schedule',
      'email_inbox_monitor',
      'daily_briefing',
      'proactive_monitor',
      'global_lead_research',
      'market_intelligence_watch'
    ) OR jsonb_typeof(v_item.value) <> 'boolean' THEN
      RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'automation_control_key_or_value_invalid';
    END IF;

    v_enabled := (v_item.value #>> '{}')::boolean;
    UPDATE public.jarvis_automation_controls
       SET enabled = v_enabled,
           note = btrim(p_note),
           updated_at = clock_timestamp(),
           updated_by = v_actor
     WHERE automation_key = v_item.key
       AND enabled IS DISTINCT FROM v_enabled;

    IF FOUND THEN
      INSERT INTO public.jarvis_automation_control_events
        (automation_key, enabled, note, actor_id)
      VALUES (v_item.key, v_enabled, btrim(p_note), v_actor);
    END IF;
  END LOOP;

  RETURN public.jarvis_automation_controls_state();
END;
$automation_control$;

REVOKE ALL ON FUNCTION public.jarvis_automation_controls_set(jsonb, text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.jarvis_automation_controls_set(jsonb, text) TO authenticated;

COMMIT;
