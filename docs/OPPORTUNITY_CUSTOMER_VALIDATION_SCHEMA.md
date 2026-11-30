# Opportunity Customer Validation – adatmodell-terv

**Azonosító:** `JARVIS-P1-005-CUSTOMER-VALIDATION-001`  
**Állapot:** implementációs szerződés / SQL migration előtt. Nem alkalmazott SQL, nem production séma.

## Alapelvek

- A first-party interjú/WTP/pilot evidence különül el a publikus URL-alapú desk-research evidence-től.
- A résztvevő személyes neve és magánelérhetősége nem mező; szerepkör és belső lead/company UUID használatos.
- A rögzített bizonyíték rekordok append-only. Helyesbítés új rekorddal és hivatkozott supersession eseménnyel történik.
- A workflow státuszváltozásai append-only eseményekből állnak elő; az alaprekordokat nem lehet UPDATE/DELETE művelettel átírni.
- A WTP/pilot státuszt az adatbázis nem emelheti pusztán AI pontszám vagy általános érdeklődés alapján.
- Nincs anon/public olvasás vagy írás. Nincs service_role közvetlen dashboard-kliens jogosultság.
- RLS és RPC authorization kizárólag `auth.jwt()->'app_metadata'->>'role'` claimet használhat; `user_metadata` nem.
- Minden write authenticated admin/operator és `auth.uid()` actor ellenőrzéssel történik; reader csak a minimális, anonimizált oszlopokat olvashatja.

## Táblák

### 1. `opportunity_validation_cycles`

- `id uuid primary key`
- `opportunity_id uuid not null references saas_opportunities(id) on delete restrict`
- `market_pattern_id uuid not null references market_problem_patterns(id) on delete restrict`
- `target_segment text not null` (1–240 karakter)
- `hypothesis text not null` (1–1600 karakter)
- `threshold_snapshot jsonb not null` (a ciklus indításakor rögzített, változtathatatlan küszöbök)
- `status text not null default 'active'` (kezdeti állapot-pillanatkép; későbbi változás csak eventben)
- `created_by uuid not null`, `created_at timestamptz not null`
- Egy ciklus egy opportunity/pattern párra és egy szűk célcsoportra vonatkozik. A küszöbök utólagos módosítása új ciklust igényel.

### 2. `opportunity_customer_interviews`

- `id uuid primary key`
- `validation_cycle_id uuid not null references opportunity_validation_cycles(id) on delete restrict`
- `company_id uuid not null references leads(id) on delete restrict`
- `occurred_on date not null`, `participant_role text not null`
- `problem_summary text not null`, `recent_example text not null`, `frequency text not null`
- `impact_summary text not null`, `workaround text not null`
- `contradicting_evidence text not null default ''`
- `consent_status text not null check in ('notes_only','explicit_recording','not_required')`
- `recording_stored boolean not null default false`
- `created_by uuid not null`, `created_at timestamptz not null`
- Ha `recording_stored=true`, a consent státusz csak `explicit_recording` lehet. A kezdeti scope nem tárol hangfájlt vagy személynevet.

### 3. `opportunity_commercial_signals`

- `id uuid primary key`
- `validation_cycle_id uuid not null`, `company_id uuid not null`
- `wtp_tier text not null check in ('W0','W1','W2','W3','W4','W5')`
- `offer_description text not null`, `evidence_summary text not null`
- `amount numeric(14,2)`, `currency char(3)`, `billing_period text`
- `budget_status text not null check in ('unknown','none','planned','approved')`
- `price_reaction text`, `procurement_step text`
- `written_evidence_ref text`, `payment_reference text`
- `created_by uuid not null`, `created_at timestamptz not null`
- W2–W5 szinthez konkrét pozitív összeg, ISO 4217 pénznem és periódus szükséges. W3 budget és procurement jel; W4 írásos intent; W5 írásos megrendelés/szerződés és külön fizetési igazolás szükséges.

### 4. `opportunity_pilot_proposals`

