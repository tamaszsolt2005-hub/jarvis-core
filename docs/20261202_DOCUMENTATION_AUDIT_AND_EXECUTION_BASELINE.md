> **Dokumentációs frissítés – 2026-12-02 15:20 UTC:** az audit során a funkciókód áttekintésének alapja a `6a612875e33df7823aa368803df1754c4804c7df` volt. Ezt követően dokumentációs hivatkozás- és státuszfrissítések készültek; a jelenlegi branch HEAD `f36dd572beb311d192a43290bfbf002a6cf0b0de`. Az új HEAD CI-je elindult (`46913360053`, PR esemény; `46913354628`, push esemény), mindkettő a lekérdezéskor pending/queued volt. Az alábbi korábbi CI állapotot az akkori HEAD pillanatképeként kell értelmezni.\n\n# JARVIS – dokumentációs audit és aktuális végrehajtási alap
**Dátum:** 2026-12-02  
**Vizsgált repository:** `tamaszsolt2005-hub/jarvis-core`  
**Vizsgált branch / HEAD:** `feature/security-evidence-market-monitoring-2026-12-02` / `6a612875e33df7823aa368803df1754c4804c7df`  
**Main HEAD:** `52ba89ce76b5e17ca77a8e98971e78eb9c122756`

> Ez a dokumentum a 2026-12-02-i audit pillanatképe. Újabb commit vagy CI-futás esetén ezt a blokkot frissíteni kell. A régebbi dátumozott jelentések történeti naplók; a funkcióspecifikus dokumentumok továbbra is a részletes viselkedés és adatmodell forrásai.

## 1. Vezetői összefoglaló

A JARVIS már nem üres váz: a repositoryban létezik a Streamlit chat/dashboard, leadkutatás, cégdosszié és snapshot, scoring/review, Task approval, CRM lifecycle, Opportunity Engine, intelligence evidence/graph, kutatási worker és költségvédelmi logika, memória, briefing/analitika/audit, valamint a mostani ágban a Security & Reliability, Source Reliability és Market Change read-only felületek.

**A fő hiány nem még egy dashboard.** A fő hiány az, hogy a kódban meglévő komponensek biztonságos, valós környezetű, végponttól végpontig igazolt, folyamatosan üzemeltetett rendszerré legyenek összekötve. A CI zöldsége önmagában nem bizonyít élő provider-kapcsolatot, production jogosultságot, valós üzleti eredményt vagy telepített alkalmazást.

## 2. Repo-, PR- és CI-állapot

| Elem | 2026-12-02-i ellenőrzött állapot |
|---|---|
| `main` | `52ba89ce76b5e17ca77a8e98971e78eb9c122756` |
| PR #48 | MERGED |
| PR #52 | MERGED |
| PR #53 | MERGED |
| PR #55 | MERGED |
| PR #61 | OPEN, nem merge-ölt; head `34ce2b6c2405fd97a594aba0b951c31679e67798` |
| PR #62 | OPEN, nem merge-ölt; head `6a612875e33df7823aa368803df1754c4804c7df`; base a PR #61 branch-e |
| JARVIS CI #5641 | Run `46911596972`, a vizsgálat pillanatában IN_PROGRESS |
| `backup-restore-integration` | SUCCESS |
| `company-research-postgres-integration` | SUCCESS |
| `test` | IN_PROGRESS; a unit/AppTest/browser tesztlépés futott |
| Coverage / CodeQL / dependency audit az aktuális HEAD-en | még nincs igazolt eredmény ebben a pillanatképben |

CI run: https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46911596972  
PR #61: https://github.com/tamaszsolt2005-hub/jarvis-core/pull/61  
PR #62: https://github.com/tamaszsolt2005-hub/jarvis-core/pull/62

**Stacked PR szabály:** a #62 a #61 branch-re épül. A két PR-t nem szabad egymástól függetlenül kezelni; merge-sorrend, base-branch frissítés és az új HEAD-ek CI-je szükséges. Egyik PR sem tekinthető merge-engedélyezettnek pusztán attól, hogy a felhasználó a fejlesztés folytatását kérte.

## 3. Dokumentációs audit – megállapítások

A repository fájlfájában 374 elem volt; a dokumentációs térképen 40+ Markdown/szöveges dokumentum található. A fő útmutatókat, a központi rendszerkézikönyvet, funkcióleltárt, roadmapet, release gate-eket, implementált/részleges képességlistát, worker-, Opportunity-, evidence-, CRM-, e-mail-, auth/migráció- és CI-elfogadási leírásokat keresztellenőriztük.

