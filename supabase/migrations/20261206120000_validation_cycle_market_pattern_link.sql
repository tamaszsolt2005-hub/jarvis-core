-- Store the market-pattern link directly for the Opportunity Center validation view.
BEGIN;
ALTER TABLE public.opportunity_validation_cycles
  ADD COLUMN IF NOT EXISTS market_pattern_id uuid
  REFERENCES public.market_problem_patterns(id) ON DELETE RESTRICT;
UPDATE public.opportunity_validation_cycles cycle
SET market_pattern_id = opportunity.market_pattern_id
FROM public.saas_opportunities opportunity
WHERE opportunity.id = cycle.opportunity_id
  AND cycle.market_pattern_id IS NULL;
ALTER TABLE public.opportunity_validation_cycles
  ALTER COLUMN market_pattern_id SET NOT NULL;
CREATE INDEX IF NOT EXISTS opportunity_validation_cycles_pattern_idx
  ON public.opportunity_validation_cycles(market_pattern_id, created_at DESC);
COMMIT;
