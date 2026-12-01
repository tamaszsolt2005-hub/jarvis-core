> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **FRISS ÁLLAPOT – 2026-12-01:** PR #48 nyitva marad, nem merge-öljük. A production release NO-GO; a legfrissebb igazolt állapotot és a nyitott teszt-/javítási kapukat a dokumentum végén található „Aktuális felülíró állapot” blokk tartalmazza.

# JARVIS – teljes rendszeráttekintés és következő lépések

**Állapotfelvétel:** 2026-11-30 · **Repo/ág:** `tamaszsolt2005-hub/jarvis-core` / `main` · **Auditált kódalap:** `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12` · **Auditdokumentum előző HEAD:** `ef3bcbb9fb86981c9ebde2ebdc52d1f896416493`  
Ez a jelentés a korábbi dátumozott státusz-pillanatképeket felülírja, de a modul- és runbook-dokumentációkat nem helyettesíti.

## Vezetői összefoglaló

A kód és a CI állapota jó: a legutóbbi main commiton a JARVIS CI mindhárom jobja, a CodeQL és a dependency vulnerability audit sikeres. A mobil 320 px-es topbar javítás PR #44-ben mainbe került. A legutóbbi két commit a task approval token- és principal-validációt szigorította, negatív tesztekkel.

**A JARVIS nem production-ready.** A fő blokkoló az éles Supabase migration-ledger és séma eltérése, a Task approval RPC-k hiánya, a service-role közvetlen Task írási grantok, az Auth/JWT smoke hiánya, valamint a valós provider és üzleti E2E igazolás hiánya. A hivatalos CLI-alapú teljes éles migrációegyeztetés még nem történt meg. Hiányzó migrációt nem szabad vakon újrajátszani.

## 1. Repo és CI

- A vizsgált kódalap: `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12`; a 2026-11-30-i dokumentációs frissítés előtti `main` HEAD: `ef3bcbb9fb86981c9ebde2ebdc52d1f896416493`.
- A repo fájfájában 316 blob fájl, 41 SQL migráció és 31 docs dokumentum található.
- Legutóbbi commitok: `b2e5351` (approval token/principal validáció szigorítása), `5b97520` (hibás token/principal negatív tesztek).
- A kódalap CI-ja: [JARVIS CI run 46476623383](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46476623383), mindhárom job SUCCESS.
- A legutóbbi dokumentációs HEAD `ef3bcbb` CI-ja: [JARVIS CI 46486280684](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46486280684), [CodeQL 46486280561](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46486280561) és [dependency audit 46486280697](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46486280697): mind SUCCESS.
- A CI izolált PostgreSQL 17 és tesztkörnyezet; nem bizonyít production sémát, Auth/JWT jogosultságot, élő provider-kapcsolatot vagy telepített UI-t.
- A nyitott PR-listában a #33 Dependabot dependency update látható. A régi #34/#35/#44 fejlesztési PR státuszok nem aktuális blokkolók.
- Lokális tesztet nem futtattunk; a minősítés a GitHub Actions eredményeire és repo-szintű áttekintésre támaszkodik.

## 2. Funkcióterületek

| Terület | Kód/CI állapot | Még nem igazolt / hiány |
|---|---|---|
| Streamlit dashboard, chat, mobil UI | Kódban megvan; mobil Chromium/Firefox/WebKit CI zöld | Kézi smoke a telepített builden; app-host/deploy bizonyíték |
| Leadkutatás, dossier, evidence | Grounded provider adapter, dossier/snapshot és lead pipeline; izolált tesztek | Élő Gemini/Search provider smoke és költségellenőrzés |
| Company Research worker | Queue, claim/lease, heartbeat, retry/dead-letter, quota/hard-budget; PG17 CI | Folyamatos scheduleres futás és többnapos operációs bizonyíték |
| Task Center/approval | RPC-kliens, token-validáció, SQL migrációs szerződés és CI-tesztek | Éles approval táblák/RPC-k hiányoznak; direct-write grantok maradtak |
| CRM/lifecycle | Owner assignment, inbound reply és lifecycle kód/migráció megvan | Production táblák/oszlopok/RPC-k egy része hiányzik; Auth user állomány korábbi snapshot szerint üres |
| Opportunity Engine | Core, scoring, evidence, approval/review kód és izolált SQL tesztek | Teljes élő pain→pattern→candidate→assessment folyamat és üzleti validáció |
| Intelligence Graph | Evidence store és graph projection kódban, izolált tesztek | Éles graph táblák hiányoznak a korábbi katalógusvizsgálat szerint |
| E-mail | Draft, permission, suppression, queue és eligibility gate | Küldés hard-disabled; automatikus küldés nincs |
| Audit/backup | Audit és backup/restore CI sikeres | Éles restore-próba és operációs elfogadás |
| Memória/briefing/analitika | Modulok és tesztek a repóban | Valós felhasználói/production smoke és adatminőség |

