> **Frissítés – 2026-12-03:** az alábbi korábbi szerepkörös leírások történeti állapotot rögzítenek. A jelenlegi JARVIS-modellben nincs alkalmazásszerepkör: minden megerősített, hitelesített Auth-felhasználó ugyanazt a JARVIS-funkciókészletet kapja. Az Auth session, `auth.uid()` actor/principal-kötés, RLS, explicit jóváhagyás, append-only audit és a backend-only `service_role` határ megmarad. A szerepkörmentes migráció tranzakciós próbája sikeres volt, de vissza lett görgetve; production alkalmazás még nem történt.

# JARVIS – teljes, aktuális rendszerkézikönyv

**Frissítve:** 2026-12-03 (coverage/CI állapotkiegészítés)  
**Korábbi teljes pytesttel ellenőrzött main commit:** `55356e177b54cb7f49b3adc6551fc52a4c63d450`  
**Legutóbbi tesztjavító main commit:** `21549148779152992e4aa614bb46abdaed0408ec`  
**Aktuális dokumentációs állapot:** `main` ág  
**Elsődleges állapotnapló:** [JARVIS_CURRENT_PROGRESS_2026-12-03.md](JARVIS_CURRENT_PROGRESS_2026-12-03.md)

> **2026-12-03 coverage/CI kiegészítés:** a 2026-12-02-i teljes CI pytest naplója 81,90% coverage-t mutatott a 82,00%-os kötelező küszöb mellett; a tesztlog hibát jelzett, miközben a workflow összesített státusza success volt. A célzott edge-case tesztek bekerültek; a 7c92957 provider-tesztje 110 sikeres és 1 hibás teszttel zárult (hiányzó lokális `client` változó); a javítás a 2154914 commitban szerepel, amelynek provider és teljes CI futásai a legutóbbi ellenőrzéskor folyamatban voltak. A coverage-kapu teljesülése és a pytest hibakódjának helyes CI-propagációja még nincs lezárva. Részletek: [2026-12-03-i fejlesztési napló](JARVIS_CURRENT_PROGRESS_2026-12-03.md).
>
> **Állapotfrissítés:** ez a rendszerkézikönyv korábbi pillanatfelvételből indult. A production migrációk, a mainre merge-ölt fejlesztések és a rollback-only smoke tesztek legfrissebb állapotát az elsődleges állapotnapló tartalmazza. A GitHub mainre merge-elés nem jelent hosting deployt; a hosting, a worker/scheduler és a kimenő e-mail továbbra sincs aktiválva.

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

- A JARVIS fejlesztése közvetlenül a `main` ágon történik.
- A legutóbb teljesen tesztelt kódcommit: `55356e177b54cb7f49b3adc6551fc52a4c63d450`.
- A teljes Python tesztcsomag ezen a kódállapoton: **1563 passed, 3 skipped**.
- A production Supabase migrációs naplója 48 alkalmazott migrációt tartalmaz; a két Task/Lead írási jogosultság-szűkítő migráció is alkalmazva és ellenőrizve.
- A production adatbázis RPC és jogosultsági smoke tesztjei rollbackkel futottak; a részletes eredményeket az elsődleges állapotnapló rögzíti.

### Release-korlátok

- Nincs hosting deploy vagy saját webcím.
- Nincs elindított worker, scheduler vagy automatikus kutatási ciklus.
- Nincs outbound e-mail-küldés.
- A Codespaces preview a fejlesztési ellenőrzésre szolgál; a felhasználó maga végzi a felület vizuális ellenőrzését.
- A valós Supabase Auth-felhasználóval végzett teljes bejelentkezési teszt még hiányzik.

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
- Élő Gemini/provider smoke még nincs lefuttatva. A kézi, egyetlen kéréses, adatbázis-írás nélküli futtatás elő van készítve a `company_research_provider_smoke.py` és a [kézi GitHub Actions workflow](../.github/workflows/company-research-provider-smoke.yml) segítségével.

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
- A worker pause/resume és a napi költségkorlát production DB-ben alkalmazott biztonsági kapuk.
- A production worker-control állapot jelenleg nincs szüneteltetve, de workert vagy schedulert nem indítottunk; a folyamatos kutatás nincs aktiválva.
- A production queue/snapshot/worker-ops migrációk a 48-as ledger részei.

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
- A production Opportunity-séma és review/assessment objektumok a 48 migrációs ledgerben szerepelnek. A 2026-12-02-i rollback-only production E2E-ben a két cégből származó pain → pattern review → SaaS shortlist → assessment útvonal sikeres volt; minden tesztadat visszagörgetve. Productionben jelenleg 0 snapshot, 0 pain, 0 pattern, 0 SaaS-jelölt és 0 assessment rekord van, ezért valós üzleti adatokkal végzett kutatási folyamat még nincs igazolva.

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

