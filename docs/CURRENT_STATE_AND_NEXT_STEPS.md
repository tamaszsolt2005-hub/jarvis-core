> **FRISS, felülíró állapot – 2026-12-03:** a legfrissebb coverage- és CI-státusz a [JARVIS 2026-12-03-i fejlesztési naplójában](JARVIS_CURRENT_PROGRESS_2026-12-03.md) található. A legutóbbi teljes pytest eredmény 81,90% coverage volt a kötelező 82,00% helyett; a 7c92957 provider tesztjében egy újonnan hozzáadott teszt `NameError` hibát adott; a lokális kliensváltozó javítása a `21549148779152992e4aa614bb46abdaed0408ec` commitban került be, a 2154914 provider tesztjei 111 sikeres teszttel lezárultak; a teljes CI még folyamatban van. A 82%-os kapu még nem tekinthető teljesítettnek.

> **FRISS, felülíró állapot – 2026-12-02:** az alábbi korábbi státuszbejegyzések történetiek. A production adatbázis 48 migrációja alkalmazva, a jogosultsági RPC-k és az Opportunity Engine rollback-only E2E ellenőrizve. A cégkutatási worker sémája telepítve van, de worker/scheduler nincs elindítva. A kézi, egyetlen Gemini/Google Search kéréses provider smoke workflow elkészült, adatbázis-írás nélkül; a tényleges szolgáltatói futás még hiányzik. Az aktuális állapot és prioritások: [JARVIS_CURRENT_PROGRESS_2026-12-02.md](JARVIS_CURRENT_PROGRESS_2026-12-02.md) és [aktuális rendszerkézikönyv](JARVIS_CURRENT_SYSTEM_REFERENCE_2026-12-02.md).

> **Point-in-time prediction snapshots – 2026-12-01:** a review-event trigger migration now captures the current Lead business-fit score, research confidence, valid evidence count + source snapshot, market-pattern confidence/evidence coverage, or SaaS-opportunity weighted score + six dimensions at the exact review transaction. Existing RPC signatures stay unchanged; old rows and nonterminal events remain NULL. Later CRM outcomes are linked only to the latest Lead snapshot captured no later than the outcome timestamp. Raw ranking scores are evaluated with ROC AUC/average precision; they are never mislabeled as calibrated probabilities. Brier/ECE are shown only for explicit probability fields. Migration: `20261201010000_capture_human_decision_prediction_snapshots.sql`; pgTAP coverage added. Repo/CI only; not applied to production.

> **Human Decision Benchmark – 2026-12-01:** az offline, read-only benchmark motorhoz elkészült az additív, DB-oldali prediction snapshot migráció is. A lead, pattern és opportunity döntési eseményeknél szerveroldali trigger rögzíti az adott score-t és a forrás-metaadatokat; a későbbi CRM outcome csak időben korábbi lead snapshothoz kapcsolódik. Nyers score-oknál ROC AUC/average precision használatos, kalibrációs mutató csak explicit probability mezőből számolható. A migráció a PR #48-ban van, productionre még nincs alkalmazva. Nincs modelltréning vagy automatikus score-módosítás. Részletek: [Human Decision Benchmark](HUMAN_DECISION_BENCHMARK.md).

> **Opportunity Evidence Audit – 2026-12-01:** elkészült az egyes üzleti lehetőségek teljes, read-only bizonyítékláncának megjelenítése (Opportunity → Pattern → Company → Dossier snapshot → Pain → Evidence → approved Assessment), explicit ellentmondásokkal és hiányzó információkkal. A korábbi Evidence Quality & Confidence Calibration fejlesztés változatlanul megmaradt és továbbra is integrált. Részletek: [Opportunity Evidence Audit](OPPORTUNITY_EVIDENCE_AUDIT.md).

> **Új P1 fejlesztés – 2026-12-01:** az Evidence Quality & Confidence Calibration első, read-only változata bekerült a napi briefingbe. Részletek: [specifikáció és tesztelési határok](EVIDENCE_QUALITY_CONFIDENCE_CALIBRATION.md), valamint a [teljes JARVIS funkcióleltár](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md). CI még fut; éles CRM-alapú kalibráció a jelenlegi production adatminta hiányában nem igazolt.

> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **Telefonos frissítési szakasz lezárva – 2026-12-01:** a telefonról irányított GitHub/CI munkacsomag lezárult; PR #48 és #33 továbbra is nyitott, merge és production release nem történt. A következő fejlesztési fókusz nem új funkció, hanem a meglévő rendszerek intelligenciájának növelése: CRM outcome feedback loop, evidence quality/confidence kalibráció, cross-company pattern intelligence, offline benchmark és kutatási prioritás. Részletek: [telefonos frissítések lezárása és intelligencia-roadmap](20261201_PHONE_UPDATES_COMPLETE_AND_INTELLIGENCE_ROADMAP.md). A „telefonos kész” státusz nem jelent manuális mobil böngészős UI smoke-ot vagy production-validációt.

> **FRISS ÁLLAPOT – 2026-12-01:** PR #48 nyitva marad, nem merge-öljük. A production release NO-GO; a legfrissebb igazolt állapotot és a nyitott teszt-/javítási kapukat a dokumentum végén található „Aktuális felülíró állapot” blokk tartalmazza.

> **Aktuális, felülíró állapot – 2026-11-30:** a részletes, main HEAD `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12` alapján készült rendszeráttekintés és prioritásos hiánylista: [2026-11-30 teljes rendszeráttekintés](20261130_SYSTEM_AUDIT_AND_NEXT_STEPS.md). A korábbi PR/branch/CI pillanatképek történetiek; a legfrissebb igazolt JARVIS CI, CodeQL és dependency audit ezen a HEAD-en sikeres. Az éles Supabase drift és a Task approval rollout továbbra is blokkoló; a CI nem production-validáció.

## 2026-11-30 – mobil WebKit teszt és GitHub Actions karbantartás

- **Mobil/WebKit tesztstabilizálás:** a `tests/test_dashboard_browser.py` 320 px-es mobil ágában az oldalsáv nyitása/zárása után a Streamlit scroll-to-bottom konténer ismét eltolhatta az üdvözlő fejléc mérését. A teszt most megvárja az oldalsáv bezárási/rerun átmenetét, majd külön visszaállítja az app konténer, a dokumentum és a window scroll pozícióját, és csak a nullához közeli scroll állapot után végzi el a változatlan szigorú fejléc-pozíció és viewport-határok ellenőrzését. A tesztelvárásokat nem lazítottuk.
- **Supabase CLI setup Action:** `.github/workflows/ci.yml` `supabase/setup-cli@v1` → `@v3`; a rögzített CLI-verzió továbbra is 3.4.0. A PR #29 ugyanezt a verzióváltást teljes zöld CI/CodeQL/dependency audit mellett validálta.
- **GitHub Actions runtime frissítések:** a CI és az öt automatizációs workflow minden érintett hivatkozásában `actions/checkout@v4` → `@v7`, `actions/setup-python@v5` → `@v7`, illetve `actions/upload-artifact@v4` → `@v7`. A PR #31 és #32 mindhárom ellenőrzése sikeres volt. A PR #30 CI-je egy WebKit mobil-fejléc mérésen bukott el (a teszt 320 px-es oldalsáv-interakció utáni negatív y koordinátát mért); ez indította a fenti tesztstabilizálást.
- **Validációs korlát:** a javításokat a `main` ágra közvetlenül rögzítettük. Az utolsó tesztmódosítás commitja `ab38a893b922517e132fadaf59b0d095ebf45bd1`. Ehhez a SHA-hoz a GitHub Actions lekérdezés még nem adott vissza új futást; a korábbi CI-futások egy része a gyors egymás utáni commitok miatt CANCELLED lett. Ezért a módosítások CI-sikerét még nem állítjuk.
- **Production változatlan:** a javítások nem érintik a Supabase production sémát, adatokat, jogosultságokat, deployt vagy worker/scheduler állapotot. A korábban dokumentált production migration-ledger és Task RPC rollout STOP gate továbbra is érvényes.

---

## Kibővített ellenőrzés – 2026-11-30 (main HEAD 3995bb8)

- **Forrás:** main commit `3995bb868363c8df372d334a2fa8adc7932f09db`; JARVIS CI run [46462870499](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46462870499).
- **CI végeredmény:** mindhárom job SUCCESS: `test`, `backup-restore-integration`, `company-research-postgres-integration`. A CodeQL [46462870483](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46462870483) és a dependency vulnerability audit [46462870411](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46462870411) szintén SUCCESS.
- **Python/UI:** 1 393 passed, 3 skipped, 0 failed; teljes coverage 83,11%, a CI 82%-os minimuma teljesült. A Chromium/Firefox/WebKit Playwright telepítés és a teljes böngészőteszt-lépés SUCCESS. A responsive screenshot és coverage artifact feltöltése sikeres; ez CI-böngészőteszt, nem élő production UI smoke.
- **PostgreSQL 17 backup/restore:** a teljes izolált backup/restore job SUCCESS. A lépések között szerepelt a Supabase CLI-vel végzett izolált migration-history drift/recovery teszt, a 41 repository migration fájlt érintő replay/ellenőrzés, a SECURITY DEFINER jogosultsági mátrix, a service-role lead ACL és a végső katalógus-postcondition. A postcondition kifejezetten igazolta az ownership, RLS, task read policy, 15+ baseline és 19 command-specifikus policy, API grant, audit trigger és privát atomic-approval RPC ACL állapotot. Az izolált restore adatbázison a backup/restore integrációs Python-teszt 1 passed.
- **PGTAP:** a backup/restore jobban a naplóban szereplő, külön számozott suite-ok 272 assertiont fedtek le; a Company Research PostgreSQL job további 84 assertiont futtatott (12 security, 15 lifecycle/quota, 8 hard-budget, 20 lifecycle-edge, 14 concurrency, 15 worker-ops). Mindkét job SUCCESS; a CI-only tesztadatbázis nem production.
- **Company Research:** izolált PostgreSQL 17 adatbázison snapshot, worker lifecycle, kvóta, napi hard budget, lifecycle edge, valódi több-session concurrency és worker-ops tesztek SUCCESS; a worker-ops migráció replayje is sikeres.
- **Éles Supabase read-only ellenőrzés:** a primary projekt migration ledgerében továbbra is 26 bejegyzés van. A `public.tasks` tábla létezik, 0 sorral és 11 oszloppal, köztük `operation_id`; a Task RPC-k és a `private.task_approvals` / `private.task_action_operations` táblák hiányoznak. A célzott Opportunity/Intelligence/CRM review objektumok közül az ellenőrzött hiányzó táblák: `opportunity_assessments`, `intelligence_entities`, `intelligence_relationships`, `lead_company_aliases`, `lead_contact_candidates`, `market_pattern_review_events`, `saas_opportunity_review_events`. A felsorolt Task/CRM/Company RPC-katalógusban 0 találat volt.
- **Éles Task jogosultság-pillanatkép:** RLS aktív, de `FORCE ROW LEVEL SECURITY` nincs bekapcsolva; authenticated SELECT és admin/operator RLS policy-k látszanak, a service_role közvetlen INSERT/UPDATE/DELETE/TRUNCATE grantjai továbbra is megvannak. `auth.users` darabszám 0, ezért élő JWT smoke nem végezhető. Ez nem új hiba, hanem a már ismert Task rollout STOP gate megerősítése.
- **Nyitott production release gate:** a 26 live ledger rekord és a 41 repository migration fájl közötti tartalmi/név szerinti eltérés, a Task RPC hiánya, a service_role direct-write jogosultság, az Auth/JWT smoke hiánya, valamint a korábbi Task idempotency migration verzió-eltérése változatlan. Az izolált CI drift-recovery nem rendezi át a production migration ledgert.
- **Figyelmeztetés:** a backup/restore CI logja jelzi a `supabase/setup-cli@v1` Node.js 20 deprecációs figyelmeztetését; a job ettől sikeres. Ez karbantartási tétel, nem futási hiba.
- **Változtatási határ:** ebben az ellenőrzési körben production SQL csak read-only lekérdezéseket futtatott; nem történt production DDL/DML, grant/revoke, Auth provisioning, deploy, worker/scheduler indítás vagy e-mail küldés.
- **Következtetés:** a repository CI és az izolált PG17 integráció jelenlegi main SHA-n teljesen zöld. Ez önmagában nem jelenti a production adatbázis és az alkalmazás teljes feature-paritását; a production release továbbra is NO-GO, amíg a migration-ledger reconciliation, kompatibilis app rollout és élő Auth/RPC smoke nincs lezárva.

---

## Friss ellenőrzés – 2026-11-30 17:05 CET (main HEAD 7fab5d0)