## 3. Éles Supabase – ismert blokkolók

Az alábbiak korábbi read-only production katalógus- és SQL-vizsgálatokból származnak; a teljes hivatalos CLI-egyeztetés még hátravan.

1. **Migration ledger – pontos egyeztetés:** 41 repo fájlból 26 migrációnév szerepel az éles ledgerben; 15 fájl neve nem szerepel benne. A 15 fájl: `20261125160000_atomic_task_approvals_and_operations`, `20261125170000_enforce_atomic_task_write_privileges`, `20261125180000_unique_normalized_lead_email`, `20261126120000_atomic_company_lead_identity_and_contact_priority`, `20261126130000_enforce_atomic_company_lead_writes`, `20261127110000_opportunity_scoring`, `20261127120000_opportunity_score_evidence`, `20261127130000_opportunity_assessment_approvals`, `20261127150000_intelligence_graph`, `20261127190000_cross_company_pattern_discovery`, `20261127200000_market_pattern_review_workflow`, `20261128100000_reject_assessments_for_rejected_opportunities`, `20261128110000_saas_opportunity_review_workflow`, `20261128120000_crm_owner_assignment`, `20261128130000_crm_inbound_reply_events`. A 26 névmegfeleltetés önmagában nem bizonyítja az SQL-hatás teljes meglétét.
2. **Verzióeltérés:** `20261125150000_task_creation_idempotency` fájlhoz a ledger `20261130154738` verziót rendeli. Több más fájlnál is átütemezett verzió szerepel, például a company research snapshot és lifecycle migrációknál. A ledgerhez kézzel ne nyúljunk.
3. **Ténylegesen hiányzó Task approval:** a read-only katalógusellenőrzés nem találta a `private.task_approvals`, `private.task_action_operations` táblákat, és hiányzik mind a négy RPC: `issue_pending_approval`, `consume_pending_approval`, `revoke_pending_approval`, `execute_approved_task_action`.
4. **Task ACL:** a `tasks` RLS aktív, de `FORCE ROW LEVEL SECURITY` nem aktív; a `service_role` közvetlen INSERT/UPDATE/DELETE/TRUNCATE jogai megmaradtak. A `20261125170000` lockdown migráció kizárólag az RPC-alapú app telepítése és smoke-ja után alkalmazható.
5. **Ténylegesen hiányzó Opportunity/Graph/CRM elemek:** a katalógusellenőrzés nem találta a `lead_company_aliases`, `lead_contact_candidates`, `opportunity_assessments`, `intelligence_entities`, `intelligence_relationships`, `market_pattern_review_events`, `saas_opportunity_review_events` táblákat; hiányzik a lifecycle `assigned_to`, `assigned_to_user_id` és `source_message_id` oszlop. A hozzájuk tartozó RPC-k sem találhatók.
6. **Ténylegesen meglévő postconditionök a mintában:** a `leads.website`, `leads.notes`, `leads.source` oszlopok megvannak; a `company_research_jobs_lead_id_idx` index megvan. A `jarvis_memory` és `jarvis_proactive_state` korábbi katalógusellenőrzésben jelen volt. Ezek az eredmények segítenek megkülönböztetni a ledger-eltérést a hiányzó funkciótól, de nem teljes sémadiffek.
7. **Adatmegőrzési előellenőrzés:** a három vizsgált lead-ütközési csoportban a normalizált e-mail címek, cégnév és webdomain duplikációs csoportjainak száma 0. Ez jó előjel a unique/identity migrációkhoz, de nem helyettesíti az egyes migrációk teljes preflightját és tranzakciós tervét.
8. **Auth:** a read-only számlálás `auth.users = 0`; valós Auth-issued JWT role-mátrix smoke ezért nem igazolt.
9. **SECURITY DEFINER/RLS:** a célzott audit 10 public SECURITY DEFINER függvényt talált; a 8 authenticated execute függvény közül több worker/CRM/lead művelet. A függvénytörzsek és üzleti szerepellenőrzések külön tesztelendők; a puszta search_path beállítás nem bizonyítja az üzleti ACL helyességét.
10. **E-mail:** az eligibility RPC csak kézi felülvizsgálati állapotig készíti elő a queue elemet; nem küld levelet.

