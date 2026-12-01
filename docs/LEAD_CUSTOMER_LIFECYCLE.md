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

## Felelős-hozzárendelés

- Felelősnek csak megerősített Supabase Auth-fiók választható, amelynek megbízható JWT-jében az `app_metadata.role` értéke `admin` vagy `operator`. A névjegyzék a szerver által kezelt Auth `raw_app_meta_data` mezőből olvassa a szerepkört.
- A felhasználói névjegyzéket a `list_crm_assignable_users` RPC szolgáltatja; közvetlen `auth.users` lekérdezés a dashboardból nincs.
- A hozzárendelést az `assign_lead_customer_owner` RPC végzi, és adatbázis-oldalon ellenőrzi a végrehajtó szerepét, a célfelhasználó jogosultságát és a lead jóváhagyott állapotát.
- Minden változás az append-only `lead_customer_lifecycle_events` táblában `owner_assigned` eseményként, indoklással kerül rögzítésre. A CRM eseménytörténete a még aktív, hozzárendelhető felelős nevét is megjeleníti; a már nem aktív célfiókot történeti, nem hozzárendelhető szereplőként jelzi. A történeti célfelhasználó UUID-ja auditadatként marad meg, nem idegen kulcsként, így egy Auth-fiók törlése sem írhatja át a naplót.
- A felelős törlése a hozzárendelés visszavonása; Auth-fiók törlése esetén az FK `ON DELETE SET NULL` módon oldja fel a hivatkozást.
- A régi, közös jelszavas munkamenet nem kap felelős-hozzárendelési írási lehetőséget.

## Migráció

- `supabase/migrations/20261127210000_lead_customer_lifecycle.sql`
- `supabase/migrations/20261128120000_crm_owner_assignment.sql`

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
3. A task lezárása és a CRM-státuszváltás külön művelet. A CRM státuszát admin/operator külön indoklással rögzíti; a task lezárása nem lépteti automatikusan a CRM-et.
4. Az ügyfélinterakció CRM eseményként kerül naplózásra. Az összefoglalóban szerepelhet a kapcsolódó task UUID és a rögzített üzleti eredmény, hogy a két append-only előzmény visszaegyeztethető legyen.
5. A task outcome a task notes `Eredmény:` sorában tárolódik. Az outcome-besorolás csak a task lezárása után, a workflow következő belső felülvizsgálati feladatának ajánlásakor történik; pozitív/negatív/nincs válasz kategórián kívüli szövegnél kézi besorolást kér.

### Outcome-megőrzés

A task action SQL a 1000 karakteres notes-korlát mellett is helyet biztosít a legújabb outcome-nak, és egy taskon belül a korábbi `Eredmény:` sort lecseréli. A több soros outcome bemenet Python- és SQL-oldalon is tiltott, hogy a workflow besorolása determinisztikus maradjon.

### Integrációs teszt

A `supabase/tests/lead_task_crm_outcome_e2e.test.sql` az izolált PostgreSQL CI-ben egy tranzakcióban végigfuttatja a leadhez kapcsolt task létrehozását, outcome módosítását, task lezárását, CRM stage/interakció rögzítését és a két audit-történet egyeztetését. A teszt near-limit task notes és outcome-felülírási esetet is lefed. A tranzakció rollbackkel zárul; production adatot nem érint.

**Korlát:** a CRM-eseményekben a task UUID jelenleg az összefoglalóban szerepel, nem külön `task_id` foreign key oszlopban. A CRM stage és interakció rögzítése szándékosan emberi művelet, nem automatikus task-trigger.

## Task owner és CRM follow-up egységesítés – tervezési döntés

**Azonosító:** JARVIS-P1-007-CRM-OWNER-FOLLOWUP-001  
**Állapot:** terv és kockázatelemzés; implementáció előtt DB/CLI környezet szükséges.  
**Branch:** feat/opportunity-customer-validation-v2  
**PR:** #43 OPEN/DRAFT; merge nem történt.

### Meglévő állapot és probléma
- A CRM-felelős a lead_customer_lifecycle.assigned_to mezőben tárolódik; az assign_lead_customer_owner RPC auditált owner_assigned eseményt rögzít.
- A Feladatközpont a tasks rekordokból id,title,notes,priority,status,due_at,completed_at,created_at,lead_id mezőket olvas; Task-felelőst nem kezel.
- A CRM next_action / next_action_due és a Task due_at mező nincs atomikusan összekötve.
- A CRM eseménytörténet append-only; a next_action_set nem jelent teljesítést vagy visszavonást.

