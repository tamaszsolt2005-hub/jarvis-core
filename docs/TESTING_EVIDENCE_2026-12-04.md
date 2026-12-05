# JARVIS – tesztelési bizonyítékok és nyitott ellenőrzések

**Dátum:** 2026-12-04  
**Repository:** `tamaszsolt2005-hub/jarvis-core`  
**Tesztelt branch:** `fix/local-test-suite-contracts`  
**Tesztelt commit:** `65274ff1d1e0ffb2c45fb2197a67ab4b054ba250`  
**PR:** [#64 – Fix stale local test-suite contracts](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/64) – nyitott, nincs merge-elve.

## 1. Összefoglaló

A rögzített commiton a teljes helyi Python tesztcsomag sikeresen lefutott, a coverage-küszöb teljesült, és az azonos commitra indított GitHub CI, CodeQL és dependency audit is sikeres.

| Ellenőrzés | Eredmény | Bizonyíték |
|---|---:|---|
| Helyi teljes pytest | **1558 passed, 0 failed, 4 skipped** | Windows PowerShell, `jarvis-core-pr-test-v6`, lent részletezve |
| Helyi coverage | **84,05%** | A kötelező minimum 82% |
| GitHub CI – `test` | SUCCESS | [Run 47379798601](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47379798601) |
| GitHub CI – company research PostgreSQL integration | SUCCESS | [Run 47379798601](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47379798601) |
| GitHub CI – backup/restore integration | SUCCESS | [Run 47379798601](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47379798601) |
| CodeQL security analysis | SUCCESS | [Run 47379798781](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47379798781) |
| Dependency vulnerability audit | SUCCESS | [Run 47379798821](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47379798821) |

A CI run három jobja: `test`, `company-research-postgres-integration`, `backup-restore-integration`; mindhárom befejeződött és sikeres lett. A CodeQL `Analyze Python` jobja és a `pip-audit` job is sikeres.

**Értelmezés:** ez erős kód-, automatizált teszt- és izolált adatbázis-bizonyíték. Nem jelenti azt, hogy a teljes élő Supabase Auth/PostgREST útvonal, a felhasználói felület manuális elfogadása vagy a production működés tesztelve lett.

## 2. Helyi teljes Python tesztcsomag

### Környezet és commit

- Munkamappa: `C:\Users\felhasználó\Documents\jarvis-core-pr-test-v6`
- HEAD: `65274ff1d1e0ffb2c45fb2197a67ab4b054ba250`
- A munkamappa külön Git worktree-ként készült a távoli `fix/local-test-suite-contracts` branch aktuális HEAD-jéből.
- A worktree detached HEAD állapotban volt; a tesztelés a commit tartalmát vizsgálta, nem egy helyi fejlesztői branch módosításait.
- A korábbi `jarvis-core-pr-test-v5` worktree nem lett felülírva.
- A régi munkamappában található `.coverage`, `coverage.xml` és `supabase/.temp/` nem lett törölve vagy módosítva.

### Futtatott parancs

```powershell
python -m pytest --cov=. --cov-report=term-missing --cov-report=xml --cov-fail-under=82
```

### Eredmény

```text
TOTAL                                 10835   1728    84%
10 files skipped due to complete coverage.
Coverage XML written to file coverage.xml
Required test coverage of 82% reached. Total coverage: 84.05%
=============================== 1558 passed, 4 skipped, 6 warnings in 305.45s (0:05:05) ===============================
```

- Sikeres teszt: **1558**
- Sikertelen teszt: **0**
- Kihagyott teszt: **4**
- Pytest warning: **6** – a figyelmeztetések részletes tartalma ebben a futási összesítésben nem került külön kategorizálásra.
- Coverage: **84,05%**, a 82%-os minimum fölött.
- A coverage riport 10 teljesen lefedett fájlt kihagyott a részletes soronkénti jelentésből; ez nem tesztkihagyás.

A `coverage.xml` és `.coverage` helyi generált tesztartefaktumok. Ezek nem forráskód-változtatások.

## 3. GitHub CI – Python, AppTest és böngészőtesztek

A workflow `.github/workflows/ci.yml` a `test` jobban:
- Python 3.11 környezetet állít be;
- telepíti a `requirements-test.txt` függőségeit;
- validálja az AWS CloudFormation backup sablont `cfn-lint`-tel;
- telepíti a Playwright Chromium, Firefox és WebKit böngészőit;
- lefuttatja a `compileall` ellenőrzést;
- futtatja a unit, Streamlit AppTest és browser teszteket;
- külön ellenőrzi a 82%-os coverage minimumot;
- feltölti a responsive UI screenshotokat és a coverage XML-t, ha keletkeztek.

A legfrissebb, itt ellenőrzött CI-futás `47379798601` mindhárom jobja sikeres. A CI teljes pytest tesztszámát ebben az ellenőrzési körben nem rögzítettük külön; a pontos 1558/4/0 eredmény a helyi Windows futásból származik.

## 4. GitHub CI – PostgreSQL és Supabase-séma tesztek

A `backup-restore-integration` job PostgreSQL 17 szolgáltatást és izolált tesztadatbázisokat használ. A workflow többek között:
- pgTAP és pgcrypto bővítményeket telepít;
- teszteli a migrációs drift helyreállítását és az additív migrációk ismételt futtathatóságát;
- ellenőrzi a teljes migrációs láncot és az aktuális workflow szerinti **52 migrációs fájlt**;
- teszteli a RLS policy-kat, a SECURITY DEFINER RPC-k jogosultsági mátrixát és a katalógus-utófeltételeket;
- ellenőrzi a lead- és task-jogosultságokat, az audit hozzáférést, az automation control védelmét és a roleless shared-workspace szerződést;
- ellenőrzi a verziózott JARVIS Memory migrációt;
- ellenőrzi az egyetlen közös CRM-munkaterület szerződését és a régi owner/assignment RPC-k eltávolítását;
- valódi, titkosított backup/restore roundtrip integrációs tesztet futtat.

A külön `company-research-postgres-integration` job PostgreSQL 17-en ellenőrzi:
- company research snapshotokat;
- worker lifecycle és security szabályokat;
- kvóta- és napi hard budget kontrollokat;
- lifecycle edge case-eket;
- több session közötti konkurens worker műveleteket;
- worker operation kontrollokat.

Mindkét PostgreSQL job sikeres volt a `47379798601` runban. Ezek izolált CI adatbázisok; nem a production Supabase adatbázison futottak.

## 5. Helyi PostgreSQL tesztkörnyezet – részben előkészített és tesztelt

A CI-től függetlenül egy helyi, Docker-alapú PostgreSQL 17 tesztkörnyezet is elő lett készítve:
- Docker image: `postgres:17-alpine`;
- konténer neve: `jarvis-pg17-test`;
- csak loopback interfészre publikált port: `127.0.0.1:55432`;
- konténer erőforráskorlátja: 1 GB memória és 2 CPU;
- PostgreSQL 17.12;
- pgTAP 1.3.4 telepítve és futás közben ellenőrizve;
- külön `audit_test` adatbázis;
- CI-szerű `anon`, `authenticated`, `service_role` szerepkörök, auth fixture függvények és tesztsémák létrehozva.

A helyi adatbázison több migráció és SQL teszt manuálisan lefutott, de a helyi migrációs menet nem tekinthető teljes, tiszta adatbázisról reprodukált migrációs bizonyítéknak:
- a történeti migrációk egy részét a függőségi sorrend miatt kézzel eltérő sorrendben kellett alkalmazni;
- egyes tesztobjektumok már léteztek, ezért egy migráció első futtatása objektumütközés miatt megszakadt; a meglévő objektumok definícióit külön megvizsgáltuk, de ez nem helyettesíti a tiszta replay-t;
- a CRM owner-assignment történeti migrációját szándékosan kihagytuk, mert a termék elvárt modellje egyetlen közös munkaterület, nem több felhasználós owner-hozzárendelés;
- a későbbi migrációk teljes és konzisztens sorrendjének bizonyítéka a sikeres GitHub CI migrációs replay, nem ez a részleges helyi menet.

Ez a helyi PostgreSQL-környezet tehát hasznos előkészítő és célzott tesztkörnyezet volt, de a tiszta migrációs lánc elfogadási bizonyítéka a CI.

## 6. Biztonsági és termékmodell-szerződés

A tesztelt commit CI migrációs és pgTAP ellenőrzései lefedik a következő kódbeli szerződéseket:
- egyetlen közös JARVIS munkaterület, több üzleti felhasználó és felhasználónkénti CRM-adatelkülönítés nélkül;
- nincs CRM owner/assignee hozzárendelési workflow;
- a régi CRM owner-assignment RPC-k eltávolítása;
- roleless shared-workspace adatbázis-szerződés;
- anon/authenticated/service-role adatbázis-jogosultságok ellenőrzése;
- RLS és SECURITY DEFINER jogosultsági tesztek;
- backend-only táblák és RPC-k katalógus-utófeltételei.

A Supabase Auth technikai hitelesítési rétegének lehetséges használata nem azonos a JARVIS-on belüli többfelhasználós termékmodellel. Ez a tesztjelentés nem állítja, hogy valós GoTrue/Auth user provisioning vagy JWT-vel végzett HTTP-s bejelentkezési teszt történt.

## 7. Kifejezetten NEM tesztelt / nyitott kapuk

| Terület | Állapot | Mi hiányzik |
|---|---|---|
| Valódi Supabase GoTrue Auth | NEM tesztelt | Valós Auth HTTP bejelentkezési/token kibocsátási útvonal izolált tesztprojekten |
| PostgREST HTTP + JWT + RLS | NEM tesztelt végponttól végpontig | Valós JWT-vel végzett HTTP SELECT/INSERT/UPDATE/RPC pozitív és negatív teszt |
| Teljes helyi Supabase stack | NEM indult el | A repositoryban nincs `supabase/config.toml`; a teljes stack erőforrásigénye a rendelkezésre álló helyi környezethez képest túl magas volt |
| Manuális dashboard smoke teszt | NEM igazolt | Az alkalmazás tényleges elindítása és a fő felhasználói útvonalak kézi végigpróbálása |
| Production adatbázis/Auth/deploy | NEM része ennek a tesztnek | Nem történt production módosítás vagy éles integrációs teszt |
| Valós provider-hívások és üzleti vertical slice | NEM igazolt ebben a futásban | Korlátozott, külön jóváhagyott staging teszt szükséges |
| Scheduler, worker folyamatos üzeme, outbound e-mail | NEM tesztelt élőben | Több ciklusos staging üzemeltetési teszt; e-mail továbbra is külön engedélyhez kötött |

A teljes Supabase stacket nem indítottuk el. Production Supabase-hez nem csatlakoztunk tesztadat létrehozása vagy módosítása céljából; production migráció, deploy, Auth user létrehozás, worker/scheduler aktiválás és outbound e-mail nem történt.

## 8. Következő tesztelési sorrend

1. **Helyi alkalmazás smoke teszt:** JARVIS elindítása a rögzített worktree-ből; indulási hibák, főoldal, navigáció, chat és fő munkafolyamatok ellenőrzése. Ezután a manuális UI eredmények dokumentálása.
2. **Izolált Supabase integrációs tesztterv:** előbb Supabase CLI konfiguráció és erőforrásigény felmérése; csak külön, lokális vagy dedikált tesztprojektben. Production nem használható.
3. **Valódi Auth/JWT/PostgREST teszt:** valós Auth-issued token és HTTP kérések; a single-workspace termékmodell megtartásával, szükségtelen többfelhasználós JARVIS-funkciók nélkül.
4. **Vertical slice stagingben:** egy kontrollált kutatási/CRM folyamat végigtesztelése szintetikus adatokkal, külső provider költség és minden mellékhatás külön jóváhagyásával.
5. **Külön release gate:** csak az előző bizonyítékok után lehet production kompatibilitásról, deployról vagy migrációról dönteni.

## 9. Változáskezelési megjegyzések

- Ez a dokumentum a `fix/local-test-suite-contracts` branch `65274ff1d1e0ffb2c45fb2197a67ab4b054ba250` commitjához tartozó tesztbizonyítékokat rögzíti.
- A PR #64 nyitva marad; ez a dokumentáció önmagában nem merge-eli.
- A tesztjelentés nem ad engedélyt production módosításra, külső provider-hívásra, e-mailküldésre vagy deployra.
- Újabb tesztfutásnál mindig rögzíteni kell a pontos commit SHA-t, a parancsot, a környezetet, az eredményt és a kihagyott teszteket.


---

## 10. Kiegészített helyi PostgreSQL / Supabase SQL tesztbizonyítékok – 2026-12-05

**Környezet:** izolált Docker PostgreSQL 17.12, konténer: jarvis-pg17-test, loopback: 127.0.0.1:55432, adatbázis: audit_test, pgTAP 1.3.4. Ez nem teljes Supabase local stack és nem production.

**Értelmezés:** az alábbiak a felhasználó által ténylegesen lefuttatott és visszajelzett tesztek. A helyi adatbázis migrációs története részben kézi sorrendű, ezért ez nem tiszta adatbázisról végrehajtott teljes, automatizált migration replay bizonyítéka. A tiszta, izolált CI migration replay külön bizonyíték.

### 10.1 Migrációk és idempotencia

Sikeresen lefutott helyben:
- a CI migration chain első nyolc migrációja, beleértve a runtime schema, RLS, anon/authenticated/public grant revocation, default privileges és audit mezők bővítését;
- audit-field és hash-chain migrációk replay-je;
- shared-workspace access és task creation idempotency migrációk kétszeri futtatása;
- atomic task approvals/operations migráció kétszeri futtatása;
- lead email uniqueness, atomic company/lead identity és contact priority migrációk;
- atomic company/lead write enforcement;
- SaaS recommendation/review, email draft link és company research snapshot migrációk;
- opportunity engine/scoring/evidence/approval, cross-company pattern és review workflow migrációk;
- CRM lead review/email/lifecycle/inbound reply, történeti CRM owner-assignment és későbbi single-workspace eltávolító migrációk;
- Intelligence evidence store és Intelligence graph;
- company research worker, budget, worker ops, FK/index és RLS optimalizálási migrációk;
- versioned JARVIS memory, roleless Auth és single-workspace CRM végső migrációk.

A külön lead_email_preflight_test adatbázisban két normalizáltan duplikált emaillel a unique-email migráció szándékosan fail-closed módon megszakadt. Ellenőrzés: mindkét rekord megmaradt (2), unique index nem jött létre (0). Ez elvárt védelmi működés.

### 10.2 Helyi SQL / pgTAP tesztek

A felhasználó által visszajelzett sikeres futások:

| Teszt / terület | Eredmény |
|---|---:|
| task_creation_idempotency | sikeres |
| task_approval_service_role | sikeres |
| task_approval_audit_fail_closed | sikeres |
| task_approval_replay_revoke | sikeres |
| task_approval_lead_linkage | sikeres |
| lead_email_uniqueness | sikeres |
| lead_company_identity_priority | sikeres |
| opportunity_engine_core | 18/18 |
| cross_company_pattern_discovery | 3/3 |
| market_pattern_review_workflow | 7/7 |
| lead_customer_lifecycle | 8/8 |
| crm_inbound_reply_events | 15/15 |
| opportunity_scoring | 9/9 |
| opportunity_assessment_approvals | 12/12 |
| saas_opportunity_review | 8/8 |
| human_decision_prediction_snapshots | 10/10 |
| opportunity_discovery_e2e | 16/16 |
| intelligence_evidence_store | 12/12 |
| intelligence_graph | 24/24 |
| company_research_worker_ops | 16/16 |
| jarvis_memory_versioning | 10/10 |
| lead_email_authz | 18/18 |
| shared_workspace_role_access | 14/14 |
| audit_access_and_integrity | 15/15 |
| crm_owner_assignment | 12/12; single-workspace szerződést is ellenőrzi |
| security_definer_authz | 20/20 |
| service_role_lead_privileges | 10/10 |
| jarvis_automation_controls | 24/24 |
| company_saas_recommendations | 10/10 |
| company_saas_recommendation_reviews | 10/10, kétszer |
| email_saas_recommendation_link | 3/3, kétszer |
| catalog_postconditions | sikeres DO blokk; ownership, RLS, task policy, API grant, audit trigger és private RPC ACL |
| company_research_snapshots | hiba nélküli SQL ellenőrzés |
| lead_task_crm_outcome_e2e | hiba nélküli SQL ellenőrzés |

Ahol nincs assertion-szám, ott csak a hiba nélküli futást rögzítjük, nem állítunk ismeretlen tesztszámot.

### 10.3 Két-session konkurenciatesztek

**Lead/company identity:** két külön PowerShell/PostgreSQL session 500 ms eltéréssel futott. Az első created, a második existing eredményt adott, ugyanazzal a lead ID-val; a verify script sikeres volt.

**Task approval:** a korábbi fix tokenes próba már elfogyasztotta a jóváhagyást és létrehozott egy taskot, ezért a fixture újrafuttatása helyesen elutasította a felhasznált/lejárt approvalt. Ezt követően egyedi tesztazonosítókkal két session futott. Mindkét SQL-hívás ugyanazt a task ID-t adta vissza: 8252774d-6c33-4c42-aaa8-cdd77bbd7ee5. A verify DO blokk hiba nélkül lefutott; ellenőrzött invariánsok: pontosan 1 task, 2 audit sor, 1 lezárt operation rekord, felhasznált approval. A PowerShell folyamat ExitCode mezői üresek voltak, ezért a shell exit code nem bizonyított; a két SQL-kimenet és a DB verify sikeres. A takarítási DROP IF EXISTS NOTICE üzenetei nem hibák.

### 10.4 Python és GitHub CI

- Helyi teljes Python suite: 1558 passed, 4 skipped, 84,05% coverage; 82%-os küszöb teljesült a 65274ff worktree-n.
- A 8e2ee7e PR HEAD-en ellenőrzött JARVIS CI run 47382144163, CodeQL 47382144170, dependency audit 47382144218; mind sikeres.
- A CI PostgreSQL 17 migration replay és integrációs tesztek izolált runner adatbázison futnak.

### 10.5 Továbbra sem tesztelt

- Valódi Supabase GoTrue Auth user/session/token kibocsátás HTTP-n.
- Valódi Auth-issued JWT-vel PostgREST HTTP SELECT/INSERT/UPDATE/RPC és RLS pozitív/negatív teszt.
- Teljes Supabase local stack; a repositoryban nincs supabase/config.toml.
- Teljesen tiszta, helyi adatbázisra automatizált teljes migration replay.
- Teljes staging vertical slice kutatás → dossier/evidence → pain → cross-company pattern → SaaS draft → human assessment.
- Újabb Gemini élő smoke; a korábbi dokumentált URL Context kérés HTTP 503-mal végződött.
- Több ciklusos scheduler/worker staging üzem.
- Manuális dashboard/UI elfogadás és production release.

Production adatbázist ezekben a tesztekben nem módosítottunk; production worker/scheduler, deploy és e-mailküldés nem történt.

## 11. MVP összefoglaló és elfogadási kapuk

### MVP cél és termékmodell

Az első MVP egyetlen közös JARVIS munkaterületet biztosító, magyar nyelvű, ember által felügyelt üzleti kutató- és leadkezelő asszisztens. Nem több-bérlős, nincs JARVIS-on belüli user directory, admin/operator/reader üzleti szerepkör vagy CRM owner assignment. A Supabase Auth technikai hitelesítési rétegként maradhat; a service_role kizárólag szerveroldali, anon nem kaphat üzleti adat-hozzáférést.

### Már implementált és tesztbizonyítékkal rendelkező képességek

- magyar Streamlit chat/dashboard, leadkutatás, scoring és lead review;
- grounded dossier/snapshot és research job/worker lifecycle alapok;
- jóváhagyásos, idempotens task műveletek és audit;
- CRM lifecycle, inbound reply feldolgozás és e-mail draft/consent kontrollok;
- cross-company pattern discovery, SaaS recommendation és opportunity assessment;
- Intelligence evidence store és graph;
- verziózott JARVIS memory és automation controls;
- PostgreSQL migrációk, RLS, SECURITY DEFINER és service-role ACL tesztek;
- backup/restore integráció, CI security és dependency ellenőrzések.

### MVP előtt még szükséges – P0

1. **Auth/JWT/PostgREST HTTP integráció:** dedikált, nem production Supabase tesztkörnyezetben valós Auth-issued token és REST/RPC kérések; anon tiltás, actor/principal binding, RLS és service-role elkülönítés ellenőrzése. A single-workspace termékmodell maradjon, ne vezessünk vissza többfelhasználós üzleti szerepköröket.
2. **Teljes üzleti vertical slice:** szintetikus/engedélyezett cégadatokon kutatástól a dossier/evidence, pain, cross-company pattern, draft SaaS candidate és emberi assessment végéig. Idempotencia, grounding, provenance, provider-hiba és fail-closed viselkedés igazolása.
3. **Provider staging smoke és költségkapu:** Gemini korábbi HTTP 503 problémájának újraellenőrzése kizárólag külön jóváhagyott, limitált, nem production staging hívással; usage, grounding és költségelszámolás ellenőrzése. Újabb fizetős hívás nem automatikusan engedélyezett.
4. **Operátori UI elfogadás:** fő felhasználói útvonalak és hibaállapotok kézi ellenőrzése, mobil nézetekkel. Ezt a többi Supabase teszt lezárása után végezzük.
5. **Release/üzemeltetési döntés:** hosting, környezeti konfiguráció, backup/restore és rollback próba, migrációs drift felülvizsgálat, monitorozás és fokozatos rollout. Production deploy/migráció csak külön engedéllyel.

### P1 – az első MVP után

- folyamatos scheduleres kutatás és többnapos worker üzem;
- idősoros költség/queue/dead-letter monitorozás és riasztás;
- valós ügyfélinterjúk, fizetési hajlandóság és SaaS pattern minőség validálása;
- CRM outcome alapú scoring kalibráció;
- automatizált outreach. Az outbound e-mail maradjon kikapcsolva, amíg külön termék- és biztonsági döntés nem születik.

**MVP státusz:** kód és automatizált tesztelés: erős, CI-ben igazolt alap. MVP release: még nem igazolt. Fő blokkolók: valós Supabase Auth/JWT/PostgREST HTTP útvonal, teljes staging vertical slice, korlátozott provider smoke és manuális UI elfogadás. A teljes autonóm SaaS-ügynök nem része az első MVP-nek.
