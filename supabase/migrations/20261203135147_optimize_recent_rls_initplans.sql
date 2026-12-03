-- Optimize the eight newer shared-workspace RLS policies without changing
-- their role predicates or approved_by ownership check.
ALTER POLICY company_saas_recommendation_reviews_shared_read
ON public.company_saas_recommendation_reviews
USING ((SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator','reader']));

ALTER POLICY company_saas_recommendations_shared_read
ON public.company_saas_recommendations
USING ((SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator','reader']));

ALTER POLICY intelligence_entities_shared_read
ON public.intelligence_entities
USING ((SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator','reader']));

ALTER POLICY intelligence_relationships_shared_read
ON public.intelligence_relationships
USING ((SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator','reader']));

ALTER POLICY market_pattern_review_events_shared_read
ON public.market_pattern_review_events
USING ((SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator','reader']));

ALTER POLICY opportunity_assessments_shared_read
ON public.opportunity_assessments
USING ((SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator','reader']));

ALTER POLICY opportunity_assessments_admin_operator_insert
ON public.opportunity_assessments
WITH CHECK (
  (SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator'])
  AND approved_by = (SELECT auth.uid())
);

ALTER POLICY saas_opportunity_review_events_shared_read
ON public.saas_opportunity_review_events
USING ((SELECT (auth.jwt() -> 'app_metadata' ->> 'role')) = ANY (ARRAY['admin','operator','reader']));
