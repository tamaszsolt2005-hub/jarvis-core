-- Versioned memory corrections preserve history and prevent stale instructions.
ALTER TABLE public.jarvis_memory
  ADD COLUMN IF NOT EXISTS supersedes_id uuid
  REFERENCES public.jarvis_memory(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS jarvis_memory_supersedes_idx
  ON public.jarvis_memory(supersedes_id)
  WHERE supersedes_id IS NOT NULL;

CREATE OR REPLACE FUNCTION public.replace_jarvis_memory(
  p_old_id uuid,
  p_content text
)
RETURNS uuid
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, public
AS $function$
DECLARE
  old_category text;
  new_id uuid;
BEGIN
  IF auth.uid() IS NULL
     OR coalesce(auth.jwt() -> 'app_metadata' ->> 'role', '') NOT IN ('admin', 'operator') THEN
    RAISE EXCEPTION 'Only an authenticated admin or operator may replace memory'
      USING ERRCODE = '42501';
  END IF;

  IF p_old_id IS NULL OR p_content IS NULL
     OR char_length(btrim(p_content)) NOT BETWEEN 1 AND 700 THEN
    RAISE EXCEPTION 'A memory ID and replacement content of 1-700 characters are required'
      USING ERRCODE = '22023';
  END IF;

  SELECT category
    INTO old_category
    FROM public.jarvis_memory
   WHERE id = p_old_id AND active = true
   FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'The source memory is missing or already superseded'
      USING ERRCODE = 'P0002';
  END IF;

  IF p_content ~* '(api[_ -]?key|service[_ -]?role|password|jelszó|token|secret|@|[+]?[0-9][0-9 ()-]{7,}|bankszámla|bankkártya|egészségügyi|diagnózis|gyógyszer|politikai nézet|vallás)' THEN
    RAISE EXCEPTION 'Sensitive or personal data cannot be stored in JARVIS memory'
      USING ERRCODE = '22023';
  END IF;

  UPDATE public.jarvis_memory
     SET active = false
   WHERE id = p_old_id AND active = true;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'The source memory was already changed'
      USING ERRCODE = '40001';
  END IF;

  INSERT INTO public.jarvis_memory (
    category, content, source, active, supersedes_id
  )
  VALUES (
    old_category, btrim(p_content), 'explicit_user_instruction', true, p_old_id
  )
  RETURNING id INTO new_id;

  RETURN new_id;
END;
$function$;

REVOKE ALL ON FUNCTION public.replace_jarvis_memory(uuid, text)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.replace_jarvis_memory(uuid, text)
  TO authenticated;

COMMENT ON COLUMN public.jarvis_memory.supersedes_id IS
  'Previous memory version replaced by this explicit user-directed correction.';
COMMENT ON FUNCTION public.replace_jarvis_memory(uuid, text) IS
  'Atomically archives one active memory and inserts its corrected version; preserves the original row.';
