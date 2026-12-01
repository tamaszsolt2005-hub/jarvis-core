> **FELÜLÍRÓ TERMÉKDEFINÍCIÓ – 2026-12-01:** a JARVIS elsődleges célja nem a CRM vagy az általános ügyfélszerzés, hanem az interneten felkutatott vállalatok mély, forrásolt feltérképezése, a releváns dokumentumok és üzleti információk összegyűjtése, a vállalati problémák feltárása, majd az adott cég számára legoptimálisabb SaaS-szolgáltatás bizonyítékokon alapuló kiválasztása és indoklása. A CRM, outreach, task, lifecycle és outcome-learning ezt a központi kutatási és ajánlási folyamatot támogatja. A részletes, elsődleges definíció: [JARVIS központi termékdefiníció](JARVIS_CORE_PRODUCT_DEFINITION.md). Az alábbi korábbi roadmap-bejegyzéseket ennek megfelelően kell értelmezni; ahol más prioritás látszik, ez a definíció az irányadó.

> **Point-in-time prediction snapshots – 2026-12-01:** a review-event trigger migration now captures the current Lead business-fit score, research confidence, valid evidence count + source snapshot, market-pattern confidence/evidence coverage, or SaaS-opportunity weighted score + six dimensions at the exact review transaction. Existing RPC signatures stay unchanged; old rows and nonterminal events remain NULL. Later CRM outcomes are linked only to the latest Lead snapshot captured no later than the outcome timestamp. Raw ranking scores are evaluated with ROC AUC/average precision; they are never mislabeled as calibrated probabilities. Brier/ECE are shown only for explicit probability fields. Migration: `20261201010000_capture_human_decision_prediction_snapshots.sql`; pgTAP coverage added. Repo/CI only; not applied to production.

> **Human Decision Benchmark – 2026-12-01:** az offline, read-only benchmark motorhoz elkészült az additív, DB-oldali prediction snapshot migráció is. A lead, pattern és opportunity döntési eseményeknél szerveroldali trigger rögzíti az adott score-t és a forrás-metaadatokat; a későbbi CRM outcome csak időben korábbi lead snapshothoz kapcsolódik. Nyers score-oknál ROC AUC/average precision használatos, kalibrációs mutató csak explicit probability mezőből számolható. A migráció a PR #48-ban van, productionre még nincs alkalmazva. Nincs modelltréning vagy automatikus score-módosítás. Részletek: [Human Decision Benchmark](HUMAN_DECISION_BENCHMARK.md).

> **Opportunity Evidence Audit – 2026-12-01:** elkészült az egyes üzleti lehetőségek teljes, read-only bizonyítékláncának megjelenítése (Opportunity → Pattern → Company → Dossier snapshot → Pain → Evidence → approved Assessment), explicit ellentmondásokkal és hiányzó információkkal. A korábbi Evidence Quality & Confidence Calibration fejlesztés változatlanul megmaradt és továbbra is integrált. Részletek: [Opportunity Evidence Audit](OPPORTUNITY_EVIDENCE_AUDIT.md).

# JARVIS – teljes funkcióleltár, készültségi állapot és intelligencia-roadmap

