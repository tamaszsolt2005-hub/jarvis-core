# JARVIS – teljes integrációs térkép és ellenőrzési jegyzőkönyv

**Dátum:** 2026-12-02  
**Vizsgált kódbázis:** `tamaszsolt2005-hub/jarvis-core`  
**Bázis:** `preview/jarvis-latest-main-2026-12-02`  
**Audit ág:** `audit/jarvis-integration-map-2026-12-02`  
**Vizsgált preview commit:** `68469d194032ee26b64a534ce96b1c03a27b3bed`  
**Élesítés:** nem történt. Production DB-módosítás, worker/scheduler aktiválás és e-mail-küldés nem történt.

## 1. Vezetői összefoglaló

A JARVIS kódbázisában a fő üzleti képességek már modulokra bontva rendelkezésre állnak. A legfontosabb összekötések is jelen vannak: cégkutatás és snapshot, bizonyíték- és intelligence-réteg, opportunity/pattern feldolgozás, SaaS-ajánlás és emberi review, CRM-életciklus, feladat-jóváhagyás, e-mail-biztonsági kapuk, audit és adatminőség.

**Ami igazolt a vizsgált preview commiton:**
- A GitHub Actions JARVIS CI teljesen sikeres: compileall, unit/AppTest/browser tesztek, responsive UI screenshotok és coverage artefactok.
- A külön PostgreSQL integrációs job sikeres: izolált PostgreSQL-en snapshot/worker migrációk, worker lifecycle/quota és több-session race tesztek.
- A backup/restore integrációs job sikeres: 47 migrációs fájl replay-je izolált teszt-adatbázisban, RPC jogosultsági mátrix és titkosított backup/restore kör.
- A preview CI futás: [JARVIS CI #5613](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46892345283).

**Ami ettől még nem igazolt:**
- a production Supabase projekt tényleges migrációs ledgerje és sémája;
- valós Gemini/provider hozzáférés, kvóta, költség és tartós hibakezelés;
- a teljes üzleti útvonal egy valós vállalattól a validált, kereskedelmileg alátámasztott SaaS-jelöltig;
- a külső scheduler/worker/GitHub workflow-k tényleges, engedélyezett futása;
- valós felhasználói Auth/RLS és többfelhasználós jogosultsági viselkedés production környezetben;
- bejövő e-mail feldolgozás élő postafiókkal, illetve kimenő e-mail küldés (utóbbi továbbra is tiltott).

**Fontos különbség:** a tesztben sikeres, izolált PostgreSQL-migráció nem jelenti azt, hogy a production adatbázis frissült. A workflow-fájl létezése nem bizonyítja, hogy a workflow engedélyezve vagy aktív. A kódbeli provider-adapter nem bizonyítja, hogy az élő API-hozzáférés működik.

## 2. A teljes üzleti adatfolyam

```mermaid
flowchart TD
  A[Nyilvános cégfelderítés / felhasználói kérés] --> B[Global lead research + provider]
  B --> C[Lead identity és lead rekord]
  B --> D[Company dossier]
  D --> E[Claim verification + intelligence evidence]
  D --> F[Lead fit assessment]
  E --> G[Research snapshot history]
  F --> H[Lead scoring / review]
  G --> H
  E --> I[Business pain hypotheses]
  I --> J[Cross-company pattern discovery]
  J --> K[Market pattern review]
  K --> L[SaaS opportunity]
  L --> M[Opportunity evaluation / evidence audit]
  M --> N[Company SaaS recommendation]
  N --> O[Human review / customer validation]
  O --> P[CRM lifecycle + tasks + outcome learning]
  P --> Q[Briefing / analytics / decision feedback]
  Q --> H
```

A diagram a forráskódban megtalált logikai folyamatot mutatja. Nem állítja, hogy a teljes útvonal élő környezetben, egyetlen tranzakcióként vagy automatikus worker-folyamatként már végigfutott.

### Adatfolyam-ellenőrző pontok

| Szakasz | Forrás → cél | Tartós adattárolás | Fő függőség | Állapot |
|---|---|---|---|---|
| Cégfelderítés | kérés → provider → normalizált lead | `leads`, kapcsolódó alias/contact táblák | `global_lead_research`, `lead_identity`, `company_dossier` | kód + tesztek |
| Dosszié | lead/provider adatok → strukturált cégprofil | `company_research_snapshots` | dossier, fit assessment, claim verification | kód + tesztek |
| Bizonyíték | állítások/források → evidence/provenance | `intelligence_evidence` | `intelligence_engine`, `claim_verification` | kód + tesztek |
| Intelligence graph | entitások/kapcsolatok → gráf | `intelligence_entities`, `intelligence_relationships` | `intelligence_graph`, SQL sync RPC-k | kód + SQL contract |
| Pain discovery | dosszié/evidence → pain hypothesis | `business_pain_hypotheses` | `market_pattern_discovery` | kód + tesztek |
| Pattern discovery | több cég pain-jei → piaci minta | `market_problem_patterns`, `market_pattern_pains` | `market_pattern_discovery` | kód + tesztek |
| Opportunity | pattern → SaaS opportunity + pontozás | `saas_opportunities`, `opportunity_assessments` | models, evaluator, evidence audit | kód + tesztek |
| SaaS-ajánlás | opportunity/lead → cégspecifikus ajánlat | `company_saas_recommendations`, `company_saas_recommendation_reviews` | `company_saas_recommendation.py`, lead review UI | kód + tesztek |
| Emberi validáció | ajánlat → review/interjú/pilot | opportunity review/validation táblák | customer validation, dashboard | kód + tesztek; valós ügyfélvalidáció nem bizonyított |
| CRM és task | döntés → lifecycle/task | `lead_customer_lifecycle`, `lead_customer_lifecycle_events`, `tasks` | CRM UI, task actions, approval RPC | kód + tesztek |
| Tanulási hurok | CRM kimenet → scoring/briefing | CRM események, prediction snapshotok | `crm_outcome_learning`, benchmark, calibration | részben kód + tesztek |
| Operáció | queue → worker → snapshot | research jobs, reservations, audit, runtime control | worker/runtime/repository | izolált DB integráció sikeres; production worker nincs igazolva |

## 3. Modulonkénti integrációs leltár

A „teszt” oszlop a repositoryban megtalált célzott tesztfájlt jelzi. A legfrissebb preview CI teljes tesztlépése sikeres volt, de ez nem jelent minden modulhoz külön élő szolgáltatói tesztet.

### 3.1 Alkalmazás, auth, közös adatkapcsolat

| Modul | Bemenet → kimenet | Supabase-táblák / RPC-k | Függőségek | Teszt | Élő bizonyíték / rés |
|---|---|---|---|---|---|
| `dashboard.py` | Streamlit UI/chat → modulhívások, UI-válaszok | többek közt `leads`, `tasks`, `logs`, opportunity táblák; approval/review RPC-k | a legtöbb üzleti modul, auth, common, vizuális rendszer | `test_dashboard_*.py`, browser/AppTest | a preview CI zöld; production UI és valós felhasználói session nem igazolt |
| `jarvis_common.py` | konfiguráció, Supabase/Gemini kliensek, naplózás → közös kliensek és segédfüggvények | `logs`, `settings` | Supabase SDK, Gemini SDK, auth | `test_jarvis_common*.py`, error tests | a CI import/teszt igazolt; éles titkok és szolgáltatói kapcsolat nem |
| `jarvis_auth.py` | session/JWT/role → engedélyezési döntés | Auth metadata és RLS; közvetlen táblahívás nincs | `jarvis_common`, Supabase Auth | `test_jarvis_auth.py`, authorization contract | production JWT/RLS smoke külön futtatandó |
| `jarvis_errors.py` | hibák → normalizált hibajelentés/audit | közvetetten `logs` | common | `test_jarvis_errors.py`, resilience/error reporting | tesztelt hibakezelési ágak; élő riasztás nem igazolt |
| `jarvis_status.py` | állapot/diagnosztikai adatok → státusz | közvetett runtime állapot | common és modulok | `test_status_helpers.py` | nincs bizonyíték folyamatos production monitorozásra |
| `health_check.py` | DB/lead/log ellenőrzések → health report | `leads`, `logs` | common, email utils | `test_health_check.py` | lokális/CI ellenőrzés; production health endpoint nem igazolt |
| `stats.py` | lead/log adatok → összesítések | `leads`, `logs` | common | nincs külön egyértelmű nevű célteszt; coverage suite érinti | külön modulteszt és valós adatos ellenőrzés szükséges |
| `jarvis_visual_system.py` | közös UI tokenek/helper-ek → egységes Streamlit CSS/UI | nincs | Streamlit oldalak | preview ág: `test_jarvis_visual_system.py`, `test_dashboard_theme.py` | CI screenshotok sikeresek; kézi UX jóváhagyás még szükséges |

### 3.2 Cégkutatás és kutatási worker

| Modul | Bemenet → kimenet | Supabase-táblák / RPC-k | Függőségek | Teszt | Élő bizonyíték / rés |
|---|---|---|---|---|---|
| `global_lead_research.py` | kutatási kérés → webes/provider találatok, lead és dossier | `leads`, `settings`; lead identity RPC | Gemini, common, identity, dossier, store | `test_global_lead_research*.py` | provider valós API-kulcsa/kvótája nincs CI-vel bizonyítva |
| `global_lead_research_job.py` | ütemezett/job kérés → global research végrehajtás | automation controls közvetetten | global research, common, automation control | `test_global_lead_research_job.py` | workflow engedélyezés és futás nincs igazolva |
| `company_dossier.py` | lead + kutatási források → strukturált dosszié | közvetlen DB nincs | intelligence engine, claim verification, lead fit | `test_company_dossier.py` | forrásminőség tesztelt; valós vállalati dossier E2E még kell |
| `company_research_execution.py` | job + provider config → research result | közvetlen DB nincs; a store/repository ír | dossier, admission, provider/Gemini, fit assessment | `test_company_research_execution.py` | valós provider és költségmérés külön smoke |
| `company_research_admission.py` | kutatási kérés + policy → elfogadás/elutasítás | nincs | tiszta policy/helper | `test_company_research_admission.py` | unit teszt; production kvóta- és auth-környezet külön |
| `company_research_config.py` | környezeti konfiguráció → provider/limit beállítás | nincs | common/config | `test_company_research_config.py` | titokkezelés és valós kulcsok nincsenek ellenőrizve |
| `company_research_policy.py` | lead/snapshot metadata → frissítési döntés | nincs | dossier/adatmodell | `test_company_research_policy.py` | tesztelt döntési logika |
| `company_research_store.py` | kutatási eredmény → snapshot history | `company_research_snapshots` | market pattern discovery, common/db adapter | `test_company_research_store.py` | CI-ben adatút tesztelve; production schema és adat nincs igazolva |
| `company_research_jobs.py` | job input/állapot → domain job objektum | közvetlen DB nincs | job repository | `test_company_research_jobs.py` | tiszta domain logika |
| `company_research_job_repository.py` | job lifecycle → Supabase RPC/adat | `company_research_jobs`, `company_research_budget_reservations`, `company_research_job_audit`; create/claim/heartbeat/complete/fail RPC | common, jobs | `test_company_research_job_repository.py` | izolált PostgreSQL lifecycle/race teszt sikeres; production worker nincs |
| `company_research_worker.py` | queue/job → execution → completion/failure | repository-n keresztül | job repository, jobs, execution callback | `test_company_research_worker.py` | izolált worker integráció zöld; folyamatos worker folyamat nincs aktiválva |
| `company_research_runtime.py` | explicit runtime kérés → worker futtatás | repository/store közvetetten | execution, repository, store, worker | `test_company_research_runtime.py` | production runtime indítás nem történt |
| `company_research_worker_cli.py` | CLI argumentum → worker/runtime indítás | közvetetten job táblák | runtime, common | worker/runtime tesztek | CLI kód megléte nem bizonyít futó worker szolgáltatást |
| `company_research_refresh_planner.py` | lead/snapshot → refresh prioritás | nincs | dossier, policy | `test_company_research_refresh_planner.py` | read-only planner tesztelt |
| `company_research_refresh_queue.py` | planner output → queue admission | repository-n keresztül jobs | repository, admission, planner | `test_company_research_refresh_queue.py` | queue logika tesztelt; scheduler nincs igazolva |
| `company_research_refresh_job.py` | refresh trigger → lead/snapshot refresh | `leads`, `company_research_snapshots`, `company_research_runtime_control` | config, repository, automation control | `test_company_research_refresh_job.py` | futás csak explicit indításnál; éles schedule nem bizonyított |
| `company_research_ops_dashboard.py` | job/runtime state → operációs UI | repository/RPC olvasás | runtime control, job repository, visual system | `test_company_research_ops_dashboard.py` | UI tesztelt; élő worker monitoring nincs |

### 3.3 Intelligence, bizonyíték és opportunity/SaaS

| Modul | Bemenet → kimenet | Supabase-táblák / RPC-k | Függőségek | Teszt | Élő bizonyíték / rés |
|---|---|---|---|---|---|
| `intelligence_engine.py` | dossier/források → normalizált evidence/claim | evidence store hívási útvonalon `intelligence_evidence` | common adatmodell, webes források | `test_intelligence_engine.py` | a pipeline kódja és tesztje megvan; források valós minősége változó |
| `claim_verification.py` | állítás + forrás → verified/uncertain/disputed címke | közvetett evidence | dossier/intelligence | `test_claim_verification.py` | unit tesztelt; valós állítások emberi auditja szükséges |
| `intelligence_graph.py` | entity/relationship input → gráf műveletek | `intelligence_entities`, `intelligence_relationships`; upsert/sync RPC-k | intelligence engine, market pattern/evidence | `test_intelligence_graph.py` | SQL és domain teszt; valós gráf telítettség/hasznosság nincs mérve |
| `evidence_quality_calibration.py` | evidence és későbbi kimenetek → kalibrációs összesítés | adatot hívó réteg biztosítja | evidence, CRM outcomes | `test_evidence_quality_calibration.py` | valós mintaszám és kalibrált valószínűség még nem bizonyított |
| `human_decision_benchmark.py` | emberi döntés + előrejelzés → benchmark | prediction snapshot tárolás SQL oldalon | opportunity assessment, evidence | `test_human_decision_benchmark.py` | benchmark logika tesztelt; érdemi valós döntési adatmennyiség nincs |
| `market_pattern_discovery.py` | több cég pain/evidence → ismétlődő piaci minta | `business_pain_hypotheses`, `market_problem_patterns`, `market_pattern_pains`, `saas_opportunities` | intelligence engine, research store | `test_market_pattern_discovery.py` | algoritmus tesztelt; valódi cross-company lefedettség nem igazolt |
| `opportunity_models.py` | pain/pattern/evidence → opportunity model | közvetetten `saas_opportunities` | intelligence engine, scoring core | `test_opportunity_models.py` | domain model tesztelt |
| `opportunity_evaluator.py` | opportunity + evidence → értékelés/pontozás | `opportunity_assessments` a persistence rétegben | models, scoring | `test_opportunity_models.py`, `test_opportunity_discovery_e2e.py` | evaluator kód tesztelt; üzleti pontszám kalibrációja élő adaton hiányzik |
| `opportunity_evidence_audit.py` | opportunity claim + source → audit/hiánylista | evidence store | intelligence evidence, evaluator | `test_opportunity_evidence_audit.py` | auditlogika tesztelt; emberi review minták szükségesek |
| `opportunity_customer_validation.py` | interjú/kereskedelmi jel/pilot → validációs rekordmodell | opportunity validation táblák | opportunity models, dashboard | `test_opportunity_customer_validation.py`, migration/schema contract | valódi ügyfélinterjú és fizetési hajlandóság nincs igazolva |
| `company_saas_recommendation.py` | cég + pain/opportunity → cégre szabott SaaS ajánlat | `company_saas_recommendations`, review tábla a persistence hívási rétegben | opportunity, dossier, scoring | `test_company_saas_recommendation.py` | ajánlás generálás tesztelt; piaci kereslet és vásárlás nincs bizonyítva |
| `lead_fit_assessment.py` | lead/dossier → ICP/fit score | közvetett lead/review réteg | dossier, scoring | `test_lead_scoring.py`, coverage tests | tesztelt logika; score valós konverzióhoz kalibrálandó |
| `lead_scoring.py` | lead adatok → score | hívó réteg tárolja | scoring core, fit assessment | `test_lead_scoring.py` | tesztelt |
| `intelligent_lead_scoring.py` | evidence/context → intelligens lead score | hívó réteg tárolja | intelligence engine, scoring core | `test_intelligent_lead_scoring.py` | tesztelt; valós konverziós tanulóadat kevés/ellenőrizendő |
| `scoring_core.py` | normalizált jellemzők → pontszám | nincs | tiszta scoring komponens | `test_scoring_core.py` | unit tesztelt |
| `lead_identity.py` | cég/domain/contact → kanonikus lead identity | `leads`, `lead_company_aliases`, `lead_contact_candidates`; `upsert_company_lead` RPC | research/lead ingestion | `test_lead_identity.py` | izolált DB contract; production duplikációk ellenőrzése szükséges |

### 3.4 CRM, feladatok és ügyfél-visszacsatolás

| Modul | Bemenet → kimenet | Supabase-táblák / RPC-k | Függőségek | Teszt | Élő bizonyíték / rés |
|---|---|---|---|---|---|
| `lead_workflow.py` | lead státusz/score → workflow javaslat | lead review state/event a dashboard persistence útvonalán | intelligent scoring | `test_lead_workflow.py` | logika tesztelt; valós CRM használat nincs igazolva |
| `lead_review_dashboard.py` | lead/research/pain/opportunity → review UI és jóváhagyási döntés | snapshots, pain hypotheses, SaaS recommendations, memory; review RPC-k | recommendation, research, opportunity, visual system | `test_lead_review_dashboard.py`, workspace tests | preview CI UI teszt zöld; valós operátori döntések nem |
| `lead_customer_dashboard.py` | lead + CRM esemény → ügyfél-életciklus UI | `lead_customer_lifecycle`, `lead_customer_lifecycle_events`; owner/lifecycle RPC-k | CRM lifecycle schema, auth | `test_lead_customer_dashboard.py` | UI/RPC contract teszt; éles csapatfolyamat nincs |
| `crm_outcome_learning.py` | CRM outcome → score/decision feedback | CRM lifecycle/event adatokat olvasó hívó réteg | lead workflow, intelligent scoring | `test_crm_outcome_learning.py` | algoritmus tesztelt; valós outcome minta nincs igazolva |
| `task_actions.py` | természetes nyelvű task intent → pending approval → jóváhagyott művelet | `tasks`, private approval store; issue/consume/revoke/execute RPC | common, auth, approval state | `test_task_actions.py`, workflow regressions | izolált RPC/security teszt; valós többfelhasználós jóváhagyás külön smoke |
| `follow_up.py` | lead + follow-up szabály → follow-up javaslat/küldési útvonal | `leads` | email sender/utils, common | `test_follow_up.py` | a küldési útvonal nem aktiválható automatikusan; valós outreach tiltott |
| `business_learning.py` | visszajelzés/eredmény → tanulság | a hívó tárolja, explicit memory útvonal | memory/CRM | `test_business_learning.py` | tiszta logika tesztelt; tanulási adatok mennyisége nem |
| `business_strategy.py` | üzleti kontextus → stratégiai összefoglaló | nincs közvetlen tárolás | business learning, lead context | `test_business_strategy.py` | unit tesztelt |
| `decision_support.py` | döntési input → döntéstámogató output | nincs közvetlen tárolás | opportunity/benchmark hívó réteg | `test_decision_support.py` | helper teszt; valós döntésminőség nincs kalibrálva |
| `jarvis_memory.py` | explicit mentés/listázás/helyesbítés → aktív memória és előzmény | `jarvis_memory`; `replace_jarvis_memory` RPC | common, dashboard chat | `test_jarvis_memory.py`, versioning/migration tests | preview CI teszt; production #55 migráció alkalmazottsága nincs igazolva |

### 3.5 E-mail és bejövő kommunikáció

| Modul | Bemenet → kimenet | Supabase-táblák / RPC-k | Függőségek | Teszt | Élő bizonyíték / rés |
|---|---|---|---|---|---|
| `lead_email_dashboard.py` | lead/recommendation → e-mail draft/revision/review UI | `lead_email_drafts`, `lead_email_draft_revisions`, event/permission/suppression/queue táblák; eligibility és suppression RPC-k | auth, email utils, SaaS recommendation | `test_lead_email_dashboard.py`, email workflow | UI és policy tesztelt; küldés nem engedélyezett |
| `email_utils.py` | címzett/tartalom → validálás és provider segédek | nincs közvetlen tárolás | SMTP/HTTP provider, common | `test_email_safety.py`, RBAC tests | provider hitelesítés/valós levélküldés nincs engedélyezve |
| `email_sender.py` | jóváhagyott draft/lead → küldési kísérlet | `leads`; queue és permission réteg külön | email utils, lead scoring, web auditor | `test_email_workflow.py`, idempotency/safety tests | kód jelen van, de kimenő küldés tiltott és nem próbálható productionön |
| `email_inbox.py` | IMAP inbox → bejövő válasz event/lead update | `settings`, `leads`; `record_crm_inbound_reply` RPC | reply analyzer, automation control | `test_email_inbox_processing.py` | élő IMAP mailbox és event ingest nem bizonyított |
| `inbox_monitor.py` | mailbox monitor → lead reply feldolgozás | `leads` | common, reply analyzer | `test_inbox_monitor.py` | monitor nincs aktiválva |
| `inbox_analyzer.py` | bejövő tartalom → intent/insight | nincs közvetlen tárolás | Gemini/common | `test_inbox_analyzer.py` | élő provider nincs igazolva |
| `reply_analyzer.py` | bejövő reply → strukturált válasz | nincs közvetlen tárolás | common | `test_reply_analyzer.py` | valós postafiók minták szükségesek |
| `chat_email.py` | chatből e-mail intent → draft/intent | közvetetten email draft réteg | dashboard, email workflow | email/chat flow tests | nincs önálló élő küldés; approval gate kötelező |

### 3.6 Automatizmusok, briefing, audit és adatminőség

| Modul | Bemenet → kimenet | Supabase-táblák / RPC-k | Függőségek | Teszt | Élő bizonyíték / rés |
|---|---|---|---|---|---|
| `automation_control.py` | automatizmus flag + indoklás → fail-closed állapot | `jarvis_automation_controls`, `jarvis_automation_control_events`; state/set RPC | common, auth | `test_automation_control.py` | CI/SQL contract; production migráció és aktív kapcsolóállapot nincs ellenőrizve |
| `proactive_monitor.py` | megfigyelési állapot → proaktív jelzés | `jarvis_proactive_state` | common és monitor job | `test_proactive_monitor.py` | nincs folyamatos aktív monitor |
| `proactive_monitor_job.py` | job trigger → proactive monitor | automation controlon keresztül | proactive monitor, common | `test_proactive_monitor_job.py` | workflow tényleges engedélyezése nincs igazolva |
| `daily_briefing.py` | lead/task/CRM/evidence/opportunity adatok → napi briefing | leads, tasks, CRM lifecycle, intelligence evidence, opportunities, patterns, snapshots | scoring, workflow, CRM learning, calibration, benchmark, automation control | `test_daily_briefing.py` | briefing kód/teszt; schedule és valós napi futás nincs |
| `jarvis_analytics.py` | logs és aggregált adatok → analitika UI | `logs` és hívó által adott aggregátumok | Streamlit, common/error handling | `test_jarvis_analytics.py` | UI/CI; production adatokkal vizuális ellenőrzés kell |
| `data_quality_guardian.py` | táblák és rekordok → adatminőségi hibák/javaslatok | több táblát olvasó adapter; közvetlen table nevek nem mindenhol statikusak | Streamlit, schema/quality checks | `test_data_quality_guardian.py` | tesztelt ellenőrzések; teljes production adatminőség nincs lefuttatva |
| `audit_admin.py` | audit log → hash-chain verify/export | `logs`, `audit_chain_state`; `verify_logs_audit_chain` | Supabase, auth/common | `test_audit_admin.py`, audit SQL tests | izolált SQL security teszt; production audit lánc ellenőrzés kell |
| `jarvis_analytics.py` | operatív adatok → trend/KPI | `logs` | pandas/plotly/Streamlit | `test_jarvis_analytics.py` | production KPI-k kalibrációja nincs igazolva |

### 3.7 Egyéb segédmodulok és infrastruktúra

| Modul | Bemenet → kimenet | Adat/kapcsolat | Teszt | Rés |
|---|---|---|---|---|
| `safe_http.py` | URL → SSRF-safe HTTP response | külső HTTP; nincs DB | `test_safe_http.py` | élő céloldal és rate-limit változó |
| `web_auditor.py` | domain/weboldal → auditált webes adatok | safe_http | `test_web_auditor.py` | éles webes lefedettség változó |
| `lead_gen.py` | lead generation bemenet → lead output | leads/lead identity útvonal | `test_lead_gen.py` | valós provider és CRM ingest külön smoke |
| `lead_research_actions.py` | lead UI action → research job/snapshot | `leads`, `company_research_jobs`, `company_research_snapshots` | `test_lead_research_actions.py` | user-triggered flow teszt; worker futás külön |
| `system_control_dashboard.py` | automation/worker state → admin UI | automation controls és worker control RPC | `test_system_control_dashboard.py` | production state nem olvasva ebben az auditban |
| `jarvis_home_dashboard.py` | KPI/briefing/aktivitás adatok → kezdőlap | a hívó által adott adatok | `test_jarvis_home_dashboard.py` | UI screenshot teszt; production adat UX ellenőrzés kell |
| `company_research_ops_dashboard.py` | worker/job állapot → ops UI | worker job/runtime control | `test_company_research_ops_dashboard.py` | nincs aktív production worker |
| `lead_customer_dashboard.py` | lifecycle és owner adatok → CRM UI | CRM lifecycle táblák/RPC | `test_lead_customer_dashboard.py` | lásd CRM szakasz |
| `lead_email_dashboard.py` | draft/permission állapot → e-mail UI | e-mail táblák/RPC-k | `test_lead_email_dashboard.py` | lásd e-mail szakasz |
| `lead_review_dashboard.py` | lead/opportunity review → review UI | research/pain/SaaS/memory | `test_lead_review_dashboard.py` | lásd opportunity szakasz |

## 4. Supabase adattérkép

Az alábbiak a `main` migrációs fájlokban és/vagy a Python adat-hozzáférési útvonalakban megtalált fő táblák. A lista nem production schema introspection: a tényleges éles adatbázis állapotát külön kell lekérdezni.

| Funkcionális terület | Táblák |
|---|---|
| Alap / audit / auth | `leads`, `settings`, `logs`, `audit_chain_state` |
| Memória | `jarvis_memory` |
| Lead identity | `lead_company_aliases`, `lead_contact_candidates` |
| Cégkutatás | `company_research_snapshots`, `company_research_jobs`, `company_research_budget_reservations`, `company_research_job_audit`, `company_research_runtime_control`, `company_research_runtime_control_events` |
| Opportunity / pain / pattern | `business_pain_hypotheses`, `market_problem_patterns`, `market_pattern_pains`, `saas_opportunities`, `opportunity_assessments`, `market_pattern_review_events`, `saas_opportunity_review_events` |
| Intelligence | `intelligence_evidence`, `intelligence_entities`, `intelligence_relationships` |
| Lead review | `lead_review_states`, `lead_review_events` |
| SaaS ajánlás | `company_saas_recommendations`, `company_saas_recommendation_reviews` |
| CRM | `lead_customer_lifecycle`, `lead_customer_lifecycle_events` |
| E-mail | `lead_email_drafts`, `lead_email_draft_revisions`, `lead_email_events`, `email_style_feedback`, `email_style_preferences`, `lead_email_contact_permissions`, `lead_email_contact_permission_events`, `email_suppression_list`, `lead_email_send_queue`, `lead_email_send_queue_events` |
| Task / approval | `tasks` és privát approval store |
| Automatizmus | `jarvis_automation_controls`, `jarvis_automation_control_events` |
| Proaktív monitor | `jarvis_proactive_state` |

### Fontos RPC-k és adatkapuk

- Research job lifecycle: `company_research_job_create`, `company_research_job_claim`, `company_research_job_heartbeat`, `company_research_job_complete`, `company_research_job_fail`.
- Research worker control: `company_research_worker_control_state`, `company_research_worker_set_paused`.
- Lead identity: `upsert_company_lead`.
- Opportunity/pattern review: `review_market_pattern`, `review_saas_opportunity`.
- SaaS ajánlás: `record_company_saas_recommendation`, `record_company_saas_recommendation_review`.
- CRM: `record_lead_customer_lifecycle_event`, `assign_lead_customer_owner`, `record_crm_inbound_reply`.
- E-mail: `record_lead_email_event`, `record_lead_email_contact_permission`, `evaluate_lead_email_send_eligibility`, `suppress_lead_email_recipient`.
- Task approval: `issue_pending_approval`, `consume_pending_approval`, `revoke_pending_approval`, `execute_approved_task_action`.
- Automatizmus-kapuk: `jarvis_automation_controls_state`, `jarvis_automation_controls_set`.
- Memory versioning: `replace_jarvis_memory`.

## 5. Tesztlefedettség és futási bizonyíték

### 5.1 Legfrissebb ellenőrzött futás

[Preview JARVIS CI – run #5613](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46892345283)

| CI job | Eredmény | Mit bizonyít |
|---|---|---|
| `test` | SUCCESS | `compileall`, unit/AppTest/browser suite, responsive screenshot és coverage artefact |
| `company-research-postgres-integration` | SUCCESS | izolált PostgreSQL snapshot/worker lifecycle/quota és valódi több-session race tesztek |
| `backup-restore-integration` | SUCCESS | 47 migráció replay izolált DB-n, security/RPC ACL ellenőrzés, titkosított backup/restore roundtrip |

A CI sikeres a `68469d194032ee26b64a534ce96b1c03a27b3bed` preview commiton. Ez a preview ág bizonyítéka, nem a `main` ágé és nem production smoke.

A `main` legutóbbi vizsgált CI futása `46872116642` hibával zárult a „Run unit, AppTest and browser tests” lépésben; a PostgreSQL integrációs és backup/restore job ugyanott sikeres volt. Ezért a preview ágon zöld eredményt kell megőrizni, és a későbbi merge előtt azonos commiton újra ellenőrizni.

### 5.2 Fontos célzott tesztek

- Cégkutatás: `test_global_lead_research.py`, `test_company_dossier.py`, `test_company_research_execution.py`, `test_company_research_worker.py`, `test_company_research_job_repository.py`.
- Intelligence: `test_intelligence_engine.py`, `test_intelligence_graph.py`, `test_claim_verification.py`, `test_market_pattern_discovery.py`.
- Opportunity: `test_opportunity_discovery_e2e.py`, `test_opportunity_models.py`, `test_opportunity_evidence_audit.py`, `test_opportunity_customer_validation.py`, `test_company_saas_recommendation.py`.
- CRM/task: `test_lead_workflow.py`, `test_lead_customer_dashboard.py`, `test_task_actions.py`, `test_crm_outcome_learning.py`.
- E-mail: `test_email_safety.py`, `test_email_workflow.py`, `test_email_inbox_processing.py`, `test_email_provider_idempotency.py`.
- Auth/audit: `test_jarvis_auth.py`, `test_authorization_contract.py`, `test_audit_admin_auth.py`, `test_audit_sql_contract.py`.
- UI: `test_dashboard_app.py`, `test_dashboard_browser.py`, `test_dashboard_chat_flow.py`, `test_jarvis_home_dashboard.py`, `test_jarvis_visual_system.py`.

## 6. Ahol a teljes folyamat jelenleg megszakadhat

| Prioritás | Lehetséges töréspont | Miért fontos | Következő ellenőrzés |
|---|---|---|---|
| P0 | Preview → main eltérés | a zöld CI a preview commitot igazolja, nem automatikusan a main-t | branch diff, PR, azonos commit CI |
| P0 | Production Supabase schema/ledger | a migrációk teszt DB-n sikeresek, de production állapot nem introspektált | read-only migration ledger + schema/RLS audit |
| P0 | Auth/JWT/RLS valós session | a teszt contract nem helyettesíti a valódi user/admin sessiont | elkülönített staging Auth/RLS smoke |
| P1 | Provider → dossier → snapshot | élő Gemini/grounding kvóta, timeout, költség és forrásminőség | 1-3 kontrollált cégkutatási smoke, költségnaplóval |
| P1 | Snapshot → pain → cross-company pattern | a kód létezik, de a valós céges mintaszám és bizonyítékminőség kérdéses | legalább több független cégből származó dataset és review |
| P1 | Opportunity → SaaS ajánlás → validáció | nincs igazolt fizetési hajlandóság vagy pilot eredmény | emberi review és valós ügyfélinterjú/pilot |
| P1 | CRM outcome → learning loop | a visszacsatolás kódja megvan, de kevés lehet a valós outcome | lifecycle eventek és előrejelzés-visszamérés |
| P1 | Worker/queue/scheduler | izolált lifecycle teszt zöld, de production worker nem aktív | staging worker kézi indítás, pause/resume és budget teszt |
| P2 | Inbox → reply → CRM | IMAP és bejövő reply live teszt nincs igazolva | tesztpostafiók, deduplikáció, suppression teszt |
| P2 | UI → valós üzleti adatok | browser screenshot CI zöld, de production adatmennyiségen még nincs UX validáció | Streamlit staging walkthrough desktop + mobil |
| P2 | Briefing/analytics → döntés | a modulok működése nem bizonyítja, hogy a mutatók üzletileg hasznosak | KPI definíció és döntési visszamérés |

## 7. A következő végrehajtási sorrend

### Fázis 1 – kód és branch stabilizálás
1. A preview branch és a main közötti teljes diff felülvizsgálata.
2. A preview zöld CI-jének megőrzése; minden későbbi commiton újrafuttatás.
3. A jelen integrációs térkép és a régi rendszerkézikönyv összehangolása.
4. A nyitott hibák javítása külön PR-ekben, nem közvetlenül mainre.

### Fázis 2 – read-only production állapotfelmérés
1. Migration ledger lekérdezés.
2. Tényleges táblák, oszlopok, indexek, FK-k, RPC-k és RLS policy-k összevetése a migrációkkal.
3. Auth role/session ellenőrzés.
4. Nincs írás, migráció vagy worker indítás ebben a fázisban.

### Fázis 3 – izolált staging E2E
1. Egy kontrollált cégkutatás.
2. Dossier + evidence + snapshot ellenőrzés.
3. Pain + cross-company pattern + opportunity.
4. SaaS ajánlás és emberi review.
5. CRM lifecycle/task és outcome visszacsatolás.
6. Költség, hibák, audit és idempotencia mérése.

### Fázis 4 – csak külön jóváhagyással
- production migráció;
- scheduler/worker aktiválás;
- e-mail küldés;
- hosting/deploy.

## 8. Biztonsági és működési korlátok

- Kimenő e-mail és automatikus válasz továbbra is tiltott.
- Automatizmus-kapcsoló megléte nem jelent aktív automatizmust.
- A worker pause/resume, budget és automation control külön kapuk.
- A public webes kutatás nem jelent marketing-hozzájárulást.
- Production Supabase migrációt nem futtattunk.
- A GitHub CI PostgreSQL és backup/restore jobjai kizárólag izolált tesztkörnyezetet használtak.
- Production deploy és hosting nem történt.

## 9. Audit megjegyzések és bizonytalanságok

1. A táblatérkép a migrációk és a statikus Python hivatkozások alapján készült. A dinamikusan átadott DB kliensek miatt nem minden modulban szerepel közvetlen `.table(...)` hívás; ilyen esetben a repository/RPC rétegen keresztül jelöltük a kapcsolatot.
2. A tesztfájl jelenléte nem jelenti, hogy minden edge case vagy élő provider útvonal lefedett.
3. A teljes preview CI sikeres, de a `main` CI jelenlegi vizsgálat szerint hibás.
4. A production Supabase projekt állapotát nem olvastuk ki; ezért a migrációk production alkalmazottságáról ez a dokumentum nem állít semmit.
5. A GitHub workflow YAML-ok és a cron konfigurációk megléte önmagában nem bizonyítja, hogy a schedule engedélyezett vagy külső szolgáltatás ténylegesen fut.

**Audit következtetés:** a JARVIS fő architekturális összekötései a kódban jelen vannak, és a legfrissebb preview commit CI-je erős izolált tesztbizonyítékot ad. A legnagyobb fennmaradó feladat nem új modulok létrehozása, hanem a production schema/Auth állapot read-only egyeztetése, majd a teljes üzleti útvonal kontrollált staging E2E igazolása.


### 3.8 Operációs és adminisztratív scriptek

| Modul | Bemenet → kimenet | Adat/kapcsolat | Teszt | Élő bizonyíték / rés |
|---|---|---|---|---|
| `scripts/supabase_auth_rls_smoke.py` | staging Supabase URL/JWT → Auth/RLS smoke eredmény | Supabase Auth + RLS; csak explicit, elkülönített tesztkörnyezetben | `test_live_supabase_auth_rls_contract.py`, auth contract tests | a script megléte nem bizonyít production smoke futást; production ellenőrzés nem történt |
| `scripts/supabase_backup.py` | DB backup/restore parancs → titkosított backup/restore művelet | Supabase/PostgreSQL backup útvonal, lokális artifact | `test_supabase_backup.py`, backup/restore integration | CI-ben izolált roundtrip sikeres; production backup futás és restore próba nincs igazolva |
| `scripts/__init__.py` | Python package marker | nincs | közvetetten script/import tesztek | nincs önálló üzleti funkció |