- A `main` HEAD: `7fab5d0879987fd6ea92b8341e897649ac59f159`.
- Az ehhez a SHA-hoz tartozó JARVIS CI run `46455058009`: a `test`, `backup-restore-integration` és `company-research-postgres-integration` job SUCCESS. CodeQL `46455058006` SUCCESS; dependency vulnerability audit `46455057965` SUCCESS. A korábbi `ac398e4` CI run `46454571957` végül CANCELLED lett; a helyette következő, aktuális HEAD-en futó CI teljesen SUCCESS.
- **Migration-ledger egyeztetés (read-only, primary Supabase):** a repositoryban 41 SQL migration fájl található, a live `supabase_migrations.schema_migrations` listában 26 bejegyzés. A 26 live bejegyzés mindegyike név szerint megfeleltethető repository fájlnak (az eltérő live verziószám ellenére); a repository 15 fájlja viszont nincs a live ledgerben. Ez már nem puszta darabszám-különbség: pontos fájlnév szerinti egyeztetés készült, a 15 fájlt alább külön rögzítjük.
- **A 15 ledgerből hiányzó fájl:** `20261125160000_atomic_task_approvals_and_operations`, `20261125170000_enforce_atomic_task_write_privileges`, `20261125180000_unique_normalized_lead_email`, `20261126120000_atomic_company_lead_identity_and_contact_priority`, `20261126130000_enforce_atomic_company_lead_writes`, `20261127110000_opportunity_scoring`, `20261127120000_opportunity_score_evidence`, `20261127130000_opportunity_assessment_approvals`, `20261127150000_intelligence_graph`, `20261127190000_cross_company_pattern_discovery`, `20261127200000_market_pattern_review_workflow`, `20261128100000_reject_assessments_for_rejected_opportunities`, `20261128110000_saas_opportunity_review_workflow`, `20261128120000_crm_owner_assignment`, `20261128130000_crm_inbound_reply_events`.
- **Migrációs függőségi sorrend és CI-failure-path felülvizsgálat (2026-11-30):** a `ci.yml` teljes PG17 backup/restore lánca explicit módon futtatja a Task RPC 16000 -> Task write-lockdown 17000 -> normalizált e-mail egyediség 18000 -> company identity 12000 -> Opportunity core/scoring/evidence/assessment -> cross-company discovery -> market review -> assessment gate -> SaaS review -> CRM owner/inbound migrációkat, idempotens replayekkel és célzott pgTAP/E2E ellenőrzésekkel. A `20261125180000` hibaüzenete a CI-ben szándékos negatív teszt: izolált fixture-ben két normalizált e-mail ütközésekor a migrációt elvártan meg kell szakítani, majd a teszt ellenőrzi, hogy mindkét lead megmarad és az egyedi index nem jött létre. Ez nem CI-hiba.
- **Release contract gate-ek:** `20261125170000` csak az RPC-alapú Task app verzió sikeres deployja és smoke tesztje után; `20261126130000` csak az összes lead-writer `upsert_company_lead` RPC-re átállása után. A `lead_identity.py` RPC-hívását a `lead_gen.py` és `global_lead_research.py` használja; a `task_actions.py` a `execute_approved_task_action` RPC-t használja. A CI SQL-replay és Python-kód megléte önmagában nem igazol éles app deployt vagy élő Auth/JWT smoke-ot.
- **Javasolt telepítési csomagolás:** (A) Task RPC `20261125160000`, majd kompatibilis app deploy + smoke, és csak utána a közvetlen Task DML-t lezáró `20261125170000`; (B) normalizált e-mail preflight + `20261125180000`, majd cégazonosítás `20261126120000`, és csak az összes writer RPC-re állása után `20261126130000`; (C) az éles Opportunity core-ra `20261127110000` scoring -> `20261127120000` evidence -> `20261127130000` assessment; `20261127190000` discovery és `20261127200000` market-pattern review, majd a 20261128100000 assessment guard és 20261128110000 SaaS review; az Intelligence Graph (`20261127150000`) csak az evidence-store és assessment előfeltételek után; (D) a CRM lifecycle + approved-lead state megléte mellett `20261128120000` owner assignment, majd `20261128130000` inbound reply. A fenti elemek közül több egymástól függetlenül is telepíthető, de a felsorolt szerződéses függőségeket nem szabad átlépni. Ez függőségi terv, nem végrehajtási engedély: a ledger timestamp eltérés és a `supabase migration new`/CLI workflow akadály továbbra is blokkolja az éles migrációkat.
- **Kibővített live katalógus-egyeztetés (read-only, 2026-11-30):** a 26/41 ledger-eltérésen belül a 20261127100000 core Opportunity táblái (business_pain_hypotheses, market_problem_patterns, market_pattern_pains, saas_opportunities) ténylegesen léteznek, de a kapcsolódó későbbi migrációk mezői/indexei hiányoznak: scoring_status, score_evidence, fingerprint, discovery_fingerprint, valamint a pain snapshot egyedi index. Ezért a core migráció jelenléte nem jelenti a teljes Opportunity feature schema jelenlétét.
- **További igazolt hiányok a live katalógusban:** opportunity_assessments, intelligence_entities, intelligence_relationships, lead_company_aliases, lead_contact_candidates, market_pattern_review_events, saas_opportunity_review_events, lead_customer_lifecycle.assigned_to, lead_customer_lifecycle_events.source_message_id, továbbá a kapcsolódó review/CRM/Task RPC-k és indexek. A meglévő intelligence_evidence nem helyettesíti az Intelligence Graph tábláit. A Task approval táblák a private sémában lennének; azokat külön sémaszűrt ellenőrzés kezeli, a fenti publikus objektumlista nem minősíti őket.
- **Kiadási következmény:** az opportunity/CRM/identity/Task migrációkat nem szabad egyetlen „hiányzó 15 fájl” kötegként automatikusan élesíteni. Több egymásra épülő migráció előfeltétele a live core objektumok állapota, az app verzió kompatibilitása, és a migrációs sorrend; a ledger és a tényleges katalógus eltéréseit objektumonként kell rendezni.
- **Éles adatok nem destruktív preflightja (read-only):** a `public.leads` táblán külön, a migráció saját normalizálási szabályait követő SQL-lekérdezés 0 normalizált e-mail duplikátumcsoportot, 0 normalizált cégnév-duplikátumcsoportot és 0 normalizált domain-duplikátumcsoportot talált. A `public.normalize_lead_company_name()` függvény viszont még nincs a live adatbázisban, ezért a preflight a migrációban használt kifejezéseket közvetlenül reprodukálta. Ez kedvező adatminőségi jelzés, de nem bizonyítja a teljes migráció alkalmazhatóságát: a consentelt kontaktjelöltek egyedi kulcsát, az alias-backfillt, a függvény/RPC jogosultságokat és a tényleges app rolloutot még külön kell ellenőrizni. Éles migrációt nem futtattam.
- **Task RPC migráció CI-ellenőrzése:** a `46455058009` backup/restore job naplója kifejezetten tartalmazza a `20261125160000_atomic_task_approvals_and_operations.sql` kétszeri replayét, a párhuzamos approval/operation és lead-linkage versenyteszteket, majd a `20261125170000_enforce_atomic_task_write_privileges.sql` kétszeri replayét és a `task_approval_service_role.test.sql` ellenőrzést. A végső `catalog_postconditions.test.sql` sikeresen lefutott, és a napló szerint a privát atomic-approval RPC ACL postcondition is teljesült. A teljes backup/restore job SUCCESS. Ez erős CI/PG17 integrációs bizonyíték a migrációk és ACL-ek működésére, de nem production alkalmazás és nem élő JWT smoke; a live Supabase katalógusban a függvények/táblák továbbra is hiányoznak.
- **Katalógus-postcondition ellenőrzés (read-only):** a live `public.tasks.operation_id` oszlop létezik (az előző additív DDL eredménye), de a Task approval/operation RPC-k és a `private.task_approvals` / `private.task_action_operations` táblák hiányoznak. A célzott RPC-katalógus lekérdezés nem talált `execute_approved_task_action`, Task approval, CRM owner assignment, CRM inbound reply vagy felsorolt opportunity/company-lead RPC függvényt. A `lead_customer_lifecycle` táblában az `assigned_to` oszlop hiányzik; a `tasks` táblában az `operation_id`-n kívül továbbra is az eredeti Task mezők vannak. Ugyanakkor több olyan domain tábla/funkció jelen van, amelynek migrációja nincs ledgerben (például Opportunity/market-pattern, lifecycle, intelligence-evidence és lead-review objektumok). Ez arra utal, hogy a live séma részben előre provisionált vagy korábban más módon létrejött; ezért a 15 fájl egyikét sem szabad automatikusan „hiányzóként” vakon újrafuttatni.
- A live ledgerben a Task idempotency migration továbbra is `20261130154738` verzióval és `20261125150000_task_creation_idempotency` névvel szerepel. A verzió-eltérés változatlanul nyitott.
- **Következtetés / stop gate:** a név szerinti mapping és a katalógusleltár most már dokumentált, de a migrációk tartalmankénti postcondition mátrixa és a CLI-alapú migration repair egyeztetés nincs kész. Továbbra sem futtatható productionben a `20261125160000` RPC migráció vagy a `20261125170000` direct-write ACL lockdown. Nem történt új production DDL/DML, grant/revoke, Auth provisioning, deploy vagy worker indítás ebben az ellenőrzési körben.
- **Következő biztonságos lépés:** a 15 fájl tartalmát egyenként összevetni a live katalógus-postconditionökkel és a CI backup/restore PG17 replay eredményével; külön jelölni a már létező objektumokat, a ténylegesen hiányzó objektumokat és a csak részben teljesült migrációkat. A ledger kézi módosítása továbbra is tilos.

---

## Friss ellenőrzés – 2026-11-30 (main HEAD ac398e4)

- A dokumentum legfrissebb main commitja: `ac398e4ba70c9710a962b2e8e177bf0f7d3b5fa2` (README állapotfrissítés után).
- Az előző blokkban szereplő Supabase Task migráció ténylegesen lefutott; a production állapotot ezért a korábbi „nem történt production DDL” mondat már nem írja le. Az egyetlen live DDL az `operation_id` oszlop és `tasks_operation_id_uidx` index additív hozzáadása volt. Nincs adat-DML, grant/revoke, Auth user létrehozás, deploy vagy worker indítás.
- A main `20261125160000_atomic_task_approvals_and_operations.sql` statikus ellenőrzése: a privát approval és operation ledger táblák RLS-t kapnak és minden közvetlen szerepkör-hozzáférés visszavonásra kerül; a SECURITY DEFINER függvények `search_path = pg_catalog` beállítást használnak; az auth útvonal `app_metadata.role` alapján admin/operator szerepkört követel meg, anon út nincs; a `service_role` kizárólag approval kiadásra kap EXECUTE-ot, míg a consume/revoke/execute RPC-k authenticated és service_role számára elérhetők. Ez statikus kódreview, nem élő RPC/JWT smoke.
- A main `task_actions.py` ellenőrzött végrehajtási útja az `execute_approved_task_action` RPC-t hívja, nem közvetlen `tasks` INSERT/UPDATE/DELETE hívást. Ez alátámasztja az RPC rollout irányát, de a teljes alkalmazás deployja és élő Auth/JWT tesztje továbbra sincs igazolva.
- A `20261125170000_enforce_atomic_task_write_privileges.sql` közvetlenül visszavonja a service_role INSERT/UPDATE/DELETE/TRUNCATE jogait; csak az RPC migráció és az RPC-t használó alkalmazás deployja után alkalmazható. Most nem futott le.
- A main HEAD `ac398e4...` CI: CodeQL `46454571872` SUCCESS; dependency audit `46454571925` SUCCESS; JARVIS CI `46454571957` backup/restore és Company Research PostgreSQL job SUCCESS, a teljes test job még futott az utolsó ellenőrzéskor. A végleges zöld státuszhoz a test job befejezését is ellenőrizni kell.
- A live migration ledger továbbra is 26 bejegyzést tartalmaz; az új sor verziója `20261130154738`, neve `20261125150000_task_creation_idempotency`. A repository 41 migration fájlja és a live ledger közötti mapping továbbra sincs teljesen reconciliálva. Ne módosítsd kézzel a ledger verzióját, ne nevezd át a migrációt olyan sorrendbe, ami a 16000/17000 rolloutot megelőzi vagy megkerüli. A további live DDL előtt a Supabase CLI `migration repair`/status egyeztetést a hivatalos CLI workflow szerint kell elvégezni.
- **Aktuális biztonságos következő lépés:** migration source/ledger mapping pontos, dokumentált egyeztetése és a 16000 migration CI-s replay/pgTAP teszt eredményeinek ellenőrzése. Production RPC migráció és privilege lockdown addig nem futtatható.