### Célmodell – implementáció előtt véglegesítendő
1. Task-felelős: nullable assigned_to UUID mező auth.users(id) hivatkozással. A hozzárendelhető felhasználókat a meglévő jogosultság-ellenőrzött CRM user-directory adja; user_metadata csak megjelenítési névhez használható.
2. CRM–Task kapcsolat: a CRM következő teendője opcionálisan egy konkrét Task rekordhoz kapcsolódjon FK-val. A szabad szöveges CRM-teendő task nélkül is maradjon használható.
3. Határidő: kapcsolt teendőnél a Task due_at legyen a pontos időpont forrása; a CRM next_action_due ennek meghatározott üzleti időzóna szerinti naptári napját tükrözze. A timezone- és éjfél-szabályt teszt rögzítse.
4. Lezárás: külön tranzakciós RPC rögzítsen next_action_completed vagy next_action_cancelled eseményt a kapcsolt taskkal, korábbi teendővel/határidővel, actorral és indoklással. Az eseménynapló továbbra is append-only.
5. Atomikus írás: owner-módosítás, CRM-kapcsolat, határidő-szinkron és follow-up lezárás egy tranzakcióban fusson, sorzárral, jóváhagyott lead ellenőrzéssel és idempotency key + payload hash védelemmel.
6. Task lezárása önmagában ne módosítsa a CRM stage-et, ne küldjön e-mailt és ne indítson ügyfélkapcsolatot. A CRM stage továbbra is külön emberi döntés.
7. Régi Task rekordoknál az új mezők NULL-ok maradjanak; meglévő adat automatikus tulajdonoshoz rendelése és törlése tilos.

### Jogosultság és adatbázis-biztonság
- RLS minden érintett public táblán; authenticated közvetlen írás tiltott, írás validált RPC-n keresztül.
- Jogosultság kizárólag auth.uid() és megbízható app_metadata.role alapján; kliens által küldött actor ID nem fogadható el.
- A CRM jelenlegi admin/operator RBAC modelljét ne írjuk át automatikusan a Customer Validation single-admin tervének mintájára.
- Új RPC-k: explicit REVOKE PUBLIC/anon, célzott GRANT, rögzített search_path; SECURITY INVOKER preferált. SECURITY DEFINER csak igazolt szükség esetén, külön ACL teszttel.
- A Data API kitettségét nem szabad implicitnek tekinteni; GRANT és RLS együtt vizsgálandó.

### Kötelező CI tesztmátrix
- admin/operator/reader/anon/service_role jogosultságok; user_metadata role-spoof tiltása;
- érvényes/nem jogosult/nem létező Task owner, NULL eltávolítás;
- nem jóváhagyott lead tiltása;
- Task due_at módosításkor CRM nap szinkronja, timezone és éjfél/DST határesetek;
- teljesítés/visszavonás idempotenciája, eltérő payload azonos kulccsal tiltott, append-only event;
- párhuzamos RPC és row-lock, tranzakciós rollback;
- régi rekordok nullable mezőkkel olvashatók;
- teljes Lead → Task → CRM follow-up → completion E2E izolált CI PostgreSQL-ben.

### Végrehajtási kapuk
1. A tasks tábla tényleges definícióját, minden író RPC-t, RLS policy-t és migration replay sorrendet teljesen fel kell térképezni.
2. A migrációt repo checkoutban a supabase migration new paranccsal kell létrehozni; kézzel timestampelt migration tilos.
3. Migráció és pgTAP kizárólag izolált CI PostgreSQL-ben validálható; production DB próbakörnyezetként nem használható.
4. CI zöld, coverage gate teljesül, CodeQL és dependency audit sikeres; ezután külön review.
5. Csak ezután jöhet a UI módosítása és böngészős smoke. A Feladatközpont addig read-only.

**Jelenlegi blokkoló:** a Supabase projekt branch-listája üres, és ebben a GitHub-only munkamenetben nincs repo CLI/checkout. Emiatt SQL migration, pgTAP vagy DB-változtatás most nem készült; production DB-t nem érintettük.
## Kódszintű audit – Task adatmodell és írási kapuk (2026-11-30)

