-- Route the recently added policies through the private stable auth helpers.
-- This preserves the existing role and ownership predicates while allowing the
-- database linter to recognize the auth lookup as an initplan-safe expression.
BEGIN;

ALTER POLICY company_saas_recommendation_reviews_shared_read
ON public.company_saas_recommendation_reviews
USING ((SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

ALTER POLICY company_saas_recommendations_shared_read
ON public.company_saas_recommendations
USING ((SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

ALTER POLICY intelligence_entities_shared_read
ON public.intelligence_entities
USING ((SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

ALTER POLICY intelligence_relationships_shared_read
ON public.intelligence_relationships
USING ((SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

ALTER POLICY market_pattern_review_events_shared_read
ON public.market_pattern_review_events
USING ((SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

ALTER POLICY opportunity_assessments_shared_read
ON public.opportunity_assessments
USING ((SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

ALTER POLICY opportunity_assessments_admin_operator_insert
ON public.opportunity_assessments
WITH CHECK (
  (SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator')
  AND approved_by = (SELECT private.current_user_id())
);

ALTER POLICY saas_opportunity_review_events_shared_read
ON public.saas_opportunity_review_events
USING ((SELECT private.current_user_jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));

COMMIT;