### Kötelező hivatalos CLI-egyeztetés

1. CLI verzió és támogatott parancsszintaxis rögzítése.
2. `supabase migration list` eredmény archiválása.
3. Távoli schema diff/pull csak olvasó vagy dry-run módban, az adott CLI-verzió dokumentált opcióival.
4. Minden eltérő verzió SQL- és katalógus-postcondition összevetése: alkalmazott hatás, részleges alkalmazás, ténylegesen hiányzó objektum.
5. Verzió/név eltérés külön dokumentálása, változtatás nélkül.
6. Függőségi és adatmegőrzési terv elkészítése. Éles DDL/DML, GRANT/REVOKE vagy migrációalkalmazás csak külön konkrét jóváhagyással.
7. A hivatalos Supabase CLI futtatására alkalmas shell/checkout környezet nem állt rendelkezésre; ezért a CLI-parancsok nem futottak le. A katalógusvizsgálat csak kiegészítő read-only bizonyíték, nem a CLI-egyeztetés helyettesítője.

**Tilos:** vak migráció-replay, `db push`, `migration repair`, kézi ledger-átírás, illetve a hivatalos CLI workflow megkerülése.

## 4. Prioritásos hátralévő munka

### P0 – release blokkolók
- [ ] Hivatalos Supabase CLI-vel teljes ledger/schema drift egyeztetés, read-only módban.
- [ ] Minden eltéréshez tételes postcondition és adatmegőrzési kockázat.
- [ ] Task approval RPC/táblák rendezési terve; a `20261125160000` és `20261125170000` sorrend megtartása.
- [ ] Auth/JWT/RLS admin/operator/reader/anon mátrix bizonyítása izolált környezetben.
- [ ] App–DB kompatibilitási mátrix, backup/rollback és smoke terv.

### P1 – üzleti végpontok
- [ ] Lead → dossier/evidence → pain → cross-company pattern → SaaS candidate → shortlist → assessment/approval E2E.
- [ ] CRM owner/follow-up/inbound reply/lifecycle/Task összekötés valós jogosultságokkal.
- [ ] Gemini/Search staging smoke valós usage, grounding és költségelszámolással.
- [ ] Ügyfélinterjú, pilot és fizetési hajlandóság mérése.
- [ ] Worker operációs megfigyelés; scheduler csak külön jóváhagyással.

### P2 – üzemeltetés és termékminőség
- [ ] App-host kiválasztása, deploy, health check, log/alert és restore gyakorlat.
- [ ] E-mail provider és kézbesítési folyamat külön jóváhagyott tervvel.
- [ ] Dependabot PR #33 dependency update review és CI.
- [ ] Telepített build kézi UI smoke; CI screenshot nem helyettesíti.

## 5. Változtatási határ

Az állapotfelmérés alatt nem történt production adatbázis-írás, migrációalkalmazás, GRANT/REVOKE, Auth user létrehozás, deploy, e-mailküldés vagy worker/scheduler indítás. A dokumentációfrissítés nem változtatja meg ezeket a release-kapukat.


## 6. P0 folytatólagos vizsgálat – 2026-11-30

Ez a kiegészítés a fenti audit után végzett, kizárólag olvasási/kódelemzési ellenőrzéseket rögzíti.

### 6.1 Task approval – app és SQL szerződés összevetése

- A `dashboard.py` szerveroldali `issue_pending_approval` hívása előtt újraellenőrzi a szükséges üzleti jogosultságokat, és a kiadást kizárólag a szerveren tartott service-role klienssel végzi.
- A jóváhagyás elfogyasztása a `consume_pending_approval` RPC-n keresztül történik; lejárat, payload-módosítás vagy principal-eltérés esetén a pending művelet eldobásra kerül, szükség esetén visszavonással.
- A tényleges task-végrehajtás a `task_actions.py` fájlban kizárólag az `execute_approved_task_action` RPC-t hívja. Auth/RBAC bekapcsolásakor ellenőrzött user-JWT kliensre vált.
- A `20261125160000` migráció grantmodellje összhangban van ezzel a hívási lánccal: az issuance csak `service_role` számára EXECUTE-olható; a consume/revoke/execute authenticated és service_role számára elérhető, a függvénytörzs principal- és trusted app_metadata.role ellenőrzést végez. A legacy service-role principal formátum külön támogatott.
- **Éles read-only újraellenőrzés:** a két private approval tábla és mind a négy task approval RPC hiányzik. A `public.tasks` táblán RLS aktív, FORCE RLS nem; a service_role SELECT/INSERT/UPDATE/DELETE/TRUNCATE jogai mind megvannak.
- Az izolált SQL tesztek tartalmaznak service-role RPC-végrehajtást, idempotens replay/revoke és tényleges direct-DML tiltás teszteket. Ezek még nem éles Supabase-bizonyítékok.
- **Rollout-kapu:** a `20261125160000` approval schema/RPC migráció, majd az app kompatibilitási és Auth/legacy smoke-ja következik; a `20261125170000` direct-write lockdown csak ezután. A lockdown előtti közvetlen írási klienshasználatot külön ki kell zárni.