**Dátum:** 2026-12-01  
**Vizsgált forrás:** `fix/global-research-rpc-auth-client`  
**Rögzített HEAD:** `d0c6fb182856e2c08fd3b23a5aeb17e54b454e21`  
**PR:** [#48](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/48) – nyitott, nem merge-ölt  
**Cél:** a meglévő JARVIS-funkciók valós, bizonyíték-alapú állapotának összefoglalása és a következő intelligencia-fejlesztések kijelölése.

> **Értelmezés:** „kész” csak a kód elkészültét jelenti, nem automatikusan éles működést. A státuszok külön kezelik a kódot, CI-t, külső integrációt és production aktiválást. A CI izolált környezetet igazol; nem helyettesíti a production E2E-t.

## 1. Vezetői összefoglaló

A JARVIS központi terméke a vállalati intelligencia és a vállalatspecifikus SaaS-ajánlás: interneten talált cégek mély, forrásolt kutatása; releváns dokumentumok és információk összegyűjtése; vállalati problémák és kielégítetlen igények feltárása; majd a legjobb SaaS-megoldás kiválasztása és indoklása. A lead, CRM, Task, e-mail, approval és outcome-learning rendszerek ezt a központi folyamatot szolgálják ki.

**Összkép:** a repository több szükséges építőelemet tartalmaz (cégfelderítés, dossier/snapshot, evidence, pain hypothesis, cross-company pattern, SaaS opportunity és assessment), de a fő termékértéket a teljes, egy vállalatra végigfuttatott kutatási és SaaS-ajánlási folyamat bizonyítja. A modulok megléte és a CI zöld állapota önmagában nem igazolja, hogy ez a teljes folyamat valós vállalati adatokon már működik. A központi hiányokat és prioritásokat ezért a kutatás mélysége, a bizonyítékok minősége, a problémák feltárása és a SaaS-illesztés alapján kell megítélni.

## 2. Státuszjelmagyarázat

- **Kész + CI:** a kód implementált és az aktuális vizsgált HEAD automatizált tesztjei sikeresek.
- **Részleges:** a fő komponensek léteznek, de egy vagy több fontos workflow/üzemi bizonyíték hiányzik.
- **Kód kész, élesben nem igazolt:** nincs elegendő production adat, valós felhasználó, provider smoke vagy deploy bizonyíték.
- **Szándékosan tiltott:** biztonsági okból nincs automatikus végrehajtás; nem szabad hiányzó funkcióként bekapcsolni.
- **Tervezett:** javaslat, még nincs implementálva.

## 3. Teljes funkcióleltár

| # | Funkció / alrendszer | Készültség | Mi van meg | Mi hiányzik / korlát |
|---|---|---|---|---|
| 1 | Streamlit alkalmazás, dashboard és navigáció | Kész + CI | Több üzleti nézet, mobil/reszponzív UI tesztek | Production host/deploy és manuális mobil smoke nincs igazolva |
| 2 | Magyar nyelvű Gemini chat | Részleges, kód kész | Üzleti kontextus, Gemini integráció, strukturált műveleti út elkülönítése | Valós konfigurációs, élő provider és production smoke nincs igazolva |
| 3 | Strukturált parancsértelmezés | Kész + CI | Parser, típusos műveletek, explicit jóváhagyási kapu | Teljes, élő felhasználói workflow smoke hiányzik |
| 4 | Leadfelderítés / Global Lead Research | Kód kész + CI | Ország/piac szerinti grounded keresés, normalizálás, duplikációvédelem, mentés | Production kutatási rekordok jelenleg nem adnak reprezentatív E2E mintát; Gemini élő smoke nincs igazolva |
| 5 | Cégdosszié és bizonyítékok | Kész + CI | Strukturált tények, forrás URL/grounding ellenőrzés, snapshot és hash | Valós adatminőség és Auth-os snapshot hozzáférés teljes smoke-ja hiányzik |
| 6 | Kutatási snapshot előzmény | Kész + CI | Append-only snapshot, időbélyeg, schema version, fingerprint, history | Production snapshot adatok jelenleg 0; éles UI/ACL smoke hiányzik |
| 7 | Lead scoring és rangsorolás | Kész + CI | Determinisztikus scoring core, hiányzó dimenziók és súlyok kezelése | Valós CRM-outcome adatokon kalibráció még nem lehetséges |
| 8 | Lead review / approve / reject | Kész + CI | Admin/operator döntés indoklással, reader read-only, döntési előzmény | Éles Auth-felhasználókkal végzett smoke nincs |
| 9 | Task Engine | Kész + CI | Strukturált task létrehozás/módosítás/lezárás, idempotencia és műveleti audit | Production task sorok 0; teljes lead→task→outcome éles E2E hiányzik |
| 10 | Task Approval és RPC-only végrehajtás | Kód + CI kész; rollout korlátozott | Approval token, actor/principal ellenőrzés, SECURITY DEFINER RPC és CI ACL-tesztek | Két lockdown migráció production rolloutja még függőben; ne tekintsük élesben teljesen aktiváltnak |
| 11 | CRM ügyfél-életciklus | Kész + CI | Lead lifecycle, státuszok, append-only események, funnel | Production lifecycle rekord és esemény jelenleg 0 |
| 12 | CRM owner assignment | Kód kész + CI | Tulajdonos-hozzárendelési workflow és migráció | Éles felhasználókkal/rekordokkal nem igazolt |
| 13 | CRM inbound reply events | Kód kész + CI | Bejövő válasz események és leadhez kötés | Production inbound események 0; teljes levélszál E2E hiányzik |
| 14 | E-mail draft és jóváhagyás | Kész + CI | AI piszkozat, szerkesztés, verziózás, jóváhagyás, suppression/consent ellenőrzés | Valós mailbox integráció és teljes inbound/outbound üzleti E2E nem igazolt |
| 15 | Automatikus outbound e-mail / válasz | Szándékosan tiltott | Biztonsági kapu és consent ellenőrzési alapok | Hard-disabled; csak külön, kifejezett engedéllyel és release tervvel változhat |
| 16 | Company Research worker és queue | Kód kész + CI | Claim/lease, heartbeat, idempotencia, retry, dead-letter, one-shot runtime | Folyamatos scheduler nincs bekapcsolva; élő Gemini és production worker futás nincs igazolva |
| 17 | Kutatási frissítési planner/queue | Kód kész + CI | Stale lead jelöltek, prioritás, limit, napi workflow kód | Ütemezett production aktiválás és valós költség/kvóta smoke hiányzik |
| 18 | Költségkeret és usage guard | Kód kész + CI | Reservation, settlement, napi hard budget logika, token/search költségbecslés | Valós modellárak és GitHub konfiguráció ellenőrzése, provider usage smoke szükséges; becslés nem szolgáltatói hard cap |
| 19 | Gemini kvóta/retry védelem | Kész + CI | Hard quota 429 nem retry-zik; átmeneti 429/5xx bounded retry; output token limitek | Élő szolgáltatói kvóta/usage teszt nincs; billing változtatás nem történt |
| 20 | Opportunity pain hypothesis | Kód kész + CI | Grounded, forrásolt üzleti problémák mentése | Production pain rekord 0; üzleti validáció hiányzik |
| 21 | Cross-company market pattern discovery | Kód kész + CI | Determinisztikus klaszterezés, több cégből származó alátámasztás, idempotencia | Production pattern rekord 0; valós mintázatminőség és hamis pozitív arány nem mérhető |
| 22 | SaaS opportunity jelöltek | Kód kész + CI | Patternből draft jelölt, státuszok és review folyamat | Production opportunity rekord 0; vevői interjú és fizetési hajlandóság validáció hiányzik |
| 23 | Opportunity scoring és assessment approval | Kód kész + CI | Hatdimenziós evidence-alapú scoring, preview, explicit jóváhagyás, append-only history | Production assessment 0; valós üzleti eredmény nincs |
| 24 | Intelligence Evidence Store | Kód kész + CI | Központi append-only evidence/provenance index | Production evidence rekord 0; frissesség és minőség üzemi monitorozása hiányzik |
| 25 | Intelligence Graph | Kód kész + CI | Domain rekordokból származtatott read-only gráf, igazolt kapcsolatok | Production graph adatok jelenleg nem állnak rendelkezésre; contradiction audit bővíthető |
| 26 | CRM Outcome Learning | Kész első, read-only verzió + CI | CRM lifecycle + task outcome + research confidence/evidence + recommendation összekötése; briefing-integráció; ellentmondáskezelés; minimum 3 döntési outcome/cohort | Production lifecycle/task/research adatok 0; valós üzleti tanulás még nem bizonyítható; automatikus scoring módosítás nincs |
| 27 | Napi JARVIS briefing | Kód kész + CI | Meglévő napi briefing, CRM outcome learning riport bekötése | A production napi workflow tényleges futása és outputja nincs most igazolva |
| 28 | Analitika és funnel | Részben kész + CI | CRM funnel, Research Ops és alap összesítések | Hosszú idősor, külső riasztás és valós üzemi trend hiányzik |
| 29 | Research Ops dashboard | Kész alapfunkciók + CI | Queue/job állapot, pause/control, budget és dead-letter nézet | Külső push riasztás és scheduleres folyamatos operáció nincs |
| 30 | Audit / admin diagnosztika | Részleges + CI | Audit log, admin nézetek, diagnosztika, hash-chain alapok | Éles Auth admin/reader smoke és teljes export-integritás bizonyítása hiányzik |
| 31 | Auth/JWT/RLS és DB biztonság | Kód + izolált CI kész; production rollout részleges | RBAC, app_metadata role, auth.uid principal, RPC/ACL/pgTAP ellenőrzések | Auth userek száma 0; teljes production JWT smoke hiányzik; lockdown/forward migrációk rolloutja külön kapu |
| 32 | Backup/restore és release folyamat | CI-ben kész alapok | Izolált PG17 backup/restore, migrációs replay és recovery tesztek | Production backup visszaállítási próba, deploy és release rollback gyakorlat nincs igazolva |
| 33 | GitHub Actions automatizmusok | Kód kész + CI | Napi briefing, kutatás/refresh, audit, backup és egyéb workflow definíciók | A workflow létezése nem bizonyítja, hogy main/production ágon aktív és sikeresen fut |
| 34 | Hosting / production alkalmazás | Nincs készre igazolva | A repo és Supabase projekt létezik | Host kiválasztása és app deploy nincs; a hosting most kifejezetten nincs napirenden |

## 4. Aktuális CI-bizonyíték

A vizsgált HEAD `d0c6fb182856e2c08fd3b23a5aeb17e54b454e21`:

- [JARVIS CI – 46607417179](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46607417179): **SUCCESS** – teszt, AppTest/böngészőtesztek, PostgreSQL integráció és backup/restore workflow.
- [JARVIS CodeQL – 46607417223](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46607417223): **SUCCESS**.
- [Dependency vulnerability audit – 46607417254](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46607417254): **SUCCESS**.
- Egy második, azonos HEAD-re futó JARVIS CI run [46607407756](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46607407756) szintén **SUCCESS**.

Ez automatizált CI-bizonyíték. Nem jelenti, hogy a Streamlit UI-t manuálisan megnyitottuk, hogy a Gemini élő API-t most meghívtuk, vagy hogy a production napi briefing lefutott.

## 5. Production adatállapot és mit jelent ez

A 2026-12-01-i, korábban elvégzett read-only production ellenőrzés szerint:

| Adatkör | Rekordszám |
|---|---:|
| Leads | 11 |
| Auth users | 0 |
| Tasks | 0 |
| CRM lifecycle | 0 |
| CRM lifecycle events | 0 |
| Company research snapshots | 0 |
| Pain hypotheses | 0 |
| Market patterns | 0 |
| SaaS opportunities | 0 |
| Opportunity assessments | 0 |
| Intelligence evidence | 0 |
| Structured research leads / grounded research sources | 0 |

Következmény: a kód és az izolált tesztek igazolhatók, de a teljes lead→research→pattern→opportunity és CRM→outcome tanulási hurok production üzleti validációja nem. A nullás táblák nem jelentik azt, hogy a funkció hibás; azt jelentik, hogy nincs megfelelő éles tesztadat és nincs valós outcome minta.

## 6. Legfontosabb nyitott feladatok – nem új funkciók

1. **Production rollout biztonsági előfeltételei:** migration állapot, a két jóváhagyott lockdown és a forward migration pontos ellenőrzése; app-kód és DB RPC kompatibilitás. Minden további production módosítás a meglévő jóváhagyási szabályok szerint.
2. **Auth/JWT smoke:** valódi admin/operator/reader identitások hiányában jelenleg nem igazolható. Ne hozzunk létre Auth usert külön engedély nélkül.
3. **Staging/provider smoke:** Gemini grounding, költségelszámolás, hard quota, retry, worker lease és snapshot útvonal, csak korlátozott és külön jóváhagyott tesztben.
4. **Briefing workflow operatív ellenőrzése:** a GitHub Actions napi workflow és a CRM outcome blokk tényleges futásának/artefaktumának ellenőrzése, anélkül hogy production munkát vagy e-mailt indítanánk.
5. **Valós, strukturált CRM és kutatási adatok:** ember által rögzített, jogszerű és megfelelően forrásolt outcome-ok szükségesek a tanulás bizonyításához.
6. **Kézi UI smoke:** külön ellenőrzés a mobil/desktop Streamlit felületen; a Playwright CI nem azonos ezzel.
7. **Production release:** hosting/deploy csak későbbi külön döntés. Jelen dokumentum nem javasolja a PR #48 merge-elését vagy éles release-t.

## 7. Javasolt fejlesztési prioritások a központi termékcél szerint

A korábbi CRM-outcome-központú sorrend nem a JARVIS elsődleges termékcélját tükrözte. A következő fejlesztéseket a vállalati kutatási és SaaS-ajánlási folyamat hiányai alapján kell priorizálni.

### P0 – Teljes vállalati kutatási vertikális szelet
Egy kiválasztott interneten megtalált vállalatra végig kell bizonyítani: cégazonosítás → releváns források és dokumentumok felkutatása → tartalomkinyerés és normalizálás → strukturált dossier/snapshot → állításszintű evidence/provenance → frissesség, duplikáció és ellentmondás kezelése. A meglévő Global Lead Research, Company Research, worker/queue, dossier és snapshot komponenseket kell összekötni és hiány szerint bővíteni; nem szabad párhuzamos kutatási rendszert építeni.

### P0 – Vállalatspecifikus problémafeltárás és SaaS-ajánlás
A dossier-ből fel kell tárni a vállalat működési problémáit, költség- és időveszteségeit, technológiai/folyamati hiányait és kielégítetlen igényeit. A tényeket el kell választani a következtetésektől. Több SaaS-alternatívát kell összehasonlítani, majd a legjobb illeszkedést bizonyítékokkal, várható üzleti értékkel, kockázattal és bizonytalansággal indokolni. Ha nincs elég adat, a rendszer kérjen további kutatást, ne találjon ki biztos választ.

### P1 – Kutatási lefedettség, információérték és költségoptimalizálás
A következő kutatási lépést a hiányzó információ, forrásfüggetlenség, frissesség, várható üzleti érték és becsült költség alapján rangsorolja. A „minél több anyag” elv releváns, változatos és megbízható információt jelent, nem duplikált dokumentumok korlátlan gyűjtését.

### P1 – Evidence minőség, ellentmondás és Data Quality Guardian
A források eredete, függetlensége, dátuma, állítástámogatása és ellentmondásai legyenek láthatók. A Guardian a központi vállalati adatkészlet minőségét védő támogató komponens, nem önálló termékcél.

### P1 – Cross-company pattern intelligence
A több cégnél ismétlődő, valóban közös üzleti problémák felismerése segít a SaaS-ajánlások és a termékstratégia javításában. A felszíni kulcsszóhasonlóság önmagában nem elegendő; a kiváltó ok, iparági kontextus, szerepkör, hatás és független bizonyíték is számít.

### P2 – Emberi döntési benchmark és CRM outcome feedback
A későbbi emberi döntések, válaszok, pilotok és üzleti eredmények visszamérése megmutatja, mennyire volt helyes a kutatás és az ajánlás. A CRM/outcome learning ezért fontos visszacsatolás, de nem előzi meg a kutatási és ajánlási magot. Kis mintából nem szabad statisztikai bizonyosságot vagy automatikus score-módosítást levezetni.

## 8. Ajánlott végrehajtási sorrend

1. A meglévő cégfelderítés, kutatási provider, worker/queue, dossier, snapshot és evidence útvonal kódszintű auditja; az ismétlődő komponensek újraépítésének elkerülése.
2. A teljes kutatási folyamat tesztelhető összekötése egy vállalat példáján, a források, dokumentumok, kinyert állítások és dosszié visszakövethetőségével.
3. A vállalatspecifikus pain/need extraction minőségének javítása, a tény–következtetés–hipotézis határok és az ellenbizonyítékok kezelésével.
4. SaaS-alternatívák felkutatása, összehasonlítása és rangsorolása; magyarázható ajánlási csomag készítése.
5. Cross-company mintázatok, evidence quality, Data Quality Guardian és kutatási prioritás integrálása.
6. CRM/outcome visszacsatolás és offline benchmark bekötése a korábbi ajánlások későbbi minőségének mérésére.

A sorrend a termékcél prioritása. A pontos implementációt mindig a repository aktuális kódja és az azonos HEAD-en futó CI bizonyítéka alapján kell meghatározni.

## 9. Biztonsági és működési korlátok

- PR #48 **OPEN**, nem merge-ölt; a felhasználó kifejezetten kérte, hogy maradjon nyitva.
- Production DDL/DML, grant/RLS/Auth módosítás, deploy, worker/scheduler indítás és outbound e-mail nem része ennek a dokumentációs munkának.
- A Gemini kvótavédelem nem billing hard cap; valós ár- és usage konfiguráció külön ellenőrzendő.
- A production üzleti táblák jelenlegi üressége miatt a valós üzleti eredmény és tanulási hatás még nem igazolható.
- A CI zöld státusza nem egyenlő production-ready állapottal.

## 10. Kapcsolódó dokumentumok

- [Funkcióleltár és részleges képességek](JARVIS_IMPLEMENTED_AND_PARTIAL_CAPABILITIES.md)
- [Fő rendszerkészültség](JARVIS_MAIN_SYSTEM_READINESS.md)
- [Fejlesztési roadmap](JARVIS_DEVELOPMENT_ROADMAP.md)
- [Capability gap report](JARVIS_CAPABILITY_GAP_REPORT.md)
- [Master dokumentáció](JARVIS_MASTER_DOCUMENTATION.md)
- [Aktuális állapot és következő lépések](CURRENT_STATE_AND_NEXT_STEPS.md)
- [Production állapot és migrációs terv](PRODUCTION_STATE_AND_MIGRATION_PLAN.md)
- [CRM lifecycle](LEAD_CUSTOMER_LIFECYCLE.md), [Lead email workflow](LEAD_EMAIL_WORKFLOW.md), [Opportunity Engine](OPPORTUNITY_ENGINE.md), [Intelligence Graph](INTELLIGENCE_GRAPH.md), [Research Worker Operations](RESEARCH_WORKER_OPERATIONS.md)

---
**Dokumentációs megjegyzés:** ez az állapot a fenti SHA-hoz kötött branch snapshot. Újabb commit vagy merge után a HEAD-et és a CI-t ismét ellenőrizni kell.