**Ellenőrzött branch HEAD a vizsgálat kezdetén:** c413fbebda58cd889c9657d93fec9ebacc1dcda3.

### Tényleges Task adatmodell
- A supabase/schema.sql szerinti public.tasks mezők: id, lead_id, title, notes, priority, status, due_at, completed_at, created_at, updated_at, operation_id. assigned_to és CRM follow-up FK jelenleg nincs.
- A tasks táblán RLS engedélyezett. A shared-workspace migration admin/operator/reader SELECT policy-t, admin/operator write policy-t definiál, de a tényleges táblajogosultságok ennél szigorúbbak: authenticated és service_role csak SELECT-et kap; PUBLIC/anon/authenticated/service_role közvetlen INSERT/UPDATE/DELETE/TRUNCATE joga visszavonva.
- A Task írás egyetlen public.execute_approved_task_action RPC-ben történik. A RPC jóváhagyási tokent fogyaszt, payload hash-t és operation_id-t ellenőriz, task sort zárol, és a task írást, audit logot, idempotency eredményt egy tranzakcióban kezeli.
- A Task create/update action allowlistje nem fogad assigned_to mezőt; a Python parser és _validate_action sem engedi. A Feladatközpont lekérdezése és táblázata sem olvas vagy jelenít meg Task ownert.
- A CRM owner külön adatmodell: lead_customer_lifecycle.assigned_to, owner_assigned event és assign_lead_customer_owner RPC. Ez a CRM jelenlegi admin/operator szerepkörét használja.

### CRM follow-up és Task kapcsolat
- A CRM lifecycle state next_action és next_action_due mezőket tárol; az eseménytípusok között stage_changed, interaction_logged, next_action_set és owner_assigned szerepel.
- A CRM RPC jelenleg next_action_set eseményt rögzít; külön next_action_completed / next_action_cancelled művelet nincs.
- A Feladatközpont CRM–Task bridge-e meglévő mezőkből, read-only módon állít elő összefüggést; a Task lead_id és a CRM lead_id közötti megfeleltetés nem valódi Task FK a CRM teendő rekordján.
- A Task due_at timestamptz, a CRM next_action_due date. A kapcsolat megvalósításához rögzíteni kell a Europe/Budapest üzleti naptári nap szabályát és a DST/éjfél teszteket; ne legyen csendes, kétirányú duplikált határidő.

### Implementációs következmények
- Az új migrációban a Task assigned_to mező nullable FK legyen auth.users(id)-re, explicit GRANT/RLS és célzott index mellett. Meglévő sorok NULL-on maradnak.
- Az új RPC műveletet a meglévő execute_approved_task_action allowlistjéhez és approval/idempotency/audit keretrendszeréhez kell illeszteni; külön, közvetlen table write útvonal nem nyitható.
- Az assignee validációt megbízható app_metadata.role alapján kell végezni. CRM/Task jelenlegi admin/operator modell marad; a Customer Validation single-admin döntés nem terjed át erre.
- A CRM teendő lezárása külön, append-only completion/cancellation eventet igényel. A Task lezárása önmagában nem törölheti és nem teljesítheti automatikusan a CRM teendőt, amíg az explicit összekapcsolt tranzakciós RPC nincs bevezetve.
- A jelenlegi dokumentált terv végrehajtása előtt még ellenőrizni kell a Supabase CLI checkoutban a tényleges schema diffet és migration replay-t. Ebben a munkamenetben nem készült migráció és nem történt adatbázis-módosítás.
## JARVIS-P1-007 – implementációs szerződés és tranzakciós határok (terv, nem kód)

Az alábbi szerződés a meglévő RPC-k és táblák vizsgálata alapján készült. Nem migráció, nem futtatható SQL, és nem jelenti azt, hogy az alkalmazás már támogatja ezeket a mezőket/műveleteket.

