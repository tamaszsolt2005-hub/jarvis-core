> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

# JARVIS – működő funkciók és részleges képességek leltára

**Frissítve:** 2026-11-30  
**Vizsgált kódág:** `main`  
**Rögzített kód HEAD:** `58b6804fc60a17cfc9d00855ad2d31565026ab92`  
**Kapcsolódó JARVIS feature PR-ek:** #38–#43 – mind MERGED  
**Alapág:** `main`  
**Központi állapotnapló:** [JARVIS_PROJECT_STATE.md](JARVIS_PROJECT_STATE.md)

> Ez a leltár a repositoryban található implementációt írja le, nem production üzemállapotot. Négy külön bizonyítékszintet használ: **kódban implementált**, **CI-ben ellenőrzött**, **külső/élő integrációval igazolt**, **productionben aktív**. Egy funkció lehet teljesen megírva úgy is, hogy az élő szolgáltatói, staging vagy production működése még nincs igazolva.

## 1. Vezetői összefoglaló

A JARVIS nem üres váz és nem csak chatfelület. A kódban több összefüggő üzleti rendszer van: magyar nyelvű AI-asszisztens, leadkutatás és pontozás, forrásolt cégdosszié és verziózott kutatási előzmény, jóváhagyásos lead- és taskfolyamat, CRM-életciklus, e-mail-piszkozat és inbound feldolgozási elemek, Opportunity Discovery, központi Intelligence evidence/graph, kutatási worker/queue és operátori Research Ops nézet.

A fő hiány nem az alapmodulok teljes hiánya, hanem a **teljes, bizonyított end-to-end összekötés**, a folyamatos üzemeltetés és a külső/production környezet igazolása.

### Állapot röviden

| Terület | Kódbeli állapot | Mi tekinthető igazoltnak | Fő korlát |
|---|---|---|---|
| Streamlit dashboard és chat | Implementált | UI és böngészőtesztek CI-ben futnak | Production host/deploy nincs igazolva |
| Leadkutatás és cégdosszié | Implementált | Modul- és integrációs tesztek | Élő Gemini/staging smoke hiányzik |
| Lead scoring és review | Implementált | Tesztelt számítási és döntési útvonalak | Valós üzleti eredmény nem bizonyított |
| Snapshot és kutatási worker | Implementált | Izolált PostgreSQL lifecycle/queue tesztek | Scheduler nincs bekapcsolva |
| Task és approval | Implementált | Kódbeli jóváhagyási és adatbázis-korlátok | Teljes lead→task→outcome E2E még hiányos |
| CRM lifecycle | Implementált | Státusz-, esemény- és funnel elemek | Owner/follow-up és inbound összekötés részleges |
| E-mail központ | Implementált, küldés tiltott | Draft/approval/suppression/auth tesztek | Outbound hard-disabled; inbound E2E hiányos |
| Opportunity Engine | Implementált alapfolyamat | Migrációs és pgTAP tesztek dokumentáltak | Discovery minősége és teljes E2E üzleti validáció hiányos |
| Intelligence evidence/graph | Implementált | Provenance és adatmodell CI-tesztek | Minőség/frissesség monitorozása hiányos |
| Research Ops/analitika | Implementált alapok | Dashboard- és logikai tesztek | Külső riasztás és idősoros operáció hiányzik |
| Auth/JWT/RLS | Implementált szabályok és tesztek | Izolált PostgreSQL role-mátrix részei | Minden domain teljes staging/production smoke-ja nincs igazolva |
| Release/üzemeltetés | Részleges | CI, migrációs replay, backup/restore teszt | Host, release-napi backup/rollback és production smoke blokkolt |

## 2. A kódban már működő/implementált funkciók

Az alábbi „működik” megfogalmazás a kódoldali funkciót jelenti. Ahol a CI-bizonyíték korlátozott vagy régebbi HEAD-hez kötött, azt külön jelzem.

### 2.1 Alkalmazás, felület és AI-chat

- Streamlit-alapú alkalmazás és központi dashboard/routing a `dashboard.py` körül.
- Magyar nyelvű, Gemini-alapú chat és üzleti kontextus.
- A beszélgetési kontextus és az alkalmazás üzleti moduljai elkülönülnek; a természetes nyelvű javaslat önmagában nem hajt végre adatbázis-műveletet.
- A strukturált műveleti parancsok parseren és explicit jóváhagyási kapun haladnak át.
- A felület külön üzleti területeket ad a Leadek, CRM, E-mail, Opportunity/Intelligence, analitika és Research Ops kezelésére.
- A mobil login és chat layout Playwright tesztelés alatt áll 390 és 320 pixeles nézetben. A login tagline méretére, viewporton belüliségére és toolbar/heading ütközésére külön assertion van.
- A mobil sidebar viselkedése **még nem elfogadott**: a tesztben használt Streamlit selector javítása folyamatban van, és a legfrissebb teljes CI még fut. A CSS és teszt módosításai önmagukban nem bizonyítják a végleges mobil UX-et.