---

## Aktuális frissítés – 2026-11-30 (mainline és Supabase Task schema állapot)

- **Main HEAD:** `b14600d535fcefb1247876e343faecaff4c18a3e`; PR #44 merge-ölve. A mobil topbar 320 px-es szigorú Playwright assertionje Chromium/Firefox/WebKit alatt a PR HEAD CI-jében sikeres. A PR #44 CI `46452447926`: 1393 passed, 3 skipped, 0 failed, 83,11% coverage; PostgreSQL research integration és backup/restore SUCCESS, CodeQL és dependency audit SUCCESS.
- **Merge utáni main CI:** run `46453479787` JARVIS CI minden jobja SUCCESS (test, backup/restore, Company Research PostgreSQL); CodeQL `46453608829` SUCCESS; dependency audit `46453479836` SUCCESS. A main CI tesztjob teljes Playwright/AppTest/unit lépése SUCCESS. CI-artifactok igazolják a böngészőtesztet, nem production böngészős smoke-ot.
- **Live Supabase Task preflight:** a `public.tasks` tábla 0 sort tartalmazott; hiányzott az `operation_id` oszlop és unique partial index; nem volt Task approval RPC vagy `private.task_approvals`/`private.task_action_operations`; `service_role` közvetlen INSERT/UPDATE/DELETE/TRUNCATE granttal rendelkezik. RLS aktív; authenticated SELECT-only.
- **Elvégzett DB-változás:** a `20261125150000_task_creation_idempotency` migration a live `kiutreccucbegskxowek` projekten sikeresen lefutott. Hozzáadta a nullable `public.tasks.operation_id uuid` oszlopot és a `tasks_operation_id_uidx` partial unique indexet. Post-check: oszlop és index létezik, Task sorok száma 0. A live migration ledger a migrációt `20261130154738` verzióval rögzíti, név: `20261125150000_task_creation_idempotency`; ez eltér a repository fájl eredeti timestampjétől, ezért a migration ledger/source mappinget külön dokumentáltan kell reconciliálni.
- **Fontos rollout gate:** a Task approval/operation migration (`20261125160000...`) még NINCS alkalmazva; approval táblák/RPC-k továbbra sincsenek live. A direct-write lockdown (`20261125170000...`) NINCS alkalmazva, és nem is alkalmazható addig, amíg az RPC-enabled app code útvonal production deployja és RPC smoke-ja nincs igazolva. A service_role direct write grant változatlan. A következő migrációt nem szabad vakon futtatni.
- **Migration workflow korlát:** a GitHub connectorral nem áll rendelkezésre repo checkout és Supabase CLI parancsfuttatás, így a kötelező `supabase migration new`/CLI workflow nem volt végrehajtható. A mostani első, additív DB migration az alkalmazásban lévő SQL-lel azonos tartalommal, Supabase migration eszközzel futott le; ezt a workflow-eltérést és a live ledger version mappinget a következő lépésben helyre kell tenni. A további DDL-t addig meg kell állítani, amíg a CLI-alapú repo migration workflow biztosított.
- **Production korlátok:** nem történt adat-DML, grant/revoke, Auth provisioning, deploy, worker/scheduler start vagy outbound email. A Task schema drift részben csökkent, de a teljes Task approval és write-path rollout NEM KÉSZ.
- **Következő sorrend:** (1) main dokumentáció és migration-ledger mapping; (2) a `20261125160000` RPC/table migration pontos CI-s PG17 replay és security review; (3) app write-path deploy sorrend bizonyítása; (4) csak utána a `20261125170000` ACL lockdown. Customer Validation DB/RPC/pgTAP és CRM–Task bridge továbbra is nyitott.

---

## Korábbi állapot – 2026-11-30