### 1. Task owner – meglévő approval RPC kiterjesztése
- A `public.tasks.assigned_to` nullable UUID mező legyen `auth.users(id) ON DELETE SET NULL` hivatkozással; régi sorok NULL értéket kapnak.
- A meglévő `execute_approved_task_action` `create` allowlistje opcionális `assigned_to` mezőt fogadjon; az `update.updates` allowlistje ugyanezt támogassa. Explicit JSON null jelentsen felelős-visszavonást.
- A Python action parser és `_validate_action`, az SQL JSON schema/allowlist és az UPDATE/INSERT ágak együtt változzanak. Csak azonosított, megerősített admin/operator célfelhasználó fogadható el; a jogosultság `auth.users.raw_app_meta_data.role` mezőből ellenőrizendő, nem `user_metadata`-ból.
- A művelet maradjon a meglévő egyszer használatos approval token, principal, payload hash, operation_id, row lock és audit tranzakció része. Külön közvetlen table-write vagy owner RPC ne jöjjön létre.
- A CRM owner és Task owner külön marad: CRM owner a `lead_customer_lifecycle.assigned_to`, Task owner a `tasks.assigned_to`; nem öröklődnek automatikusan egymásból.

### 2. CRM follow-up ↔ Task kapcsolat és határidő
- A `lead_customer_lifecycle` kapjon nullable `next_action_task_id` mezőt, FK-val `tasks(id)`-re. A linkelt Task `lead_id` értéke kötelezően egyezzen a lifecycle `lead_id` értékével, és a link csak jóváhagyott leadnél, nyitott Taskra állítható be.
- A meglévő szabad szöveges `next_action` továbbra is a CRM-teendő leírása; task nélküli CRM follow-up továbbra is megengedett. Egy leadnek legfeljebb egy aktuális CRM follow-up Task kapcsolata legyen.
- Linkelt teendőnél a Task `due_at` (`timestamptz`) az egyetlen pontos időpont-forrás. A CRM `next_action_due` (`date`) a `due_at AT TIME ZONE 'Europe/Budapest'` naptári napja legyen. NULL `due_at` → NULL CRM dátum. Ne történjen implicit helyi időzóna-feltételezés.
- A Task due_at módosítása a meglévő approval-gated Task RPC-n belül frissítse ugyanabban a tranzakcióban a kapcsolt CRM dátumot. A CRM oldali link létrehozásakor a dátum a Task aktuális due_at értékéből származzon. A Task határidejét ne írja át CRM dátum alapján.
- Ha a linkelt Task másik leadhez tartozik, lezárt, vagy a lead nem approved, a művelet teljes egészében bukjon; ne maradjon részleges CRM vagy Task módosítás.

### 3. Teljesítés és visszavonás – explicit, auditált különbség
- Ha a jóváhagyott `close` Task action olyan Taskot zár le, amely az adott lead aktuális `next_action_task_id` értékével egyezik, ugyanabban az RPC-tranzakcióban kerüljön be `next_action_completed` esemény, majd a lifecycle aktuális `next_action`, `next_action_due` és `next_action_task_id` mezői ürüljenek. A CRM stage nem változhat.
- Ha a CRM teendőt a Task lezárása nélkül vonják vissza, külön `cancel_lead_customer_followup` RPC rögzítsen `next_action_cancelled` eseményt kötelező 5–500 karakteres indoklással, actor=`auth.uid()`, és ürítse az aktuális follow-up mezőket. A Task maradjon nyitott; csak a CRM-kapcsolat szűnjön meg.
- Az eseménytábla őrizze meg a task UUID-t, az eseménykori teendőszöveget és határidőt, az indoklást/összefoglalót és az actort. Az eseménynapló továbbra is append-only; az esemény task FK-ja törlés esetén ne veszítse el a történeti azonosítót (RESTRICT vagy nem FK történeti UUID, döntés a schema review során).
- Az esemény enum/check constraint csak célzott migrációban bővüljön a két új event típussal; az eddigi stage_changed, interaction_logged, next_action_set és owner_assigned megmarad.

### 4. Idempotencia, jogosultság, hibakezelés
- A CRM follow-up írásoknak külön, privát operation ledger kell (`operation_id`, principal, canonical payload hash, result, created_at), mert a jelenlegi `record_lead_customer_lifecycle_event` RPC nem idempotens. Azonos operation_id + principal + payload visszaadja a korábbi eredményt; eltérő principal/payload ütközést dob.
- A follow-up RPC-k csak authenticated admin/operator számára legyenek elérhetők, `auth.uid()` actorral, jóváhagyott lead ellenőrzéssel, lifecycle `FOR UPDATE` és Task `FOR UPDATE` zárral. A kliens által küldött actor ID tiltott.
- Explicit REVOKE PUBLIC/anon, célzott GRANT authenticated; fixed empty search_path, teljesen kvalifikált objektumnevek, minimal SECURITY DEFINER csak indokolt esetben. A közvetlen táblajogosultság maradjon visszavonva; service_role ne kapjon új általános write útvonalat.
- Minden állapotmódosítás, event insert és idempotency ledger write egyetlen tranzakcióban történjen. Event insert/ledger/audit hiba esetén a Task és CRM state változás is rollbackeljen.

