> **FELÜLÍRÓ TERMÉKDEFINÍCIÓ – 2026-12-01:** a JARVIS elsődleges célja nem a CRM vagy az általános ügyfélszerzés, hanem az interneten felkutatott vállalatok mély, forrásolt feltérképezése, a releváns dokumentumok és üzleti információk összegyűjtése, a vállalati problémák feltárása, majd az adott cég számára legoptimálisabb SaaS-szolgáltatás bizonyítékokon alapuló kiválasztása és indoklása. A CRM, outreach, task, lifecycle és outcome-learning ezt a központi kutatási és ajánlási folyamatot támogatja. A részletes, elsődleges definíció: [JARVIS központi termékdefiníció](JARVIS_CORE_PRODUCT_DEFINITION.md). Az alábbi korábbi roadmap-bejegyzéseket ennek megfelelően kell értelmezni; ahol más prioritás látszik, ez a definíció az irányadó.

> **Point-in-time prediction snapshots – 2026-12-01:** a review-event trigger migration now captures the current Lead business-fit score, research confidence, valid evidence count + source snapshot, market-pattern confidence/evidence coverage, or SaaS-opportunity weighted score + six dimensions at the exact review transaction. Existing RPC signatures stay unchanged; old rows and nonterminal events remain NULL. Later CRM outcomes are linked only to the latest Lead snapshot captured no later than the outcome timestamp. Raw ranking scores are evaluated with ROC AUC/average precision; they are never mislabeled as calibrated probabilities. Brier/ECE are shown only for explicit probability fields. Migration: `20261201010000_capture_human_decision_prediction_snapshots.sql`; pgTAP coverage added. Repo/CI only; not applied to production.

> **Human Decision Benchmark – 2026-12-01:** az offline, read-only benchmark motorhoz elkészült az additív, DB-oldali prediction snapshot migráció is. A lead, pattern és opportunity döntési eseményeknél szerveroldali trigger rögzíti az adott score-t és a forrás-metaadatokat; a későbbi CRM outcome csak időben korábbi lead snapshothoz kapcsolódik. Nyers score-oknál ROC AUC/average precision használatos, kalibrációs mutató csak explicit probability mezőből számolható. A migráció a PR #48-ban van, productionre még nincs alkalmazva. Nincs modelltréning vagy automatikus score-módosítás. Részletek: [Human Decision Benchmark](HUMAN_DECISION_BENCHMARK.md).

> **Opportunity Evidence Audit – 2026-12-01:** elkészült az egyes üzleti lehetőségek teljes, read-only bizonyítékláncának megjelenítése (Opportunity → Pattern → Company → Dossier snapshot → Pain → Evidence → approved Assessment), explicit ellentmondásokkal és hiányzó információkkal. A korábbi Evidence Quality & Confidence Calibration fejlesztés változatlanul megmaradt és továbbra is integrált. Részletek: [Opportunity Evidence Audit](OPPORTUNITY_EVIDENCE_AUDIT.md).

> **Új P1 fejlesztés – 2026-12-01:** az Evidence Quality & Confidence Calibration első, read-only változata bekerült a napi briefingbe. Részletek: [specifikáció és tesztelési határok](EVIDENCE_QUALITY_CONFIDENCE_CALIBRATION.md), valamint a [teljes JARVIS funkcióleltár](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md). CI még fut; éles CRM-alapú kalibráció a jelenlegi production adatminta hiányában nem igazolt.

> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **Új irány – 2026-12-01:** a telefonról irányított GitHub/CI frissítési szakasz lezárult. A következő fejlesztési fókusz a meglévő rendszerek intelligenciájának növelése, nem új funkciók gyűjtése. Lásd: [telefonos frissítések lezárása és intelligencia-roadmap](20261201_PHONE_UPDATES_COMPLETE_AND_INTELLIGENCE_ROADMAP.md).

> **FRISS ÁLLAPOT – 2026-12-01:** PR #48 nyitva marad, nem merge-öljük. A production release NO-GO; a legfrissebb igazolt állapotot és a nyitott teszt-/javítási kapukat a dokumentum végén található „Aktuális felülíró állapot” blokk tartalmazza.

> **Aktuális, felülíró állapot – 2026-11-30:** a részletes, main HEAD `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12` alapján készült rendszeráttekintés és prioritásos hiánylista: [2026-11-30 teljes rendszeráttekintés](20261130_SYSTEM_AUDIT_AND_NEXT_STEPS.md). A korábbi PR/branch/CI pillanatképek történetiek; a legfrissebb igazolt JARVIS CI, CodeQL és dependency audit ezen a HEAD-en sikeres. Az éles Supabase drift és a Task approval rollout továbbra is blokkoló; a CI nem production-validáció.

> **Aktuális fejlesztési státusz – 2026-11-30.** A tartós ág a `main`; a PR #38–#43 fejlesztési lánc mainbe merge-ölve. A 320 px-es mobil topbar regresszió külön PR #44-ben javítás alatt áll. Az első CSS-korrekció nem változtatott a böngésző által mért topbar pozíción; a második a topbar y=-12 px értékét adta a 320 px-es ellenőrzéskor. A `4a746dc0bf9e8cae6928a0ddeee039a7aa9baa06` a Streamlit app scroll konténerét és a dokumentumot a viewport tetejére állítja a 320 px-es assertion előtt, valamint diagnosztikai screenshotot és DOM-geometriát rögzít. A `bc1d3f384e015a88048b13611b7b95784fc81dcc` megvárja a viewport-resize utáni layout stabilizálódását, majd csak ezután reseteli a scrollt és rögzíti a diagnosztikát. A Playwright elvárás változatlanul azt követeli, hogy a topbar a 60 px magas Streamlit toolbar alatt legyen. A PR #44 kódot is tartalmazó HEAD-jén (`a32d835ffaae6a1ab6c5daa584f836347809ef1e`) a JARVIS CI `46439798445` SUCCESS: 1393 passed, 3 skipped, 0 failed, 83,11% coverage; a PostgreSQL research integration és backup/restore SUCCESS, CodeQL `46439798281` SUCCESS, dependency audit `46439798376` SUCCESS. A legfrissebb, dokumentációs változtatásokat tartalmazó HEAD `02bec12cbf1d092d5227fdfbec55859266b3b4f1` CI-je (`46450923837`) szintén teljesen SUCCESS, a három CI job és a screenshot/coverage artifact upload sikeres. A 320 px-es Chromium/Firefox/WebKit assertion mindhárom böngészőben átment, és a 320 px-es CI screenshotokat kézzel is ellenőriztem. PR #44 nyitott; merge nem történt.
>
> **Kiemelt fejlesztési fókusz:** először a mobil böngészőteszt bizonyított javítása; utána a live Supabase Task approval schema/ACL eltérésének izolált PG17-ben reprodukálható egyeztetése; ezt követően Customer Validation és CRM–Task hiányok. A live Supabase migration ledger 25 bejegyzése és a repo 41 migration fájlja közötti számbeli eltérés önmagában nem jelent 16 hiányzó migrációt; az SQL-tartalmak és katalógus-postconditionök egyeztetése szükséges.
>
> **Környezet és biztonság:** a JARVIS alkalmazás nincs production deployolva; a jelenleg hozzáférhető Railway accountban csak a VolleyForm projekt van. A Supabase élő projekt read-only audit alatt áll; nincs production migration, Auth/RLS/GRANT változtatás, worker/scheduler indítás vagy outbound email. A feature PR merge csak külön, konkrét felhasználói jóváhagyással történhet.