### Dokumentumok szerepe és irányadó sorrendje

1. **Ez a fájl:** aktuális, dátumozott repo/PR/CI állapot és végrehajtási prioritás.
2. `AGENTS.md`: munkavégzési szabályok és kötelező dokumentumolvasási sorrend.
3. `JARVIS_DEVELOPMENT_ROADMAP.md`: termékfejlesztési fázisok és hosszú távú sorrend.
4. `JARVIS_CURRENT_SYSTEM_REFERENCE_2026-12-02.md`: modulok, architektúra, parancsok, biztonság és üzemeltetés.
5. `JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md` és `JARVIS_IMPLEMENTED_AND_PARTIAL_CAPABILITIES.md`: képességleltár és intelligence backlog.
6. `20261130_SYSTEM_AUDIT_AND_NEXT_STEPS.md`, `REMAINING_WORK_AND_RELEASE_GATES.md`, `PRODUCTION_STATE_AND_MIGRATION_PLAN.md`: production/release bizonyítékok és korlátozások.
7. Az egyes domain dokumentumok (Opportunity, CRM, worker, evidence, e-mail, task, memory stb.): a részletes funkcióspecifikációk.

### Talált dokumentációs adósság

- Több központi fájl még PR #48-at, #52/#53/#55 nyitott státuszt vagy 2026-11-28/30-i branch/HEAD-et említ aktuálisként. Ezek közül a PR #48/#52/#53/#55 ma már merge-ölt; a #61/#62 az aktuális stacked fejlesztés.
- A régi dátumozott státuszok és a jelenlegi kódbeli funkciók néhol összemosódnak: egy régi „nincs implementálva” megállapítás már nem feltétlenül igaz, de egy későbbi kódbeli implementáció sem bizonyít production aktiválást.
- A Security / Source Reliability / Market Change dokumentum leírja az új felületek határait, de nem helyettesíti a központi teljes funkcióleltár frissítését.
- A worker dokumentációban a worker runtime megléte és a scheduler tényleges bekapcsolása külön állapot. Ezt mindenhol külön kell kezelni.
- A Market Change Monitoring jelenlegi scope-ja a már tárolt dossier snapshotok és pattern/review rekordok összevetése; **nem** élő hírcsatorna, nem folyamatos versenytárs-crawl.
- A CI-elfogadási dokumentumokban korábbi run/HEAD szerepel. Minden új „kész” állításhoz a tényleges aktuális commit SHA-hoz kötött CI-t kell rögzíteni.

A történeti dokumentumok dátumozott részeit nem töröljük és nem írjuk át úgy, mintha az akkori állapot nem létezett volna. Az új állapotot felülíró, dátumozott blokkban kell rögzíteni.

## 4. Mi van már meg a kódban?

Az alábbiak kódoldali képességek; a tényleges futásukhoz konfiguráció, jogosultság és integráció szükséges lehet.

- **Alkalmazás:** Streamlit dashboard, chat, navigáció, mobil UI és munkaterületek.
- **Lead és cégkutatás:** grounding-alapú keresés, lead identity/duplikációkezelés, scoring és emberi review.
- **Cégdosszié:** forrásolt dossier, snapshot/verziózás, kutatási előzmény.
- **Worker:** tartós job queue/repository, claim/lease, heartbeat, retry/dead-letter, idempotencia, concurrency és budget/rate admission, actual-cost elszámolási alap, explicit worker runtime.
- **Opportunity / Intelligence:** pain hipotézis, cross-company pattern discovery, SaaS candidate, evidence/provenance, scoring és emberi review/approval, Intelligence Graph, outcome/decision learning.
- **CRM / Task:** ügyfél-életciklus, interakció/follow-up, approvalhoz kötött task műveletek.
- **Memória és működés:** verziózott memória-helyesbítés, briefing, analitika, audit és rendszervezérlő.
- **PR #62:** admin-only Security & Reliability Center, evidence metadata/freshness dashboard, snapshot/pattern változásfigyelés.

## 5. Mi hiányzik ahhoz, hogy JARVIS ténylegesen működő rendszer legyen?

### P0 – belső rendszer megbízható elindítása