### 5. CI tesztkonkrétumok
- Task action parser és SQL RPC: assigned_to hiányzik / UUID / null / rossz típus / extra kulcs / nem létező user / unconfirmed user / reader / spoofolt user_metadata.role.
- Create és update approval: az assigned_to a jóváhagyott payload hash része; eltérő ownerrel új payload kell; ugyanazon operation_id más payloadra ütközést ad.
- Link: jóváhagyott lead + azonos lead_id + nyitott task pozitív; másik lead, lezárt task, nem approved lead és párhuzamos link negatív.
- Dátum: Europe/Budapest éjfél előtti/utáni UTC időpont, téli/nyári offset, DST átállás, NULL due_at, due_at törlése; CRM dátum csak a Taskból származik.
- Close: csak a ténylegesen linkelt aktuális follow-upot teljesítse; nem kapcsolt Task lezárása ne írjon CRM eventet; stage változatlan; duplikált close idempotens.
- Cancel: kötelező indoklás, Task nyitva marad, follow-up link és current state törlődik, event append-only; ismétlés idempotens.
- Párhuzamos link/update/close/cancel, lock sorrend, deadlock elkerülés és teljes rollback.
- End-to-end tranzakciós pgTAP: approved lead → task create ownerrel → CRM link → due_at update → Budapest date sync → close/completion event → state clear; külön cancellation ág.

### 6. Nyitott implementációs döntés
- A CRM link UI-ja külön, explicit „Kapcsolás meglévő feladathoz” művelet legyen, ne automatikus link a közös lead_id alapján. A jelenlegi read-only CRM–Task bridge változatlan marad az új migráció és CI elfogadásáig.
- A Task owner UI csak az adatbázis/RPC és parser tesztek után kerüljön a Feladatközpontba. A CRM owner UI változatlan marad.
- A Supabase CLI checkout hiánya továbbra is blokkolja a szabályos `supabase migration new` futtatását; ezért ebben a commitban kizárólag specifikációs dokumentáció változik.
### 7. Párhuzamossági és referenciális integritási pontosítás
- **Kötelező globális lock-sorrend a több sort érintő műveleteknél: Task → lifecycle.** A meglévő `execute_approved_task_action` close/update útvonala előbb a Task sort zárolja; az új CRM link/cancel műveleteknek ehhez kell igazodniuk. Ellenkező sorrendű lifecycle → Task zárolás deadlockot okozhat.
- CRM cancel/link művelet: először lock nélkül olvassa ki a lifecycle aktuális `next_action_task_id` értékét; ha van kapcsolt Task, zárolja azt `FOR UPDATE`, majd zárolja a lifecycle sort `FOR UPDATE`, és újraellenőrzi, hogy a kapcsolat még ugyanaz-e. Ha közben megváltozott, a művelet kontrollált serialization/retry hibával álljon le, ne írjon részlegesen.
- Task close/update: a meglévő Task `FOR UPDATE` után keresse meg és zárolja a hozzá tartozó lifecycle sort; az aktuális `next_action_task_id`-t újra ellenőrizze. Ez biztosítja a Task → lifecycle sorrendet mindkét irányból.
- CRM link: a cél Taskot zárolja először, utána a lifecycle sort; ellenőrizze a Task lead_id egyezését és open státuszát a zárolás alatt. A link felülírása csak explicit unlink/cancel eseménnyel együtt történhet, ne csendes pointer-cserével.
- Referenciális védelem: a `tasks` táblán legyen UNIQUE `(id, lead_id)` kulcs, a lifecycle `(next_action_task_id, lead_id)` mezőpárja pedig erre hivatkozzon. Ez adatbázis-szinten is kizárja a másik leadhez tartozó Task kapcsolását. A lifecycle `next_action_task_id` mezőre részleges UNIQUE index biztosítsa, hogy egy Task legfeljebb egy aktuális CRM follow-uphoz legyen kapcsolva.
- A composite FK csak a lead-egyezést garantálja; a Task `status='open'` és a lead approved állapot továbbra is RPC-ben, zárolt sorok mellett ellenőrizendő. A lezárt Task történeti event UUID-ja ne vesszen el a Task törlésével; Task törlés a linkelt/history-referenced esetekben tiltott vagy külön archiválási policy szükséges.
- A lock/constraint negatív tesztek tartalmazzanak párhuzamos CRM cancel vs Task close, Task due_at update vs CRM cancel, két lifecycle rekord ugyanarra a Taskra, és két Task ugyanarra a lifecycle-re versenyhelyzetet. Elvárt eredmény: egyetlen konzisztens commit, a másik művelet kontrollált retry/constraint hiba, deadlock nélkül.