### 2.2 Leadfelderítés, kutatás és cégdosszié

- Ország/piac szerinti, explicit indítású cégfelderítés a `global_lead_research.py` körüli kutatási útvonalon.
- Grounding-alapú, nyilvános forrásokból származó cégadatok, forrás-URL-ek és kivonatok feldolgozása.
- Strukturált cégdosszié: tények, üzleti kontextus, szakmai döntéshozói kontextus és bizonyítékok.
- A pontos Google grounding URL ellenőrzése; szabad szöveges megjegyzés nem válik automatikusan hiteles bizonyítékká.
- Lead/domain normalizálás és duplikációvédelem, tranzakciós RPC-vel.
- Kutatási snapshot: UUID, időbélyeg, tartalom-hash és append-only előzmény.
- Read-only snapshot history/dossier megtekintés.
- Fail-closed frissességi és refresh-candidate policy; elutasított/opt-out lead nem kerül automatikus újrakutatási jelöltként vissza.

### 2.3 Lead scoring és Leadkezelő

- Külön Lead prioritás pontozás a kutatási bizonyosság, üzleti illeszkedés és bizonyíték-erősség alapján.
- Közös determinisztikus számítási mag a `scoring_core.py` modulban: tartományellenőrzés, súlyösszeg, hiányzó értékek kezelése és fordított dimenzió.
- Rangsorolt Lead lista, keresés/szűrés és kiválasztott Lead részletező panel.
- Leadhez kötött források, kutatási bizonyítékok és döntési előzmények.
- Admin/operator jóváhagyás vagy elutasítás indoklással; reader olvasási szerep.
- Elutasított leadek AI-megbeszélése/elemzése és visszajelzési adatok a későbbi döntésekhez.
- A jóváhagyás nem jelent kapcsolatfelvételi engedélyt, és nem indít automatikus e-mailt.

### 2.4 Task Engine és jóváhagyásos műveletek

- Strukturált, parserrel értelmezett task/műveleti parancsok.
- Task-javaslat készíthető a forrásolt Lead- és kutatási kontextusból.
- A task létrehozása és az érzékenyebb művelet külön emberi jóváhagyási kapuhoz kötött.
- Task állapotok, határidő és outcome-mezők, valamint az eseményekhez kötött workflow-elemek.
- Következő teendő/follow-up jelöltek és consent-aware szabályok.
- A természetes nyelvű chatválasz nem helyettesíti a strukturált parancsot vagy a jóváhagyást.

### 2.5 CRM – ügyfél-életciklus

- A jóváhagyott Lead külön CRM/Ügyfélkapcsolatok folyamatba vihető.
- Ügyfél-életciklus státuszok: kapcsolatfelvétel, válasz, minősítés, ajánlat, pilot, ügyfél, elvesztett.
- Admin/operator kézzel rögzíthet státuszváltást, interakciót és következő teendőt határidővel.
- A változások append-only eseménytörténetben maradnak; reader csak olvas.
- Konverziós tölcsér/funnel riport a státusz- és eseménytörténetből; az elvesztett leadek külön láthatók.
- A CRM nem küld e-mailt és nem kommunikál automatikusan az ügyféllel.

### 2.6 E-mail központ és kommunikációs biztonság

- Jóváhagyott Leadhez személyre szabott, szerkeszthető AI e-mail-piszkozat készíthető.
- Draft szerkesztés, jóváhagyás/elutasítás, verzióelőzmény és stílus-visszajelzés.
- Strukturált globális e-mail stílusprofil.
- Kapcsolatfelvételi engedélyek, suppression lista és küldési sorhoz kötött jogosultsági/eligibility ellenőrzések.
- Inbound email workflow elemei: beérkező üzenet leadhez kapcsolása, kategorizálás és emberi felülvizsgálati jelzés.
- Az automatikus outbound küldés és automatikus válaszadás **szándékosan hard-disabled**; ez nem hiányzó bekapcsolás, hanem biztonsági kapu.
- A bejövő válaszok strukturált CRM-adatfrissítése és a teljes levelezési szál E2E igazolása még részleges.