1. PR #61/#62 helyes stacked integrációja; a PR #62 aktuális CI teljes lezárása, coverage ellenőrzése (a repo elfogadási küszöbe 82%), CodeQL és dependency audit az aktuális integrált HEAD-en.
2. A dokumentációban szereplő ellentmondó régi státuszok központi helyesbítése és a PR/CI bizonyítékok egységesítése.
3. Teljes app smoke: bejelentkezés, chat, navigáció, leadkutatás, dossier, Opportunity, CRM, Task approval, memória, analitika, Security/Evidence/Market oldalak; jogosultsági és üres/hibaállapotok.
4. Valós Auth-issued JWT szerepkörmátrix: anon/reader/operator/admin, session lejárat/frissítés, user_metadata spoof elutasítása, RPC/RLS és append-only audit.
5. A production Supabase migration ledger/schema drift friss, read-only újraellenőrzése. A korábbi dokumentumokban szereplő hiányzó migrációk és közvetlen service-role/authenticated írási jogok **nem tekinthetők rendezettnek**, amíg új, aktuális katalógus- és postcondition-bizonyíték nincs. Semmit nem szabad vakon újrajátszani.
6. App host kiválasztása és elkülönített, kontrollált kiadási terv; jelen pillanatban nincs igazolt production app-host/deploy.

### P1 – üzleti adatút és valós érték bizonyítása

1. Egy teljes, kontrollált vertical slice: kiválasztott cégek → grounded kutatás → dossier/evidence → pain → több cégen átívelő pattern → SaaS candidate → evaluator preview → emberi approval.
2. CRM út: lead → owner → task → kapcsolat/interakció → inbound reply → ajánlat/pilot → lezárt outcome. Duplikáció, ismeretlen feladó, opt-out, idempotencia és audit.
3. Valós ügyfélinterjúk, probléma-súlyosság, árteszt és fizetési hajlandóság. A publikus desk research és az AI-score nem bizonyít WTP-t vagy product-market fitet.
4. A tanulási és confidence kalibráció csak valós, elegendő méretű, nem ellentmondó emberi outcome-mintán értelmezhető.

### P2 – kontrollált autonóm működés

1. Élő, nem production Gemini/provider smoke: auth, grounding, usage, timeout, 429/503, retry, lease/heartbeat és tényleges költségelszámolás.
2. Bizonyítható provider/search query- és költségkorlát; reservation-overrun védelem. A becslés/utólagos settlement nem azonos szolgáltatói hard cappal.
3. Scheduler, többciklusos worker futtatás, pause/resume, kill switch, alerting, latency/error/cost monitoring, napi operációs riport.
4. Külső piaci hírcsatorna / versenytárs-monitorozás csak jóváhagyott forráslistával, jogi/ToS ellenőrzéssel, rate limitekkel, költségkerettel és scheduler-kapukkal.
5. Inbound email stabilizálása; outbound e-mail csak külön jogi, consent/suppression, idempotencia, provider és explicit jóváhagyási kapu után.

### P3 – a teljes SaaS-vízió

- Terméktiltó/ütközésnapló globális és cégenkénti hatókörrel.
- Ajánlat-, pilot-, szerződés- és bevételi folyamat.
- AI-assisted PRD → backlog → prototípus → build/test → staging → release, minden külső mellékhatás emberi jóváhagyásával.
- Multi-tenant, billing, ügyfélportál és SaaS-üzemeltetés, ha a cél már külső ügyfeleknek értékesített termék.

## 6. A következő fejlesztési sorrend

1. **Most:** PR #61/#62 CI és stacked diff/review lezárása; dokumentációs státuszok egységesítése.
2. **Ezután:** P0 app/Auth/RLS/migráció/release ellenőrzés – production módosítás nélkül, read-only audit + CI/izolált tesztek.
3. **Utána:** P1 vertical slice és CRM/outcome E2E, mock providerrel és izolált PostgreSQL-lel.
4. **Majd:** külön jóváhagyott, nem production provider smoke, költség és retry bizonyítékokkal.
5. **Csak ezután:** scheduler és folyamatos automatizmus kontrollált aktiválása.
6. **Végül:** üzleti pilot/WTP, release és SaaS-termékesítés.

## 7. Biztonsági és változtatási határ

Ez az audit nem végzett production adatbázis-írást, migrációt, GRANT/REVOKE/Auth provisioning műveletet, secret-változtatást, deployt, worker/scheduler aktiválást vagy e-mailküldést. A PR #61/#62 merge-elése nem történt meg. Ezek mind külön, konkrét jóváhagyást igényelnek.

**Kötelező értelmezés:** „kódban megvan” ≠ „CI-ben tesztelt” ≠ „stagingben/élő providerrel igazolt” ≠ „productionben aktív és üzemeltetett”. A további dokumentáció minden funkciónál külön jelölje ezt a négy bizonyítékszintet.