**Main állapot:** verziózott helyesbítés és memória-előzmény (a `20261202113000_versioned_jarvis_memory` migráció a production ledgerben is szerepel):
- `Frissítsd a memóriát: [régi emlék egyedi szövege] => [új emlék]`
- `Mutasd a memória történetét`
- A régi rekord inaktívvá válik, de megmarad; az új rekord `supersedes_id` mezővel hivatkozik rá.
- A normál visszakeresés csak aktív emlékeket ad.
- Két vagy több érdemi tokenből álló, teljes egyezést követel; hiányzó vagy többértelmű találatnál nem ír.
- Az adatbázis-módosítás egy tranzakciós, SECURITY INVOKER RPC-n keresztül történik; admin/operator szerepkör szükséges.
- A migráció: `20261202113000_versioned_jarvis_memory.sql`; a main része és a production migrációs naplóban is szerepel.
- A funkció kódbeli és sémabeli jelenléte nem jelenti azt, hogy hosting deploy vagy folyamatos háttérfolyamat történt.

### 3.11 Analitika, briefing, audit és adatminőség

- Napi briefing és follow-up queue jellegű összefoglalók.
- Vezetői és operatív analitika.
- Audit események és adminisztratív áttekintés.
- Data Quality Guardian és diagnosztikai elemek.
- A confidence/benchmark jellegű mutatók csak a megfelelő forrásadatokkal értelmezhetők; a nyers rangsorpont nem kalibrált valószínűség.

### 3.12 Rendszervezérlő és automatizálási kapcsolók

A Rendszervezérlő oldal a main része. A production adatbázisban öt DB-alapú automatizmus-kapcsoló van, mind az öt kikapcsolt állapotban:
1. `company_research_schedule` – automatikus cégkutatás
2. `email_inbox_monitor` – bejövő e-mail figyelése
3. `daily_briefing` – napi briefing
4. `proactive_monitor` – proaktív monitorozás
5. `global_lead_research` – globális cégkutatás

A kapcsolók admin/operator jogosultsággal, kötelező indoklással és auditnaplóval módosíthatók. Hiányzó rekord vagy DB-hiba esetén fail-closed viselkedés érvényesül. A kapcsolók jelenleg mind false értékűek; a módosításuk önmagában nem indít azonnali munkát. A worker pause/resume és a napi budget ettől független kapu. Kimenő e-mail nincs engedélyezve.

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
| `audit_access.py`, `data_quality_guardian.py` | Audit és adatminőség |
| `company_research_ops_dashboard.py` | Kutatási worker operációs nézet |
| `automation_control.py` | Mainen lévő DB-alapú automatizmus-kapuk |

A fájllista funkcionális térkép, nem teljes importgráf. A pontos implementációhoz mindig az adott commit forráskódját és migrációit kell megvizsgálni.

## 5. Adatbiztonság és jogosultságok

- Auth/RLS útvonalon minden megerősített, hitelesített felhasználó azonos JARVIS-hozzáférést kap; nincs alkalmazásszerepkör.
- A művelet-végrehajtás továbbra is külön, kifejezett emberi jóváhagyáshoz és adott esetben kötelező indokláshoz kötött.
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

A pontos mezőket, elfogadott kifejezéseket és jóváhagyási folyamatot a [JARVIS_COMMAND_GUIDE.md](JARVIS_COMMAND_GUIDE.md) részletezi. A verziózott memória-helyesbítés és memória-előzmény parancsai a main részei; a migráció productionben is alkalmazva van.

## 8. Működtetési és release-korlátok