- **Tartós ág / baseline:** `main`, legutóbb ellenőrzött main HEAD: `5f4c301afa130b71010f703586e287dd0367ea7c`. A PR #38–#43 integrációja mainen megtörtént.
- **Aktív mobiljavítás:** PR #44, `fix/JARVIS-P0-009-mobile-topbar-release-gate`. A második CSS-javítás CI-je (`46438391505`, commit `88cd423c0439c8e1b157172246abbe0d2f6670bd`) 1390 passed / 3 failed / 3 skipped, coverage 83,11%; a három böngésző 320 px-es topbar assertionje -12 px-es viewport pozíciót mért. Ezután a `4a746dc0bf9e8cae6928a0ddeee039a7aa9baa06` commit a 320 px-es ellenőrzés előtt explicit módon a Streamlit app scroll konténerét és a dokumentumot a tetejére állítja, és diagnosztikai screenshotot/DOM-geometriát ment. A `bc1d3f384e015a88048b13611b7b95784fc81dcc` commit a viewport átméretezése után megvárja a layout stabilizálódását, majd csak ezután állítja a scroll pozíciót és rögzíti a diagnosztikát. A végső PR HEAD `a32d835ffaae6a1ab6c5daa584f836347809ef1e` CI-je (`46439798445`) **SUCCESS**: 1393 passed, 3 skipped, 0 failed, coverage 83,11%. A 320 px-es szigorú topbar assertion Chromium, Firefox és WebKit alatt mind sikeres.
- **PR #44 legfrissebb ellenőrzött HEAD:** `02bec12cbf1d092d5227fdfbec55859266b3b4f1` (2026-11-30). JARVIS CI `46450923837` SUCCESS: a `test`, `company-research-postgres-integration` és `backup-restore-integration` job mind SUCCESS; a teljes unit/AppTest/Playwright tesztlépés és a screenshot/coverage artifact upload is SUCCESS. CodeQL `46450923767` SUCCESS; dependency audit `46450923861` SUCCESS. A tesztlépés az előző, kódot is módosító HEAD-en 1393 passed, 3 skipped, 0 failed, coverage 83,11% volt; a mostani HEAD dokumentációs változtatásokat tartalmaz. PR #44 OPEN, merge nem történt.
- **PR #44 korábbi ellenőrzései:** a Company Research PostgreSQL-integráció, backup/restore, CodeQL és dependency audit sikeres; a korábbi két próbálkozás a 320 px-es topbar assertion miatt bukott; a végső javítás és scroll-diagnosztika után a teljes tesztjob SUCCESS. A javítás CI-ben igazolt; PR #44 továbbra is OPEN, merge nem történt.
- **SECURITY DEFINER Advisor felülvizsgálat (read-only):** a 8 figyelmeztetés mindegyikének EXECUTE jogosultsága `authenticated` számára adott, de anon EXECUTE egyiknél sincs. Mind a 8 függvény üres/fixált `search_path`-pal fut; az auth-kapu `auth.jwt().app_metadata.role`-t használ, `user_metadata`-ra hivatkozás nem látható. A worker control-state `admin/operator/reader` szerepkört enged olvasásra; a pause setter és a lifecycle/email/review műveletek admin/operator szerepkört, a legtöbb érzékeny útvonal `auth.uid()`-t is ellenőriz. Ez jelenleg nem bizonyított jogosultsági rés, hanem felülvizsgálandó, tudatosan kitett RPC-felület; valós admin/operator/reader JWT pozitív és negatív smoke továbbra sincs, mert `auth.users` üres. Production grantot vagy függvényt nem módosítottam.
- **Élő Supabase read-only audit:** a `public.tasks` táblából hiányzik a `operation_id`; a hozzáférhető katalógusban nem található a dokumentált Task approval RPC; a `service_role` közvetlen Task INSERT/UPDATE/DELETE/TRUNCATE jogokkal rendelkezik. A részletes, javítandó eltérés a [GitHub #45 hibajegyben](https://github.com/tamaszsolt2005-hub/jarvis-core/issues/45) követhető. A duplikált #46 hibajegy lezárva #45 duplikátumaként. A PR #44 CodeQL (`46439798281`) és dependency audit (`46439798376`) SUCCESS.
- **Migrációs egyeztetés:** a live ledger 25 sort tartalmaz, a repository 41 migration fájlt. A 16-os számbeli eltérés nem bizonyít hiányzó migrációkat; a live ledgerben átnevezett/verzió-átképezett nevek is vannak. SQL-tartalom és katalógus-postcondition alapján kell egyeztetni, nem számlálással.
- **Production/deploy:** a JARVIS app nincs production deployolva; a hozzáférhető Railway accountban csak a VolleyForm projekt látható. A Supabase projekt read-only auditja nem adott írási engedélyt. Nem történt production DDL/DML, Auth user létrehozás, GRANT/REVOKE, deploy, worker/scheduler indítás vagy outbound email.
- **További nyitott release/feature kapuk:** Customer Validation 5 DB-táblája/RPC-je/pgTAP-ja; CRM Task owner és lifecycle kapcsolat; valós admin Auth/JWT smoke; SECURITY DEFINER figyelmeztetések teljes funkciónkénti felülvizsgálata; élő Gemini/provider smoke; UI/runtime smoke.

**Következő sorrend:** (1) PR #44 csak a kifejezett merge-jóváhagyás után integrálható; (2) dokumentált live Task schema drift részletes migrációs/postcondition mátrixa izolált PG17 tesztekkel; (3) Customer Validation és CRM–Task domain hiányok kódbeli/migrációs tesztelése izolált környezetben; (4) staging/Auth/provider és UI smoke csak megfelelő izolált környezetben. Production módosítás és PR merge külön, konkrét jóváhagyás nélkül tilos.

---

## Aktuális frissítés – 2026-11-28

A részletes, friss állapot és hiánylista: [JARVIS aktuális állapot és még hiányzó feladatok](20261128_CURRENT_STATUS_AND_REMAINING_GAPS.md). A legutóbbi CI 83,17% coverage-et adott, de a mobil fejléc-pozíció ellenőrzése mindhárom böngészőben hibás; a PostgreSQL-integráció, backup/restore, CodeQL és dependency audit zöld. PR #35 draft, nem merge-ölt; a CRM owner assignment migráció nincs productionben.

> **Friss állapot – 2026-11-28, PR #35 HEAD: fa0fa892a14b164c4ac3173578a177d455a20731.** PR #35 nyitott draft, nem merge-ölt. A legfrissebb funkcióleltár és prioritások: [implementation status and roadmap](20261128_IMPLEMENTATION_STATUS_AND_ROADMAP.md), [gap register](20261128_JARVIS_GAP_REGISTER.md). A mobil login/chat browser-ellenőrzések és a Research Ops számláló/költség edge case javítások a branchben vannak. A 8412057 HEAD CI-je f-string syntax errorral bukott; a ca6ba391 javította, de a javító commit friss CI-je még nem igazolt. A korábbi CI-ben PostgreSQL research integration, backup/restore, CodeQL és dependency audit sikeres volt. Friss coverage és screenshot artifact még nincs igazolva. Production DB/deploy nincs módosítva.

 Az aktuális PR #35 állapot, funkcióleltár, hiánylista és fejlesztési terv a [2026-11-28 implementation status and roadmap](20261128_IMPLEMENTATION_STATUS_AND_ROADMAP.md) dokumentumban található. A PR #35 a vizsgálatkor nyitott draft volt, base: `main`, HEAD: `b22635b11a625371fd45f53e9366aa8c59644090`. Ezen a HEAD-en a JARVIS CI tesztjobja 1340 passed / 2 failed / 3 skipped eredménnyel zárult, 83,33% coverage mellett; a két hiba a lead workspace tesztek UI fake-jében volt. A fake javítása új commitot hozott létre; az új HEAD CI-jét még ellenőrizni kell. CodeQL, dependency audit, PostgreSQL research integration és backup/restore integration sikeres volt a korábbi HEAD-en. A felhasználó 82%-os coverage-t elfogadott. Ez nem production vagy staging igazolás.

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

# JARVIS – aktuális állapot és következő lépések

> **AKTUÁLIS FEJLESZTÉSI ÁLLAPOT – 2026-11-27 (PR #34 és PR #35).** A `feature/daily-hard-budget-cap` ág PR #34-e továbbra is open + draft, merged=false. Az Opportunity Engine fejlesztése a `feature/opportunity-center-readonly` ágon, a [PR #35](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/35) részeként található; PR #35 a PR #34-re épül, open + draft, merged=false. A pontos aktuális kód-HEAD-et és CI-állapotot a PR #35 GitHub-oldala mutatja; a branch folyamatosan frissül. Egyik PR sem merge-ölhető külön, konkrét felhasználói engedély nélkül.
>
> **PR #35-ben implementált:** Opportunity Center dashboard; forrásolt céges problémahipotézisek; legalább két különböző vállalathoz kötött, validálható piaci mintázatok; SaaS-jelöltek; hatdimenziós, bizonyítékhoz kötött pontozás; provider-neutral evaluator és session-state előnézet; explicit admin/operator jóváhagyás; immutable, append-only döntési előzmény, idempotenciakulcs, actor/model/version/time és opportunity/pattern snapshot mezők.
>
> **Pontozás:** probléma bizonyítottsága 25%, üzleti érték 20%, fizetési hajlandóság 15%, megvalósíthatóság 15%, újraértékesíthetőség 15%, kockázat 10% fordított irányban. Hiányzó score-dimenzió esetén nincs összpontszám. Minden dimenzióhoz rationale és source evidence szükséges; a hipotézis nem válik automatikusan ténnyé.
>
> **Jogosultság:** hitelesített `admin` és `operator` szerepkör explicit gombnyomással menthet; `reader` csak olvashat; anon nem fér hozzá. A DB trigger ellenőrzi a szerepkört, a validált mintázatot, a két külön céges alátámasztást és a forrás-egyezést. A jóváhagyási előzmény UPDATE/DELETE művelete tiltott. A dashboard user path nem használ service-role írási megkerülést.
>
> **Központi Intelligence Engine:** `intelligence_engine.py` közös provenance szerződés; `20261127140000_intelligence_evidence_store.sql` tartós, append-only `intelligence_evidence` indexet hoz létre. Trigger indexeli a Lead `research_evidence`, a cégdosszié snapshot `evidence_records` és az Opportunity pain evidence rekordokat. A globális leadkutatás kizárólag Google-groundinggel igazolt cégdosszié-tényeket ír strukturált Lead evidence mezőbe; szabad szöveges modell-összefoglalót nem emel bizonyítékká. Az Opportunity Center új Intelligence áttekintő füle forráslinkeket, domain-összesítést és időbélyegeket mutat. A migráció RLS-en keresztül csak authenticated olvasást ad; service_role append-only írásra jogosult. A központi index nincs szinkronizálva külső/korábbi, strukturálatlan Lead jegyzetekből.
>
> **Migrációk:** `20261127100000` core, `20261127110000` scoring, `20261127120000` score evidence, `20261127130000` approval history, `20261127140000` Intelligence evidence store. Ezek a PR branch részei; production adatbázison nem futottak le. A dashboard nincs production deployolva.
>
> **CI és tesztelés:** az Intelligence evidence store pgTAP tesztje 12 assertiont ellenőriz, és a migráció idempotencia-replay is bekerült a CI-be. A dashboard és Lead-kutatás AppTest/unit tesztjei frissültek. A felhasználó kérésére lokális tesztet és kézi CI-dispatch-et nem futtattunk. A pushok automatikus GitHub Actions futást indítanak; az aktuális PR HEAD-hez tartozó CI-t külön ellenőrizni kell. A CI izolált adatbázis, nem production-validáció.
>
> **Következő lépések:** dokumentációs és kód review; a legfrissebb CI eredmény megvárása; Auth/JWT/RLS és migrációk izolált környezetű felülvizsgálata; külön jóváhagyás után staging smoke. Production migration, Auth/RLS éles módosítás, deploy és PR merge továbbra is külön engedélyhez kötött.
**Frissítve:** 2026-11-26  
**Aktív fejlesztési ág:** `main`  
**PR állapot:** #26, #27 és #28 merge-ölve a `main` ágba.  
**PR #28 merge commitja:** `9ceb2f7fdd0130240c15dc4e1701d3fba1bdb53c`  
**Legutóbbi CI:** [#3187](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45900450820), mindhárom job sikeres. A merge commit külön post-merge CI-je nincs igazolva.

A teljes összefüggő leírás: [JARVIS Master Documentation](JARVIS_MASTER_DOCUMENTATION.md).

## Aktuális P1 végrehajtási állapot

> **Frissítés – 2026-11-26:** PR #26–#28 merge-ölve a main ágba. A worker lifecycle, repository/RPC, queue bridge, injektálható grounded Gemini adapter, snapshot-persist→complete, idempotencia, lease/heartbeat/retry/dead-letter és költségelszámolási callback kódban implementált, CI #3187-ben tesztelt. Scheduleres automatikus indítás, élő Gemini/staging smoke, Auth-os snapshot SELECT (fail-closed), teljes manuális dashboard smoke és production deploy még nincs. A napi hard budget cap teljes kikényszerítése még fejlesztendő; production DB és deploy nem módosult.

- A one-shot runtime kötelezően injektált snapshot-adatbázist kap, és a worker sikeres lezárása előtt elmenti a validált dossziét a `company_research_snapshots` táblába.
- A snapshot az `operation_id` alapján determinisztikus UUID-t kap. Ha a snapshot insert sikerült, de a job complete lease-vesztés vagy átmeneti hiba miatt nem, az ismételt worker futás ugyanazt a snapshotot ismeri fel; eltérő tartalommal nem írja felül.
- A mentett snapshot a `lead_id` idegen kulcson keresztül kapcsolódik a leadhez. A snapshot ID és a mentés ténye a job eredményébe is bekerül; a job csak a mentés után complete-elhető.
- A worker külön teszteli a persist → complete sorrendet és azt, hogy mentési hiba esetén nincs sikeres complete, hanem retry/dead-letter útvonal indul.
- A CI új, külön PostgreSQL 17 jobot kapott: izolált fixture, snapshot + worker migrációk, snapshot pgTAP, 15 lifecycle/kvóta assertion és 14 valódi két-session `dblink` race assertion.
- **Ellenőrzési státusz:** A korábbi CI #3136 történeti eredmény; az újabb PR #28 HEAD ellenőrzése a CI #3187, mindhárom job sikeres. A külön PostgreSQL 17 jobban a snapshot-teszt, 20/20 lifecycle/kvóta, 12/12 security és 14/14 konkurencia assertion sikeres. Valódi Gemini API-hívás és production adatbázis-módosítás továbbra sem történt.

## 1. Telepítési és környezeti állapot

- A JARVIS Streamlit alkalmazás helyi fejlesztés alatt áll.
- Nincs kiválasztott JARVIS production app-host vagy production alkalmazás URL.
- A létező Supabase production projekt különálló adatbázis; nem jelenti az alkalmazás deployját.
- A jelenlegi feature branch migrációi nem lettek production adatbázisra alkalmazva.
- A Railway `VolleyForm` projekt nem JARVIS.

## 2. Mi van már a kódban?

### Meglévő JARVIS-alapok
- Magyar nyelvű Gemini chat és üzleti kontextus.
- Explicit kérésre indított, grounding-alapú leadkutatás, legfeljebb 15 új cég/futás.
- Cégazonosítás és duplikációszűrés közös íróúttal.
- Lead scoring, kutatási bizonyosság és belső workflow-ajánlások.
- Task létrehozás/módosítás/lezárás jóváhagyásos útvonallal.
- Read-only task center és consent-aware follow-up queue.
- Outcome-alapú belső következő lépések.
- Üzleti memória, napi briefing, analitika és audit.
- Bejövő e-mail/inbox komponensek konfigurációtól függően; outbound küldés hard-disabled.

### PR #27 – cégkutatás első szelete
- Strukturált üzleti tények és nyilvános szakmai döntéshozói kontextus bekérése.
- `company_dossier.py`: forrás URL és grounding domain ellenőrzés, engedélyezett ténykategóriák, privát elérhetőségek kizárása.
- Dosszié snapshot metaadat: UUID, UTC időbélyeg, schema version és SHA-256 fingerprint.
- `company_research_store.py`: validált, append-only snapshot mentés és korlátozott történetlekérdezés.
- `company_research_snapshots` SQL migráció: RLS engedélyezés, anon/authenticated tiltás, service_role SELECT/INSERT.
- Fail-closed dosszié-frissességi szabály.
- `company_research_policy.py`: elutasítás/opt-out kizárása, két válasz nélküli utánkövetés után automatikus refresh szüneteltetése, meg nem keresett leadek megtartása.
- `company_research_refresh_planner.py`: read-only stale candidate kiválasztás, uncontacted prioritás, friss snapshot kihagyása, duplikációszűrés és limit.

## 3. Mi nincs még kész?

- A planner bekötése a DB-ből lapozva beolvasott leadekhez és legfrissebb snapshotokhoz.
- Automatikus cégkutatási scheduler és háttérworker.
- Claim/lease, heartbeat, retry limit, dead-letter és költség/rate limit a kutatási workerhez.
- A refresh policy bekötése a teljes CRM/outreach eseményállapotba.
- A két follow-up limit megbízható érvényesítése ténylegesen elküldött eseményekből.
- Kutatási előzmény és frissítési státusz UI.
- Bizonyítékokra épülő üzleti problémahipotézis motor.
- Egyedi SaaS-termékötlet-generálás és rangsorolás.
- Globális és cégenkénti „mit ne ajánljunk” napló.
- Személyre szabott ajánlati csomag és outbound compliance gate.
- Teljes értékesítési pipeline és szerződéses projektindítás.
- AI-assisted fejlesztési, tesztelési és átadási folyamat.

## 4. Kutatási frissítési szabály – tervezett viselkedés

| Cég állapota | Frissítési döntés |
|---|---|
| Még nem kerestük meg | Kutatható |
| 0–1 válasz nélküli follow-up | Kutatható |
| Legalább 2 válasz nélküli follow-up | Automatikus frissítés szünetel |
| Kifejezett elutasítás | Kizárva |
| Leiratkozás / do-not-contact | Kizárva |
| Érdeklődés / későbbi egyeztetés | Kutatható, felülvizsgálható |
| Nem besorolt bejövő válasz | Nem tekinthető válaszhiánynak |

A policy önmagában nem küld üzenetet, nem módosít lead státuszt, és nincs workerbe kötve. A kutathatóság nem jelent kapcsolatfelvételi engedélyt.

## 5. Következő fejlesztési sorrend

1. A PR #26–#28 integrációja megtörtént; következő lépés a main ágon a fennmaradó költségkorlát, scheduler és Auth/RLS feladatok fejlesztése.
2. A dokumentált snapshot migráció és store kód további ellenőrzése.
3. A read-only planner bekötése lapozott lead- és snapshot-lekérdezéshez, majd tesztelés nagy adathalmazon.
4. Megbízható outreach eseményszámláló és állapotmapping a follow-up policy-hoz.
5. Idempotens, jóváhagyott ütemezésű kutatási worker.
6. Kutatási UI és emberi ellenőrzés.
7. Ezután üzleti problémahipotézis és SaaS-ötletmotor.

## 6. Változtatási és biztonsági határok

- A PR #26, #27 és #28 2026-11-26-án merge-ölve lett a main ágba.
- Production Supabase DDL/DML, migration, GRANT/REVOKE, Auth/RBAC, secret és infrastruktúra módosítása tilos külön engedély nélkül.
- Production deploy és outbound e-mail küldés nincs engedélyezve.
- CI zöld státusza csak az adott SHA-ra és az adott tesztkörnyezetre érvényes.


## Közös pontozási modell

A Lead prioritás és az Opportunity Score közös scoring_core.py számítási magot használ, de külön súlyozott dimenziókkal és eltérő üzleti jelentéssel. A Lead prioritás cégek kutatási sorrendjét segíti; az Opportunity Score a több cégnél visszatérő probléma SaaS-megoldásának értékét becsüli. Hiányos dimenzió esetén egyik sem ad végső pontszámot. A régi lead_scoring.py::score_lead csak adatmező-teljességi heurisztika.

## Opportunity Engine – aktuális fejlesztési állapot

A PR #35-ben a C stratégiához illeszkedő első Opportunity Engine-szelet készült el: egyedi céges problémákból indul, több cégen át ismétlődő mintázatokat kapcsol össze, majd SaaS-jelölteket rangsorol. A dashboard az Opportunity Center oldalon biztosítja a céges problémák, piaci mintázatok, SaaS-ötletek, értékelési előnézet és döntési előzmények áttekintését.

**Kódban implementált:**
- forrásolt cégprobléma-hipotézisek confidence és státusz mezőkkel;
- validált piaci mintázat csak legalább két különböző céghez kötött problémával;
- alátámasztásvesztés esetén automatikus `under_review` visszaminősítés;
- SaaS-jelöltek, hatdimenziós súlyozott pontozás és dimenziónkénti rationale/evidence;
- provider-neutral evaluator, explicit előnézet és elégtelen bizonyíték esetén pontozás nélküli kimenet;
- admin/operator által explicit gombnyomással menthető, append-only értékelési előzmény;
- reader read-only hozzáférés, actor attribution, idempotenciakulcs, immutable snapshotok;
- DB triggeres ellenőrzés a szerepkörre, pattern állapotra, két cégre és forrás-egyezésre.

**Nem állítható késznek:** a PR nincs merge-ölve; migrációk production DB-re nem kerültek; nincs production deploy; nincs valós ügyfél-validáció, piaci méret/versenytárs/árazási validáció és unit economics kalibráció. A preview Gemini-hívást indíthat, de önmagában nem ment; mentés csak külön jóváhagyásra történik.

**Következő sorrend:**
1. A PR #35 aktuális HEAD-jéhez tartozó CI eredmény megvárása és review; a lokális tesztfuttatás a felhasználó kérésére elmarad.
2. Az approval migration és az RLS/JWT viselkedés izolált CI-környezetű eredményének áttekintése.
3. A cégdosszié history és Opportunity Center eltérő hozzáférési modelljének dashboard-szintű hibakezelése.
4. Evidence minőségi szabályok és az evaluator dimenziónkénti üzleti kalibrálása.
5. Piaci alternatívák, TAM/SAM/SOM, árképzés és unit economics elemzés, majd emberi ügyfél-validáció.
6. Csak külön engedéllyel staging/production migráció, Auth/RLS éles változtatás vagy deploy.

Részletes adatmodell, score-képlet, forrásmodell és biztonsági szabály: [Opportunity Engine dokumentáció](OPPORTUNITY_ENGINE.md).

## 7. Új fejlesztési fókusz – 2026-11-26

A PR #28 a cégkutatási előzmények read-only dashboardját vezeti be. A navigációs routing hiányát a 2fa7b9410d5cbd49140391a633853ad73d81a1b9 commit javítja. Az új CI elindult; a javítás teljes CI-eredménye még nincs igazolva. A felület Auth esetén fail-closed, nem használ service-role megkerülést.

A háttérmotor DB-független lifecycle, tartós repository/RPC adapter, planner queue bridge, egyszeri injektált worker, bounded exponential retry, explicit heartbeat callback, admission policy, grounded Gemini provider adapter és atomikus budget reservation formájában implementált. A scheduleres automatikus indítás és az élő Gemini/staging futás még nincs bekapcsolva. Production DB, migrációfuttatás, deploy és outbound e-mail továbbra is tiltott külön jóváhagyásig.

A felhasználó kérése szerint a kisebb módosítások után nem állunk meg külön ellenőrzési körre: több összefüggő funkció elkészülte után futtatunk átfogó ellenőrzést.


### 7.1 Háttérmotor első implementációja

A PR #28 ágán már szerepel a company_research_jobs.py tiszta, DB-független job-lifecycle modul és a tests/test_company_research_jobs.py tesztcsomag. Megvalósított elemek: queued/running/retry_wait/succeeded/dead_letter állapotok; stabil operation ID; lease claim és expiry utáni reclaim; tulajdonoshoz kötött heartbeat és completion; véges retry és dead-letter. A tartós tárolás és az atomi RPC claim is implementált; a worker kódja injektált handlerrel futtatható. Scheduleres automatikus indítás még nincs. A kapcsolódó CI #3187 sikeres.


### 7.2 Tartós háttérmotor – repository adapter szerződés

A tartós repository-réteg kódja és a planner-queue híd már hozzáadva a PR #28 branchhez. A szerződés DB-független `CompanyResearchJobRepository` protokollt és injektált Supabase klienst használó adaptert határoz meg. A Supabase adapter nem hozhat létre saját klienst, nem olvashat környezeti service-role secretet, és importáláskor sem kapcsolódhat adatbázishoz.

Kötelező adattárolási invariánsok:
- `operation_id` adatbázis-oldali UNIQUE kulcs; az ismételt create idempotensen a már létező jobot adja vissza.
- A claim, heartbeat, complete és fail műveletek adatbázis-oldali RPC-szerződésen keresztül, egyetlen tranzakcióban és feltételes állapot-/lease-ellenőrzéssel történnek.
- A Python oldali SELECT+UPDATE nem tekinthető atomi claimnek.
- A worker az aktuális, le nem járt lease tulajdonosaként végezhet heartbeatet és lezárást; lejárt vagy lecserélt lease-szel rendelkező worker nem írhatja felül az új tulajdonos állapotát.
- A repository metódusok validált job objektumot adnak vissza, vagy egyértelműen jelzik a konfliktust/nem jogosult állapotot.
- A fake repository tesztek a protokoll és az adapter leképezését ellenőrzik; az SQL/RPC konkurencia-viselkedés külön izolált adatbázis-integrációs tesztet igényel.

Az SQL migration csak verziókezelt repository-fájl lehet. A job tábla belső worker-adat: RLS bekapcsolva, PUBLIC/anon/authenticated hozzáférés tiltva, kizárólag backend service role számára engedélyezett műveletek. A migrationt és RPC-kat production Supabase-re nem alkalmazzuk. Ez a fázis nem tartalmaz scheduler-t, Gemini kutatás-végrehajtást vagy outbound mellékhatást.


A megvalósított fájlok: `company_research_job_repository.py` (Protocol + injektált Supabase RPC adapter), `company_research_refresh_queue.py` (planner jelöltek idempotens jobként sorba állítása), `supabase/migrations/20261126153000_company_research_jobs.sql` (service-role-only job tábla és tranzakciós RPC-kontraktus), valamint fake kliens/repository tesztek. A migration kizárólag repository-fájl, nem lett futtatva. A funkciócsomag elkészülte után lekértük az aktuális head workflow-run és combined-status adatait; mindkettő üres listát adott, ezért a CI eredménye jelenleg nem igazolt.


### 7.3 Egyszeri worker-orchestration

A PR #28 ágán elkészült a `company_research_worker.py`: injektált repositoryból legfeljebb egy előkészített jobot claimel, injektált handlerrel feldolgozza, majd complete vagy bounded fail művelettel lezárja. A grounded Gemini handler adapter implementált, de élő API-hívás és scheduleres automatikus futtatás nincs bekapcsolva. A handler hibáinak szövege nem kerül a job rekordba, csak korlátozott hibakód és általános, titokmentes üzenet. Lejárt lease esetén a worker nem jelenti sikeresnek a műveletet.


### 7.4 Retry backoff finomítása

Következő kódszelet: determinisztikus, exponenciális és felső korláttal védett retry késleltetés. A worker az attempt_count alapján növeli a várakozást, de konfigurált maximum fölé nem léphet; a retry továbbra is bounded, dead-letterbe kerül a limitet elérő job. Ez nem helyettesíti a globális rate limitet vagy költségkeretet.


### 7.5 Kutatási admission policy

A következő egység egy tiszta, DB-független admission döntés: óránkénti globális joblimit, domainenkénti napi limit, párhuzamos joblimit és napi költségkeret ellenőrzése. A költség egész mikro-USD egységben szerepel, lebegőpontos kerekítési hibák nélkül. A policy csak a megadott usage snapshot alapján dönt; tartós számlálást és atomikus foglalást későbbi repository/RPC réteg biztosít.


### 7.6 Hosszú jobok lease-heartbeat támogatása

A worker handler heartbeat callbacket kap. A Gemini provider adapter a hosszú szinkron API-kérés alatt konfigurálható időközönként háttérszálból frissíti a lease-t; hamis heartbeat vagy callback-kivétel esetén a provider eredményét eldobja, és a worker nem complete-olhatja sikeresként.


### 7.7 Admission és költségkeret – első implementáció

Elkészült a `company_research_admission.py` DB-független policy, amely globális óránkénti joblimitet, domainenkénti napi limitet, párhuzamos joblimitet és napi költségkeretet vizsgál egész mikro-USD egységben. A `company_research_refresh_queue.py` új admission-aware enqueue útvonala egyetlen batchen belül frissíti a helyi usage snapshotot, így a batch nem lépi túl saját kvótáját. Több párhuzamos folyamat közötti hard limithez még atomikus DB reservation szükséges; ez a Python policy önmagában nem biztosít globális költségplafont.

A Gemini provider adapter a worker callbackjét leállítható daemon szálból, konfigurálható időközönként hívja a szinkron provider-kérés alatt; a szál a kérés lezárásakor leáll.


### 7.8 Worker- és idempotencia-hardening

A worker most már ellenőrzi a claim válasz alakját, a handler eredményének JSON-kompatibilitását és maximális méretét (alapértelmezésben 256 KiB), másolatot ad a handlernek a payloadból, és a provider által adott hibakódot szűri, hogy titok vagy tetszőleges szöveg ne kerüljön a job állapotába. A repository create művelete az `operation_id` egyezése mellett a `job_type`, `lead_id` és payload egyezését is megköveteli; azonos idempotency key eltérő tartalommal konfliktus. A domain kvótakulcsok kis-/nagybetűtől függetlenül normalizálódnak.

A költségbecsléshez elkészült az `estimate_research_cost_microusd()` egész számú, felfelé kerekítő segédfüggvény. A szolgáltatói tokenárakat a hívó adja át; a kód nem tartalmaz beégetett modellárakat.


### 7.9 Atomikus worker concurrency limit

A claim RPC most már tranzakciós advisory lockkal sorosítja a claim döntéseket, megszámolja az aktív, le nem járt lease-eket, és csak a konfigurált párhuzamossági plafon alatt vesz fel új jobot. A Python repository és az egyszeri worker a `max_concurrent_jobs` értéket átadja az RPC-nek. Ez a korlát a claim műveletnél érvényesül, nem pusztán az enqueue előtti usage snapshotban. A SQL migration repository-fájl marad, production adatbázisra nem futott le; izolált PostgreSQL konkurenciateszt még szükséges.


### 7.10 Atomikus költségfoglalás és tartós worker-audit

A job létrehozása most `company_research_job_create(jsonb,bigint,bigint)` RPC-n keresztül történik. A tranzakció napi UTC budget advisory lockot vesz fel, összeadja az adott nap tartós költségfoglalásait, és a job rekorddal egy tranzakcióban rögzíti az új reservationt. A budget túllépés rögzített, nem érzékeny hibakóddal utasítja el az enqueue-t; a queue ezt `daily_cost_limit` okként jelzi. Az operation ID idempotens újraküldése nem foglal újra költséget.

Elkészült a `company_research_budget_reservations` tábla, valamint az append-only `company_research_job_audit`. A létrehozás, claim, heartbeat, sikeres lezárás, retry/dead-letter és végső lease-expiry események tranzakciósan auditálódnak. Az audit tábla service_role számára SELECT/INSERT jogosultságú; UPDATE/DELETE nincs adva. A reservation előzetesen becsült összeget foglal; az actual-cost extractor és a complete RPC tranzakciós settlementje implementált. Az actual cost meghaladhatja a becslést, ezért a napi hard cap túllépés elleni védelem még fejlesztendő. A globális óránkénti és domain napi limit továbbra is csak a jelenlegi snapshotos admission rétegben érvényesül, nem atomikus DB reservation.

A migration továbbra is csak repository fájl, production DB-re nem lett alkalmazva. Izolált PostgreSQL tranzakciós/konkurenciateszt szükséges a tényleges adatbázis-garancia igazolásához.

A `SupabaseCompanyResearchJobRepository.list_audit()` korlátozott, legfeljebb 1000 eseményt visszaadó, service-role-only RPC olvasási útvonalat is biztosít operation ID szerint. A dashboard még nincs erre az audit streamre rákötve.


### 7.11 Atomikus hourly és domain rate limit

A job-create RPC immár adatbázisoldalon is kikényszeríti a globális óránkénti joblimitet és a domainenkénti napi limitet. A budget-, hourly- és domain-ellenőrzések egy közös tranzakciós advisory lock alatt futnak, az idempotens operation ID visszajátszás pedig a korábbi jobot adja vissza, nem fogyaszt új kvótát. A DB a létrehozási időt maga állítja be, így a kliens nem tud régi `created_at` értékkel kvótát megkerülni. A domain összehasonlítás kis-/nagybetűtől független.

A worker concurrency plafon továbbra is külön, atomikus claim RPC-ben érvényesül. A napi költségkeret becsült költségfoglalással védett; az actual-cost settlement callback és a tranzakciós elszámolás implementált. A becslést meghaladó tényleges költség miatti hard cap túllépés még külön védelemre szorul. Az hourly/domain limit a job létrehozásokat számolja, beleértve a később sikertelen jobokat is.


### 7.12 Tényleges költség elszámolása

A worker opcionális `actual_cost_extractor` callbacket fogad. Ha a provider handler a normalizált, JSON-kompatibilis eredményből tényleges költséget tud számolni, a worker azt nemnegatív egész mikro-USD értékként átadja a complete RPC-nek. A job sikeres lezárása és a reservation `settled` állapotba állítása egy tranzakcióban történik; a becsült foglalást a tényleges költség váltja fel, és az audit esemény is rögzíti az actual cost értéket. Ha nincs extractor, a becsült reservation megmarad, tehát a rendszer konzervatívan számol. A provider adapter kódban be van kötve a worker handlerhez; élő szolgáltatói hívás nélkül valós tokenhasználatot még nem validáltunk.

A régi, snapshot admission nélküli refresh enqueue útvonalat is lezártam: mostantól kötelező megadni a becsült költséget és a limit-konfigurációt, és az adapter ugyanazokat az adatbázisoldali költség/hourly/domain paramétereket küldi be. Így egyik Python enqueue belépési út sem hagyja ki a hard DB kvótákat.


### 7.13 Gemini grounded research execution adapter

Elkészült a `company_research_execution.py` provider adapter rétege. A `GeminiGoogleSearchCompanyResearchProvider` injektált Gemini klienssel és modellel működik, Google Search grounding eszközt kér, legfeljebb három próbálkozással és exponenciális backoff-fal kezeli a tranziensekre korlátozott retry-t. A grounding URL-eket a provider metaadataiból veszi át; a `build_company_dossier` csak az ezekkel egyező hostokról származó tényeket tartja meg. A döntéshozói mezők kizárólag nyilvános szakmai kontextust tartalmazhatnak; privát e-mail és telefonszám nem kerül a dossziéba.

A workerhez `make_company_research_handler()` adapter adható. A Gemini provider adapter a szinkron API-kérés és retry-időszak alatt konfigurálható időközönként háttérszálból frissíti a lease-t. Hamis heartbeat vagy callback-kivétel esetén a provider eredményét eldobja. A provider tokenhasználatot visszaadja, a konfigurált input/output tokenárakból `make_gemini_actual_cost_extractor()` számol mikro-USD actual costot. A tokenárakat a hívó adja meg, nincs beégetett árazás.

Fontos: a Gemini kliens és modell injektált; a modul nem olvas secretet, nem hoz létre klienst, és nem indít önálló API-hívást. A worker→provider→dossier→snapshot→lead→complete/audit kódút implementált és CI-vel tesztelt; valós provider hívás és éles scheduleres futtatás nincs bekapcsolva. Outbound e-mail továbbra is tiltott.

A `company_research_runtime.py` explicit composition root is elkészült: `run_company_research_worker_once()` összeköti az injektált repositoryt, Gemini grounding providert, one-shot workert és konfigurált tokenáras actual-cost extractort. Importkor nem futtat semmit, nem készít klienst vagy secretet; kizárólag explicit függvényhíváskor claimel legfeljebb egy jobot. Scheduler, dashboard trigger és automatikus háttérfuttatás továbbra sincs.


### 7.14 Hosszú Gemini-kérések lease-heartbeat javítása

A Gemini provider adapter most a teljes szinkron API-kérés és retry-időszak alatt periodikusan megújítja a lease-t a worker heartbeat callbackjén keresztül. A heartbeat külön leállítható daemon szálon fut; lease-vesztéskor a provider eredménye nem használható fel. A javítást két célzott teszt fedi, a teljes CI-ellenőrzés az új PR head SHA-ján következik.


## 8. Főrendszer-készültségi felmérés – 2026-11-26

A legfrissebb összesített funkcióleltár, a „kész főrendszer” elfogadási feltételei, valamint a P0/P1/P2 és production release teendők külön dokumentumban szerepelnek: [JARVIS_MAIN_SYSTEM_READINESS.md](JARVIS_MAIN_SYSTEM_READINESS.md). A P1 worker→provider→dossier→snapshot→lead FK→job completion út kódoldali runtime-integrációja és a PostgreSQL worker lifecycle/kvóta/konkurencia tesztek a PR #28 HEAD-en CI-vel igazoltak (Run #3136). Még hátra van a valós Gemini provider smoke, Auth/RLS szerepkörteszt, a teljes helyi manuális dashboard smoke és néhány worker lifecycle peremfeltétel mélyebb SQL-lefedése.


## 9. Dashboard navigációs audit – 2026-11-26

A Chat, Feladatok, Analitika, Cégkutatás, Audit napló és Beállítások navigációs útvonalait áttekintettük. A Settings korábban csak dekoratív HTML volt; most dedikált, kattintható, read-only konfigurációs oldal, titokértékek megjelenítése nélkül. A rendszerdiagnosztika csak kézi indításra fut, és jelzi a Gemini próbakérés lehetséges költségét. Auth módban a Settings settings.read jogosultságot igényel, a teljes diagnosztika admin-only. A runtime titkok, Auth/RBAC, RLS és outbound e-mail zár UI-ból nem módosítható.

A Feladatközpont üres tasklista esetén korábban elrejtette az utánkövetési sort; a korai visszatérést javítottuk és AppTestet adtunk hozzá. A Cégkutatás Auth/RLS módban továbbra is fail-closed, az Audit külön Supabase Auth-admin belépést kér. A dashboard tesztcsomag két Settings teszttel és egy üres tasklista/utánkövetés regressziós teszttel bővült. Az audit utáni új HEAD teljes CI-ellenőrzése még szükséges.


## 8. Központi konfiguráció- és hibakezelés – 2026-11-26

A PR #28 ágán egységes, titokmentes hibakategorizálás készült a `jarvis_errors.py` modulban. A rendszer külön kezeli a hiányzó/hibás konfigurációt, jogosultság- és hitelesítési hibát, API-kvótát/rate limitet, hálózati hibát, timeoutot, átmeneti szolgáltatáskiesést és hibás kérést. A kategóriához magyar, műveleti útmutatót adó üzenet tartozik; a szolgáltatói hiba teljes szövege és a secret nem kerül a chat felületére.

A Gemini kliens a kategorizálás alapján korlátozottan újrapróbálkozik hálózati, timeout, rate limit és átmeneti szolgáltatáshibánál. Hitelesítési és jogosultsági hibára nincs retry vagy másik jogosultsági útvonal. A dashboard chat megőrzi a megállási szakaszt, de a felhasználónak csak biztonságos, kategorizált segítséget mutat. A titokmentes naplózás továbbra is best-effort; naplózási hiba nem írhatja felül az eredeti hibát.

A hozzáadott tesztek lefedik a hibakategóriákat, a secret UI-ból való kizárását, a hálózati retryt és az auth/permission fail-closed viselkedést. A teljes CI-t az összefüggő fejlesztési csomag lezárásakor kell futtatni; az implementáció önmagában még nem jelent zöld CI-t. Production konfiguráció, DB, jogosultság, secret és infrastruktúra nem módosult.


Történeti CI-hibajegyzet: a #3019 két AppTest elvárása később javítva lett. A frissebb PR #28 HEAD CI #3187 mindhárom jobja sikeres; a korábbi hiba nem aktuális blokkoló.


## 9. Következő munka és ellenőrzési terv – 2026-11-26

A felhasználói tesztelési elvárás szerint nem ismételjük meg minden commit után a teljes, már korábban igazolt tesztcsomagot. A célzott tesztelési szabályokat és a még hiányzó ellenőrzéseket a [JARVIS_REMAINING_WORK_REPORT.md](JARVIS_REMAINING_WORK_REPORT.md) tartalmazza.

A konfigurációs és runtime hibakezelési kód bekerült: hiányzó/hibás kötelező secret, hibás Supabase HTTP(S) URL, hálózati hiba, timeout, API rate limit/kvóta, szolgáltatáskiesés, hitelesítési és jogosultsági hiba kategorizálása. A Gemini modellváltás kizárólag rate-limit/szolgáltatás-túlterhelés esetén engedélyezett; hitelesítési és permission hiba esetén nincs fallback. A felhasználói felület kategorizált, titokmentes segítséget mutat.

Történeti CI #3019 összefoglaló; ezt a hibát a későbbi commitok javították. A jelenlegi dokumentációs referencia a PR #28 HEAD CI #3187, amely teljesen sikeres.


### 7.9 PostgreSQL worker konkurencia- és kvótatesztek

A PR #28 ágon elkészült két új SQL tesztfájl, de futtatási eredmény még nincs:
- `supabase/tests/company_research_jobs.test.sql`: 15 pgTAP assertion az idempotenciára, napi költségfoglalásra, óránkénti/domain kvótára, claim plafonra, heartbeat-re, actual-cost settlementre és auditra.
- `supabase/tests/company_research_jobs_concurrency.test.sql`: 14 pgTAP assertion két független `dblink` PostgreSQL sessionnel. Valódi párhuzamos budget reservation és párhuzamos worker claim versenyt indít.

Következő lépés: a helyi Supabase/PostgreSQL elindítása után `supabase test db` futtatása izolált környezetben, majd az esetleges hibák javítása és az eredmény commit SHA-hoz kötött dokumentálása. A concurrency teszthez `dblink` extension kell. A production DB-n sem tesztet, sem migrációt nem futtatunk. A jelenlegi napi keret a becsült költséget foglalja le, majd a tényleges költséget könyveli; alulbecslés esetén a tényleges költés meghaladhatja a becsült keretet, ezért a valódi hard cap külön tervezési feladat.


## Aktuális állapot – 2026-11-26, CI #3121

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
2. **[KÉSZ – CI #3136, izolált PostgreSQL 17]** `company_research_jobs_lifecycle_edges.test.sql`: 20/20 lifecycle/kvóta assertion; `company_research_jobs_security.test.sql`: 12/12 security assertion; `company_research_jobs_concurrency.test.sql`: 14/14 valódi, két `dblink` sessionnel futó konkurencia assertion; a snapshot-tároló SQL teszt is sikeres. A futtatás kizárólag eldobható CI-adatbázisban történt.
3. Worker lifecycle teljesítése/tesztelése: lease expiry és reclaim, heartbeat, párhuzamos claim és concurrency plafon, retry/dead-letter, idempotencia, óránkénti/napi/domain kvóták, actual-cost settlement és audit tranzakció.
4. Auth/RLS izolált szerepkörtesztek: reader/admin, valós JWT, RPC, service-role kizárólag trusted server oldalon; fail-closed és nincs jogosultsági fallback.
5. Valódi Google GenAI SDK/izolált staging integrációs próba: 429, 503, timeout, auth, grounding metadata, usage/cost és retry/heartbeat; production kulcs és production DB nélkül.
6. Teljes helyi manuális dashboard smoke: Chat, Feladatok, Analitika, Cégkutatás, Audit, Beállítások; üres adat, hiányzó/hibás konfiguráció, hálózat, kvóta és permission állapotok.
7. Chat gyorsműveletek valódi kattintható műveletté alakítása; user preference mentés csak jóváhagyott adattárolási modell alapján, a titkok és biztonsági zárak változtathatatlanul hagyásával.

**P2 – későbbi terméképítési szakasz:** scheduler/automatikus háttérkutatás; SaaS-ötletmotor és piaci alternatívaelemzés; globális és cégenkénti tiltó/ütközésnapló; ajánlatgenerálás és outreach workflow; jogszerű marketing-hozzájárulás/suppression modell; outbound e-mail külön engedélyezés után; AI-assisted termékfejlesztés és build/test/release pipeline.

### PR és környezeti állapot

PR #26, #27 és #28 merge-ölve a main ágba; a stacked PR-lánc lezárult. A JARVIS app helyi fejlesztés alatt van, nincs production app-host/deploy. A production DB-n nem történt módosítás; nincs production migration, deploy, secret-változtatás vagy e-mailküldés. A dokumentált CI nem jelent production readiness-t.


### 7.8 Worker SQL-életciklus szélső esetei – 2026-11-26

A korábbi 15 lifecycle/kvóta és 14 konkurencia assertion mellé új, 20 assertionös izolált PostgreSQL pgTAP csomag készült: `supabase/tests/company_research_jobs_lifecycle_edges.test.sql`. Lefedi az expired lease reclaimet és tulajdonosváltást, a régi worker heartbeat/complete tiltását, retry_wait átmenetet, max-attempt dead-lettert, végső próbálkozás utáni lease-expiry dead-lettert, valamint az UTC napi budget rollover viselkedését. A teszt bekerült a PostgreSQL 17 CI jobba és a migration-contract teszt is ellenőrzi a CI bekötést. A commit elkészült; a tényleges pgTAP futási eredmény az új head CI-jéhez kötött, addig nem tekintjük igazoltnak.


### 7.9 Worker RPC / RLS jogosultsági tesztek – 2026-11-26

Az előző lifecycle-edge csomag mellé elkészült a `supabase/tests/company_research_jobs_security.test.sql` 10 pgTAP assertionnel. Ellenőrzi a három worker tábla RLS-bekapcsolását, az anon és authenticated közvetlen táblaelérésének tiltását, a service_role szükséges és korlátozott táblajogosultságait, a hat worker RPC kizárólag service_role általi futtathatóságát, valamint az audit append-only jogosultsági határait. A PostgreSQL 17 CI job futtatja, a Python migration-contract teszt pedig ellenőrzi a CI bekötést. A tényleges futási eredmény az új head CI-jéhez kötött.


### 7.10 Gemini SDK és Auth/RLS regressziós tesztek – 2026-11-26

A Gemini hibakezelési tesztek kiegészültek a Google GenAI SDK tényleges `ClientError`/`ServerError` kivételosztályaival: 429 RESOURCE_EXHAUSTED, 503 UNAVAILABLE, 504 DEADLINE_EXCEEDED, 403 PERMISSION_DENIED, 400 API_KEY_INVALID és 500 INTERNAL. A generate_text tesztek ellenőrzik a valós SDK-kivétel retry viselkedését, valamint hogy auth/permission hibánál nincs retry. A tesztek mockolt model klienssel futnak, élő API-hívás nélkül; mockolt HTTP transport még nincs bekötve.

Az Auth tesztek külön ellenőrzik, hogy a tárolt kliensoldali role és a user_metadata role nem írhatja felül a frissen lekért, szerveroldali app_metadata role-t, és hogy nem megerősített fiókkal a refreshelt session is elutasításra kerül. A worker security pgTAP csomag 12 assertionre bővült: a snapshot history RLS-ét, publikus role-ok kizárását és service_role append-only jogosultságát is ellenőrzi. Az új futások eredménye a friss CI-hez kötött.


## Aktuális státusz felülvizsgálata – 2026-11-26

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


## Intelligence Graph – új fejlesztési réteg

A PR #35 branch tartalmazza a `intelligence_entities` és `intelligence_relationships` származtatott gráftáblákat, forrásrekordokat szinkronizáló triggeres karbantartást, idempotens backfillt, a `intelligence_graph.py` bounded Graphviz projection modult és az Opportunity Center új **Intelligence Graph** fülét. A gráf a meglévő üzleti rekordokat köti össze, nem helyettesíti azokat. A Python tesztek 9 esetet, a pgTAP teszt 24 assertiont fed le; a teszteket helyben a felhasználó kérésére nem futtattuk. A CI push után automatikusan indul. Részletek: [Intelligence Graph](INTELLIGENCE_GRAPH.md).


---

## UI és munkafolyamat állapotfrissítés – 2026-11-27 18:05 CET

Ez a blokk a korábbi Opportunity Engine státusz mellé rögzíti a legutóbbi üzleti dashboard-fejlesztéseket. Nem módosítja a korábbi PR/CI állításokat; a PR aktuális HEAD-jét és CI-jét külön kell lekérdezni.

### Elkészült a feature branchben

| Terület | Változás | Commit |
|---|---|---|
| Lead Intelligence Center | Kétpaneles lista + kijelölt lead részletező panel, státusz/rendezés szűrők | `a2dbfda7a88e8c5a53fad1b3b8d051793bf0bfcf` |
| Lead Intelligence Center | Keresés tényleges bekötése a szűrt listába | `8e4ae2b56f588d39b0c523965dee9809efc7046b` |
| Analitika | Régebbi aktivitások dátummal jelennek meg, nem csak óra:perc formában | `cfb1da6d39b67ee02516c54759806738f14b064a` |
| E-mail központ | Tab-tartalmak helyes indexhez rendelése | `5962eda938c2f3950097c3c24b0a2b0fb22cf717` |

A Leadkezelő első UI-stílus commitja: `1e933a81dc1c3812ff408f32702d942bc10d03b4`. A kétpaneles nézet kódja GitHubról visszaolvasva ellenőrizve. A böngészős vizuális ellenőrzés még hiányzik; a jobb oldali részletező tartalom és a keskeny képernyős viselkedés felhasználói képernyőképpel ellenőrizendő. A JARVIS oldalsáv/navigáció változatlanul hagyandó.

### Legutóbb ismert adatminőségi állapot

- Production ellenőrzéskor 11 lead volt, de 0 lead rendelkezett grounding forrásmezővel, 0 lead bármilyen source mezővel és 0 cégkutatási snapshot volt.
- Ugyanezen korábbi ellenőrzéskor 0 lead review approval és 0 e-mail-piszkozat/jóváhagyott/elutasított e-mail, valamint 0 bejövő e-mail válasz volt.
- Emiatt a lead prioritási pontszám hiánya és az E-mail központ üres listái az ellenőrzött adatokkal összhangban voltak. A CRM 0 jóváhagyott lead miatt üres. A Feladatközpont jelenlegi DB-száma nem lett ebben az ellenőrzésben frissítve.
- Ezek időponthoz kötött megfigyelések, nem garantált aktuális rekorddarabszámok.

### Következő fejlesztési sorrend

1. **UI-validálás és stabilizálás:** a kétpaneles Leadkezelő böngészős ellenőrzése valós felbontáson; kiválasztás, keresés, státuszfilter, rendezés, üres állapot, részletező tartalom, forráslinkek és jogosultsági állapot. Csak reprodukálható hiba esetén kódmódosítás.
2. **Adatminőségi vertikális szelet:** egy kiválasztott leadnél grounded cégkutatás → snapshot/dossier → strukturált evidence → lead score. A pontozás csak elegendő strukturált bizonyítéknál jelenjen meg; hiányzó adatot ne töltsön ki kitalált értékkel.
3. **Opportunity Discovery end-to-end:** több külön cég forrásolt pain rekordja → candidate market pattern → SaaS draft; idempotencia, klaszter-minőség, forrás-visszakövethetőség és emberi pattern review ellenőrzése.
4. **Üzleti folyamat összekötése:** jóváhagyott lead → CRM státusz/interakció → feladatjavaslat és következő teendő → külön e-mail-piszkozat. Minden átmenet emberi jóváhagyású marad; lead approval nem consent, e-mail approval nem küldési engedély.
5. **Auth/RLS és staging kapu:** reader/admin/operator/anon hozzáférési mátrix, JWT/session lejárat, snapshot és evidence olvasási jogosultság, migration replay kizárólag izolált staging környezetben.
6. **Üzemeltetés és költségvédelem:** worker scheduler, pause/resume, napi hard budget cap és provider usage/heartbeat/retry megfigyelhetőség csak a manuális vertical slice bizonyítása után.
7. **Release előkészítés:** migration drift és backup/restore review, külső e-mail hard gate fenntartása, CI az aktuális SHA-n, majd külön döntés a merge-ről és deployról.

### Munkamód és tiltott automatikus lépések

A felhasználó kérésére külön teszteket nem futtatunk. A kódolvasás és GitHub-fájl-visszaolvasás nem helyettesíti a böngészős ellenőrzést. Production adatbázis módosítása, migration futtatása, Auth/RLS éles változtatása, PR merge, deploy és e-mail küldés külön, konkrét engedély nélkül nem történhet. Részletes terv: [LEAD_INTELLIGENCE_CENTER.md](LEAD_INTELLIGENCE_CENTER.md).


### P1 architektúra-ellenőrzés – pontosított hiányzó összekötések

A részletes kódáttekintés alapján a meglévő kutatási worker nem kapcsolható közvetlenül a Leadkezelő gombjához:

- A `company_research_job_create` RPC csak `service_role` számára engedélyezett; `authenticated` nem hívhatja.
- A `run_company_research_worker_once()` explicit backend függvény, de dashboard-trigger/scheduler nincs igazolva.
- A worker snapshot-persister elmenti a dossier-t, a pain hipotéziseket és pattern discoveryt, de nem írja vissza a Lead pontozási bemenetét.
- A Lead pontozója jelenleg a globális leadkutatás által írt `Leadkutatás;` notes-kontraktust vár; a worker dossier prompt nem állít elő ilyen fit assessmentet.
- A globális leadkutatás meglévő új-cég-felderítő útja nem helyettesíti a kiválasztott meglévő lead célzott újrakutatását.

Ezért P1 első fejlesztési egysége nem egy UI-gomb, hanem a szűkített admin/operator enqueue határ, a kontrollált one-shot worker indítás, az egységes grounded assessment adatkontraktus és az idempotens snapshot→Lead dashboard visszacsatolás. Részletesen: [P1 architektúra és végrehajtási terv](LEAD_INTELLIGENCE_CENTER.md#p1--részletes-architektúra-ellenőrzés-2026-11-27).


### P1.1 előrehaladás – egyedi lead kutatásának sorba állítása

A feature branchben elkészült az admin/operator jogosultsághoz kötött, egyetlen leadre szóló kutatásindítási kérés:

- Új `lead_research_actions.py` szerveroldali enqueue szolgáltatás.
- Friss Auth + `research.manage` jogosultság ellenőrzése a service-role kliens létrehozása előtt.
- Kötelező runtime pricing/token/limit konfiguráció, meglévő atomikus queue kvóták.
- Lead Intelligence Center „Kutatás kérése” művelet admin/operator számára.
- Csak tartós queue rekord jön létre; worker, Gemini API és outbound kapcsolatfelvétel nem indul.

Commitok: `338f70e8`, `6b1c1f67`, `09024c38`, `926511c6`.

A módosított fájlokat GitHubról visszaolvastuk, a hívási útvonalat statikusan ellenőriztük. Külön teszt nem futott, böngészős UI-ellenőrzés nem történt, a queue-t nem hívtuk meg és production adatbázist nem módosítottunk. Migration, merge és deploy nem történt. Következő: P1.2 kontrollált one-shot worker végrehajtás, a scheduler és automatikus futás bekapcsolása nélkül.


### P1.2 – one-shot worker belépési pont

Új `company_research_worker_cli.py` került a feature branchbe. Privát backend környezetből kézzel futtatható: `python -m company_research_worker_cli`. Importáláskor nem indul el, és a Streamlit nem hívja.

A belépési pont kötelező pricing/limit konfigurációt és modellár-egyezést ellenőriz, service-role klienssel fail-closed módon ellenőrzi a worker pause-control rekordot, majd legfeljebb egy jobot futtat a meglévő config-alapú worker útvonalon. A meglévő heartbeat, token limit, grounded provider, snapshot/pain mentés és költségelszámolás marad használatban. Kimenete nem tartalmaz kutatási tartalmat.

Commit: `9cf0f6b57116383e82de92062d1ca74b1d6d4b93`.

A CLI visszaolvasva és statikusan ellenőrizve. Külön teszt nem futott, CLI/worker/queue nem indult, Gemini API-hívás és DB-módosítás nem történt. A `20261127220000_company_research_worker_ops.sql` migration szükséges a pause-controlhoz, de production alkalmazása nincs igazolva; ha hiányzik, a CLI fail-closed módon leáll. Nincs merge/deploy/scheduler.


### P1.3 – grounded lead-fit assessment szerződés

A feature branch külön, verziózott `lead_fit_assessment` objektumot validál a kutatási válaszban. A szerződés tartalmazza a fit score-t (0–100), confidence értéket (0–1), indoklást, fit/risk jeleket, következő lépést és forrásolt evidence rekordeket. A validátor elutasítja a bool, NaN/Infinity, hibás típusú és tartományon kívüli számokat. Evidence csak a Google grounding metadata-val pontos URL-egyezés esetén marad meg; a cím/snippet kizárólag a provider metadata-ból származhat. A tény, hipotézis és AI assessment külön típus. Grounded evidence hiányában score/confidence null. Az assessment része a dossier fingerprintnek és az idempotens snapshotnak.

**P1.4 hátralévő:** a Lead Intelligence Center pontozását a legfrissebb snapshot assessmentjére kell átállítani; ez a lépés nem ír Lead notes mezőt és nem használja a régi `Leadkutatás;` parser útvonalat.


### P1.4 – Lead Intelligence Center pontozás snapshot assessmentből (2026-11-27)

A Lead Intelligence Center pontozási útvonala átállt a legfrissebb `company_research_snapshots` rekord `dossier.lead_fit_assessment` mezőjére. A régi `Leadkutatás;` szövegparser többé nem része ennek a dashboard pontozásának; a külön `intelligent_lead_scoring.py` modul más fogyasztói számára változatlanul megmaradt.

- A snapshotok a bejelentkezett felhasználó meglévő adatbázis-kliensén keresztül, RLS mellett olvashatók; a dashboard nem használ service-role kerülőutat. Az Auth adatút admin/operator/reader szerepköröket enged a felhasználói kliens létrehozásakor, a snapshot SELECT policy pedig ugyanezekre a szerepkörökre korlátoz.
- A legfrissebb snapshot kiválasztása `researched_at DESC, snapshot_id DESC` sorrendben történik.
- Pontszám csak `status=assessed`, véges 0–100 fit score, véges 0–1 confidence és legalább egy érvényes, HTTP(S) URL-hez kötött evidence esetén készül. A súlyozás: fit 60%, confidence 25%, evidence erősség 15% (legfeljebb négy bizonyíték számít a komponensben).
- Nincs snapshot esetén „Kutatás szükséges”; hiányzó/elégtelen/hibás assessment esetén nincs pontszám; snapshot olvasási hiba esetén külön adatforrás-hiba jelenik meg, nem üres kutatási állapot.
- A részletező panel mutatja az indoklást, fit/risk jeleket, következő kutatási lépést, confidence értéket és a validált forrásokat. A pain rekordek kifejezetten hipotézisként, nem bizonyított tényként jelennek meg.
- A forráslinkek csak HTTP(S), hitelesítő adat nélküli, localhost/local/internal és nem publikus IP címeket kizáró URL-validálás után jelennek meg.
- A meglévő admin/operator döntési, AI-javaslat és research enqueue műveletek jogosultsági feltételei változatlanok; reader számára csak olvasás marad.

A P1.3 Gemini adapterben a `response_mime_type="application/json"` beállítás GitHub forrásban igazolt. A módosított dashboard fájlt GitHubról visszaolvastuk, a snapshot-kiválasztást, scoring guardokat, forrásmegjelenítést és jogosultsági kapukat statikusan ellenőriztük. Külön teszt, böngészős UI-ellenőrzés, worker/queue/Gemini futtatás, DB-módosítás vagy migration nem történt; merge és deploy nincs.


### P1.5 – Kutatási állapot, jobazonosító és audit megjelenítése (2026-11-27)

A Lead Intelligence Center és a Kutatási műveletek oldal összekötése elkészült a feature branchben:

- A worker control-state RPC leadenként a legutóbbi kutatási jobot adja vissza (státusz, próbálkozás, létrehozás/frissítés, lease, operation ID, hibakód), nem csupán az utolsó 25 globális jobot.
- A Lead Intelligence Center a hitelesített `company_research_worker_control_state` RPC-ből megjeleníti a job státuszát és teljes operation ID-ját; snapshot esetén a legutóbbi kutatás időpontját és az értékelési evidence darabszámát is.
- A Kutatási műveletek oldal megjeleníti a worker állapotot, leadenkénti legutóbbi jobokat, pause/resume auditot és az utolsó 50 job-audit eseményt.
- A vezérlési RPC hiányzó singleton rekord esetén hibával leáll; az UI nem tekinti a hiányos állapotot engedélyezett workernek.
- A napi költségkijelzés különválasztja a függő foglalást, a napi keretből lekötött összeget és az elszámolt tényleges költséget. A korábbi „foglalt keret” felirat félrevezető volt, mert a lezárt foglalások tényleges költségre átvezetett összege is beleszámított.
- Az enqueue útvonal hibás vagy hiányzó snapshot-válasznál fail-closed módon leáll; a planner korábban elutasítja az IP-, localhost-, belső és hibás domaineket, valamint a hitelesítő adatot tartalmazó webcímeket.

Érintett fájlok: `lead_review_dashboard.py`, `lead_research_actions.py`, `company_research_refresh_planner.py`, `company_research_ops_dashboard.py`, `supabase/migrations/20261127220000_company_research_worker_ops.sql`.

**P1 összesítés:** a P1.1–P1.5 kódoldali elemei elkészültek a feature branchben. Ez nem jelenti az élő adatúton való működés igazolását: a worker-ops migration production alkalmazása nincs igazolva, a CLI/worker/queue/Gemini futtatás és a böngészős UI-ellenőrzés nem történt meg. Scheduler nincs és P1-ben szándékosan nincs bekapcsolva. A Google Search query allowance költségfoglalási feltételezés, nem provider-oldali kemény query limit; az actual usage elszámolása és a következő enqueue-k költségkeret-védelme megvan, de egyetlen provider-hívás túllépheti a becsült query foglalást. Ezért a teljes napi hard cost cap nem tekinthető garantáltnak, amíg a provider oldali korlát vagy konzervatívabb költségvédelem nincs igazolva.

A migration csak repository artefaktum; production DB-hez nem nyúltunk. Külön teszt, worker/queue/Gemini futtatás, böngészős ellenőrzés, merge és deploy nem történt.


### P1.1–P1.5 kiegészítő stabilizálás – idempotens újrakérés és audit (2026-11-27)

- A kutatási enqueue a legutóbbi job állapotát még a queue művelet előtt lekéri; hibás vagy nem elérhető jobállapot esetén nem próbál új jobot létrehozni.
- Már sorban/futó/újrapróbálásra váró job esetén az eredeti operation ID-t használja, így az ismételt kattintás idempotens marad.
- Hibazsákba került job után egy új, determinisztikus retry operation ID és új költségfoglalás készül az új, kifejezett kutatáskérésre; a korábbi job/audit rekord változatlanul megmarad. A worker automatikus retry-je továbbra is egy provider próbálkozásra korlátozott, amíg a sikertelen provider-hívások költsége nem mérhető megbízhatóan.
- A legfrissebb snapshot kiválasztása azonos kutatási időpont esetén `snapshot_id DESC` tie-breaket is használ.
- A research planner az IP-címet, belső/localhost domaint, hibás IDNA/domain nevet és credentialt tartalmazó URL-t még a queue előtt elutasítja.

A módosítások GitHubon visszaolvasandók és statikusan ellenőrizendők. Nem futott teszt, worker, queue vagy Gemini hívás; production DB-t, merge-et és deployt nem érintettünk.


A P1.1 újrakérési viselkedésének pontosítása: ha ugyanahhoz a leadhez már `queued`, `running` vagy `retry_wait` job tartozik, a backend a meglévő operation ID/státusz visszaadásával válaszol, nem hoz létre második jobot. `dead_letter` esetén az explicit új kérés új operation ID-t és új foglalást kap, akkor is, ha a korábbi kísérlet a snapshot beszúrása után, a további persist/discovery lépés közben hibázott. A lead-lista a kutatási prioritást külön nevezi meg, és leadenként a legutóbbi job állapotát, azonosítóját, a snapshot időpontját és az evidence darabszámát mutatja.


### P1 költségvédelmi kiegészítés

A queue migration a foglaláskor érvényes napi költségkeretet is eltárolja. Sikeres job lezárásakor az actual cost tranzakciósan a foglalás helyére kerül, a napi összes lekötött összeg és az esetleges kerettúllépés pedig a `succeeded` audit esemény metaadataiba kerül. A worker-ops RPC ezt a napi limitet és `over_budget` állapotot visszaadja; a műveleti felület külön figyelmeztet, ha a ténylegesen lekötött összeg meghaladta a keretet. A következő enqueue-kat az adatbázis napi kvótakapujának összesített foglalása blokkolja. Ez észleli és megállítja a további munkákat, de nem tudja visszamenőleg megakadályozni, hogy egyetlen Google Search provider-hívás a becsült query allowance fölé kerüljön; a provider-oldali query hard limit továbbra sem igazolt.


## Production remediation status – 2026-11-27

A production adatbázis Advisor-auditja alapján az alábbi, visszafelé kompatibilis javítások ténylegesen alkalmazva lettek a Jarvis Supabase projekten:

- A cégkutatási queue, a napi actual-cost elszámolás és a worker pause/ops infrastruktúra migrációi alkalmazva: `20261126153000_company_research_jobs`, `20261126170000_company_research_daily_hard_budget_cap`, `20261127220000_company_research_worker_ops`.
- A nyolc korábban hiányzó FK index és a kutatási jobok `lead_id` indexe létrejött. A production FK-katalógus read-only ellenőrzése minden FK-hoz megfelelő vezető indexet mutatott.
- A 38 RLS initplan figyelmeztetés megszűnt: a policy-k a nem exponált `private` sémában lévő, SECURITY INVOKER, STABLE JWT/UID segédfüggvényeket használják. A 7 többszörös permissive SELECT policy megszűnt; a write szabályok parancsonkénti INSERT/UPDATE/DELETE policy-kba kerültek, az admin/operator/reader olvasási kör változatlan.
- A worker queue, budget, audit, runtime-control és `jarvis_proactive_state` táblákra explicit, API-szerepköröket tiltó RLS policy került. A `service_role` backend-hozzáférése változatlan.

A friss Advisor teljesítményjelzései között már csak az alacsony prioritású, használatlan indexek INFO kategóriájú jelzései maradtak. A biztonsági Advisor 8 authenticated SECURITY DEFINER RPC figyelmeztetést továbbra is jelez; ezek szándékos, belső admin/operator szerepkör-ellenőrzéssel, üres search_path-szel és PUBLIC/anon revoke-val védett RPC-k. A hat RLS policy nélküli tábla közül öt worker/backend-only, egy a `jarvis_proactive_state`; ezek zárt alapértelmezett hozzáférése szándékos, nem nyitottuk meg őket.

A production migrációk sikeresen lefutottak. A worker/CLI/Gemini tényleges futtatása, a böngészős UI ellenőrzés és a deploy még nincs igazolva. A CI automatikusan fut a feature branchen; merge csak zöld, teljes ellenőrzés után következhet.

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


## 2026-12-03 – Egységes, szerepkör nélküli JARVIS Auth-modell

- A JARVIS alkalmazásszintű `admin`, `operator`, `reader` jogosultsági modelljét a main ágon szerepkör nélküli, egységes Auth-modell váltja fel.
- Minden megerősített, hitelesített Supabase Auth-felhasználó ugyanazt az alkalmazásfunkció-készletet kapja; az anon hozzáférés továbbra is tiltott.
- Megmarad az Auth session frissítése és ellenőrzése, az `auth.uid()` alapú actor/principal-kötés, az RLS, a one-use approval token, a külön emberi jóváhagyás, az append-only audit, az üzleti invariánsok és a backend-only `service_role`.
- A szerepkörmentes migráció: `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A korábbi migrációk immutable történeti fájlok; az új migráció a végleges aktív sémát módosítja.
- A migrációt a production Supabase projekten tranzakcióban lefuttattuk ellenőrzési céllal. A tranzakció alatt 58-ról 0-ra csökkent az aktív public policyk app_metadata-hivatkozása, és a migráció függvényellenőrzése is sikeresen lefutott. A tranzakciót teljesen visszagörgettük; ezt követő read-only audit ismét 58 policyt mutatott. **Production adatbázis-változás nem történt.**
- A migráció éles alkalmazása továbbra is külön, kifejezett jóváhagyáshoz kötött. Production deploy, Auth user provisioning, worker/scheduler indítás és outbound e-mail nem történt.
- A szerepkörmentes SQL-tesztek assertion-számai statikusan egyeznek a `plan(...)` értékekkel. Ez nem helyettesíti a teljes pytest/pgTAP/CI futást; a felhasználó kérésének megfelelően új CI nem indult.
- A korábbi, szerepkörmátrixról szóló szakaszok történeti naplóbejegyzések; a fenti egységes Auth-modell az aktuális célállapot.


## Éles szerepkörmentes átállás – 2026-12-04

A Supabase production migrációs naplója már tartalmazza a `20261204104009 / remove_jarvis_application_roles` bejegyzést. Ez a production adatbázison rögzített alkalmazást jelzi; a repository migrációs fájlja `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A két verzióazonosító eltér, ezért a dokumentáció külön jelzi a naplóban szereplő production verziót, és nem állítja, hogy a repository fájl verziószáma azonos a naplóbejegyzéssel.

**2026-12-04-i read-only production ellenőrzés:** 64 public RLS-policy; közülük 0 tartalmaz `app_metadata` szerepkörfeltételt; 0 public táblánál hiányzik az RLS; 0 public/private függvényben maradt `app_metadata`-hivatkozás. A `private.assert_task_approval_principal()` és a `public.list_crm_assignable_users()` függvények léteznek. A Supabase platform-szerepkörök (`anon`, `authenticated`, `service_role`, `supabase_read_only_user`, `pg_read_all_data`, `pg_monitor`) megmaradtak.

Az Auth-session, az `auth.uid()`-alapú principal/actor-kötés, az RLS, az egyszer használatos jóváhagyási tokenek, az audit és a service-role szerveroldali elkülönítése továbbra is biztonsági követelmény. Ez a szerepkörmentesítés nem jelent anon hozzáférést vagy hitelesítés nélküli globális hozzáférést.

**Rollout-határ:** a fenti adatbázis-ellenőrzés read-only volt. E dokumentálási körben nem történt új migráció-alkalmazás, deploy, worker/scheduler indítás, e-mail-küldés, üzleti adatírás vagy CI-futtatás. A korábbi kódmódosítások a GitHub `main` ágán maradnak; az utolsó ellenőrzött repository commit továbbra is `0a207124579ee2d3333f6b6c37d05cee3275652d`.
