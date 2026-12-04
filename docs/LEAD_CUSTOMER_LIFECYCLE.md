> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **FRISS ÁLLAPOT – 2026-12-01:** PR #48 nyitva marad, nem merge-öljük. A production release NO-GO; a legfrissebb igazolt állapotot és a nyitott teszt-/javítási kapukat a dokumentum végén található „Aktuális felülíró állapot” blokk tartalmazza.

# JARVIS CRM – ügyfél-életciklus és interakciók

## Cél

A Leadkezelőben jóváhagyott leadek ügyfélkapcsolati folyamatának követése. A CRM az ember által végrehajtott kapcsolatfelvételt és ügyfélinterakciókat naplózza; nem kezdeményez automatikus kapcsolatfelvételt.

## Életciklus

- approved_lead – jóváhagyott lead
- contacted – kapcsolatfelvétel megtörtént
- responded – válaszolt
- qualified – minősített érdeklődő
- proposal – ajánlat előkészítése / elküldve
- pilot – pilot
- customer – ügyfél
- lost – lezárt / elvesztett

A státusz manuálisan módosítható. Nincs automatikus státuszváltás e-mailből, és a bejövő válaszra JARVIS nem küld választ.

## Rögzíthető események

- Státuszváltozás indoklással.
- Interakció rögzítése: kézzel rögzített e-mail, telefon, megbeszélés, belső jegyzet vagy egyéb csatorna.
- Következő teendő és opcionális határidő.

Minden esemény append-only előzményként kerül tárolásra. A CRM aktuális állapota külön táblában gyorsan lekérdezhető.

## Jogosultság

- admin / operator: a CRM-eseményeket kizárólag a record_lead_customer_lifecycle_event RPC-n keresztül rögzítheti.
- reader: csak olvashat.
- anon: nincs hozzáférése.
- A művelet csak lead_review_states.review_status = approved leaden engedélyezett.
- A dashboard authenticated Supabase klienst használ; nincs service-role írási kerülőút.

## Biztonsági határ

- A CRM nem küld e-mailt, nem indít follow-upot és nem változtat kapcsolatfelvételi engedélyt.
- Az e-mail csatorna kiválasztása csak egy korábban megtörtént, kézzel rögzített interakció naplózása.
- A kimenő e-mailküldés EMAIL_DELIVERY_ENABLED = False hard gate változatlanul aktív.
- A bejövő ügyfélválaszokat JARVIS külön jelzi és a jóváhagyott lead CRM-előzményébe is rögzíti; válaszadás csak a felhasználó későbbi utasítására történhet. Az IMAP Message-ID egyedi kulcs, így az ismételt feldolgozás nem hoz létre duplikált CRM-eseményt.

## Egyszemélyes, közös CRM-munkaterület

A JARVIS egyetlen közös munkaterületet használ. A CRM nem tartalmaz felhasználói névjegyzéket, felelős-hozzárendelési felületet, RPC-t vagy több Auth-fiók közötti munkamegosztást. A Supabase Auth kizárólag technikai hitelesítési réteg; a CRM-adatok közös munkaterülethez tartoznak, nem külön felhasználói tulajdonhoz.

A korábbi CRM-migrációból származó owner oszlopok és eseménytípusok adatmegőrzési okból a sémában maradhatnak, de az alkalmazás nem olvassa, nem írja és nem használja őket. Az új migráció a többfiókos owner RPC-ket eltávolítja. A CRM eseménytörténet aktív része a státuszváltozásokat, kézzel rögzített interakciókat és következő teendőket őrzi meg. Az outbound e-mail-küldés ettől továbbra is külön, kikapcsolt funkció.

## Migráció

- `supabase/migrations/20261127210000_lead_customer_lifecycle.sql`
- `supabase/migrations/20261128120000_crm_owner_assignment.sql` (legacy, nem alkalmazandó termékfunkció; RPC-it a `20261204120000_remove_multi_account_crm_owner_assignment.sql` migráció eltávolítja)

A migráció kizárólag a PR #35 fejlesztési ágban van; production adatbázison nem futott le.


## Lejárt következő teendők

A CRM dashboard a rögzített `next_action` és `next_action_due` mezőkből külön lejárt teendő számlálót és szűrőt képez. Csak akkor jelöl egy sort lejártnak, ha tényleges teendő szöveg és múltbeli dátum is van; a mai határidő még nem lejárt, a hibás dátumot pedig nem minősíti automatikusan késedelmesnek. A dátum-összehasonlítás Europe/Budapest helyi naptári nap szerint történik. A listában a lejárt teendők kerülnek előre, a lead részlete pedig figyelmeztetést jelenít meg. Ez megjelenítési és prioritási funkció, nem küld automatikus értesítést vagy e-mailt.


## Feladatközpont-integráció