---

## Aktuális felülíró állapot – 2026-12-01 (PR #48, production read-only ellenőrzés)

**Döntés: PR #48-at NEM merge-öljük.** A PR nyitva marad a `fix/global-research-rpc-auth-client` ágon. A dokumentációs frissítés nem jelent merge-, deploy- vagy production-módosítási engedélyt.

### Ellenőrzött fejlesztési állapot
- PR #48 aktuális dokumentált HEAD: `499a005427c74364746c6833e71c78101a44f843`. A PR nyitott és merge-elhetőként jelzett, de a merge kifejezetten elhalasztva.
- A PR-hez tartozó legutóbbi teljes CI futások: `46542890189` és `46542879283`; a `test`, `company-research-postgres-integration` és `backup-restore-integration` jobok sikeresek. A CodeQL `46542890167`, a dependency audit `46542890672` sikeres. Ez izolált CI-bizonyíték, nem production E2E.
- A backup/restore integráció a 42 repository migration fájl izolált PostgreSQL 17 replay-jét is ellenőrzi. A pgTAP/catalog utófeltételek, worker auth fix és market-pattern index ellenőrzések sikeresek.
- A PR #48 kódja javítja a Global Lead Research user-JWT/service-role RPC kliens szétválasztását, szigorítja a lead írási ACL-eket, javítja a worker-control SECURITY DEFINER auth.uid() ellenőrzését, és előrehozott migrációval pótolja a már élesben korábban lefutott történeti migrációk módosításait.

### Production Supabase – csak olvasási ellenőrzés
- Projekt: `kiutreccucbegskxowek`, státusz ACTIVE_HEALTHY, PostgreSQL 17.11.
- A legutóbbi ellenőrzött adatszámok: `leads=11`, `auth.users=0`, `tasks=0`, `company_research_jobs=0`, `lead_customer_lifecycle=0`, `saas_opportunities=0`, `market_problem_patterns=0`, `opportunity_assessments=0`, `intelligence_evidence=0`. A `logs` tábla 45 sort tartalmazott.
- A Task approval táblák és RPC, valamint a `upsert_company_lead` RPC léteznek. A Task végrehajtó RPC authenticated/service_role számára engedélyezett, anon számára tiltott; a lead identity upsert RPC service_role-only.
- **A két jogosultság-lezáró migráció még nincs alkalmazva:** `20261125170000_enforce_atomic_task_write_privileges.sql` és `20261126130000_enforce_atomic_company_lead_writes.sql`. A production ACL-pillanatkép szerint service_role közvetlen Task INSERT/UPDATE/DELETE, illetve authenticated és service_role közvetlen Lead írási jogosultságok még fennállnak.
- További, még nem alkalmazott forward migráció: `20261201000524_fix_worker_control_auth_and_market_pattern_index.sql`. A worker-control auth javítás és az `opportunity_assessments_market_pattern_idx` index élesben ezért még nem igazolt.
- A production migration ledger 39 bejegyzést tartalmaz; a repository 42 migrációs SQL fájljából 3 nincs a ledgerben: a fenti két lockdown és a forward fix. A ledger eltérő verziószámai miatt a verziókat nem szabad vakon átírni vagy a migrációkat név alapján automatikusan újrafuttatni.
- Ebben az ellenőrzési körben production DDL/DML, GRANT/REVOKE, migráció, Auth provisioning, deploy vagy workerindítás nem történt.