---

> **HITeles, frissített állapot – 2026-11-27 13:37 CET.** Ez a státuszblokk a dokumentum alábbi korábbi, dátumozott állapotjelentéseit felülírja. A vizsgált kód a `feature/opportunity-center-readonly` branch PR #35-ös állapota, HEAD: `f90225235b804ca0d13930d11bbf1f1ae627e9f2`. PR #35 nyitott, Draft, nem merge-ölt; a PR #34-re épül. A HEAD-hez tartozó automatikus JARVIS CI run `45999509740` befejeződött `success` eredménnyel. A felhasználó kérésének megfelelően lokális tesztet és kézi CI-dispatch-et nem futtattunk. Ez a CI az izolált tesztkörnyezetet igazolja, nem production üzemet.
>
> **Kész a kódban (PR #35):** Opportunity Engine adatmodell és dashboard; céges problémahipotézisek és legalább két külön céghez kötött validált piaci mintázatok; SaaS-jelöltek; hatdimenziós, forrásbizonyítékhoz kötött scoring; evaluator preview session state-ben; explicit admin/operator jóváhagyás és append-only assessment history; közös `intelligence_engine.py` evidence/provenance szerződés és append-only `intelligence_evidence` index Lead-, dossier- és pain-forrásokhoz; Intelligence áttekintő; származtatott Intelligence Graph és Graphviz dashboardfül. A gráf forrásai a domain táblák, az AI által kitalált kapcsolatok nem válnak automatikusan igazolt élekké. A gráf Python projection determinisztikus, duplikált node ID esetén bemenet-sorrendtől függetlenül választ rekordot.
>
> **Biztonsági és release-határ:** a PR #35 migrációi csak a repository/CI részei; production adatbázison nem futottak le. A dashboard nincs production deployolva. Az assessment preview nem ment automatikusan; a mentés explicit admin/operator jóváhagyás. A dashboard authenticated/RLS útvonalat használ, nincs service-role write bypass. A PR merge, production migráció, Auth/RLS éles módosítás és deploy külön, konkrét engedélyt igényel.
>
> **Pontosítás a már meglévő kutatási pipeline-ról:** a cégfelderítés és a kutatási worker nem hiányzó funkció. A `global_lead_research.py` grounded, országválasztásos cégeket keres és leadként ment; a dossier/snapshot réteg forrásolt cégprofilt állít elő; a `company_research_worker.py` egy job queue/claim/lease/heartbeat/retry/dead-letter életciklust kezel; a `company_research_execution.py` a provider→dossier→snapshot→lead mentési útvonalat köti össze; a `company_research_runtime.py` explicit hívásra egy worker jobot futtat végig. Ezek kódoldali elemei CI-ben teszteltek, de schedulerből történő folyamatos futtatás és élő Gemini/staging smoke nincs igazolva. **A tényleges hiányzó összekötő réteg:** a már mentett Lead/dossier/pain adatokból automatikusan vagy egyértelműen indítható, end-to-end cross-company pattern discovery → SaaS candidate generation → evaluation/approval folyamat; különösen annak bizonyítása, hogy a pain-ek több cég között megbízhatóan csoportosulnak és a pattern/opp rekordok létrejönnek. Emellett hiányzik a folyamatos scheduleres kutatás, valós ügyfélinterjú/fizetési hajlandóság-validáció, élő staging/provider smoke és production release. A már meglévő cégkutatási/worker rendszert újraépíteni nem cél.
>
> **Javasolt következő sorrend:** (1) PR #34/#35 kód-, migráció-, RLS- és dokumentációs review, stacked PR függőség tisztázása; (2) izolált staging környezetben Auth/JWT/RLS és migráció smoke, production érintése nélkül; (3) Opportunity Discovery adatfolyam első, kézi/explicit indítású vertical slice-e: kiválasztott cégek → grounded kutatás → dossier/evidence → pain hypothesis → market pattern; (4) adatminőségi és evidence-minimum szabályok, mintázat deduplikáció és emberi validáció; (5) ügyfélinterjúk/fizetési hajlandóság validálása, majd SaaS-jelölt értékelés; (6) csak ezután scheduler/automatizálás és release-terv. Tesztet helyben nem futtatunk, kézi CI-dispatch nincs.

---

# JARVIS – elsődleges fejlesztési útiterv

> **AKTUÁLIS FEJLESZTÉSI ÁLLAPOT – 2026-11-27 (PR #34 és PR #35).** A `feature/daily-hard-budget-cap` ág PR #34-e továbbra is open + draft, merged=false. Az Opportunity Engine fejlesztése a `feature/opportunity-center-readonly` ágon, a [PR #35](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/35) részeként található; PR #35 a PR #34-re épül, open + draft, merged=false. A legutóbb ellenőrzött kód-HEAD `8cb080856f745dc5f8278f78a836791a75b48355`; a dokumentációs commitok ezt a HEAD-et tovább fogják mozgatni. Egyik PR sem merge-ölhető külön, konkrét felhasználói engedély nélkül.
>
> **PR #35-ben implementált:** Opportunity Center dashboard; forrásolt céges problémahipotézisek; legalább két különböző vállalathoz kötött, validálható piaci mintázatok; SaaS-jelöltek; hatdimenziós, bizonyítékhoz kötött pontozás; provider-neutral evaluator és session-state előnézet; explicit admin/operator jóváhagyás; immutable, append-only döntési előzmény, idempotenciakulcs, actor/model/version/time és opportunity/pattern snapshot mezők.
>
> **Pontozás:** probléma bizonyítottsága 25%, üzleti érték 20%, fizetési hajlandóság 15%, megvalósíthatóság 15%, újraértékesíthetőség 15%, kockázat 10% fordított irányban. Hiányzó score-dimenzió esetén nincs összpontszám. Minden dimenzióhoz rationale és source evidence szükséges; a hipotézis nem válik automatikusan ténnyé.
>
> **Jogosultság:** hitelesített `admin` és `operator` szerepkör explicit gombnyomással menthet; `reader` csak olvashat; anon nem fér hozzá. A DB trigger ellenőrzi a szerepkört, a validált mintázatot, a két külön céges alátámasztást és a forrás-egyezést. A jóváhagyási előzmény UPDATE/DELETE művelete tiltott. A dashboard user path nem használ service-role írási megkerülést.
>
> **Migrációk:** `20261127100000` core, `20261127110000` scoring, `20261127120000` score evidence, `20261127130000` approval history. Ezek a PR branch részei; production adatbázison nem futottak le. A dashboard nincs production deployolva.
>
> **CI és tesztelés:** a felhasználó kérésére lokális tesztet és kézi CI-dispatch-et nem futtattunk. A kód commitján a GitHub Actions automatikusan indult; a korábbi ellenőrzéskor run `45987043894` folyamatban volt, ez nem jelent zöld CI-t. A dokumentációs commit után az aktuális PR HEAD-hez tartozó legfrissebb CI-t külön kell ellenőrizni. A CI izolált adatbázis, nem production-validáció.
>
> **Következő lépések:** dokumentációs és kód review; a legfrissebb CI eredmény megvárása; Auth/JWT/RLS és migrációk izolált környezetű felülvizsgálata; külön jóváhagyás után staging smoke. Production migration, Auth/RLS éles módosítás, deploy és PR merge továbbra is külön engedélyhez kötött.
**Aktuális ág:** `main`  
**PR állapot:** #26, #27 és #28 merge-ölve.  
**PR #28 merge commitja:** `9ceb2f7fdd0130240c15dc4e1701d3fba1bdb53c`  
**CI #3187:** mindhárom job sikeres.

**Központi dokumentáció:** [JARVIS Master Documentation](JARVIS_MASTER_DOCUMENTATION.md)  
**Aktuális állapot:** [CURRENT_STATE_AND_NEXT_STEPS.md](CURRENT_STATE_AND_NEXT_STEPS.md)

A roadmap a fejlesztési sorrendet határozza meg. A kódban lévő funkciót, CI-vel tesztelt viselkedést, külső integrációt és productionben aktív működést külön kell kezelni. A fejlesztési ciklusok között nem szükséges minden apró commit után külön kézi ellenőrzési megállót tartani: a kapcsolódó funkciócsomag elkészülte után egyben kell futtatni és áttekinteni a releváns ellenőrzéseket.

## Alapelv
A JARVIS először kutat és elemez, utána javasol. Adatbázis-írás, külső kapcsolatfelvétel, szerződés vagy fejlesztésindítás csak külön jogosultság- és jóváhagyási kapun keresztül történhet.

## Aktuális Phase 1 végrehajtási állapot

A job → claim → grounded provider → validált dosszié → append-only snapshot → lead FK-kapcsolat → job completion út most a one-shot runtime-ban össze van kötve. A snapshot ID a job operation ID-jából determinisztikusan képződik, így a snapshot insert utáni worker retry nem hoz létre új snapshotot; azonos operation ID eltérő tartalommal konfliktust jelez. A worker csak a snapshot mentése után complete-elhet.

A PostgreSQL worker tesztek külön CI jobban, eldobható PostgreSQL 17 adatbázisban futnak. A job 15 lifecycle/kvóta és 14 két-session `dblink` konkurenciatesztet, valamint a snapshot tároló tesztjét futtatja. **A tényleges sikerességet csak az új commiton befejeződő CI igazolhatja.** A scheduler és automatikus futtatás nincs bekapcsolva; élő Gemini API-kérés nem történt.

## Jelenlegi funkcionális alap
| Terület | Állapot | Korlát |
|---|---|---|
| Magyar Gemini chat | Implementált | API és helyi konfiguráció szükséges |
| Explicit céges leadkutatás | Implementált | Nem autonóm folyamatos worker |
| Cégazonosítás/deduplikáció | Implementált | Migrációs release kapuk külön kezelendők |
| Lead scoring/workflow ajánlás | Implementált | Belső javaslat, nem külső végrehajtás |
| Task CRUD | Jóváhagyásos | Külön approval szükséges |
| Task center/follow-up queue | Read-only | Nem küld üzenetet |
| Cégdosszié és snapshot store | Implementált kódban | Production migráció nem történt |
| Cégkutatási előzmény UI | PR #28-ban | Authos SELECT RLS-jogosultság még tervezendő; aktuális head CI-je nem igazolt |
| Refresh policy és candidate planner | Implementált tiszta modulok | Nincs DB-integráció és worker |
| Outbound email | Hard-disabled | Nincs küldési engedély |

## Phase 1 – cégkutatás és dosszié-előzmények
Meglévő kódszeletek: grounding-alapú strukturált cégkutatás; forrásdomainhez kötött tényvalidálás; nyilvános szakmai döntéshozói kontextus; snapshot UUID/időbélyeg/schema/hash; append-only store; refresh eligibility policy; read-only stale candidate planner; read-only dashboard előzményoldal a PR #28-ban.

Hátralévő munka: a #28 routing javítás és az aktuális funkciócsomag CI-igazolása; Authos felhasználói SELECT RLS-jogosultság külön tervezése és izolált tesztelése; planner bekötése lapozott lead- és snapshot-lekérdezéshez; follow-up számláló megbízható integrációja ténylegesen elküldött eseményekkel; atomikus globális rate/budget reservation, tartós audit, scheduler és emberi felülvizsgálat.

## Phase 1A – biztonságos háttérmotor (következő fejlesztési fókusz)
Először DB- és külső API-független job-lifecycle modult kell készíteni. Kötelező állapotok: queued, claimed/running, succeeded, retry_wait és dead_letter. Minden jobhoz stabil operation ID, lease owner/expiry, attempt counter, created/updated timestamp és last error metadata tartozik. A claim legyen atomi a későbbi repository-szerződés szerint; lejárt lease visszavehető; heartbeat csak az aktuális lease tulajdonosának sikerülhet; ugyanaz az operation ID nem hozhat létre duplikált üzleti műveletet. Retry csak konfigurált átmeneti hibákra, véges számú próbálkozással. A dead-letter állapot emberi felülvizsgálatot igényel.

Az első szelet tiszta Python logika és fake repository tesztek. Nem csatlakozik production Supabase-hez, nem futtat migrációt, nem hív Gemini API-t, nem ütemez automatikus munkát és nem küld üzenetet.

## Phase 2 – üzleti problémahipotézis

**Állapot: első implementáció PR #35-ben.**

A `business_pain_hypotheses` modell, confidence/státusz és forrás-evidence mezők, valamint az Opportunity Center céges probléma nézete elkészült. A hipotézis és bizonyított tény külön kezelendő. További feladat: a kutatási dosszié tényekből történő automatizált, ellenőrizhető hipotézis-képzés és az evidence minőségének mélyebb validálása. Részletek: [Opportunity Engine](OPPORTUNITY_ENGINE.md).

## Phase 3 – ismétlődő piaci mintázatok és SaaS-termékötlet motor

**Állapot: első implementáció PR #35-ben.**

A több cég problémáit összekötő `market_problem_patterns` és `market_pattern_pains` modell, a legalább két különböző céges alátámasztást kikényszerítő validáció, a `saas_opportunities` jelöltek és a provider-neutral evaluator elkészült. A pontozás hat dimenziót használ: probléma bizonyítottsága 25%, üzleti érték 20%, fizetési hajlandóság 15%, megvalósíthatóság 15%, újraértékesíthetőség 15%, kockázat 10% fordított irányban. Hiányos bizonyíték esetén nincs pontszám.

Az evaluator csak előnézetet készít; explicit emberi jóváhagyás szükséges a tartós mentéshez. Az append-only értékelési előzmény, az admin/operator írási és reader olvasási jogosultság, a forrás-egyezés és az idempotencia alapja PR #35-ben implementált. További feladat: piaci alternatívák, TAM/SAM/SOM, árképzés, unit economics, ügyfél-validáció és a pontozási dimenziók üzleti adatokkal történő kalibrálása. Részletek: [Opportunity Engine](OPPORTUNITY_ENGINE.md).

## Phase 4 – globális és cégenkénti termék-tiltó napló
Globális, iparági és cégenkénti kizárások; elutasított ajánlatok és korábbi sikertelen ötletek; determinisztikus fingerprint és szemantikus hasonlóságvizsgálat; aktív projektek és ügyfélközi kizárólagosság ellenőrzése; auditált feloldás és emberi jóváhagyás.

## Phase 5 – személyre szabott ajánlat és outreach előkészítés
Forrásolt üzleti megfigyelés és problémahipotézis; személyre szabott ajánlati tervezet; marketingjogalap, országonkénti szabályok, suppression és opt-out ellenőrzés; emberi jóváhagyás. Outbound email hard-disabled marad.

## Phase 6 – válaszkezelés és értékesítési pipeline
Külön állapot az érdeklődés, kérdés, elutasítás, későbbi kapcsolatfelvétel, leiratkozás, besorolásra váró válasz és válasz nélküli állapot. A „nincs válasz” nem egyenlő elutasítással.

## Phase 7 – szerződött AI-assisted termékfejlesztés
Elfogadott és verziózott scope; írásos szerződés/megrendelés; adatkezelés, tulajdonjog, licencek és felelősség; külön belső projektindítási jóváhagyás; specifikáció, architektúra, kód, teszt, security review, ügyfél-elfogadás és átadás.

## Phase 8 – mérés és tanulás
Az ajánlások, elutasítások, ügyfélhasználat, fejlesztési költség és eredmény visszacsatolása a kutatás és rangsorolás javításához.

## Release és biztonsági szabály
A roadmap nem jogosít production DB-módosításra, migrációfuttatásra, Auth/RBAC aktiválásra, secret-változtatásra, deployra, e-mailküldésre vagy PR merge-re. Ezek külön, konkrét jóváhagyást igényelnek.


## Aktuális prioritások – 2026-11-26

> PR #26–#28 merge-ölve a main ágba. CI #3187: 3/3 job sikeres. A worker, queue bridge, provider adapter, snapshot persist→complete, lease/heartbeat/retry/dead-letter és költségelszámolási callback kódban implementált. Következő: napi hard budget cap, scheduleres futtatás, Auth/RLS snapshot-hozzáférés, élő Gemini staging smoke, helyi manuális dashboard smoke. Production DB/deploy nincs engedélyezve vagy végrehajtva.

## Korábbi fejlesztési napló – 2026-11-26 (történeti)

Elkészült a háttérmotor első, DB-független kódszelete: company_research_jobs.py és tests/test_company_research_jobs.py. Tartalmaz job létrehozást, operation ID-t, lease claimet és lejárt lease visszavételt, heartbeatet, sikeres lezárást, bounded retry-t és dead-letter átmenetet. Ez még nem tartalmaz tartós adattárolást vagy valódi atomikus konkurens claimet; ezeket majd a repository-adapter és adatbázis oldali egyediség/locking biztosítja. Nincs scheduler, automatikus kutatás vagy külső API-hívás.


## Phase 1B – tartós job repository és SQL/RPC szerződés

- DB-független `CompanyResearchJobRepository` Protocol és injektált kliensű Supabase adapter.
- Idempotens create az `operation_id` adatbázis UNIQUE kulcsával.
- Claim, heartbeat, complete és fail kizárólag tranzakciós DB RPC-kontraktuson keresztül; Python SELECT+UPDATE nem tekinthető atomikusnak.
- Fake repository és adapter mapping tesztek; későbbi külön SQL concurrency teszt.
- Belső job tábla RLS-sel, PUBLIC/anon/authenticated tiltással és service-role-only hozzáféréssel.
- Migration csak repository-fájl, production alkalmazás nélkül. Nincs saját kliens létrehozás, secret olvasás, scheduler, Gemini-hívás vagy outbound side effect.


### Phase 1B megvalósítási napló

A PR #28 branchben elkészült a `CompanyResearchJobRepository` Protocol és az injektált Supabase adapter (`company_research_job_repository.py`), a planner és repository közötti idempotens enqueue híd (`company_research_refresh_queue.py`), a service-role-only job tábla és tranzakciós RPC-k migrationje, valamint a fake adapter/queue tesztek. Az RPC claim `FOR UPDATE SKIP LOCKED` mintát alkalmaz; heartbeat/complete/fail csak aktív lease tulajdonostól fogad el módosítást. Production DB-re nem csatlakozott, a migration nem futott le. A csomag elkészülte után lekértük az aktuális head workflow-run és combined-status adatait; mindkettő üres listát adott, így a CI-eredmény nem igazolt.


### Phase 1C – egyszeri worker-orchestration

A PR #28 ágban elkészült a `company_research_worker.py` injektált repository + handler alapú egyszeri végrehajtója. Egy hívás legfeljebb egy jobot claimel, handler eredményét complete-eli, hibáját bounded retry/dead-letter útvonalra küldi, és lease-vesztésnél nem állít sikert. A kivételszöveg nem kerül a tartós jobrekordba. A tényleges cégkutatási handler, scheduler, Gemini/API-integráció és automatikus futtatás továbbra sincs engedélyezve vagy implementálva.


### Phase 1D – bounded exponential retry backoff

- Exponenciális késleltetés attempt_count alapján, konfigurálható felső korláttal.
- Pozitív egész bemenetek validálása, overflow-biztos számítás.
- Worker-integráció és determinisztikus tesztek.
- Nem helyettesíti a globális provider rate limitet, concurrency limitet vagy költségkeretet.


### Phase 1E – admission policy és költségvédelmi döntés

- Globális óránkénti joblimit, domainenkénti napi limit és párhuzamos futási limit.
- Napi költségkeret egész mikro-USD-ben.
- Determinisztikus, DB-független döntési függvény és határérték tesztek.
- A policy önmagában nem foglal kvótát; konkurens hard limithez később atomikus DB/RPC reservation szükséges.


### Phase 1F – worker lease heartbeat callback

- Opcionális callback hosszú handler műveletek közbeni lease-megújításhoz.
- Kizárólag explicit handler checkpointból fut, automatikus timer/worker thread nélkül.
- Lease-vesztés és stale worker tesztek.


### Phase 1E/1F megvalósítási napló

Elkészült a `company_research_admission.py` és az admission-aware planner queue útvonal, valamint az exponenciális, capped retry backoff a workerben. A worker kétparaméteres handler esetén explicit heartbeat callbacket ad át. A policy és a worker viselkedéséhez fake-alapú tesztek kerültek a repositoryba. A több worker közötti globális kvótafoglalás még nincs megoldva; hard budget enforcementhez adatbázis-oldali atomikus reservation kell.


### Phase 1G – worker és idempotencia hardening megvalósítva

- Claim/handler eredmény JSON alak- és méretellenőrzés, másolt payload átadása.
- Hibakód szűrés és kivételüzenet kizárása a tartós jobrekordból.
- Operation ID újrafelhasználásának ellenőrzése immutable job mezők szerint.
- Domain napi usage kulcsainak case-insensitive normalizálása.
- Egész mikro-USD alapú tokenköltség-becslés felfelé kerekítéssel, vendor árak beégetése nélkül.


### Phase 1H – atomikus worker concurrency limit

- A claim RPC tranzakciós advisory lockkal sorosítja a kapacitásellenőrzést.
- Aktív, le nem járt lease-ek számlálása és plafon ellenőrzése a job felvétele előtt.
- A repository/worker explicit concurrency ceiling paramétert ad át.
- Fake adapter teszt lefedi az RPC-paraméterezést; valódi konkurenciateszt izolált PostgreSQL környezetben még szükséges.


### Phase 1I – tartós budget reservation és worker audit implementálva

- Atomikus napi UTC cost reservation a job-create RPC tranzakciójában, advisory lockkal.
- Idempotens operation ID replay nem foglal újra költséget.
- Túllépéskor kontrollált `daily_cost_limit` elutasítás.
- Tartós budget reservation tábla és append-only lifecycle audit tábla.
- Audit események: enqueue, claim, heartbeat, success, retry, dead-letter és final lease expiry.
- Production migration nem futott; PostgreSQL konkurencia-/tranzakcióteszt, actual-cost settlement, reservation release és atomikus hourly/domain rate quota még szükséges.

- Korlátozott (1–1000 sor) operation ID szerinti audit-list RPC és repository metódus.


### Phase 1J – atomikus rate limit enforcement implementálva

- Globális UTC óránkénti jobkvóta adatbázisoldali ellenőrzése.
- Domainenkénti UTC napi jobkvóta adatbázisoldali ellenőrzése, case-insensitive domain kulccsal.
- A költségkeret és rate limit ellenőrzések közös tranzakciós advisory lock alatt futnak.
- Idempotens operation ID replay nem fogyaszt új kvótát.
- A DB állítja be a job `created_at` értékét.
- A tényleges provider-költség elszámolása és reservation release még hátravan.


### Phase 1K – actual cost settlement alap implementálva

- Opcionális worker actual-cost extractor callback.
- Szigorú egész mikro-USD validáció.
- Sikeres job completion és reservation settlement ugyanabban az RPC-tranzakcióban.
- Audit metadata tartalmazza a tényleges költséget.
- Provider-specifikus token usage adapter és valós költségmérés még hátravan.

- Minden Python enqueue helper a kötelező budget/hourly/domain limiteket adja át; a korlátokat megkerülő egyszerű queue útvonal megszüntetve.


### Phase 1L – grounded provider execution adapter alap implementálva

- Gemini + Google Search grounding provider adapter, injektált klienssel/modellel.
- Strukturált JSON és provider grounding URL validáció; csak grounded hostra hivatkozó tények kerülnek a dossziéba.
- Retry maximum 3 próbálkozással, exponenciális backoff.
- Worker handler factory és lease ellenőrzés provider hívás előtt/után.
- Provider token usage metadata és konfigurált input/output tokenáras actual cost extractor.
- A hosszú szinkron provider hívás alatti heartbeat renewal implementálva: konfigurálható időközű, leállítható háttérszál frissíti a lease-t; lease-vesztéskor a provider eredménye nem használható fel.
- Nyitott: valós runtime/queue/store integráció, provider hitelesítés és end-to-end futtatás.

- One-shot runtime composition root: repository, grounded Gemini provider, worker és actual-cost extractor explicit injektált összekötése.
- Még nincs scheduler, dashboard trigger, credential/client bootstrap vagy automatikus háttérfuttatás.


#### Phase 1L hibajavítás – Gemini lease renewal

A provider adapter a teljes szinkron kérés és retry-szakasz alatt külön daemon szálból, konfigurálható időközönként frissíti a worker lease-t. A heartbeat hibája vagy hamis eredménye lease-vesztést okoz; a provider válasz nem kerül visszaadásra sikeres eredményként. A heartbeat szál a kérés lezárásakor leáll. Két célzott teszt ellenőrzi a periodikus renewal és a lease-vesztés viselkedését.


## Főrendszer-készültségi kapu – 2026-11-26

A belső főrendszer és az autonóm SaaS-ügynök két külön cél. A főrendszer lezárási feltételeit és a P0/P1/P2 feladatokat a [JARVIS_MAIN_SYSTEM_READINESS.md](JARVIS_MAIN_SYSTEM_READINESS.md) tartalmazza. A core lead → approval/task → audit E2E és az előző core commit teljes CI-je sikeres. A dashboard navigációs leltár, a read-only Settings oldal és az üres tasklista melletti utánkövetési sor hibajavítása elkészült; az audit utáni aktuális HEAD teljes CI-je, a valós Auth/RLS hozzáférés, worker SQL konkurencia és snapshot E2E, majd dokumentált helyi smoke következik. Scheduler, teljes SaaS-ötletmotor, tiltó napló, outreach és AI-fejlesztési pipeline nem blokkolja a belső core asszisztens lezárását.


## Szelektív tesztelési és bizonyíték-kezelési szabály

A teljes CI nem minden commit utáni kötelező lépés. Változatlan kód korábban sikeres tesztjeit nem ismételjük feleslegesen. A módosított modulokhoz tartozó célzott tesztek, közvetlen regressziós tesztek és új integrációs kockázatok ellenőrzése az elsődleges. Teljes CI-t csak egy összefüggő fejlesztési mérföldkő lezárásakor és merge/release gate-ként futtatunk. A backup–restore, SQL konkurencia, Auth/RLS és valós provider smoke külön bizonyítékot igényel; az egyik sikeres tesztje nem helyettesíti a másikat.

A jelenlegi nyitott feladatok és a korábban már igazolt tesztkörök tételes listája: [JARVIS_REMAINING_WORK_REPORT.md](JARVIS_REMAINING_WORK_REPORT.md).


## Roadmap státuszfrissítés – 2026-11-26

**Aktuális PR #28 HEAD:** `4e5bed363285553525aae89ff4aae78b5e79de2b`. **CI:** [Run #3136](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45883574515) – mindhárom job sikeres: Python/AppTest/browser tesztek (`140128615157`), izolált PostgreSQL worker-integráció (`140128614819`), backup–restore (`140128615278`). Eredmény: **1144 passed, 3 skipped, 0 failed**, coverage **90,17%**; `python -m compileall -q .` sikeres. A PostgreSQL job sikeresen lefuttatta a snapshot-tároló tesztet, a **15/15 lifecycle/kvóta** és a **14/14 két-session dblink konkurencia** assertiont.

### P0 – fejlesztési csomag állapota

A Gemini és külső szolgáltatások hibakezelési P0 kódcsomag **elkészült és a fenti teljes CI zölden ellenőrizte**. Ide tartozik a Google GenAI státuszkódok normalizálása, központi retry-besorolás, korlátozott exponenciális retry, 429/503 fallback, auth/config/invalid-request no-retry, biztonságos provider-kód allowlist, titokmentesített hibajelzés és az SMTP duplikált újraküldésének kizárása. A Settings AppTest korábbi hibája is javítva van.

**Korlát:** valódi Google Gemini API-val végzett élő/staging smoke nem történt. A CI a mockolt/tesztelt viselkedést igazolja, nem a szolgáltató élő válaszát. Ez a külső integrációs ellenőrzés továbbra is hátralévő feladat.

### Jelenlegi termékképességek – mi van ma a JARVIS-ban?

- Magyar nyelvű, Gemini-alapú üzleti chat (működéséhez helyi API-konfiguráció szükséges).
- Kifejezett felhasználói kérésre indított, Google Search groundingre épülő lead/cégkutatás; dokumentált korlátja legfeljebb 15 új cég egy futásban.
- Cégazonosítás és duplikációszűrés; lead scoring, kutatási bizonyosság és belső workflow-ajánlások.
- Jóváhagyáshoz kötött task létrehozás/módosítás/lezárás; read-only Feladatok központ és utánkövetési sor.
- Üzleti memória, napi briefing, analitika és audit funkciók.
- Cégdosszié/snapshot és read-only kutatási előzmény UI kódban; a worker runtime→provider→snapshot→lead FK→complete/audit út CI-vel igazolt. Auth módban a snapshot oldal továbbra is fail-closed, amíg az RLS olvasási jogosultság nincs megfelelően kiépítve.
- Read-only Beállítások oldal, konfigurációs státuszok és kézi diagnosztika; titokértékek nem jelennek meg és nem szerkeszthetők.
- Bejövő inbox/e-mail komponensek konfigurációtól függően rendelkezésre állhatnak; **kimenő e-mail küldés hard-disabled**.

### Ami még NINCS kész – a SaaS-vízió és a tényleges termék közötti különbség

A JARVIS jelenleg nem autonóm SaaS-értékesítő vagy önálló SaaS-gyár. Nincs kész automatikus piacfigyelő/cégfelderítő scheduler, folyamatos háttérkutatás, teljesen bekötött és bizonyított worker adatút, automatikus SaaS-termékötlet- és versenytárselemző motor, globális/cégenkénti termék-tiltó és ütközésnapló, automatikus személyre szabott outreach, outbound e-mail, illetve AI-alapú teljes termékfejlesztési/build/release pipeline. Ezek célfunkciók, nem jelenlegi kész képességek.

### Következő javítások és lezárási sorrend

**P1 – állapot és még hátralévő feladatok:**
1. **[KÉSZ – kódoldali runtime E2E, CI #3136]** Queue → claim → grounded provider → dossier validáció → snapshot mentés → lead FK-kapcsolat → job completion/audit bekötve. A worker csak a snapshot mentése után complete-elhet; operation ID-alapú stabil snapshot UUID, idempotens replay és persist-hiba esetén retry/dead-letter viselkedés célzott tesztet kapott. Élő Gemini API-hívás nem történt.
2. **[KÉSZ – CI #3136, izolált PostgreSQL 17]** `company_research_jobs.test.sql`: 15/15 lifecycle/kvóta assertion; `company_research_jobs_concurrency.test.sql`: 14/14 valódi, két `dblink` sessionnel futó konkurencia assertion; a snapshot-tároló SQL teszt is sikeres. A futtatás kizárólag eldobható CI-adatbázisban történt.
3. Worker lifecycle teljesítése/tesztelése: lease expiry és reclaim, heartbeat, párhuzamos claim és concurrency plafon, retry/dead-letter, idempotencia, óránkénti/napi/domain kvóták, actual-cost settlement és audit tranzakció.
4. Auth/RLS izolált szerepkörtesztek: reader/admin, valós JWT, RPC, service-role kizárólag trusted server oldalon; fail-closed és nincs jogosultsági fallback.
5. Valódi Google GenAI SDK/izolált staging integrációs próba: 429, 503, timeout, auth, grounding metadata, usage/cost és retry/heartbeat; production kulcs és production DB nélkül.
6. Teljes helyi manuális dashboard smoke: Chat, Feladatok, Analitika, Cégkutatás, Audit, Beállítások; üres adat, hiányzó/hibás konfiguráció, hálózat, kvóta és permission állapotok.
7. Chat gyorsműveletek valódi kattintható műveletté alakítása; user preference mentés csak jóváhagyott adattárolási modell alapján, a titkok és biztonsági zárak változtathatatlanul hagyásával.

**P2 – későbbi terméképítési szakasz:** scheduler/automatikus háttérkutatás; SaaS-ötletmotor és piaci alternatívaelemzés; globális és cégenkénti tiltó/ütközésnapló; ajánlatgenerálás és outreach workflow; jogszerű marketing-hozzájárulás/suppression modell; outbound e-mail külön engedélyezés után; AI-assisted termékfejlesztés és build/test/release pipeline.

### PR és környezeti állapot

PR #26, #27 és #28 merge-ölve a `main` ágba 2026-11-26-án. A JARVIS app továbbra is helyi fejlesztés alatt áll, production app-host/deploy nincs. A production DB-n nem történt módosítás; nincs production migration, deploy, secret-változtatás vagy e-mailküldés. A dokumentált CI nem jelent production readiness-t.


## Aktuális roadmap státusz – 2026-11-26

> **Aktuális állapot – 2026-11-26 (a korábbi státuszblokkokat felülírja).** A PR #26, #27 és #28 mind merge-ölve van a `main` ágba. A PR #28 merge commitja: `9ceb2f7fdd0130240c15dc4e1701d3fba1bdb53c`. A PR #28 HEAD-hez tartozó CI #3187 (run `45900450820`) mindhárom jobja sikeres: Python/AppTest/browser tesztek, izolált PostgreSQL 17 worker-integráció, valamint backup–restore/security. A PR #26 HEAD-en a JARVIS CI, CodeQL és dependency audit sikeres; a PR #27 HEAD-en a JARVIS CI sikeres. A merge commiton külön post-merge workflow/státusz nem jelent meg, ezért a merge utáni újrafuttatás nem tekinthető igazoltnak.
>
> **Implementált és CI-vel tesztelt:** cégdosszié és append-only snapshot tárolás; read-only előzmény-dashboard; worker job lifecycle, repository/RPC adapter, queue bridge és worker; injektálható grounded Gemini provider adapter; snapshot mentés a job sikeres lezárása előtt; idempotencia; lease/heartbeat/retry/dead-letter; PostgreSQL lifecycle, kvóta, security és két-session konkurenciatesztek. A CI izolált adatbázist használ, nem productiont.
>
> **Még nincs élesben igazolva / nincs bekapcsolva:** ütemezett automatikus futtatás; a worker schedulerből történő indítása; élő Gemini API/staging smoke; Auth-os snapshot SELECT (a dashboard Auth módban fail-closed, a snapshot tábla service_role-only); teljes manuális helyi dashboard smoke; production app-host és deploy.
>
> **Költségkorlát:** a becsült költségfoglalás, actual-cost settlement callback és tranzakciós elszámolás kódban megvan. A provider adapter nincs élő szolgáltatói hívással validálva, és az actual cost a becslést meghaladhatja; ezért a napi hard cap teljes kikényszerítése még külön feladat.
>
> **Biztonsági határ:** production Supabase migráció/DDL/DML, grant/RLS/Auth módosítás, secret-változtatás, deploy és outbound e-mail nem történt. A kimenő e-mail hard-disabled. A CI-zöld állapot önmagában nem production readiness.
>
> **Következő fókusz:** (1) napi hard budget cap és reservation-overrun védelem; (2) scheduler/operációs vezérlés és worker futtatási életciklus; (3) izolált Auth/JWT/RLS jogosultsági tesztek, különösen snapshot history hozzáférés; (4) élő, nem production Gemini staging smoke usage/grounding/retry/heartbeat ellenőrzéssel; (5) teljes helyi dashboard manuális smoke; (6) production migration drift és hozzáférési modell független felülvizsgálata, majd külön release-döntés.
>
> A dokumentum korábbi PR-állapotai, régi CI-run számai és „nincs worker” megjegyzései történeti feljegyzések; a fenti blokk az aktuális összefoglaló. Részletek: [PR #26](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/26), [PR #27](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/27), [PR #28](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/28), [CI #3187](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45900450820).


## Intelligence Graph – fejlesztési állapot

Az Intelligence Graph első implementációja PR #35-ben elkészült: gráf-adatmodell, meglévő rekordok backfillje, triggeres szinkronizálás, Python-projekció és read-only dashboard. Következő validációs feladat a friss commitok CI-eredményének ellenőrzése, majd később a gráf-szűrés, iparági/entitás-alapú fókusz és a nagyobb adatmennyiségek lapozott vizsgálata. Production migráció és deploy nem történt. Részletek: [INTELLIGENCE_GRAPH.md](INTELLIGENCE_GRAPH.md).


---

## Prioritási frissítés – 2026-11-27 18:05 CET

A roadmap következő iterációja az üzleti értékhez vezető, ellenőrizhető adatfolyamot priorizálja, nem újabb elszigetelt dashboard-modulokat.

### P0 – Lead Intelligence Center UI-validálás
- A már elkészült kétpaneles elrendezés böngészős ellenőrzése.
- Keresés, státuszfilter, rendezés, leadkiválasztás és részletező panel összhangja.
- Részletek / Források / Döntési előzmények információs hierarchiájának befejezése, ha a képernyőn valóban hiányzik.
- Reszponzív viselkedés és üres/hiba/jogosultság állapotok.
- A JARVIS oldalsáv és navigáció érintetlen marad.

### P1 – Grounded lead vertical slice
- Egy kiválasztott cég kutatása valós, nyilvános forrásokkal.
- Dossier/snapshot és központi evidence index összhangja.
- Strukturált research evidence és lead score csak bizonyíték alapján.
- Forrás-URL, excerpt, megfigyelési idő, confidence és bizonytalanság visszamutatása.
- Nincs automatikus lead approval vagy outreach.

### P2 – Opportunity Discovery bizonyítása
- Több cégnél ismétlődő pain hipotézisek minőségének ellenőrzése.
- Candidate pattern és SaaS draft idempotens létrejötte.
- Emberi pattern review és indoklás.
- Téves klaszterezés, duplikáció és kevés bizonyíték kezelése.
- Fizetési hajlandóságot csak ügyfélinterjú vagy más megfelelő bizonyíték támaszthatja alá.

### P3 – CRM és feladatfolyamat összekapcsolása
- Lead approval → CRM státusz → interakció → következő teendő.
- Task javaslat és létrehozás explicit jóváhagyással.
- Outcome-alapú workflow stage és lezárási ok.
- CRM esemény és task kapcsolat visszakövethető legyen.
- Nincs automatikus ügyfélválasz vagy kapcsolatfelvétel.

### P4 – E-mail munkafolyamat lezárása küldés nélkül
- Jóváhagyott leadhez piszkozat, emberi címzettforrás, külön szerkesztés és jóváhagyás.
- Consent, suppression és queue eligibility külön állapot.
- Bejövő válasz kategorizálása csak jelzés; automatikus válaszadás tiltott.
- Az outbound hard gate maradjon kikapcsolva.

### P5 – Üzemeltetési érettség
- Auth/JWT/RLS staging ellenőrzés.
- Worker scheduler és pause/resume.
- Napi hard budget cap és provider usage accounting.
- Observability: futások, retry, dead-letter, provider hibák, költség.
- Production release csak külön migrációs/security/backup review és explicit engedély után.

**Elfogadási elv:** egy fázis csak akkor tekinthető késznek, ha a felület, az adatmodell, a jogosultság, az audit és a hibás/üres állapot is összhangban van. A forráskód-visszaolvasás önmagában nem UI-smoke. Külön tesztfuttatás a jelenlegi felhasználói korlátozás mellett nem indítható; merge és deploy külön engedélyt igényel.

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



---

## 2026-12-01 – Funkciónkénti CI-elfogadás és későbbi éles tesztelés

**Elfogadott fejlesztési szabály:** jelenlegi szakaszban minden új funkciót a forráskód, az automatizált tesztek és a GitHub Actions CI alapján ellenőrzünk. Ha az adott funkcióhoz tartozó tesztek és a teljes kötelező CI zöld, az eredményt és a korlátokat dokumentáljuk, majd továbblépünk a következő funkcióra. Nem követelmény, hogy minden funkciót most éles adatokkal teszteljünk.

**Későbbi éles tesztelési szakasz:** csak akkor indul, amikor a tervezett funkciók elkészültek és kód szerint elfogadottak. Akkor külön rollout-terv, migrációs és jogosultsági ellenőrzés, kontrollált valós adatokon végzett smoke/E2E és eredménydokumentáció szükséges. A CI-fixture vagy izolált PostgreSQL sikerét soha nem nevezzük production E2E-nek.

### CI-ellenőrzött állapot – PR #48
- PR: https://github.com/tamaszsolt2005-hub/jarvis-core/pull/48 – **OPEN, NOT MERGED**.
- Ellenőrzött HEAD: `22bf20f4ab3871b9d9287299e275234ee622d981`.
- JARVIS CI run: https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46624510575 – **SUCCESS**.
- Kötelező jobok: `test`, `company-research-postgres-integration`, `backup-restore-integration` – mindhárom sikeres.
- Ugyanezen HEAD CodeQL és dependency vulnerability audit – mindkettő sikeres.
- Ez kód/CI elfogadás az izolált tesztkörnyezetben; nem éles adatú E2E, nem deploy és nem migrációs engedély.

### A három intelligenciafunkció elfogadási státusza

1. **CRM Outcome Learning** – determinisztikus, read-only CRM/outcome elemzés; a pozitív, negatív, válaszolt és nem reagált esetek elkülönítése, ellentmondások kizárása, minimális kohorszméret alkalmazása. Kód- és CI-tesztekkel elfogadott. Éles üzleti eredményeken történő validáció későbbi szakaszra marad; a jelenleg ellenőrzött production CRM/task táblák üresek.
2. **Evidence Quality & Confidence Calibration** – a források frissességének, provenance- és excerpt-teljességének, valamint a rendelkezésre álló emberi döntési/outcome adatoknak a riportolása. A metadata-minőségi mutató nem igazságérték. Kód- és CI-tesztekkel elfogadott; éles evidence adatok hiányában production kalibráció még nincs igazolva.
3. **Opportunity Evidence Audit** – opportunity → pattern → company/pain → evidence → assessment lánc, explicit ellentmondások és hiányzó információk feltárása. Determinisztikus, read-only audit; nem állítja, hogy a rögzített adatok szemantikailag igazak. Kód- és CI-tesztekkel elfogadott; éles opportunity rekordok hiányában production adatú validáció későbbre marad.

### Előrejelzési pillanatképek és benchmark
- A review eseményekhez készített point-in-time prediction snapshot migráció és tesztjei a repository CI migrációs láncában szerepelnek. A snapshotok jövőbeli review döntések mérését támogatják; a benchmark csak megfelelő későbbi outcome-ok és elegendő mintanagyság mellett ad értelmezhető eredményt.
- A snapshot migráció production alkalmazása külön rollout-lépés, nem következik a CI zöld eredményéből.

### Munkafolyamat minden következő funkcióhoz
1. Kód és célzott regressziós tesztek elkészítése.
2. Teljes GitHub Actions CI, PostgreSQL-integráció, backup/restore és releváns biztonsági ellenőrzések futtatása.
3. Sikertelenség esetén javítás; dokumentációs „kész” státusz csak zöld, azonos commit HEAD-re vonatkozó CI után.
4. Zöld eredménynél dokumentálni: commit, workflow-run, tesztelt viselkedés, korlátok, production státusz.
5. A következő funkció fejlesztése ugyanezzel a ciklussal.
6. Az összes funkció elkészülte után külön éles tesztelési/rollout terv és jóváhagyás.

**Változtatási korlátok:** PR #48 nem merge-elhető automatikusan; production migráció, deploy, Auth felhasználó létrehozása, worker/scheduler aktiválása, e-mailküldés és hosting változtatás továbbra sem része ennek a CI-elfogadási szakasznak. Ezek külön, kifejezett jóváhagyást igényelnek.