### 6.2 Auth/JWT – meglévő biztonságos smoke útvonal

- A repóban már létezik a `.github/workflows/supabase-auth-rls-live.yml` manuálisan indítható workflow.
- Ez a `supabase-integration` GitHub Environmentet használja, és külön nem production tesztprojektet vár: `JARVIS_TEST_SUPABASE_URL`, `JARVIS_TEST_SUPABASE_PUBLISHABLE_KEY`, `JARVIS_TEST_SUPABASE_SERVICE_ROLE_KEY` environment secret, valamint `JARVIS_TEST_SUPABASE_PROJECT_REF` environment variable.
- A smoke script explicit módon visszautasítja a production projekt refet (`kiutreccucbegskxowek)); admin/operator/reader és user_metadata-spoof tesztfelhasználókat hoz létre, Auth-issued JWT-ket használ, és a saját ideiglenes fixture-jeit takarítja. Az append-only audit események megmaradnak a tesztprojektben.
- A script valós PostgREST/RLS és approval issue/consume jogosultságokat tesztel. Nem bizonyítja önmagában a teljes app UI-t vagy a production migrációk telepítettségét.
- A workflow-t ebben a körben nem indítottuk el. A GitHub Environment secret értékei nem olvashatók és nem kérjük, hogy bárki chatben ossza meg őket. A production `auth.users` korábbi 0-s számlálása miatt a valós production role smoke továbbra sem igazolt.

### 6.3 Production katalógus – friss, célzott postcondition

A 2026-11-30-i read-only lekérdezés 17 célobjektumot ellenőrzött: 9 táblát és 8 függvényt. Mind a 17 hiányzik az éles katalógusból:
- Táblák: `private.task_approvals`, `private.task_action_operations`, `public.lead_company_aliases`, `public.lead_contact_candidates`, `public.opportunity_assessments`, `public.intelligence_entities`, `public.intelligence_relationships`, `public.market_pattern_review_events`, `public.saas_opportunity_review_events`.
- Függvények: `issue_pending_approval`, `consume_pending_approval`, `revoke_pending_approval`, `execute_approved_task_action`, `review_market_pattern`, `review_saas_opportunity`, `assign_lead_customer_owner`, `record_crm_inbound_reply` (a megfelelő publikus sémában és aláírással).

### 6.4 Következő kapuk

1. A hivatalos Supabase CLI-vel továbbra is szükséges a teljes migration list/schema diff; a jelenlegi connectorban nincs elérhető shell/checkout/CLI futtatási útvonal, ezért ledger-javítás vagy migráció-alkalmazás nem történt.
2. A `supabase-integration` GitHub Environmentet egy külön, eldobható Supabase tesztprojekttel kell konfigurálni, majd a meglévő live Auth/RLS workflow-t lefuttatni.
3. A Task approval live smoke-ot ki kell egészíteni a teljes `execute_approved_task_action` end-to-end ággal, mert a jelenlegi live script issue/consume tesztet végez, míg a teljes végrehajtási és direct-DML negatív esetek jelenleg izolált SQL tesztekben szerepelnek.
4. Production DDL/GRANT/REVOKE továbbra sem engedélyezett ebben a vizsgálati szakaszban.



### 6.5 CI migrációs bizonyíték és javított tesztterv

- A `530fab5` commit CI futásában a `backup-restore-integration` job sikeresen lefuttatta a pinned Supabase CLI-t egy kizárólag helyi, izolált PostgreSQL 17 fixture ellen. A CLI migration-list/repair viselkedését is ellenőrizte egy mesterséges, részlegesen alkalmazott ledgeren; ez nem production projekt.
- Ugyanez a job a teljes audit/CRM/Opportunity/Task migrációs lánc lényeges részeit izolált PostgreSQL-en alkalmazta és újrajátszotta, köztük a Task approval és lockdown (`251600`, `251700`), company identity és write-lockdown (`261200`, `261300`), Opportunity scoring/evidence/assessment (`271100`–`271300`), Intelligence Graph (`271500`), cross-company pattern és review (`271900`, `272000`), rejected-assessment/SaaS review (`281000`, `281100`), CRM owner és inbound reply (`281200`, `281300`) migrációkat. A job a security-definer authorization mátrixot és a catalog postcondition tesztet is lefuttatta.
- A `backup-restore-integration` és `company-research-postgres-integration` jobok SUCCESS eredménnyel zárultak a `530fab5` commit futásában. A standard `test` job a vizsgálat pillanatában még futott; ezért a teljes CI-t nem minősítjük zöldnek.
- A CRM inbound pgTAP tesztben a deklarált terv `plan(14)` volt, miközben 15 ellenőrzés futott. A javítás: `plan(15)`, és a CI elvárt kimenete is `1..15` lett. A javító commitok: `dd5389b` (tesztterv), `4fc696a` (CI assertion). Ezek után a javított CI-futás eredményét még ellenőrizni kell.
- Következtetés: a repóban már van Supabase CLI-t használó CI, de az csak izolált fixture-en dolgozik. Ez nem egyezteti a production migration ledgert, nem igazolja az éles schema drift hiányát, és nem jogosít fel production migrációra.



### 6.6 CI állapotfrissítés

- A `530fab5` futás standard `test` jobja később `cancelled` lett, miközben a következő main commitok érkeztek; ezért az új live-smoke kód tesztje nem kapott zöld vagy piros végső eredményt ebben a futásban.
- A `dd5389b` és `4fc696a` javítások után a legfrissebb ellenőrzéskor a main HEAD-hez még nem volt check-run jelentve. A javított pgTAP terv és CI assertion tehát bekerült, de az új CI-eredmény még hiányzik.
- A `backup-restore-integration` és `company-research-postgres-integration` a korábbi `530fab5` futásban SUCCESS; az `Analyze Python` és `pip-audit` szintén SUCCESS. Ez nem teszi a teljes futást zölddé, mert a `test` job cancelled.


### 6.7 Supabase Security Advisor – friss ellenőrzés

- A 2026-11-30-i Security Advisor továbbra is 8 `authenticated_security_definer_function_executable` figyelmeztetést jelez: worker control, lead-email eligibility/contact/event, CRM lifecycle, lead review és recipient suppression RPC-k.
- A figyelmeztetés azt jelenti, hogy az `authenticated` szerep elérheti ezeket a SECURITY DEFINER függvényeket; önmagában nem bizonyít kihasználható hibát. A repó izolált SQL tesztjei a reader tiltást, az operator/admin engedélyezést és a `user_metadata.role` spoof elutasítását ellenőrzik.
- A figyelmeztetéseket nem szabad vakon megszüntetni az EXECUTE jogok visszavonásával: a dashboard legitim műveletei is ezeket az RPC-ket használják. A teljes Auth/JWT live smoke szükséges a valós PostgREST viselkedés igazolásához.
- Advisor leírás és lehetséges remediation: https://supabase.com/docs/guides/database/database-linter?lint=0029_authenticated_security_definer_function_executable



### 6.8 Company identity rollout – alkalmazáskód-kompatibilitás

- A `global_lead_research.py` és a `lead_gen.py` a közös `lead_identity.upsert_company_lead()` wrapperen keresztül hívja a `public.upsert_company_lead` RPC-t; a vizsgált app-kód nem használ közvetlen lead INSERT-et.
- A globális leadkutatás ezután a `research_evidence` mezőt közvetlenül frissíti. A `20261126130000` lockdown migráció ezt a nem identitásjellegű oszlopfrissítést kifejezetten megtartja, miközben az identitás és consent mezők közvetlen módosítását lezárja.
- A biztonságos sorrend: `20261126120000` registry + RPC + preflight/backfill → app verzió ellenőrzése minden instance-on → teljes leadkutatás/import smoke → `20261126130000` közvetlen írási lockdown. A migráció maga újra, táblazár alatt ellenőrzi a duplikációkat, és csak ezután zárja le a grantokat.
- A három kategóriára korábban mért 0 duplikáció nem helyettesíti a lockdown migráció saját, teljes preflightját.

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

