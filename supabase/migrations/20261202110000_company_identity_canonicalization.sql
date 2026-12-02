-- Align PostgreSQL company alias normalization with company_identity.py.
-- Existing lead UUIDs and aliases are preserved; no automatic company merge occurs.
BEGIN;

CREATE OR REPLACE FUNCTION public.normalize_lead_company_name(p_name text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
SET search_path = pg_catalog
AS $$
  SELECT nullif(
    regexp_replace(lower(btrim(coalesce(p_name, ''))), '[[:space:]]+', ' ', 'g'),
    ''
  );
$$;

CREATE OR REPLACE FUNCTION public.normalize_lead_company_domain(p_website text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
SET search_path = pg_catalog
AS $$
  WITH candidate AS (
    SELECT lower(
      split_part(
        regexp_replace(btrim(coalesce(p_website, '')), '^https?://', '', 'i'),
        '/', 1
      )
    ) AS host
  ), cleaned AS (
    SELECT regexp_replace(
      regexp_replace(regexp_replace(regexp_replace(host, '[?#].*
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
  invalid_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO invalid_domains
  FROM public.lead_company_aliases
  WHERE alias_type = 'domain'
    AND public.normalize_lead_company_domain(alias_value) IS NULL;

  IF duplicate_names > 0 OR duplicate_domains > 0 OR invalid_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization needs manual review (duplicate names %, duplicate domains %, invalid domains %)',
      duplicate_names, duplicate_domains, invalid_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''), '^www[.]', ''), ':(80|443)
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''), '[.]
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
 OR host !~ '^[a-z0-9.-]+
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''), '^www[.]', ''), ':(80|443)
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''), '[.]
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
 OR host !~ '[.]' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''), '^www[.]', ''), ':(80|443)
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''), '[.]
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
, ''
    ) AS host
    FROM candidate
  )
  SELECT CASE
    WHEN host = '' OR host ~ ':[0-9]+$' THEN NULL
    ELSE host
  END
  FROM cleaned;
$$;

-- Rebuild only the comparison keys after normalization. Abort on collisions;
-- never pick a winner or merge leads implicitly.
DO $canonical_alias_preflight$
DECLARE
  duplicate_names bigint;
  duplicate_domains bigint;
BEGIN
  SELECT count(*) INTO duplicate_names
  FROM (
    SELECT public.normalize_lead_company_name(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'name'
    GROUP BY public.normalize_lead_company_name(alias_value)
    HAVING count(*) > 1
  ) collisions;

  SELECT count(*) INTO duplicate_domains
  FROM (
    SELECT public.normalize_lead_company_domain(alias_value)
    FROM public.lead_company_aliases
    WHERE alias_type = 'domain'
    GROUP BY public.normalize_lead_company_domain(alias_value)
    HAVING count(*) > 1
  ) collisions;

  IF duplicate_names > 0 OR duplicate_domains > 0 THEN
    RAISE EXCEPTION
      'Canonical company alias normalization found conflicts (names %, domains %); manual review required',
      duplicate_names, duplicate_domains;
  END IF;
END;
$canonical_alias_preflight$;

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_name(alias_value)
WHERE alias_type = 'name'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_name(alias_value);

UPDATE public.lead_company_aliases
SET alias_value = public.normalize_lead_company_domain(alias_value)
WHERE alias_type = 'domain'
  AND alias_value IS DISTINCT FROM public.normalize_lead_company_domain(alias_value);

COMMIT;
