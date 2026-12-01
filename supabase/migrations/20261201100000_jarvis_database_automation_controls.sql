-- Database-backed, fail-closed switches for scheduled JARVIS automations.
-- Every automation starts disabled. GitHub Actions service_role may read only;
-- authenticated operators change state only through the audited RPC below.
BEGIN;

CREATE TABLE public.jarvis_automation_controls (
  automation_key text PRIMARY KEY CHECK (automation_key IN (
    'company_research_schedule',
    'email_inbox_monitor',
    'daily_briefing',
    'proactive_monitor',
    'global_lead_research'
  )),
  enabled boolean NOT NULL DEFAULT false,
  note text NOT NULL DEFAULT 'Initial state',
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by uuid
);

CREATE TABLE public.jarvis_automation_control_events (
  event_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  automation_key text NOT NULL CHECK (automation_key IN (
    'company_research_schedule',
    'email_inbox_monitor',
    'daily_briefing',
    'proactive_monitor',
    'global_lead_research'
  )),
  enabled boolean NOT NULL,
  note text NOT NULL CHECK (length(btrim(note)) BETWEEN 5 AND 500),
  actor_id uuid NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

INSERT INTO public.jarvis_automation_controls (automation_key, enabled)
VALUES
  ('company_research_schedule', false),
  ('email_inbox_monitor', false),
  ('daily_briefing', false),
  ('proactive_monitor', false),
  ('global_lead_research', false);

ALTER TABLE public.jarvis_automation_controls ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jarvis_automation_control_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.jarvis_automation_controls FROM PUBLIC, anon, authenticated, service_role;
REVOKE ALL ON TABLE public.jarvis_automation_control_events FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON TABLE public.jarvis_automation_controls TO service_role;

CREATE OR REPLACE FUNCTION public.jarvis_automation_controls_state()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $automation_control$
DECLARE
  v_role text := auth.jwt() -> 'app_metadata' ->> 'role';
  v_actor uuid := auth.uid();
  v_controls jsonb;
  v_events jsonb;
BEGIN
  IF v_actor IS NULL OR COALESCE(v_role, '') NOT IN ('admin', 'operator') THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'automation_control_read_forbidden';
  END IF;

  SELECT COALESCE(jsonb_object_agg(
    automation_key,
    jsonb_build_object(
      'enabled', enabled,
      'note', note,
      'updated_at', updated_at,
      'updated_by', updated_by
    )
  ), '{}'::jsonb)
  INTO v_controls
  FROM public.jarvis_automation_controls;

  SELECT COALESCE(jsonb_agg(event_row ORDER BY event_row->>'created_at' DESC), '[]'::jsonb)
    INTO v_events
    FROM (
      SELECT jsonb_build_object(
        'event_id', event_id,
        'automation_key', automation_key,
        'enabled', enabled,
        'note', note,
        'actor_id', actor_id,
        'created_at', created_at
      ) AS event_row
      FROM public.jarvis_automation_control_events
      ORDER BY created_at DESC, event_id DESC
      LIMIT 30
    ) recent_events;

  RETURN jsonb_build_object('automations', v_controls, 'recent_events', v_events);
END;
$automation_control$;

CREATE OR REPLACE FUNCTION public.jarvis_automation_controls_set(
  p_controls jsonb,
  p_note text
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $automation_control$
DECLARE
  v_role text := auth.jwt() -> 'app_metadata' ->> 'role';
  v_actor uuid := auth.uid();
  v_item record;
  v_enabled boolean;
  v_control_count integer;
BEGIN
  IF v_actor IS NULL OR COALESCE(v_role, '') NOT IN ('admin', 'operator') THEN
    RAISE EXCEPTION USING ERRCODE = '42501', MESSAGE = 'automation_control_write_forbidden';
  END IF;
  IF p_note IS NULL OR length(btrim(p_note)) NOT BETWEEN 5 AND 500 THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'automation_control_note_required';
  END IF;
  IF p_controls IS NULL OR jsonb_typeof(p_controls) <> 'object' THEN
    RAISE EXCEPTION USING ERRCODE = '22023', MESSAGE = 'automation_control_payload_invalid';
  END IF;
  SELECT count(*) INTO v_control_count FROM jsonb_object_keys(p_controls);
  IF v_control_count = 0 OR v_control_count > 5 THEN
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
      'global_lead_research'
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

REVOKE ALL ON FUNCTION public.jarvis_automation_controls_state() FROM PUBLIC, anon;
REVOKE ALL ON FUNCTION public.jarvis_automation_controls_set(jsonb, text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.jarvis_automation_controls_state() TO authenticated;
GRANT EXECUTE ON FUNCTION public.jarvis_automation_controls_set(jsonb, text) TO authenticated;

CREATE OR REPLACE FUNCTION public.reject_jarvis_automation_control_event_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $automation_audit$
BEGIN
  RAISE EXCEPTION 'Automation control audit events are append-only; % is not permitted', TG_OP
    USING ERRCODE = '55000';
END;
$automation_audit$;

REVOKE ALL ON FUNCTION public.reject_jarvis_automation_control_event_mutation()
  FROM PUBLIC, anon, authenticated, service_role;

DROP TRIGGER IF EXISTS jarvis_automation_control_events_no_update_delete
  ON public.jarvis_automation_control_events;
CREATE TRIGGER jarvis_automation_control_events_no_update_delete
  BEFORE UPDATE OR DELETE ON public.jarvis_automation_control_events
  FOR EACH ROW EXECUTE FUNCTION public.reject_jarvis_automation_control_event_mutation();

DROP TRIGGER IF EXISTS jarvis_automation_control_events_no_truncate
  ON public.jarvis_automation_control_events;
CREATE TRIGGER jarvis_automation_control_events_no_truncate
  BEFORE TRUNCATE ON public.jarvis_automation_control_events
  FOR EACH STATEMENT EXECUTE FUNCTION public.reject_jarvis_automation_control_event_mutation();

COMMENT ON TABLE public.jarvis_automation_controls IS
  'Fail-closed switches for scheduled JARVIS automation; changed only through audited admin/operator RPC.';
COMMENT ON TABLE public.jarvis_automation_control_events IS
  'Append-only audit history for scheduled automation switch changes.';

COMMIT;
