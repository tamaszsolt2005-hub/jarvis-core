> **2026-12-02 – AKTUÁLIS FELÜLÍRÓ ÁLLAPOT:** a repo/PR/CI állapot és a P0–P3 végrehajtási sorrend elsődleges forrása a [2026-12-02 dokumentációs audit és végrehajtási alap](20261202_DOCUMENTATION_AUDIT_AND_EXECUTION_BASELINE.md). PR #48/#52/#53/#55 merge-ölt; PR #61 és #62 nyitott, a #62 a #61 branch-re épül. A #62 korábbi CI-futásában a két PostgreSQL integrációs job sikeres, a fő tesztjob még futott; az újabb dokumentációs commitok CI-eredményét külön ellenőrizni kell. Az alábbi korábbi PR/CI pillanatképek történetiek, nem aktuális státuszok.\n\n# JARVIS – teljes, aktuális rendszerkézikönyv

**Frissítve:** 2026-12-02  
**Alap:** `main` HEAD `434087ae0f7e152fdb04966bcc3f6ca43bdc9e9f`  
**Dokumentációs ág:** `docs/jarvis-complete-documentation-2026-12-02`  
**Kapcsolódó fejlesztési PR-ek:** [#53 Rendszervezérlő](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/53), [#55 verziózott memória](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/55)

> Ez a dokumentum a jelenlegi kódállapotot és a külön fejlesztési ágakon lévő, még be nem olvasztott funkciókat szétválasztja. A `main`-be merge-ölt kód, egy nyitott PR, a CI-ben ellenőrzött kód és a productionben aktív szolgáltatás nem ugyanaz. A PR-ekben szereplő funkciók nem tekinthetők a main részének.

## 1. Vezetői összefoglaló

A JARVIS egy magyar nyelvű, Streamlit-alapú B2B üzleti intelligencia-munkatér. Nem pusztán chat: a célja a vállalatok nyilvános információinak kutatása, forrásolt cégdossziék összeállítása, üzleti problémák feltárása, több cégen átívelő mintázatok felismerése, majd bizonyítékokra épülő SaaS-lehetőségek rangsorolása. A CRM, feladatkezelés, e-mail-feldolgozás, briefing, analitika és audit ezt a kutatási folyamatot támogatja.

**A fő üzleti rétegek a kódban már léteznek.** A legfontosabb hátralék a biztonságos és ellenőrzött teljes end-to-end üzembe állítás: valós szolgáltatói/staging smoke, production sémával és jogosultságokkal való egyeztetés, ütemezés és hosting, valós üzleti eredményekből származó kalibráció.

### Bizonyítékszintek

| Szint | Mit jelent | Mit nem jelent |
|---|---|---|
| Kódban implementált | A forráskód tartalmazza a funkciót | Nem bizonyítja, hogy fut productionben |
| CI-ben ellenőrzött | Az adott commit tesztjei izolált környezetben lefutottak | Nem bizonyít élő provider- vagy production működést |
| Staging/élő integrációval igazolt | Valós, elkülönített szolgáltatói környezetben tesztelt | Nem jelent automatikus production aktiválást |
| Productionben aktív | Éles környezetben telepített és engedélyezett | Csak külön ellenőrzött release után állítható |

## 2. Repository- és release-állapot

### Main

- A legutóbb ellenőrzött `main` HEAD: `434087ae0f7e152fdb04966bcc3f6ca43bdc9e9f`.
- [PR #52](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/52) merge-ölve: prémium dashboard/home, közös vizuális rendszer, dosszié-bizonyítékok és SaaS-ajánlati UI.
- A PR #52 merge nem jelent hosting deployt.
- A main jelenlegi fájltartalmában a PR #55 memória-verziózás migrációja és pgTAP tesztje nem szerepel.

### Nyitott fejlesztések – nem main

| PR | Állapot | Tartalom | Release-korlát |
|---|---|---|---|
| [#53](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/53) | Open, Draft, nem merge-ölt; legutóbbi ellenőrzéskor mergeable=false | DB-alapú Rendszervezérlő, öt automatizmus-kapcsoló, audit, worker-vezérlés | Main alapja elavult; újra kell alapozni/ütközéseket rendezni, friss CI kell |
| [#55](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/55) | Open, Draft, mergeable=true; nem merge-ölt | Verziózott, auditálható memória-helyesbítés | A migráció csak a PR ágban van; production DB-re nincs alkalmazva |

A PR #53 legutóbb olvasott headje: `07f398a77b6808c161341188c420890ba0bcac8a`; base SHA-ja `56c692719e67ec8106bbde0d0c60fe5cb3f827a1`, ezért a jelenlegi mainhez képest újraellenőrzés szükséges. A PR #55 headje: `f8ccc511414c41c7a775d7a6e90d8325e4bf9a88`, base SHA-ja a jelenlegi main `434087a...`.

**Nincs jóváhagyott production deploy, production migráció, worker/scheduler aktiválás vagy outbound e-mail küldés.** Ezeket ez a dokumentációs munka sem hajtja végre.

## 3. Funkcionális térkép

### 3.1 Dashboard és chat

- Streamlit-alapú, magyar nyelvű üzleti munkatér.
- A PR #52-ben merge-ölt új dashboard-home KPI-kat, friss kutatási elemeket, lehetőség-kontextust és modulcsoportokat jelenít meg.
- A közös vizuális réteg egységesíti a munkaterületek tipográfiáját, kártyáit, állapotjelzéseit, mobil-elrendezését és csökkentett animációját.
- A chat kontextushoz üzleti memória és a releváns üzleti adatok kerülhetnek be.
- A dashboard UI nem azonos a nyilvános, telepített szolgáltatással; jelenleg nincs igazolt production app-host.

### 3.2 Cégfelderítés és kutatás

- A `global_lead_research.py` nyilvános, grounding-alapú cégfelderítést támogat.
- A kutatási folyamat strukturált vállalati tényeket és forráshivatkozásokat dolgoz fel.
- A domain- és URL-ellenőrzés célja, hogy a dossziéba csak ellenőrizhető forrás kerüljön.
- A kutatás nem jelent kapcsolatfelvételi engedélyt, és önmagában nem küld e-mailt.
- Élő Gemini/provider smoke és folyamatos production kutatás nincs e dokumentum alapján igazolva.

### 3.3 Cégdosszié és kutatási előzmények

- Strukturált vállalati profil, tények, döntéshozói kontextus és források.
- Snapshot UUID, időbélyeg, schema version és SHA-256 tartalomlenyomat.
- Append-only kutatási előzmény és frissességi ellenőrzés.
- A PR #52 a dossziéban forrásrészletet, bizonyítéktípust, megfigyelési időt és eredeti URL-t is megjelenít.
- A snapshot-táblák jogosultsági modellje külön ellenőrzést igényel; az alkalmazás Auth útvonala fail-closed módon működik, ha a szükséges jogosultság nem áll rendelkezésre.

### 3.4 Kutatási worker és költségvédelem

- Queue/job lifecycle: claim, lease, heartbeat, retry és dead-letter állapotok.
- A provider → dossier → snapshot → lead adatútvonalat a kutatási execution/runtime modulok kapcsolják össze.
- Idempotencia és tranzakciós költségfoglalás/elszámolás kódbeli elemei léteznek.
- A worker pause/resume és a napi költségkorlát külön biztonsági kapuk.
- A kód megléte nem bizonyítja a scheduler folyamatos futását; nincs jóváhagyott worker-aktiválás.

### 3.5 Lead scoring és emberi review

- Kutatási prioritás és lead scoring a rendelkezésre álló adatok alapján.
- A Lead Review felületen jóváhagyás, elutasítás és indoklás kezelhető.
- A pontszámok rangsorolási/értékelési jelek; nem automatikusan vásárlási valószínűségek.
- Hiányzó bizonyíték vagy score-dimenzió esetén a rendszer nem kezelheti a hiányt bizonyított pozitív értékként.
- A jóváhagyás nem jelent marketing-hozzájárulást.

### 3.6 Opportunity Engine és SaaS-ajánlás

- Cégspecifikus, forráshoz kötött üzleti problémahipotézisek.
- Több vállalatnál ismétlődő problémákból piaci mintázatok.
- SaaS-jelöltek, bizonyítékhoz kötött hatdimenziós értékelés és emberi review.
- A hat dimenzió: probléma bizonyítottsága, üzleti érték, fizetési hajlandóság, megvalósíthatóság, újraértékesíthetőség és kockázat.
- A fizetési hajlandóság nem következtethető ki pusztán AI-becslésből; valós ügyfélinterjú vagy más hiteles piaci bizonyíték kell.
- Az Opportunity Evidence Audit és Intelligence Graph a forráslánc olvashatóságát segíti.
- Az assessment preview önmagában nem ment; az érdemi döntés emberi jóváhagyáshoz kötött.
- A PR-ekben lévő újabb migrációk productionre nincsenek alkalmazva.

### 3.7 Task Engine és jóváhagyás

- Chatből előkészíthető feladatművelet.
- A feladat létrehozása/módosítása/lezárása jóváhagyási kapun keresztül történik.
- A javaslat és az adatbázis-módosítás külön lépés.
- Függő jóváhagyás nélkül a jóváhagyó kifejezés nem indít műveletet.
- A feladat- és CRM-folyamatok teljes production E2E-je külön validálandó.

### 3.8 CRM és ügyfél-életciklus

- Jóváhagyott leadek kézzel követhető ügyfél-életciklusa.
- Státuszok, interakciós napló, következő teendő és határidő.
- Append-only esemény- és döntési előzmények.
- A CRM nem küld automatikusan levelet, és nem válaszol az ügyfélnek.

### 3.9 E-mail központ

- E-mail-piszkozatok, stílusprofil, bejövő válaszok és suppression/opt-out kezelésének kódbeli elemei.
- A bejövő levelek feldolgozása nem ad engedélyt automatikus válaszra.
- **Kimenő e-mailküldés és automatikus válasz jelenleg tiltott.**
- A nyilvános e-mail-cím nem jelent marketing-hozzájárulást.

### 3.10 Üzleti memória

**Main állapot:** explicit mentés, listázás és felejtés a `jarvis_memory.py` funkcióin keresztül; a dashboard a releváns aktív emlékeket a chat kontextusába illesztheti. Az emlékek érzékeny adatainak kizárása és a felhasználói explicit parancs alapelve fontos.

**PR #55 – még nem main:** verziózott helyesbítés és memória-előzmény:
- `Frissítsd a memóriát: [régi emlék egyedi szövege] => [új emlék]`
- `Mutasd a memória történetét`
- A régi rekord inaktívvá válik, de megmarad; az új rekord `supersedes_id` mezővel hivatkozik rá.
- A normál visszakeresés csak aktív emlékeket ad.
- Két vagy több érdemi tokenből álló, teljes egyezést követel; hiányzó vagy többértelmű találatnál nem ír.
- Az adatbázis-módosítás egy tranzakciós, SECURITY INVOKER RPC-n keresztül történik; admin/operator szerepkör szükséges.
- A migráció: `20261202113000_versioned_jarvis_memory.sql`; kizárólag a PR #55 branch része, productionre nem futott le.
- A funkciót addig nem szabad mainben elérhetőként dokumentálni, amíg PR #55 nincs merge-ölve és a migráció nincs biztonságosan rolloutolva.

### 3.11 Analitika, briefing, audit és adatminőség

- Napi briefing és follow-up queue jellegű összefoglalók.
- Vezetői és operatív analitika.
- Audit események és adminisztratív áttekintés.
- Data Quality Guardian és diagnosztikai elemek.
- A confidence/benchmark jellegű mutatók csak a megfelelő forrásadatokkal értelmezhetők; a nyers rangsorpont nem kalibrált valószínűség.

### 3.12 Rendszervezérlő – PR #53

A PR #53 egy külön Rendszervezérlő oldalt ad hozzá, de még nyitott Draft PR, nem része a mainnek. A tervezett öt DB-alapú automatizmus-kapcsoló:
1. `company_research_schedule` – automatikus cégkutatás
2. `email_inbox_monitor` – bejövő e-mail figyelése
3. `daily_briefing` – napi briefing
4. `proactive_monitor` – proaktív monitorozás
5. `global_lead_research` – globális cégkutatás

A kapcsolók admin/operator jogosultsággal, kötelező indoklással és auditnaplóval módosíthatók. Hiányzó rekord vagy DB-hiba esetén fail-closed viselkedés a cél. A kapcsoló mentése nem indít azonnali munkát; a következő workflow-futásnál érvényesül. A worker pause/resume és a napi budget ettől független kapu. A PR #53 nem engedélyezi a kimenő e-mailt.

## 4. Fő architektúra és modulok

| Fájl/modul | Felelősség |
|---|---|
| `dashboard.py` | Streamlit UI, chat, auth, routing és oldalak összekötése |
| `jarvis_home_dashboard.py` | Dashboard kezdőlap |
| `jarvis_visual_system.py` | Közös UI/visual system |
| `global_lead_research.py` | Nyilvános céges kutatás |
| `company_dossier.py` | Strukturált dosszié és forrásvalidáció |
| `company_research_store.py` | Snapshot mentés és előzmény |
| `company_research_worker.py` | Queue worker lifecycle |
| `company_research_execution.py` | Provider és üzleti mentési útvonal |
| `company_research_runtime.py` | Explicit worker runtime |
| `company_research_policy.py` | Kutatás-frissítési jogosultsági döntések |
| `company_research_refresh_planner.py` | Read-only frissítési prioritás |
| `lead_scoring.py`, `intelligent_lead_scoring.py`, `scoring_core.py` | Lead rangsorolás és scoring |
| `lead_review_dashboard.py` | Lead review és SaaS-ajánlati felület |
| `task_actions.py`, `lead_workflow.py` | Jóváhagyásos feladatműveletek |
| `lead_customer_dashboard.py` | CRM/ügyfél-életciklus |
| `lead_email_dashboard.py`, `email_utils.py` | E-mail központ és küldési biztonsági kapu |
| `jarvis_memory.py` | Explicit üzleti memória |
| `opportunity_models.py`, `opportunity_evaluator.py` | Opportunity scoring és evaluator |
| `market_pattern_discovery.py` | Cross-company pattern discovery |
| `intelligence_engine.py`, `intelligence_graph.py` | Evidence/provenance és gráf |
| `daily_briefing.py`, `jarvis_analytics.py` | Briefing és analitika |
| `audit_admin.py`, `data_quality_guardian.py` | Audit és adatminőség |
| `company_research_ops_dashboard.py` | Kutatási worker operációs nézet |
| `automation_control.py` | PR #53 DB-alapú automatizmus-kapuk; nem main |

A fájllista funkcionális térkép, nem teljes importgráf. A pontos implementációhoz mindig az adott commit forráskódját és migrációit kell megvizsgálni.

## 5. Adatbiztonság és jogosultságok

- Auth/RLS útvonalon a felhasználói jogosultságot a hitelesített session és a trusted `app_metadata.role` határozza meg.
- Az admin/operator műveletek explicit engedélyhez és adott esetben kötelező indokláshoz kötöttek.
- A service-role kulcs szerveroldali titok; nem kerülhet a Streamlit kliensbe, dokumentációba vagy chatbe.
- A CI titkokat nem szabad logolni vagy commitolni.
- A hiányzó auth, hiányzó DB-állapot vagy DB-hiba biztonságkritikus útvonalon fail-closed működést igényel.
- Az audit és döntési előzmények append-only jellege megőrzi a visszakövethetőséget.
- A nyilvános kutatás és a CRM-adat nem jelent consentet vagy outreach engedélyt.

## 6. Helyi fejlesztői indítás

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run dashboard.py --server.port 8501
```

Linux/macOS:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run dashboard.py --server.port 8501
```

Tesztfüggőségek és tesztek:

```bash
python -m pip install -r requirements-test.txt
python -m compileall -q .
python -m pytest -q
```

A dashboardhoz szükséges környezeti változókat és titkokat helyben, biztonságos secret store-ból kell megadni. Jelszót, API-kulcsot vagy service-role kulcsot ne másolj dokumentumba vagy chatbe. A Python verziót a CI konfigurációjával kell egyeztetni; a korábbi CI alap Python 3.11-et használt.

## 7. Támogatott chat-parancsok

A parser és az aktuális main kód alapján a fő parancscsoportok:

- **Memória mentése:** `Jegyezd meg: [üzleti preferencia vagy tanulság]`
- **Memória listázása:** `Mutasd a memóriát` / `Mit jegyeztél meg?`
- **Memória elfelejtése:** `Felejtsd el: [egyedi emlék]`
- **Feladat létrehozása:** `Hozz létre feladat: [cím]`
- **Feladat módosítása:** `Módosítsd a feladatot: [UUID]; prioritás=high; határidő=ÉÉÉÉ-HH-NN`
- **Feladat lezárása:** `Zárd le a feladatot: [UUID]`
- **Cégkutatás:** természetes nyelvű, egyértelmű kutatási kérés; a pontos parserfeltételeket a [parancs kalauz](JARVIS_COMMAND_GUIDE.md) tartalmazza.
- **Analitika/briefing:** természetes nyelvű kérés a vezetői vagy napi összefoglalóhoz.

A pontos mezőket, elfogadott kifejezéseket és jóváhagyási folyamatot a [JARVIS_COMMAND_GUIDE.md](JARVIS_COMMAND_GUIDE.md) részletezi. A PR #55 új memória-helyesbítő és előzmény-parancsai még nem main funkciók.

## 8. Működtetési és release-korlátok

Jelenlegi dokumentált határ:
- JARVIS alkalmazás production hosting/deploy nincs igazolva.
- Production Supabase migrációt nem szabad automatikusan alkalmazottnak tekinteni.
- A PR #55 és #53 migrációi csak a saját feature águkban találhatók.
- Nincs jóváhagyott scheduler/worker aktiválás.
- Kimenő e-mail és automatikus válasz tiltott.
- PR merge, production DB módosítás, secret/variable módosítás, deploy, worker indítás és külső e-mail külön, konkrét jóváhagyást igényel.
- CI siker kizárólag az adott commit izolált tesztjeit igazolja.

## 9. Következő prioritások

1. **PR #53 újraalapozása és felülvizsgálata:** a mainhez képesti base/head eltérés rendezése, migráció és CI újbóli ellenőrzése.
2. **PR #55 teljes CI lezárása és kódreview:** verziózott memória parser, RPC, RLS és migráció idempotencia.
3. **Dokumentáció és migrációs sorrend összehangolása:** main vs feature PR külön kezelése.
4. **Staging Auth/JWT/RLS smoke:** kizárólag elkülönített környezetben.
5. **Valós end-to-end üzleti folyamat:** cégkutatás → dosszié → pain → cross-company pattern → SaaS-jelölt → emberi döntés.
6. **Külső szolgáltatói smoke és költségmérés:** Gemini/grounding, retry, usage és költség.
7. **Üzemeltetés:** hosting, scheduler, riasztás, backup/restore runbook – csak külön release-döntéssel.
8. **Valós ügyfél-visszajelzés és kalibráció:** fizetési hajlandóság, konverzió és döntési minőség mérésével.

## 10. Kapcsolódó dokumentumok

- [JARVIS architektúra és adatfolyamok](JARVIS_DOCUMENTATION.md)
- [JARVIS parancs kalauz](JARVIS_COMMAND_GUIDE.md)
- [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md)
- [Implementált és részleges képességek](JARVIS_IMPLEMENTED_AND_PARTIAL_CAPABILITIES.md)
- [Opportunity Engine](OPPORTUNITY_ENGINE.md)
- [Intelligence Graph](INTELLIGENCE_GRAPH.md)
- [Release gate-ek](REMAINING_WORK_AND_RELEASE_GATES.md)
- [PR #52 – dashboard](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/52)
- [PR #53 – Rendszervezérlő](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/53)
- [PR #55 – memória-verziózás](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/55)
