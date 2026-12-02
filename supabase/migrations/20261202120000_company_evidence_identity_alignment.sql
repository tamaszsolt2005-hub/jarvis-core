-- Finish the shared CompanyIdentity contract in the evidence index.
-- intelligence_evidence.lead_id is the canonical company_id (leads.id).
BEGIN;

UPDATE public.intelligence_evidence
SET entity_type = 'company',
    entity_id = lead_id::text
WHERE source_domain = 'lead'
  AND lead_id IS NOT NULL
  AND (entity_type IS DISTINCT FROM 'company' OR entity_id IS DISTINCT FROM lead_id::text);

COMMENT ON COLUMN public.intelligence_evidence.lead_id IS
  'Canonical company_id; references leads.id for all evidence source domains.';

COMMIT;