### Hátralévő javítások és kötelező tesztek
1. **PR #48 review és dokumentációs CI:** a friss dokumentációs commit után az új PR HEAD teljes CI/CodeQL/dependency audit eredményét ellenőrizni kell; az előző zöld futások csak a korábbi HEAD-et igazolják.
2. **Global Lead Research Auth kliens:** valós, jogosultságkezelt Auth felhasználóval ellenőrizni kell a `leads.write` RBAC útvonalat, a user-JWT olvasási/audit/research-evidence útvonalat és a service-role-only `upsert_company_lead` RPC hívást. Jelenleg 0 Auth user miatt live smoke blokkolt; tesztfelhasználót csak külön jóváhagyással szabad létrehozni.
3. **Task approval élő smoke:** valós admin/operator Auth JWT-vel ellenőrizni a principal kötést, egyszer használatos approval tokent, idempotenciát, auditot, tiltott reader/anon hozzáférést és a create/update/close útvonalat. Production tasks üres, Auth user nincs; ezért a production E2E nem végezhető el jelenleg.
4. **Task ACL lockdown:** a `20261125170000...` migráció csak azután alkalmazható, hogy az app kompatibilis verziója bizonyítottan kizárólag az approval RPC-t használja, és a live smoke sikeres. A service_role közvetlen Task DML megszüntetésének hatását ellenőrizni kell.
5. **Lead identity ACL lockdown:** a `20261126130000...` migráció előtt minden futó Lead-író útvonalat fel kell mérni. Az identity létrehozás/upsert RPC útvonalat és az operatív státusz/`research_evidence` frissítések megmaradását Auth és service-role szerepkörrel élőben kell tesztelni. A CI ACL teszt sikeres, de production smoke még nincs.
6. **Forward worker/index fix:** a `20261201000524...` migráció éles alkalmazása előtt külön release-jóváhagyás, migrációs sorrend- és katalógusreview kell; utána worker RPC Auth hiányos JWT-vel tiltás, érvényes Auth JWT-vel engedélyezés, valamint az index valid/ready állapotának ellenőrzése szükséges.
7. **Production migrációs eljárás:** a 3 függő migrációt a repository pontos verzióival, Supabase CLI-vel, a teljes ledger és SQL hash ellenőrzés után kell kezelni. A név-only MCP apply és a nyers SQL/ledger kézi kerülőút nem elfogadható.
8. **App release és host:** a JARVIS production host/deploy továbbra sincs kiválasztva/engedélyezve; a hosting feladat szándékosan halasztva. A kompatibilis app rollout és valós browser/UI smoke a lockdownok előfeltétele.
9. **Opportunity/CRM live E2E:** a production táblák üresek, ezért a lead → research → evidence → pattern → SaaS opportunity → human review és a CRM lifecycle adatút production működése nincs igazolva. Előbb kontrollált, jóváhagyott valós üzleti rekordokra és Auth szerepkörökre van szükség; CI fixture nem helyettesíti ezt.
10. **Provider és automatizálás:** a Global Lead Research legutóbbi futása Gemini API 429 RESOURCE_EXHAUSTED kvótahibával állt le; provider quota/plan rendezés és költségkorlát-ellenőrzés szükséges. A Company Research scheduler kikapcsolva marad; e-mail automatizáció inbound/outbound lépései jelenleg skip állapotúak, outbound SMTP hard-disabled.
11. **Felhasználói felület:** a CI Playwright böngészőteszt sikeres, de manuális production UI smoke nem történt. A sidebar/navigation nem módosítható; külön jóváhagyott P0-001 mobil sidebar kivétel az egyetlen meglévő engedély.

### Release döntés és változtatási határ
- **Release: NO-GO. PR #48: OPEN, NOT MERGED.**
- Nincs production migration, deploy, Auth user létrehozás, worker/scheduler aktiválás, e-mailküldés vagy hosting változtatás.
- A két lockdown migráció korábbi elvi jóváhagyása nem írja felül az app-kompatibilitási és live-smoke STOP gate-eket. A forward worker/index migráció külön jóváhagyást igényel.
- Következő munka: dokumentációs PR HEAD CI ellenőrzése, majd a nyitott teszt- és release-gate-ek rendezése. Merge vagy production változtatás csak új, kifejezett jóváhagyással.