Jelenlegi dokumentált határ:
- JARVIS alkalmazás production hosting/deploy nincs igazolva.
- A production Supabase migrációs ledger 48 alkalmazott migrációt tartalmaz, beleértve a worker-ops, automatizmus-kapuk, verziózott memória és jogosultsági migrációkat.
- Nincs hosting deploy vagy saját webcím.
- Nincs elindított worker, scheduler vagy automatikus kutatási ciklus.
- A kézi, egyetlen Gemini/Google Search provider smoke elő van készítve, de még nincs lefuttatva; nem ír adatbázist.
- A teljes Auth-útvonalat valódi bejelentkezett Supabase felhasználóval még nem teszteltük.
- Kimenő e-mail és automatikus válasz tiltott.
- PR merge, production DB módosítás, secret/variable módosítás, deploy, worker indítás és külső e-mail külön, konkrét jóváhagyást igényel.
- CI siker kizárólag az adott commit izolált tesztjeit igazolja.

## 9. Következő prioritások

1. **Élő provider smoke:** a kézi, egyetlen kéréses Gemini/Google Search futás elindítása, grounding és tényleges költség ellenőrzése.
2. **Cégkutatás és mentés összekötése:** a provider-válasz után a dossier snapshot, pain hipotézis és market-pattern discovery adatútvonalának igazolása; a DB-oldali rollback-only teszt már sikeres.
3. **Hitelesített alkalmazásfolyamat:** valódi Supabase Auth felhasználó JWT-jével ellenőrizni a lead/task/review műveleteket.
4. **Opportunity minőség:** a forrásolt mintázatok és SaaS-jelöltek emberi review-ja, később valós ügyfél-visszajelzéssel és fizetési hajlandósággal.
5. **Hosting és mobilalkalmazás:** csak a funkcionális stabilizálás lezárása után, külön release-döntéssel.
6. **Scheduler és automatikus kutatás:** külön jóváhagyás, költségkorlát és monitoring után; most nincs aktiválva.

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


## Éles szerepkörmentes átállás – 2026-12-04

A Supabase production migrációs naplója már tartalmazza a `20261204104009 / remove_jarvis_application_roles` bejegyzést. Ez a production adatbázison rögzített alkalmazást jelzi; a repository migrációs fájlja `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A két verzióazonosító eltér, ezért a dokumentáció külön jelzi a naplóban szereplő production verziót, és nem állítja, hogy a repository fájl verziószáma azonos a naplóbejegyzéssel.

**2026-12-04-i read-only production ellenőrzés:** 64 public RLS-policy; közülük 0 tartalmaz `app_metadata` szerepkörfeltételt; 0 public táblánál hiányzik az RLS; 0 public/private függvényben maradt `app_metadata`-hivatkozás. A `private.assert_task_approval_principal()` és a `public.list_crm_assignable_users()` függvények léteznek. A Supabase platform-szerepkörök (`anon`, `authenticated`, `service_role`, `supabase_read_only_user`, `pg_read_all_data`, `pg_monitor`) megmaradtak.

Az Auth-session, az `auth.uid()`-alapú principal/actor-kötés, az RLS, az egyszer használatos jóváhagyási tokenek, az audit és a service-role szerveroldali elkülönítése továbbra is biztonsági követelmény. Ez a szerepkörmentesítés nem jelent anon hozzáférést vagy hitelesítés nélküli globális hozzáférést.

**Rollout-határ:** a fenti adatbázis-ellenőrzés read-only volt. E dokumentálási körben nem történt új migráció-alkalmazás, deploy, worker/scheduler indítás, e-mail-küldés, üzleti adatírás vagy CI-futtatás. A korábbi kódmódosítások a GitHub `main` ágán maradnak; az utolsó ellenőrzött repository commit továbbra is `0a207124579ee2d3333f6b6c37d05cee3275652d`.


## UI-frissítés – Claude prototípus integráció

A feltöltött Claude UI-prototípus vizuális irányából bekerült a sötét/világos téma kapcsoló, valamint a forrásolt tények (kék), üzleti hipotézisek (borostyán, szaggatott) és AI-értékelések (lila) eltérő, szemantikus jelölése. A meglévő Streamlit oldalak és biztonsági/adatkezelési útvonalak maradtak az alapok; a prototípus fiktív adatai és demó-gombjai nem kerültek át. Részletek: [Claude UI integrációs napló](docs/JARVIS_CLAUDE_UI_INTEGRATION_2026-12-04.md). A változtatásokhoz tesztek készültek, de ebben a körben nem futott pytest vagy CI, production deploy sem történt.