A Feladatközpont külön CRM-teendő nézetben olvassa a jóváhagyott leadek `lead_customer_lifecycle.next_action` és `next_action_due` mezőit. A nézet a meglévő `tasks.lead_id` kapcsolaton keresztül megmutatja, van-e már nyitott feladat az adott leadhez, és felsorolja annak címét. A lezárt feladat nem számít aktív kapcsoltnak.

- A CRM-teendő és a JARVIS-feladat két külön rekord marad; a nézet nem hoz létre automatikusan feladatot és nem módosít adatot.
- Csak jóváhagyott lead CRM-teendője jelenik meg.
- A lejárt állapot a Europe/Budapest szerinti helyi naptári nap alapján készül.
- Ha a CRM lifecycle vagy a lead review adatforrás hibás, a nézet figyelmeztetést mutat, nem tekinti üresnek az adatot.
- A feladat létrehozása/módosítása továbbra is a chat külön jóváhagyási folyamatán keresztül történik.

A felelős-hozzárendelés kódja és migrációja a feature ágon elkészült. A külön pgTAP biztonsági teszt az izolált PostgreSQL CI-ben fut; production alkalmazás csak sikeres CI után következhet.


## Bejövő e-mail és CRM eseménykapcsolat

- A bejövő IMAP-válaszok a `record_crm_inbound_reply` service-role RPC-n keresztül kerülnek a CRM eseménytörténetébe.
- Csak jóváhagyott leadhez készül CRM lifecycle esemény; a nem jóváhagyott lead továbbra is az e-mail-feldolgozásban és naplóban szerepel.
- A Message-ID egyedi idempotenciakulcs. Az ismételt feldolgozás ugyanazt az eseményt adja vissza.
- Az `approved_lead` és `contacted` státusz `responded` értékre lép; későbbi státuszok nem kerülnek vissza.
- A rendszer csak eseményt rögzít és a follow-upot leállítja; automatikus válasz vagy új kimenő levél nem indul.
- A rendszer által rögzített esemény `00000000-0000-0000-0000-000000000000` actor UUID-t használ, amely a naplóban a JARVIS inbox workert jelenti.
- Migráció: `supabase/migrations/20261128130000_crm_inbound_reply_events.sql`.


## Lead → Task → CRM → Outcome – ellenőrzött kézi átadás

A belső folyamat az alábbi, emberi döntési pontokat megtartó módon kapcsolódik össze:

1. A kutatási workflow a grounded leadből belső task-javaslatot készít, amely a `lead_id` mezőn keresztül kapcsolódik a leadhez.
2. A task tényleges létrehozása külön, principalhez kötött, egyszer használatos jóváhagyással, atomikus adatbázis-RPC-n keresztül történik. A művelet auditált és idempotens.
3. A task lezárása és a CRM-státuszváltás külön művelet. A CRM státuszát az egyetlen hitelesített JARVIS-operátor külön indoklással rögzíti; a task lezárása nem lépteti automatikusan a CRM-et.
4. Az ügyfélinterakció CRM eseményként kerül naplózásra. Az összefoglalóban szerepelhet a kapcsolódó task UUID és a rögzített üzleti eredmény, hogy a két append-only előzmény visszaegyeztethető legyen.
5. A task outcome a task notes `Eredmény:` sorában tárolódik. Az outcome-besorolás csak a task lezárása után, a workflow következő belső felülvizsgálati feladatának ajánlásakor történik; pozitív/negatív/nincs válasz kategórián kívüli szövegnél kézi besorolást kér.

### Outcome-megőrzés

A task action SQL a 1000 karakteres notes-korlát mellett is helyet biztosít a legújabb outcome-nak, és egy taskon belül a korábbi `Eredmény:` sort lecseréli. A több soros outcome bemenet Python- és SQL-oldalon is tiltott, hogy a workflow besorolása determinisztikus maradjon.

### Integrációs teszt

A `supabase/tests/lead_task_crm_outcome_e2e.test.sql` az izolált PostgreSQL CI-ben egy tranzakcióban végigfuttatja a leadhez kapcsolt task létrehozását, outcome módosítását, task lezárását, CRM stage/interakció rögzítését és a két audit-történet egyeztetését. A teszt near-limit task notes és outcome-felülírási esetet is lefed. A tranzakció rollbackkel zárul; production adatot nem érint.

**Korlát:** a CRM-eseményekben a task UUID jelenleg az összefoglalóban szerepel, nem külön `task_id` foreign key oszlopban. A CRM stage és interakció rögzítése szándékosan emberi művelet, nem automatikus task-trigger.

## Korábbi owner/follow-up terv – visszavonva

A korábbi JARVIS-P1-007 terv több Auth-fiókot, CRM- és Task-felelősöket, felhasználói névjegyzéket és owner-hozzárendelést feltételezett. Ez a terv a termékmodell pontosítása után **nem érvényes**.