### 2.7 Opportunity Discovery és SaaS-jelöltek

- A grounded cégkutatás strukturált, forrásolt pain/problémahipotéziseket ment.
- A `market_pattern_discovery.py` determinisztikus, heurisztikus klaszterezést végez a különböző cégekhez tartozó hasonló, forrásolt problémákon.
- Legalább két különböző cég szükséges candidate market pattern létrehozásához.
- A rendszer idempotens mintázatot és draft SaaS-jelöltet hozhat létre.
- A pattern státusza nem lesz automatikusan validált.
- Admin/operator validálhat, további vizsgálatra tehet vagy elutasíthat mintázatot; kötelező indoklás és append-only review event tartozik a döntéshez.
- SaaS-jelölt review státuszok: `under_review`, `shortlisted`, `rejected`; a shortlist csak validált mintázat esetén lehetséges.
- Hatdimenziós Opportunity Score: probléma bizonyítottsága, üzleti érték, fizetési hajlandóság, megvalósíthatóság, újraértékesíthetőség, kockázat.
- Provider-neutral evaluator preview; a preview session state-ben marad, önmagában nem ment DB-rekordot.
- A végleges assessment mentéséhez admin/operator explicit jóváhagyás kell; az előzmény append-only.
- Elutasított SaaS-jelölt értékelését a provider-hívás előtti logikai kapu és adatbázis-trigger is blokkolja.

### 2.8 Központi Intelligence Evidence és Graph

- Közös evidence/provenance szerződés a Lead, dossier és Opportunity domain között az `intelligence_engine.py` körül.
- Forrás URL, kivonat, forrástípus, megfigyelési/rögzítési idő, evidence-jelleg és kapcsolódó entitás tárolása.
- Append-only, deduplikált `intelligence_evidence` központi index.
- Intelligence áttekintő dashboardfül a domain-összesítésekkel és forráslinkekkel.
- Származtatott Intelligence Graph: Leadek, cégdossziék, pain-ek, mintázatok, SaaS-jelöltek, assessmentek és evidence rekordok közötti igazolt kapcsolatok.
- A gráf read-only projekció; AI által kitalált kapcsolat nem válik automatikusan bizonyított ténnyé.

### 2.9 Kutatási worker, queue és futtatási életciklus

- Research job queue és repository/RPC adapter.
- Job claim/lease, heartbeat, idempotencia, retry és dead-letter életciklus.
- One-shot worker runtime, amely explicit hívásra egy jobot végigvisz.
- Grounded Gemini provider adapter injektálható interfésszel.
- Provider → dossier → snapshot → pain mentés → pattern discovery útvonal kódbeli összekötése.
- Snapshot mentése a job sikeres lezárása előtt.
- PostgreSQL CI tesztek a lifecycle, kvóta, biztonság és párhuzamos session/claim viselkedés ellenőrzésére.
- A scheduleres, folyamatos automatikus futtatás nincs engedélyezve és nem indítható el a jelenlegi projektkorlátok mellett.

### 2.10 Research Ops, analitika és megfigyelhetőség

- Research Ops operátori dashboard a job-állapotokhoz.
- Pause/resume és worker-vezérlési elemek a kódban.
- Költségfoglalás/elszámolás és budget-kihasználtsági adatok.
- Dead-letter, költségkeret és lejárt/hiányzó lease helyi dashboard-riasztásai.
- Alap analitika és audit/esemény nézetek.
- Funnel riport a CRM-életciklusból.
- A helyi dashboard figyelmeztetés nem azonos külső push/e-mail riasztással; külső értesítés nincs bekapcsolva.

### 2.11 Auth, RLS és adatbázis-védelmek

- Supabase Auth/RBAC admin/operator/reader szerepkörökkel.
- A jogosultsági döntések az `app_metadata.role` claimre épülnek; a felhasználó által módosítható `user_metadata.role` nem jogosultsági forrás.
- RLS policy-k és RPC EXECUTE ACL-ek a domain táblák és műveletek körül.
- SECURITY DEFINER függvények rögzített search_path elvárásai és anon/PUBLIC RPC-hozzáférés korlátozása.
- Append-only üzleti döntési és evidence előzmények; tiltott UPDATE/DELETE műveletek.
- CI pgTAP tesztek a snapshot CRUD, lead-email ACL/RPC, katalógus postcondition és egyéb domain role-mátrixokra.
- A PR #38 P0-007-C ága tartalmazza az anon/reader/operator/admin/service_role mátrixot, a JWT metadata-hamisítás tesztjét és a kapcsolódó CI-bekötést. A PR #38 nincs merge-ölve; a PR #39 alapágként erre épül.

