-- Exercise the final, post-migration service_role boundary on public.leads.
-- Run only after 20261126130000_enforce_atomic_company_lead_writes.sql
-- in the isolated PostgreSQL 17 CI fixture.
BEGIN;
SELECT plan(5);

INSERT INTO public.leads (id, company_name, status)
VALUES (
  'a0000000-0000-4000-8000-000000000006',
  'Service role privilege fixture',
  'new'
);

SET LOCAL ROLE service_role;
SELECT is(
  (SELECT count(*) FROM public.leads
   WHERE id='a0000000-0000-4000-8000-000000000006'),
  1::bigint,
  'service_role can read the lead required by backend workflows'
);
UPDATE public.leads SET status='qualified'
 WHERE id='a0000000-0000-4000-8000-000000000006';
SELECT is(
  (SELECT status FROM public.leads
   WHERE id='a0000000-0000-4000-8000-000000000006'),
  'qualified',
  'service_role can update the explicitly granted lead status column'
);
SELECT throws_ok(
  $$INSERT INTO public.leads (company_name) VALUES ('service-role direct insert denied')$$,
  '42501', NULL,
  'service_role cannot insert leads directly'
);
SELECT throws_ok(
  $$UPDATE public.leads SET company_name='service-role identity tamper'
    WHERE id='a0000000-0000-4000-8000-000000000006'$$,
  '42501', NULL,
  'service_role cannot update protected lead identity columns'
);
SELECT throws_ok(
  $$DELETE FROM public.leads
    WHERE id='a0000000-0000-4000-8000-000000000006'$$,
  '42501', NULL,
  'service_role cannot delete leads directly'
);
RESET ROLE;

SELECT * FROM finish();
ROLLBACK;