A JARVIS egyetlen közös munkaterületet és egyetlen operátori munkafolyamatot használ. Nem készül CRM- vagy Task-owner mező, felhasználólista, assignee-választó, többfiókos munkamegosztás vagy ezekhez tartozó RPC. A Supabase Auth technikai hitelesítési réteg marad; az adatbázis-műveletek hitelesített identitáshoz kötése, az RLS, az audit és az egyszer használatos jóváhagyási tokenek továbbra is kötelezők.

A CRM következő teendői, státuszai és interakciói közös munkaterület-adatok. A státuszváltás és a teendő rögzítése külön emberi művelet marad; automatikus e-mail-küldés nem történik.
 
## Kódszintű audit – Task adatmodell és írási kapuk (2026-11-30)

**Ellenőrzött branch HEAD a vizsgálat kezdetén:** c413fbebda58cd889c9657d93fec9ebacc1dcda3.

### Tényleges Task adatmodell
- A supabase/schema.sql szerinti public.tasks mezők: id, lead_id, title, notes, priority, status, due_at, completed_at, created_at, updated_at, operation_id. assigned_to és CRM follow-up FK jelenleg nincs.
- A tasks táblán RLS engedélyezett. A shared-workspace migration admin/operator/reader SELECT policy-t, admin/operator write policy-t definiál, de a tényleges táblajogosultságok ennél szigorúbbak: authenticated és service_role csak SELECT-et kap; PUBLIC/anon/authenticated/service_role közvetlen INSERT/UPDATE/DELETE/TRUNCATE joga visszavonva.
- A Task írás egyetlen public.execute_approved_task_action RPC-ben történik. A RPC jóváhagyási tokent fogyaszt, payload hash-t és operation_id-t ellenőriz, task sort zárol, és a task írást, audit logot, idempotency eredményt egy tranzakcióban kezeli.
- A Task create/update action allowlistje nem fogad assigned_to mezőt; a Python parser és _validate_action sem engedi. A Feladatközpont lekérdezése és táblázata sem olvas vagy jelenít meg Task ownert.
- A CRM nem tartalmaz owner/assignee adatmodellt; a közös munkaterülethez tartozó lifecycle és eseményadatok nem felhasználói fiókokhoz vannak rendelve.

### CRM follow-up és Task kapcsolat
- A CRM lifecycle state next_action és next_action_due mezőket tárol; az aktív eseménytípusok a státuszváltást, interakciót és következő teendőt naplózzák.
- A CRM RPC jelenleg next_action_set eseményt rögzít; külön next_action_completed / next_action_cancelled művelet nincs.
- A Feladatközpont CRM–Task bridge-e meglévő mezőkből, read-only módon állít elő összefüggést; a Task lead_id és a CRM lead_id közötti megfeleltetés nem valódi Task FK a CRM teendő rekordján.
- A Task due_at timestamptz, a CRM next_action_due date. A kapcsolat megvalósításához rögzíteni kell a Europe/Budapest üzleti naptári nap szabályát és a DST/éjfél teszteket; ne legyen csendes, kétirányú duplikált határidő.

### Implementációs következmények
- Task owner/assignee mező nem készül; a Taskok a közös munkaterület részei.
- A Task írása továbbra is a meglévő execute_approved_task_action approval/idempotency/audit keretrendszerén keresztül történik.
- Nincs assignee-validáció és nincs JARVIS admin/operator/reader üzleti szerepkör; a backend műveletek hitelesített Auth-identitáshoz kötöttek.
- A CRM teendő lezárása külön, append-only completion/cancellation eventet igényel. A Task lezárása önmagában nem törölheti és nem teljesítheti automatikusan a CRM teendőt, amíg az explicit összekapcsolt tranzakciós RPC nincs bevezetve.
- A jelenlegi dokumentált terv végrehajtása előtt még ellenőrizni kell a Supabase CLI checkoutban a tényleges schema diffet és migration replay-t. Ebben a munkamenetben nem készült migráció és nem történt adatbázis-módosítás.
## JARVIS-P1-007 – korábbi terv lezárása

A korábbi Task owner, CRM owner és többfelhasználós follow-up tervet a single-workspace termékdöntés felülírta. Az abban szereplő `assigned_to` mezők, user-directory, assignee-validáció, owner RPC-k és többfelhasználós tesztmátrix nem implementálandó követelmények.

A Taskok és CRM follow-upok továbbra is ugyanahhoz az egyetlen JARVIS-munkaterülethez tartoznak. A Task létrehozása/módosítása jóváhagyás-köteles marad, de nem rendelünk Taskot külön Auth-fiókhoz. A CRM eseménynapló append-only, a stage-változás és a következő teendő külön emberi döntés.