## 3. Részben működő vagy még nem bizonyított képességek

Ezeknél a kód egy része már rendelkezésre áll, de a teljes üzleti, integrációs vagy üzemeltetési folyamat hiányos.

### 3.1 P0 – UI és kiadási stabilitás

1. **Mobil sidebar és topbar:** a sidebar nyitás/zárás és login 320/390 px Playwright tesztjei már léteznek. A 320 px screenshot review külön felső státusz/profil topbar-takarást jelzett; erre mobil felső padding és topbar layout fix készült (`5a2377f`), valamint új 320/390 px Playwright viewport/header-visibility assertion (`9f19fbe`). Az új HEAD CI és screenshot review még szükséges; addig nincs végleges vizuális elfogadás.
2. **Login mobilnézet:** 320/390 px méret, minimum betűméret, viewporton belüliség és heading/toolbar ütközés tesztje megvan. A korábbi CI screenshotokon a login form elfért; a friss módosítások aktuális HEAD-en futó CI- és screenshot-ellenőrzése még szükséges.
3. **Production UI smoke:** nincs igazolt JARVIS production app-host/URL, ezért valódi production böngészős smoke nem végezhető.
4. **Release runbook és migrációs forrás-egyeztetés:** a 13 ledger version/name eltérés eredete bizonyított, a korábbi production-only snapshot-read SQL külön repository fájlban reprezentált, a 16 repo-only feature migráció fájlonkénti pre/postcondition/rollback mátrixa és a release STOP gate-ek dokumentáltak. A 41 fájlos CI replay újraellenőrzése, független SQL review, release-napi backup/restore, jóváhagyott host és tényleges deploy/rollback smoke továbbra sincs igazolva; production release NO-GO.

### 3.2 Lead → task → CRM → outcome teljes folyamat

- A Lead, task és CRM alrendszerek külön-külön implementáltak.
- Az owner/felelős hozzárendelés és az assignable Auth-felhasználók teljes működése nem igazolt.
- Lejárt follow-up, következő belső task és outcome egységes, végponttól végpontig tartó állapotgépe hiányos.
- A teljes lead → jóváhagyás → kapcsolatfelvétel (ember által) → válasz → CRM státusz → ajánlat/pilot → ügyfél/vesztett útvonal még nem igazolt integrált E2E-ként.

### 3.3 Inbound e-mail → CRM

- A bejövő e-mail feldolgozás és kategorizálás elemei léteznek.
- A teljes levelezési szál, alias/UID checkpoint, duplikációmentes ismételt feldolgozás és strukturált CRM-adatfrissítés élő integrációs bizonyítéka hiányzik.
- Automatikus válaszadás nem cél és nincs engedélyezve; minden ügyfélkommunikáció emberi döntéshez kötött.

### 3.4 Opportunity Discovery üzleti minősége

- A pain → candidate pattern → draft SaaS candidate útvonal implementált.
- A klaszterezés heurisztikus; precision/recall, téves pozitív/negatív arány és valós adatokon mért minőség nincs igazolva.
- A technikai score nem bizonyít fizetési hajlandóságot.
- Valós ügyfélinterjú, pilot, ajánlat és tényleges willingness-to-pay adatok hiányoznak.
- A teljes pain → pattern → candidate → evaluator → approval üzleti E2E külön validációt igényel.

### 3.5 Gemini/provider és költségkontroll

- A provider adapter, becsült költségfoglalás és actual-cost settlement callback kódban rendelkezésre áll.
- Élő Gemini/staging API smoke nincs igazolva; usage, grounding, timeout, 429/503 és retry valós szolgáltatói viselkedése nem bizonyított.
- A becsült foglalás és az utólagos actual-cost elszámolás önmagában nem garantál provider oldali hard capet egyetlen hívásra.
- A Gemini Search grounding query-számának konfigurálható, provider oldali korlátja nincs igazolva.
- A 24 órás/napi költségkeret teljes kikényszerítését és reservation-overrun elleni védelmet további bizonyíték szükséges alátámasztani.

### 3.6 Scheduler és autonóm üzem

- A worker one-shot futtatása és a queue lifecycle kódban létezik.
- A scheduler/ütemezett automatikus futás nincs bekapcsolva.
- A `JARVIS_COMPANY_RESEARCH_SCHEDULE_ENABLED` nem engedélyezhető ebben a munkamenetben; a worker/scheduler nem indult el.
- Többnapos, folyamatos, önálló működés, operátori pause/resume és kill-switch valós környezetű E2E-je nincs igazolva.