- `id uuid primary key`, `validation_cycle_id uuid not null`, `company_id uuid not null`
- `scope text not null`, `exclusions text not null`
- `kpis jsonb not null`: 1–3 KPI, mindegyikhez `name`, `baseline`, `target`, `measurement_method`
- `starts_on date not null`, `ends_on date not null check (ends_on > starts_on)`
- `commercial_type text not null check in ('free','paid')`
- `amount numeric(14,2)`, `currency char(3)`
- `customer_owner_role text not null`, `stop_conditions text not null`
- `status text not null default 'proposed'` (kezdeti állapot-pillanatkép; későbbi döntés eventből számítandó)
- `created_by uuid not null`, `created_at timestamptz not null`
- Paid pilothoz pozitív ár és pénznem kötelező. Az approval státusz nem módosítható közvetlenül ezen a táblán.

### 5. `opportunity_customer_validation_events`

- `id uuid primary key`, `validation_cycle_id uuid not null`
- `entity_type text not null`, `entity_id uuid not null`
- `event_type text not null`, `event_payload jsonb not null`
- `actor_id uuid not null`, `created_at timestamptz not null`
- Append-only napló a cycle megnyitásáról, interjú/kereskedelmi jel/pilot rögzítéséről, review döntésekről, jóváhagyásról, elutasításról és supersessionről. Az esemény actorát a DB állítja `auth.uid()`-ból.

## Jogosultsági mátrix

| Művelet | anon | authenticated reader | authenticated operator/admin | service_role |
|---|---:|---:|---:|---:|
| SELECT anonimizált üzleti rekordok | deny | allow | allow | külön backend szükség nélkül deny |
| INSERT validation record | deny | deny | allow | deny |
| UPDATE / DELETE evidence rekord | deny | deny | deny | deny |
| INSERT event | deny | deny | csak engedélyezett RPC-n keresztül | deny |
| Státusz/jóváhagyás | deny | deny | külön review RPC + event | deny |

A táblákra RLS kötelező. A közvetlen táblajogosultságok a szükséges legkisebb SELECT/INSERT oszlopokra korlátozandók. A státusz- és eseményírás tranzakciós, SECURITY INVOKER RPC-n keresztül történjen; minden függvény fix `search_path = ''`, explicit role check és `auth.uid()` actor check mellett. SECURITY DEFINER csak igazolt szükség esetén, szűk trigger helperként engedhető.

## RPC-k és tranzakciós szerződés

A migráció külön RPC-ket vezet be:
- `create_opportunity_validation_cycle(...)`
- `record_opportunity_customer_interview(...)`
- `record_opportunity_commercial_signal(...)`
- `propose_opportunity_pilot(...)`
- `review_opportunity_pilot(...)`

Mindegyik:
1. authenticated admin/operator app_metadata role-t ellenőriz;
2. ellenőrzi a payload mezőit és az opportunity/pattern kapcsolatot;
3. egy tranzakcióban rögzíti a rekordot és az eseményt;
4. idempotency key alapján biztonságosan retry-olható;
5. nem küld e-mailt, nem indít külső providert és nem indít pilotot.

A pilot review RPC csak akkor írhat `pilot_approved` eseményt, ha a pilot proposal minden mezője valid, az ügyfél írásos jóváhagyásának hivatkozása megvan, és az admin/operator explicit jóváhagyta. Ez sem indít automatikus külső műveletet.

## CI pgTAP tesztkövetelmények

- mind az öt tábla létezik, RLS engedélyezve;
- anon SELECT/INSERT/UPDATE/DELETE deny;
- reader SELECT allow, minden write deny;
- operator/admin insert és RPC pozitív utak;
- `user_metadata.role=admin` spoof deny;
- UPDATE/DELETE append-only deny;
- W0–W5 evidence mezők és tier-korlátok;
- recording consent check;
- paid pilot amount/currency és 1–3 KPI/date validation;
- ügyféljóváhagyás nélküli pilot approval deny;
- actor spoof és idempotency duplicate deny;
- event és rekord ugyanabban a tranzakcióban; failure esetén nincs részleges rekord.

## Megvalósítási korlát

A repository-only SQL migrációt a Supabase CLI `supabase migration new` parancsával kell létrehozni a helyi fejlesztői checkoutban, majd az isolated CI PostgreSQL migration chainben kell igazolni. A jelenlegi GitHub fájlkezelő eszköz nem futtatja ezt a CLI parancsot; ezért ez a dokumentum a séma szerződése, nem helyettesíti a migrációt. Production DB-re nem alkalmazható.