### 3.7 Monitoring és operáció

- Helyi Research Ops figyelmeztetések és alap analitika megvannak.
- Külső riasztás, alert history, provider latency/token/usage idősor, workflow-run monitorozás, dead-letter trend és üzleti minőségmutatók hiányosak.
- A backup/restore CI roundtrip nem helyettesíti a release-napi, friss backup és visszaállítás igazolását.

### 3.8 Auth/RLS és migrációk

- A P0-007-C role-mátrix tesztkódja és CI-bekötése a PR #38 ágán létezik.
- Nem minden teljes domain és production adatút rendelkezik friss, staging/production-szerű végponttól végpontig bizonyítékkal.
- A repository migrációs replay izolált PostgreSQL-ben fut; ez nem production migráció és nem teljes, fizetős staging Supabase.
- Production migration history eltérések auditja és a 16 repo-only migráció release-sorrendje dokumentált, de production alkalmazásuk NO-GO marad.

## 4. Tudatosan tiltott vagy emberi jóváhagyáshoz kötött működések

Ezeket nem szabad hiányzó automatikaként értelmezni.

- Outbound e-mail küldés hard-disabled; automatikus válasz és follow-up küldés nincs engedélyezve.
- Lead jóváhagyás nem jelent kapcsolatfelvételi hozzájárulást.
- Opportunity pattern validálás, SaaS-jelölt shortlist és assessment mentés emberi döntéshez kötött.
- Production deploy és migráció nem automatikus.
- Scheduler/worker folyamatos futtatása nincs bekapcsolva.
- A preview és javaslat nem ment automatikusan üzleti döntést.
- Külső szolgáltatói vagy ügyféloldali mellékhatás csak külön jóváhagyással történhet.

## 5. Következő fejlesztési sorrend

| Prioritás | Feladat | Elfogadási bizonyíték |
|---|---|---|
| P0-001 | Mobil sidebar és login véglegesítése | 320/390 px × Chromium/Firefox/WebKit teszt és friss screenshot review; valódi sidebar open/close, overlay, nincs chat-szűkülés/overflow |
| P0-004 | Release/rollback runbook | Fájlonkénti precondition/postcondition, rollback/forward-fix, release backup/restore és app-kompatibilitás |
| P0-007 | Auth/JWT/RLS és migration reconciliation | Teljes role-mátrix, CI pgTAP, migrációs eltérések bizonyítékai |
| P1 | Lead/task/CRM/inbound E2E | Egy teljes tesztelt üzleti útvonal ownerrel, follow-uppal, válasszal és outcome-mal |
| P1 | Opportunity Discovery üzleti E2E | Forrásolt pain-től emberileg validált patternig és assessmentig, valós minőségméréssel |
| P1 | Piaci validáció | Interjú, pilot, ajánlat és fizetési hajlandóság strukturált adatai |
| P2 | Provider hard budget és élő smoke | Gemini staging teszt, usage/latency/429/timeout és tényleges költségkorlát |
| P2 | Scheduler és operáció | Külön engedélyezett scheduler, kill switch, alert history és monitoring |
| P2 | Hosting/release | Igazolt host, backup/restore, production UI smoke, deploy és rollback terv |
| P3 | SaaS terméképítési pipeline | Validált opportunity-ből jóváhagyott termékterv, prototípus, backlog és külön engedélyes build/release |

## 6. Aktuális ellenőrzési korlátok és döntések

- A vizsgált branch HEAD: `cfb58d3`; PR #39 OPEN/DRAFT, merged=false. A PR #38 szintén OPEN és nincs merge-ölve.
- A `cfb58d3` HEAD JARVIS CI futása a dokumentum készítésekor még **IN_PROGRESS** volt: test és backup/restore integráció folyamatban, company-research PostgreSQL integration sikeres. A CodeQL és dependency audit checkek sikeresek ezen a commiton.
- A korábbi `a5fb73f` HEAD-en a mobil sidebar teszt mindhárom böngészőben hibázott a nem létező collapsed-control selector miatt. Ezt a selector `stExpandSidebarButton`-ra váltásával javítottuk `cfb58d3`-ban; a javítás eredményét az új CI-nek kell igazolnia.
- A korábbi CI screenshotok a login 320/390 px elrendezésének javulását mutatták; ezek nem production screenshotok.
- A korábbi 83,29% coverage a `ab799bfd` HEAD-en volt igazolva; nem szabad automatikusan a `cfb58d3` HEAD-re átörökíteni. Az új coverage artifact megvárandó.
- Production app-host nincs igazolva; production UI smoke BLOKKOLT.
- Nincs PR merge, production deploy, production DDL/DML, migration repair, GRANT/REVOKE, adatírás/törlés, fizetős staging/hosting, helyi tesztfuttatás, worker/scheduler indítás vagy e-mailküldés.
- A release döntés továbbra is **NO-GO**.

## 7. Kapcsolódó részletes dokumentumok

- [Központi projektállapot](JARVIS_PROJECT_STATE.md)
- [Release és rollback runbook](JARVIS_RELEASE_ROLLBACK_RUNBOOK.md)
- [Opportunity Engine](OPPORTUNITY_ENGINE.md)
- [CRM ügyfél-életciklus](LEAD_CUSTOMER_LIFECYCLE.md)
- [Lead e-mail workflow](LEAD_EMAIL_WORKFLOW.md)
- [Research Worker műveletek](RESEARCH_WORKER_OPERATIONS.md)
- [Intelligence Graph](INTELLIGENCE_GRAPH.md)
- [Funkcióleltár és roadmap](20261128_IMPLEMENTATION_STATUS_AND_ROADMAP.md)


## 7. 2026-11-30 – friss ellenőrzési állapot (HEAD `505845685c0a54065588da3c2773906bd66f95ab`)

### Ellenőrzött CI-területek

- Login acceptance 320/390px méreten, Chromium/Firefox/WebKit; 390px dashboard topbar és sidebar open/close ellenőrzés sikeres. A 320px dashboard topbar mérés a takarási assertionnél elbukik, ezért a 320px sidebar open/close ebben a futásban nem jutott el az ellenőrzésig. A topbar eltérés elfogadott és elhalasztott.
- CRM inbound reply SQL validációs és idempotencia suite: 14 assertiones teszt, benne blank source ID, hibás kategória, üres summary és más leadhez tartozó replay tiltása. A friss isolated PostgreSQL backup/restore job sikeres.
- Inbound email monitor retry reconciliation teszt: final audit failure utáni ismételt feldolgozás ugyanazzal a message ID-val, duplikált CRM esemény nélkül; a monitor továbbra is opt-in és outbound küldés nincs.
- Backup/restore PostgreSQL integráció és Company Research PostgreSQL integráció a 5058456 HEAD push/PR CI-jében sikeres.
- Coverage 83.30%; CodeQL és dependency audit sikeres.
- Auth/JWT/RLS role matrix, service_role és nyolc SECURITY DEFINER RPC tesztjei korábbi, külön rögzített CI bizonyítékkal rendelkeznek (cc66b42 HEAD, 42/42 SECURITY DEFINER assertion).

### Elfogadott, de nem zöld CI kivétel

A 5058456 HEAD JARVIS CI push és PR tesztjobja egyaránt FAIL: 1370 passed, 3 failed, 3 skipped. Mindhárom bukás ugyanaz a 320px-es topbar/header elhelyezési assertion Chromium, Firefox és WebKit alatt (topbar y≈28px, Streamlit header height 60px). A felhasználó ezt ideiglenes vizuális eltérésként elfogadta; jelen körben nem javítjuk. A kivétel nem változtatja meg a CI futás hivatalos FAIL állapotát.

### Mit nem igazol ez a leltár?

A CI eredmények nem bizonyítják a teljes JARVIS production működését. Továbbra is részleges/nem igazolt:
- teljes Lead → task → CRM → outcome üzleti E2E;
- élő IMAP és külső e-mail provider integráció;
- élő Gemini/provider smoke, tényleges usage és provider oldali hard cost cap;
- scheduleres folyamatos működés és külső monitoring/riasztás;
- production Auth/RLS smoke, hoston végzett browser UI smoke, tényleges deploy és rollback.

A 320px-es topbar eltérés külön, elfogadott vizuális backlogként marad. A 16 repo-only migráció production deployja, host létrehozása és release műveletek továbbra sincsenek engedélyezve.


## 8. 2026-11-30 – Lead → Task → CRM → Outcome ellenőrzés

- **CI-ben adatbázis-integrációs szinten ellenőrizve:** lead-linked task létrehozás, one-use approval, atomic/idempotent task action, outcome módosítás, task close, authenticated operator CRM stage/interakció és audit-history reconciliation.
- Új teszt: `supabase/tests/lead_task_crm_outcome_e2e.test.sql`, CI workflow-ba bekötve.
- Outcome-megőrzési javítás a repository-only `20261125160000_atomic_task_approvals_and_operations.sql` migrációban: near-limit task notes esetén is megmarad a legfrissebb outcome; korábbi outcome sor lecserélődik; multiline outcome tiltott.
- A CRM stage és interakció külön emberi lépés maradt. A task UUID jelenleg az interakció summary szövegében kapcsolja össze a task- és CRM-előzményt; külön CRM `task_id` FK még nincs.
- A `e26a3dc` HEAD-hez tartozó backup/restore és Company Research PostgreSQL integráció SUCCESS, CodeQL és dependency audit SUCCESS. A Python/AppTest/Playwright teljes test job ekkor még folyamatban volt; a coverage/overall CI státusz nem lett előre PASS-nak minősítve.
- Nem igazolt: production UI smoke, élő felhasználói üzleti E2E, strukturált task↔CRM FK, automatikus CRM stage advancement. Outbound email és scheduler továbbra is tiltott.


## 9. 2026-11-30 – Lead → Task → CRM → Outcome: friss CI és következő végrehajtási terv

**Aktuális dokumentációs HEAD:** `8effc0e10a48ad4ee7644c4954c5c82c8b5d0fcb`.  
**PR #39:** OPEN/DRAFT, nem merge-ölt. A #38/#39 merge továbbra sem része a munkának.

### 9.1 Friss ellenőrzési eredmény
- A Lead → Task → CRM → Outcome adatbázis-integrációs E2E SQL teszt bekerült a CI migration/backup-restore láncába.
- Outcome-megőrzési hiba javítva: a legutolsó `Eredmény:` sor marad, near-limit notes mellett sem vágódik le, több soros outcome elutasított.
- A legfrissebb HEAD-en a backup/restore + 41 fájlos migration replay és a Company Research PostgreSQL integration SUCCESS.
- CodeQL és dependency audit SUCCESS.
- Coverage **83.30%**, az előírt 82% fölött.
- A JARVIS CI összességében FAIL, mert a korábban elfogadott 320px topbar/header assertion Chromium/Firefox/WebKit alatt megbukik; 1371 teszt PASS, 3 FAIL, 3 SKIP. Ez a vizuális eltérés parkolópályán marad, nem része a következő funkcionális modulnak.
- CI screenshot artifact: 15 kép; ez nem production UI smoke.

### 9.2 Következő fejlesztési sorrend
1. **Opportunity Discovery belső E2E:** pain/evidence → cross-company pattern → SaaS candidate → evaluator preview → emberi review/approval → append-only assessment. Izolált PostgreSQL fixture, legalább két cég, idempotencia, deduplikáció, reader/operator/admin és user_metadata spoof negatív tesztek. Provider mockolt, nincs élő Gemini-hívás.
2. **Lead/Task/CRM owner és follow-up:** előbb owner/Auth adatmodell audit; majd jogosultság, aktív/ismeretlen user, due date, lejárt follow-up és következő belső task tesztek. CRM stage nem változik automatikusan.
3. **Inbound email → CRM offline E2E:** fake IMAP/UIDVALIDITY fixture, checkpoint/retry/idempotencia, duplicate message, unknown sender, opt-out és audit failure reconciliation. Monitor opt-in marad, outbound email nincs.
4. **Provider budget/hibakezelés:** mockolt timeout, 429/503, retry cap, usage és actual-cost reconciliation, reservation/budget fail-closed teszt. Belső becslés nem bizonyít provider oldali hard capet.
5. **Később, külön jóváhagyással:** élő provider smoke, scheduler, host, production DB migration, deploy/rollback és production UI smoke.

### 9.3 Végrehajtási és biztonsági kapuk
Minden modul külön azonosítót kap; előbb forráskód- és séma-audit, majd negatív jogosultsági/idempotencia tesztmátrix, izolált CI fixture, teljes CI/security/coverage ellenőrzés, végül dokumentációs frissítés. Helyi tesztfuttatás nincs. Nincs fizetős staging, production adatírás, scheduler/worker indítás, outbound e-mail vagy PR merge. A production/release állapot NO-GO.


## 10. 2026-11-30 – Opportunity Discovery E2E és shortlist approval gate

- Azonosító: `JARVIS-P1-003-OPP-E2E-001`.
- Javítás: az assessment adatbázis-triggerlánc most már csak `validated` pattern + `shortlisted` SaaS candidate esetén enged assessment mentést. Draft/under_review/rejected jelölt nem kaphat jóváhagyott értékelést. A SECURITY DEFINER guard `FOR SHARE` zárolással sorosítja az assessmentet a párhuzamos review státuszváltásokkal.
- A pattern review és SaaS review továbbra is emberi döntés; a discovery csak candidate/draft rekordot hoz létre.
- Új SQL E2E: `supabase/tests/opportunity_discovery_e2e.test.sql` (18 assertion), két külön cég source-backed pain adataival, role-spoof negatív esetekkel, pattern review, SaaS review, shortlist és assessment mentés.
- Új Python composed E2E: `tests/test_opportunity_discovery_e2e.py`, valós discovery/evaluator függvények fake DB és mock provider mellett; idempotencia, shortlist gate és nem perzisztáló preview.
- A meglévő approval SQL teszt 15 assertionre bővült.
- CI eredmény a `cc9c33c` HEAD-en: SQL E2E 18/18 és approval matrix 15/15 PASS; backup/restore + migration replay és Company Research PostgreSQL integration SUCCESS; CodeQL és dependency audit SUCCESS. Python/AppTest/Playwright: 1372 PASS, 3 SKIP, 3 FAIL, 83.30% coverage. A három bukás kizárólag a korábban parkolópályára tett 320px topbar vizuális assertion; az új Opportunity composed Python E2E a sikeres tesztek között van. A teljes JARVIS CI emiatt FAIL, nem release-ready.
- Nem igazolt: élő provider, valós fizetési hajlandóság, ügyfélinterjú/pilot, production DB, production UI és deploy. A teljes release továbbra is NO-GO.


## 11. Opportunity ügyfélvalidáció – módszertan dokumentálva, implementáció nyitott

- `docs/OPPORTUNITY_CUSTOMER_VALIDATION_PLAYBOOK.md` rögzíti a desk research, problem interview, solution validation, WTP, LOI, paid pilot és repeatability bizonyítéki szintjeit.
- Külön kezeli a nyilvános forrásbizonyítékot és a first-party ügyfélinterjú / kereskedelmi bizonyítékot.
- Meghatározza az interjúk rögzítési minimumát, a W0–W5 fizetési hajlandóság létrát, a pilot elfogadási kaput, az előre rögzítendő validációs küszöböket és az adatminimalizálási elveket.
- **Állapot:** dokumentált módszertan; nincs még validation adatmodell, dashboard tab, ügyféladat vagy valós pilot. Ezek külön fejlesztési és felhasználói tevékenységet igényelnek.


## 12. Opportunity ügyfélvalidáció – részleges implementáció

- Elkészült `opportunity_customer_validation.py`: interjú-, W0–W5 kereskedelmi jel- és pilot gate domain validáció.
- Elkészült `tests/test_opportunity_customer_validation.py`: célzott pytest a dátum, kötelező probléma-bizonyíték, recording consent, WTP bizonyíték, currency/amount és pilot KPI/approval feltételekre.
- A 2026-11-30 `JARVIS-P1-005-CUSTOMER-VALIDATION-002` javítás szigorította a teljes ISO dátum ellenőrzést, a recording flag boolean típusát, és kizárja a cent alatti összegek nullára kerekítését. Regressziós tesztek lefedik ezeket.
- Opportunity Center új „Ügyfélvalidáció” tabja a tervezett táblákat olvassa és hiányzó schema esetén read-only, egyértelmű státuszt mutat.
- `docs/OPPORTUNITY_CUSTOMER_VALIDATION_SCHEMA.md` rögzíti az öt táblás adatmodellt és az egyetlen admin fiókra szabott RLS/RPC jogosultsági tervet.
- **Legutóbbi korábbi CI a `69ae4ad` HEAD-en:** CodeQL és dependency audit SUCCESS; backup/restore és Company Research PostgreSQL integration SUCCESS; Python/AppTest/Playwright 1385 PASS, 3 SKIP, 3 FAIL, coverage 83.09%. A három hiba kizárólag a korábban parkolt 320 px topbar assertion Chromium/Firefox/WebKit alatt; emiatt a teljes CI FAIL.
- **Új CI a `a00420f` kód-/teszt HEAD-en:** JARVIS CI, CodeQL és dependency audit elindult; végső státuszukat a legfrissebb HEAD-re még ellenőrizni kell.
- **Nem kész:** SQL migration, RLS, RPC, append-only DB eventek, admin adatfelvitel és PostgreSQL E2E. A Supabase CLI `migration new` parancs nem volt elérhető a GitHub-only környezetben, ezért SQL migrációt nem improvizáltunk. Production DB nem változott.
