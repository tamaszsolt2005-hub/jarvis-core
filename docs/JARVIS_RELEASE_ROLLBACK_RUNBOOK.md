> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **FRISS ÁLLAPOT – 2026-12-01:** PR #48 nyitva marad, nem merge-öljük. A production release NO-GO; a legfrissebb igazolt állapotot és a nyitott teszt-/javítási kapukat a dokumentum végén található „Aktuális felülíró állapot” blokk tartalmazza.

# JARVIS production release és rollback runbook

> **Állapot: DRAFT / production végrehajtásra nem engedélyezett.** A dokumentum a 2026-11-29-i read-only Supabase migration-ledger lekérdezés és a main migrációs fájllista alapján készült. Nem engedélyez db push-t, migration repairt, production DDL/DML-t, GRANT/REVOKE műveletet, app deployt vagy Auth/RLS flag aktiválást.

- Runbook ID: JARVIS-P0-004-RUNBOOK-001
- Supabase: Jarvis / kiutreccucbegskxowek, PostgreSQL 17.11, eu-west-1
- Alkalmazás: Streamlit; jelenleg nincs igazolt JARVIS production host vagy URL.
- Snapshot: 2026-11-29. Release előtt minden read-only állapotot frissíteni kell.

## 1. Végrehajtási korlátok

- Production DB nem staging. A runbook készítésekor kizárólag migration ledger listázás történt; migráció nem futott.
- Nincs fizetős Supabase branch/staging létrehozás; izolált PostgreSQL 17 CI integrációt kell használni.
- Nincs adat törlés, e-mailküldés, production secret módosítás, Auth user provisioning vagy feature flag aktiválás.
- A Gemini worker és scheduler kikapcsolva marad.
- A JARVIS app host kiválasztása és első deployja külön release-döntés; a meglévő VolleyForm Railway projekt nem JARVIS host.
- A CI screenshot/browser teszt nem production UI smoke.
- Minden production változtatáshoz külön, konkrét release jóváhagyás, aktuális backup-restore bizonyíték és független SQL review szükséges.

## 2. Production és repository migration drift

### 2.1 Read-only production ledger snapshot

A Supabase list_migrations friss eredménye 25 ledger bejegyzést adott (2026-11-29, read-only snapshot). Több rekord verziószáma eltér a repository SQL-fájljának timestampjétől. Ezt driftként kell kezelni; nem szabad automatikusan újrafuttatni vagy migration repair-rel átírni.

| Production ledger version | Ledger name | Repository megfeleltetés |
|---|---|---|
| 20261117090000 | add_leads_website | 20261117090000_add_leads_website.sql |
| 20261117100000 | add_logs_level | 20261117100000_add_logs_level.sql |
| 20261119191911 | create_jarvis_memory_and_fk_indexes | azonos timestampű fájl |
| 20261119192040 | complete_jarvis_runtime_schema | azonos timestampű fájl |
| 20261119192145 | enable_rls_on_legacy_posts | azonos timestampű fájl |
| 20261119192412 | revoke_anon_authenticated_public_table_and_sequence_privileges | azonos timestampű fájl |
| 20261119192559 | secure_postgres_default_privileges_public_schema | azonos timestampű fájl |
| 20261127153912 | 20261126140000_company_research_snapshot_history | eltérő ledger version; azonos nevű repo fájl |
| 20261127153931 | 20261127100000_opportunity_engine_core | eltérő ledger version; azonos nevű repo fájl |
| 20261127153933 | 20261127140000_intelligence_evidence_store | eltérő ledger version; azonos nevű repo fájl |
| 20261127153935 | 20261127160000_lead_review_workflow | eltérő ledger version; azonos nevű repo fájl |
| 20261127153937 | 20261127170000_lead_email_drafting_and_feedback | eltérő ledger version; azonos nevű repo fájl |
| 20261127153939 | 20261127180000_lead_email_contact_permissions_and_queue | eltérő ledger version; azonos nevű repo fájl |
| 20261127153942 | 20261127210000_lead_customer_lifecycle | eltérő ledger version; azonos nevű repo fájl |
| 20261127154023 | 20261120090000_expand_logs_audit_fields | eltérő ledger version; azonos nevű repo fájl |
| 20261127154025 | 20261123093000_admin_audit_access_and_hash_chain | eltérő ledger version; azonos nevű repo fájl |
| 20261127154037 | 20261124130000_shared_workspace_role_access | eltérő ledger version; azonos nevű repo fájl |
| 20261127154043 | authenticated_company_research_snapshot_read | `20261127154043_authenticated_company_research_snapshot_read.sql` – a production mgmt-api logból rekonstruált, külön forrásfájl |
| 20261127205028 | 20261126153000_company_research_jobs | eltérő ledger version; azonos nevű repo fájl |
| 20261127205033 | 20261126170000_company_research_daily_hard_budget_cap | eltérő ledger version; azonos nevű repo fájl |
| 20261127205037 | 20261127220000_company_research_worker_ops | eltérő ledger version; azonos nevű repo fájl |
| 20261127205055 | add_missing_foreign_key_indexes | azonos timestampű repo fájl |
| 20261127205134 | index_company_research_jobs_lead_id | azonos timestampű repo fájl |
| 20261127205250 | optimize_rls_policy_initplans_and_remove_duplicate_reads | azonos timestampű repo fájl |
| 20261127205410 | make_backend_only_rls_denials_explicit | azonos timestampű repo fájl |

A ledgerben 25 sor van; a forrás-szétválasztás után a repository 41 migrációs fájlt tartalmaz. A név alapján megfeleltetett, eltérő version értékű rekordokat nem szabad hiányzó migrációként újrafuttatni. A 13 version/name eltérés eredetét a management API logok bizonyítják. A snapshot-read ledgerbejegyzés külön, a logból rekonstruált repository fájlt kapott; a production ledgerhez nem nyúltunk.

### 2.2 Repo-only / nem egyeztetett migrációk

Az alábbi fájlokhoz nem találtunk azonos nevű production ledger rekordot. Ez nem bizonyítja önmagában, hogy a SQL-hatás teljesen hiányzik a live sémából; mindegyikhez read-only schema/postcondition audit szükséges.

| Repository migráció | Téma / előzetes függőség |
|---|---|
| 20261125150000_task_creation_idempotency.sql | Task operation key; approval/RPC réteg előfeltétele |
| 20261125160000_atomic_task_approvals_and_operations.sql | Approval és tranzakciós task RPC; audit mezők + operation key után |
| 20261125170000_enforce_atomic_task_write_privileges.sql | Végső service-role task DML lockdown; csak RPC app deploy és smoke után |
| 20261125180000_unique_normalized_lead_email.sql | Normalizált e-mail egyediség; meglévő duplikátumok read-only ellenőrzése |
| 20261126120000_atomic_company_lead_identity_and_contact_priority.sql | Cégazonosság/alias és kontaktjelölt; konfliktusok előzetes ellenőrzése |
| 20261126130000_enforce_atomic_company_lead_writes.sql | Cég-lead írások RPC-re terelése; előző migráció és RPC app deploy után |
| 20261127110000_opportunity_scoring.sql | Opportunity Engine core után |
| 20261127120000_opportunity_score_evidence.sql | Scoring után |
| 20261127130000_opportunity_assessment_approvals.sql | Score/evidence után |
| 20261127150000_intelligence_graph.sql | Evidence store és Opportunity Engine core után |
| 20261127190000_cross_company_pattern_discovery.sql | Intelligence graph/evidence és lead review után |
| 20261127200000_market_pattern_review_workflow.sql | Cross-company pattern discovery után |
| 20261128100000_reject_assessments_for_rejected_opportunities.sql | Assessment approval objektumok után |
| 20261128110000_saas_opportunity_review_workflow.sql | Market pattern review és assessment után |
| 20261128120000_crm_owner_assignment.sql | CRM lead/customer lifecycle után |
| 20261128130000_crm_inbound_reply_events.sql | CRM owner/follow-up alap után |

A fenti táblázat előzetes logikai függőségi sorrend, nem végrehajtási engedély. A pontos SQL dependency-ket a teljes fájltartalomból és PostgreSQL 17 CI replayből kell igazolni. A privilege-lock migrációkat csak kompatibilis app rollout után szabad mérlegelni.

## 3. Migrációs rendezési és rollout sorrend

### Gate A – drift reconciliation (read-only)

1. Friss list_migrations és read-only schema snapshot.
2. A 25 ledger sor és a 40 repository fájl pontos egyeztetése: verzió, név, SQL SHA-256, létrejött objektumok és postcondition.
3. A ledgerben eltérő verzió alatt szereplő migrációk eredetének tisztázása.
4. A `authenticated_company_research_snapshot_read` logforrásának egyeztetése a `20261127154043_authenticated_company_research_snapshot_read.sql` fájllal; a source split kizárólag repository-rekonstrukció, nem production végrehajtás.
5. A 16 repository-only fájl esetén megállapítani, hogy a hatás hiányzik, részben jelen van vagy más migrációval lefedett.
6. Semmilyen ledger javítás, migráció futtatás vagy DDL nem része ennek a kapunak.

### Gate B – izolált PostgreSQL 17 bizonyítás

1. A jelenlegi CI migration replay és production-shape fixture legyen zöld.
2. Teljes lánc replay a repo fájlok időrendi sorrendjében.
3. Legacy adatmegőrzés: settings, posts, leads, logs; nincs drop/truncate vagy veszteséges típusváltás.
4. Minden migráció utáni katalógus-postcondition, index, constraint, trigger, function owner, SECURITY DEFINER search_path, EXECUTE grant, RLS policy és role grant ellenőrzése.
5. Audit hash-chain és approval/task RPC tranzakciós/versenyhelyzet tesztjei, rollback on audit failure.
6. Cég-lead alias konfliktus, normalizált e-mail duplikáció és minden backfill precondition ellenőrzése.
7. A privilege-lock migrációk külön tesztfázisban: az új app write pathnak előbb működnie kell.
8. CI zöld eredmény és független SQL review nélkül nincs production változtatás.

### Gate C – app compatibility és deploy előkészítés

1. Azonosítani és jóváhagyni a tényleges JARVIS app hostot. Jelenleg nincs igazolt production host; ez a kapu blokkolt.
2. Runtime verzió, build artifact, requirements/lockfile, Streamlit entrypoint, env var nevek és health check eljárás rögzítése. Titkos értékeket soha ne írjunk dokumentumba.
3. RPC-kompatibilis alkalmazáskód deployolható legyen a privilege-lock előtt.
4. Feature flag-ek maradjanak OFF, amíg az Auth/JWT/RLS és app smoke nincs igazolva.
5. SMTP/outbound email hard-disabled marad.

## 4. Release előtti backup gate

A release napján, közvetlenül DB változtatás előtt:

1. Indítsd a jóváhagyott encrypted production backup workflow-t a pontos, release-re jelölt main commit SHA-n.
2. Ellenőrizd a workflow teljes sikerét: logical dump, age titkosítás, OIDC, privát S3 upload, SSE-KMS ellenőrzés, titkosított manifest és SHA-256 hash ellenőrzés.
3. Ugyanazt az archívumot töltse le/visszafejtse és különálló, eldobható PostgreSQL 17 célba állítsa vissza.
4. Ellenőrizd a restore postconditionöket, public/private sémákat, extension függőségeket, audit hash chain és RLS helper függvényeket.
5. Ellenőrizd a takarítást; ideiglenes restore konténer és plaintext helyi dump maradék nélkül eltávolítva.
6. Rögzítsd a workflow URL-t, run ID-t, commit SHA-t, manifest hash-t és időpontot.
7. Ha bármelyik lépés nem sikeres, NO-GO: nincs migráció és nincs app deploy.

Meglévő bizonyíték: production encrypted backup #45 (2026-11-29) teljesen sikeres, különálló PostgreSQL 17 restore-ral. Ez a backup hiba javítását bizonyítja, de egy későbbi release napján új backup futtatása szükséges. A logikai DB dump nem helyettesíti a Storage bináris objektumok, Auth/Realtime platformadatok, projektbeállítások és platformtitkok külön mentését.

## 5. Production release eljárás – csak külön GO döntés után

### 5.1 Preflight

- Main HEAD és release tag pontos rögzítése.
- CI, CodeQL és dependency audit zöld ugyanazon commit SHA-n.
- P0 hibák lezárva vagy írásban elfogadott kivétel.
- Friss backup gate teljesült.
- Migration drift lista lezárt; nincs ismeretlen vagy ütköző ledger állapot.
- Független SQL review aláírva.
- App host és visszaállítási hozzáférés ellenőrizve.
- Változtatási ablak, felelős, rollback trigger és kommunikációs terv rögzítve.

### 5.2 Migráció futtatása

- Egyszerre egy jóváhagyott migrációs csomag; pontos verziók és sorrend a release checklistben.
- Minden migráció után read-only postcondition SQL, RLS/grant/trigger/function ellenőrzés.
- Hiba, váratlan rekordszám, lock vagy permission eltérés esetén azonnali STOP; ne folytasd a következő migrációval.
- A migration ledger javítása nem helyettesíti a SQL futtatását és fordítva.
- A 20261125170000 és 20261126130000 privilege-lock migrációk csak az RPC-t használó app telepítése és sikeres smoke után, külön engedéllyel futhatnak.

### 5.3 App deploy és health check

- Deploy kizárólag jóváhagyott JARVIS hostra; új/fizetős szolgáltatás létrehozása nem része ennek a runbooknak.
- Rögzítsd a commit SHA-t, build azonosítót és runtime verziót.
- Ellenőrizd a Streamlit process indulását, a read-only health_check.run_self_diagnostics() eredményét, Supabase kapcsolatot, szükséges táblák/oszlopok/RPC-k elérhetőségét.
- Auth/JWT/RLS ellenőrzés tesztfiókokkal, külön engedélyezett izolált környezetben; production user provisioning külön döntés.
- Browser smoke: login, chat, dashboard, mobil 320/390 px; Chromium/Firefox/WebKit ahol hoston megvalósítható.
- Ellenőrizd a logokat, hibaarányt, worker/scheduler állapotot és az outbound e-mail hard-disable állapotot.
- A Gemini worker/scheduler maradjon OFF.

### 5.4 Post-release megfigyelés

- Read-only DB postcondition snapshot és alkalmazás health ismételt ellenőrzése.
- Error rate, auth failure, RPC hibák, DB latency és audit trigger hibák figyelése.
- Semmilyen kézi adatjavítás vagy automatikus retry nem történhet a hiba okának megértése nélkül.
- Rögzítsd a végső státuszt és bizonyítékokat a JARVIS_PROJECT_STATE.md fájlban.

## 6. Alkalmazás rollback

Ha az adatbázis-változás kompatibilis marad a korábbi appal:

1. Állítsd le az új release további rolloutját; scheduler/worker maradjon OFF.
2. Azonosítsd a legutóbbi ismert jó app commit/build SHA-t.
3. Rollback az app hoston az előző buildre, vagy Git-alapú release esetén készíts célzott revert commitot (ne force-pusholj, ne írj át main historyt).
4. Ellenőrizd a health checket, login, chat és dashboard read-only smoke-ot.
5. Ellenőrizd, hogy a DB továbbra is kompatibilis a visszaállított appal.
6. Rögzítsd a rollback okát, időpontját, előző/új SHA-t és postcondition eredményeket.

Az alkalmazás rollback nem adatbázis rollback. Additive, már alkalmazott migrációkat nem szabad automatikusan DROP-pal visszafordítani. A DB sémát általában meg kell tartani, és a régi app kompatibilitását kell biztosítani. Nem visszafelé kompatibilis migrációnál előre definiált expand/contract stratégia szükséges.

## 7. Adatbázis-helyreállítás / restore incidens

DB restore csak akkor, ha a hiba adatvesztést vagy helyrehozhatatlan adat-/séma-korrupciót okozott, és a normál forward-fix nem biztonságos.

1. Állítsd le az app írási forgalmát és minden workert/schedulert; outbound e-mail maradjon tiltva.
2. Ne törölj és ne próbálj kézi javítást élesben. Rögzítsd az incidens időpontját, utolsó ismert jó backupot, hibás migrációt és érintett adatokat.
3. Válaszd ki a backupot, ellenőrizd manifest/hash és titkosítási metaadatok alapján.
4. Először disposable PostgreSQL 17 célon restore-old és ellenőrizd a sémát, extensions, RLS helper, audit chain, táblarekord-szám és alkalmazási postconditionöket.
5. Készíts külön incidensdöntést a Supabase production restore műveletre; ez adatvesztést okozhat a backup időpontja után, ezért külön, kifejezett jóváhagyás kell.
6. A jóváhagyott Supabase restore után read-only ellenőrizd a projekt állapotát, migration ledgert, táblákat, RLS/grants, Auth és Storage állapotot.
7. Csak az app kompatibilitási és smoke ellenőrzése után nyisd vissza a forgalmat.
8. Rögzítsd a RPO/RTO tényleges értékét, az elveszett vagy újrajátszott tranzakciókat, és az incidens utóelemzését.

A production backup #45 restore tesztje izolált PostgreSQL konténerbe történt; nem bizonyítja a Supabase platformszintű projekt restore (Auth, Storage, Realtime, secrets/config) teljes egészében automatikus helyreállíthatóságát.

## 8. GO / NO-GO checklist

| Gate | GO feltétel | Jelenlegi állapot |
|---|---|---|
| CI / security | Zöld azonos release SHA-n | `da9221a` HEAD-en JARVIS CI `46305246522`, CodeQL `46305246513`, dependency audit `46305246515` SUCCESS; coverage 83.29%. A frissebb docs-only HEAD `6f7f0b9` teljes CI/CodeQL/dependency PASS. A `569193aa` guardrail első CI-je a pgTAP extension-függvények téves beszámítása miatt bukott a függvényellenőrzésnél; a javított szűrés CI-je jelenleg fut. |
| Migration drift | Minden ledger/file eltérés magyarázott és review-zott | A 13 version/name eltérés eredete bizonyított; a production-only snapshot-read SQL külön repository fájlba szétválasztva; 16 repo-only feature migráció dokumentált. A `supabase_admin` default ACL latent future-object kockázata külön release preflight marad. A 41-fájlos replay új CI-je ellenőrzés alatt. |
| PostgreSQL replay | Teljes production-shape PG17 replay és adatmegőrzés | A legutóbbi igazolt baseline: 40 fájl / 70 `psql --file` hívás SUCCESS (`46305246522`). A snapshot-read source split miatt a CI lánc 41 fájl / 72 hívás ellenőrzése most újrafut; nem üres Supabase bootstrap (lásd §12). |
| Backup | Release napi encrypted backup + isolated restore sikeres | CI encrypted backup/restore roundtrip SUCCESS a `46305246522` runban; release-napi production backup továbbra is kötelező. |
| SQL review | Független review és security postcondition | Független SQL review még hiányzik; a CI catalog postconditionök zöldek, de ez nem helyettesíti a független review-t. |
| App host | JARVIS production host és deploy útvonal jóváhagyva | A felhasználó döntése alapján host létrehozása elhalasztva; nincs igazolt JARVIS host, deploy és production UI smoke nem végezhető. |
| Auth/RLS smoke | Jóváhagyott tesztkörnyezetben bizonyított | Izolált PostgreSQL pgTAP role/JWT/RLS matrix PASS; live Auth/RLS smoke nem futott. |
| Rollback | App rollback kompatibilitás és DB recovery döntési terv | 16 repo-only migration pre/postcondition/rollback matrix dokumentált; production rollback nem történt, két privilege-lock migration külön app-compatibility gate alatt marad. |
| Production change approval | Konkrét release/migráció engedély | NINCS – production migration/deploy továbbra is külön, kifejezett GO-hoz kötött. |

**Jelenlegi döntés: NO-GO.** A forenzikus migration-history source reconciliation a repositoryban dokumentálva van, de production migrációt és app deployt továbbra sem szabad elindítani: hiányzik a független SQL review, a friss release-napi backup, az igazolt host és a konkrét release jóváhagyás. A 41-fájlos CI replay újraellenőrzése is kötelező.


## 9. 2026-11-29 – célzott production objektum/postcondition audit (read-only)

**Vizsgált main SHA:** bcf55d2437a52487f57e9633bc47dee527d86bdd.  
**Production projekt:** Jarvis / kiutreccucbegskxowek, PostgreSQL 17.11, ACTIVE_HEALTHY.  
**Módszer:** Supabase migration history, public catalog/information_schema, pg_policies és pg_proc SELECT lekérdezések, valamint repository SQL-fájl olvasása. Semmilyen DDL/DML, migration repair, grant vagy deploy nem történt.

### 9.1 Pontosított history/file számlálás

- Production migration history: **25** bejegyzés (a korábbi 26-os dokumentációs számlálás hibás volt).
- Main repository: **40** SQL migrációs fájl (a korábbi 39-es számlálás hibás volt).
- Repository-only / azonos nevű ledger rekord nélküli fájl: **16**.
- Production-only ledger név: **1** – authenticated_company_research_snapshot_read.
- 13 ledger bejegyzés olyan névvel szerepel, amely a repository migráció timestampjét és nevét tartalmazza, de a ledger version eltér a fájl timestampjétől. A fájlnevek egyezése nem bizonyítja a fájl tartalmának azonosságát; hash és objektum-postcondition ellenőrzés szükséges.

### 9.2 CRM – részben egyezik, a legújabb CRM kiegészítések nincsenek productionben

| Migráció | History | Production objektum állapot |
|---|---|---|
| 20261127210000_lead_customer_lifecycle | Ledgerben 20261127153942 néven/version alatt rögzítve | lead_customer_lifecycle és lead_customer_lifecycle_events létezik; RLS enabled; shared-read policy-k jelen vannak |
| 20261128120000_crm_owner_assignment | Nincs ledger rekord | assigned_to és assigned_to_user_id oszlopok hiányoznak; list_crm_assignable_users és assign_lead_customer_owner függvények hiányoznak |
| 20261128130000_crm_inbound_reply_events | Nincs ledger rekord | source_message_id oszlop hiányzik; inbound_reply_recorded event típus és record_crm_inbound_reply függvény hiányzik |

A lifecycle eseménytábla production CHECK constraintje még csak stage_changed, interaction_logged, next_action_set értékeket enged. Ez megerősíti, hogy az owner assignment és inbound reply migráció nincs alkalmazva. **Következtetés:** a CRM alapséma productionben jelen van, a CRM owner assignment és inbound reply repository feature-ök viszont még nincsenek productionbe migrálva.

### 9.3 Opportunity Engine – core jelen van, score/approval/review/graph rétegek hiányosak

| Migráció | History | Production objektum állapot |
|---|---|---|
| 20261127100000_opportunity_engine_core | Ledgerben 20261127153931 | business_pain_hypotheses, market_problem_patterns, market_pattern_pains és saas_opportunities léteznek; RLS enabled |
| 20261127110000_opportunity_scoring | Nincs ledger rekord | A repository fájl nem egyeztetett; külön postcondition audit szükséges |
| 20261127120000_opportunity_score_evidence | Nincs ledger rekord | saas_opportunities táblán csak az alapséma oszlopai vannak; score/evidence kiegészítő oszlopok nem láthatók |
| 20261127130000_opportunity_assessment_approvals | Nincs ledger rekord | opportunity_assessments tábla hiányzik |
| 20261127150000_intelligence_graph | Nincs ledger rekord | intelligence_evidence létezik (külön ledger entry); intelligence_entities és intelligence_relationships hiányzik |
| 20261127190000_cross_company_pattern_discovery | Nincs ledger rekord | A migráció postconditionjei nincsenek a production history-ban igazolva |
| 20261127200000_market_pattern_review_workflow | Nincs ledger rekord | market_pattern_review_events tábla hiányzik |
| 20261128100000_reject_assessments_for_rejected_opportunities | Nincs ledger rekord | Az assessment tábla hiányában az erre épülő trigger/funkció sem igazolt |
| 20261128110000_saas_opportunity_review_workflow | Nincs ledger rekord | saas_opportunity_review_events tábla hiányzik |

**Következtetés:** az Opportunity Engine productionben csak a core adatmodell egy része. A scoring, assessment approval, graph materialization és market/SaaS review workflow fájlok nincsenek a ledgerben; a vizsgált production katalógus a fontos elvárt objektumok hiányát is megerősíti. Ezeket nem szabad most automatikusan deployolni.

### 9.4 RLS / jogosultságok – pozitív alapállapot, de a későbbi modulok hiányosak

- A vizsgált public base táblák mindegyikén RLS enabled volt; a pg_class snapshotban egyetlen public base table sem jelent meg RLS nélkül. RLS FORCE egyik vizsgált táblán sem volt beállítva.
- A leads, tasks, lead_review_states/events, lead_customer_lifecycle/events, business_pain_hypotheses, market_problem_patterns, market_pattern_pains, saas_opportunities és intelligence_evidence táblákon a várt role-alapú shared-read vagy admin/operator policyk jelen voltak.
- A private.current_user_jwt() helper a policy definíciókban app_metadata.role értéket használ; a szerepkör-ellenőrzés nem user_metadata alapú.
- A repository RLS optimalizáló migrációjából származó private.current_user_jwt/current_user_id helper-ek productionben léteznek; a public függvényeknél ellenőrzött SECURITY DEFINER függvények üres search_path beállítással futnak.
- Az opportunity_assessments, market_pattern_review_events, saas_opportunity_review_events, intelligence_entities és intelligence_relationships táblák hiányoznak, így a hozzájuk tartozó jövőbeli RLS policyk productionben nem ellenőrizhetők.
- A jelenlegi production listában az intelligence_evidence shared-read policy jelen van; a graph node/edge táblák viszont hiányoznak.
- A RLS enabled önmagában nem bizonyítja a teljes hozzáférési modell helyességét: role matrix, table/sequence/function ACL és anon/authenticated/service_role teszt még szükséges.

### 9.5 Audit döntés és következő lépések

**Production állapot:** részleges migrációs egyezés; CRM és Opportunity Engine több repository funkciója productionben hiányzik. A RLS alapréteg aktív és a vizsgált táblákon role-alapú policyk láthatók, de a nem telepített modulok RLS-e nem auditálható live.

Következő, továbbra is read-only/CI feladatok:
1. A 13 eltérő ledger version és repo SQL fájl SHA-256 egyezésének bizonyítása.
2. A 16 repo-only migráció teljes SQL dependency és postcondition elemzése, különösen a scoring/assessment/graph/review és CRM migrációknál.
3. A repository-only migrációk teljes replayje izolált PostgreSQL 17 CI-ben, production-shape fixture-rel.
4. Auth/JWT/RLS role matrix és ACL ellenőrzés izolált CI-ben.
5. Csak ezek után külön release döntés és friss backup gate.

**NO-GO:** ez az audit nem ad engedélyt semmilyen production migrációra. A CRM és Opportunity Engine repo-only fájljai hiányzó production funkciót írnak le, de az alkalmazás kompatibilitás, migrációs sorrend és SQL biztonság CI-bizonyítása nélkül nem telepíthetők.


## 10. JARVIS-P0-007 – Migration reconciliation / isolated CI evidence (2026-11-29)

### 10.1 Inventory and hash method

- Main HEAD checked: `2dc9a4a50e5964ca3f611a2ff586dd89f2da1e3d`; production Supabase PostgreSQL 17.11 project `kiutreccucbegskxowek`.
- 41 repository migration SQL files after historical source split; 25 production ledger records; 16 repo-only feature migrations; no remaining production-only ledger name; 13 ledger version values differ from their filename timestamps.
- The 40 repository SQL texts were fetched from GitHub main and SHA-256 digests computed inside production PostgreSQL using read-only SELECT expressions over `extensions.digest(convert_to(sql_text,'UTF8'),'sha256')`. No schema/data write was performed. The ledger has no hash column, so this proves the current repository file digests, not byte-for-byte equality with the historical SQL executed in production.

### 10.2 CI replay coverage

- The current `.github/workflows/ci.yml` references 34 distinct migration SQL files. The six not directly referenced are `20261127170000_lead_email_drafting_and_feedback.sql`, `20261127180000_lead_email_contact_permissions_and_queue.sql`, `20261127205055_add_missing_foreign_key_indexes.sql`, `20261127205134_index_company_research_jobs_lead_id.sql`, `20261127205250_optimize_rls_policy_initplans_and_remove_duplicate_reads.sql`, and `20261127205410_make_backend_only_rls_denials_explicit.sql`; these are already represented in the production ledger. All 16 repository-only migrations are referenced in the CI integration chain.
- The migration audit integration uses an isolated PostgreSQL 17 service and production-shape fixture, then runs the repository-only migration paths with their relevant pgTAP assertions and selected idempotent replays. It is not a blank-database bootstrap of all 40 SQL files; base Supabase/auth/public objects are fixture-provisioned. This distinction must remain explicit in release claims.
- Latest checked HEAD CI #4297 (run 46272705572) SUCCESS: jobs `company-research-postgres-integration`, `test`, `backup-restore-integration` all SUCCESS. CodeQL #741 (run 46272705551) SUCCESS; dependency audit #740 (run 46272705557) SUCCESS.

### 10.3 Residual reconciliation

- The 13 mismatched ledger versions cluster around a 2026-11-27 batch window, consistent with a historical batch application/repair rather than the filename timestamps. The ledger does not prove which exact SQL bytes were applied or the operator/deploy source. Per-file deployment history/log evidence remains required before assigning definitive provenance.
- The former production-only ledger entry `authenticated_company_research_snapshot_read` is now represented by `supabase/migrations/20261127154043_authenticated_company_research_snapshot_read.sql`. The file was reconstructed from the 2026-11-27 15:40:43.106 UTC management API SQL log; its matching production ledger record already exists. Never apply it to production again.
- The 16 repo-only migrations were reviewed by dependency/effect category. Critical ordering constraints include: atomic task/lead RPCs before direct-write privilege lockdown; core opportunity/evidence tables before scoring/assessment/graph/review extensions; CRM lifecycle before owner assignment and inbound reply event RPCs. The graph migration includes trigger/backfill effects; normalized-email uniqueness requires duplicate preflight.
- No production DDL/DML, migration repair, GRANT/REVOKE, deploy, or data writes occurred. No paid staging/DB branch was created and no research worker/scheduler was started.

**Decision: NO-GO for production migrations.** The 13 ledger version origins and the former production-only snapshot-read SQL source are reconciled in repository history; the 16 repo-only feature migrations remain unapplied in production. Independent SQL review, current Auth/RLS production smoke, host, release-day backup and explicit approval remain separate gates. Never infer production safety from isolated CI alone.


## 10. 2026-11-29 – forenzikus migration-history reconciliation és 40-fájlos CI gate

### 10.1 Vizsgálati módszer és bizonyíték

- Production projekt: `kiutreccucbegskxowek`, PostgreSQL 17.11. A vizsgálat kizárólag Supabase unified PostgreSQL log SELECT, migration history listázás és `pg_default_acl` katalógus SELECT lekérdezés volt.
- Logablak: 2026-11-27 00:00–2026-11-28 00:00 UTC; `source='postgres_logs'`, `application_name='mgmt-api'`, `event_message ILIKE '%apply sql from post body%'`.
- A lekérdezés 19 management API SQL-végrehajtási eseményt talált. A migration history aktuális read-only listája 25 rekordot ad; a 13 eltérő version érték mindegyikéhez a logban azonosítható a repository migráció neve és a végrehajtási idő.
- A verzióeltérés tehát nem 13 ismeretlen vagy hiányzó migráció: a Supabase management API a fájl timestampje helyett a végrehajtás idején generált version értéket rögzítette. Az eredetet az alábbi naplóesemények támasztják alá.

| Production ledger version | Ledger name / repository SQL | PostgreSQL log UTC | Eredmény |
|---|---|---|---|
| 20261127153912 | 20261126140000_company_research_snapshot_history | 15:39:12.631 | Az alap snapshot tábla/index és service_role jogosultság végrehajtva; a későbbi authenticated read külön művelet |
| 20261127153931 | 20261127100000_opportunity_engine_core | 15:39:31.374 | Repository SQL-tartalommal egyezik |
| 20261127153933 | 20261127140000_intelligence_evidence_store | 15:39:33.466 | Repository SQL-tartalommal egyezik |
| 20261127153935 | 20261127160000_lead_review_workflow | 15:39:35.393 | Repository SQL-tartalommal egyezik |
| 20261127153937 | 20261127170000_lead_email_drafting_and_feedback | 15:39:37.499 | Repository SQL-tartalommal egyezik |
| 20261127153939 | 20261127180000_lead_email_contact_permissions_and_queue | 15:39:39.599 | Repository SQL-tartalommal egyezik |
| 20261127153942 | 20261127210000_lead_customer_lifecycle | 15:39:42.260 | Repository SQL-tartalommal egyezik |
| 20261127154023 | 20261120090000_expand_logs_audit_fields | 15:40:23.699 | Repository SQL-tartalommal egyezik |
| 20261127154025 | 20261123093000_admin_audit_access_and_hash_chain | 15:40:25.608 | Repository SQL-tartalommal egyezik |
| 20261127154037 | 20261124130000_shared_workspace_role_access | 15:40:37.115 | A sikeres végrehajtás a repository SQL-tartalommal egyezik |
| 20261127205028 | 20261126153000_company_research_jobs | 20:50:28.076 | Repository SQL-tartalommal egyezik |
| 20261127205033 | 20261126170000_company_research_daily_hard_budget_cap | 20:50:33.612 | Repository SQL-tartalommal egyezik |
| 20261127205037 | 20261127220000_company_research_worker_ops | 20:50:37.001 | Repository SQL-tartalommal egyezik |

### 10.2 Snapshot-read és a production-only ledger sor eredete

A `20261127153912` rekordhoz tartozó 15:39:12.631 logban végrehajtott SQL a snapshot alaptáblát, indexeket, RLS-t és a service_role jogosultságot hozta létre. A jelenlegi repository `20261126140000_company_research_snapshot_history.sql` fájl ezen felül authenticated SELECT hozzáférést és shared-read policy-t is tartalmaz.

A külön production-only `authenticated_company_research_snapshot_read` ledger sor forrása bizonyított: a 2026-11-27 15:40:43.106 UTC management API log teljes SQL-t tartalmazott:
- `GRANT SELECT ON TABLE public.company_research_snapshots TO authenticated`
- a `company_research_snapshots_shared_read` policy létrehozása;
- a trusted `auth.jwt() -> 'app_metadata' ->> 'role'` role-lista ellenőrzése (`admin`, `operator`, `reader`).

A production SQL-történet két külön végrehajtásból állt, de a jelenlegi repository `20261126140000_company_research_snapshot_history.sql` fájlja a második, `authenticated_company_research_snapshot_read` műveletet is magába olvasztotta. A történeti forrás helyreállításához az alapfájlt a `424363a` commitban lévő eredeti tartalomra kell visszaállítani, és a már létező `20261127154043` ledger rekordot külön `20261127154043_authenticated_company_research_snapshot_read.sql` fájllal kell reprezentálni. Ez kizárólag repository source-reconciliation: **a SQL-t productionben nem szabad újra futtatni**, mert a ledger szerint már alkalmazva van. A Supabase CLI ebben a környezetben nem érhető el, ezért a fájl létrehozása nyitott feladat; timestampet nem találunk ki.

### 10.3 Shared-workspace migráció sikertelen első kísérlete

- 15:40:27.514 UTC-kor egy `20261124130000_shared_workspace_role_access` nevű SQL-kísérlet a repository fájlon felüli `ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin` blokkot is tartalmazta.
- Ugyanebben a sessionben 15:40:27.540 UTC-kor PostgreSQL `ERROR 42501: permission denied to change default privileges` hibát naplózott. Ez a tranzakció nem tekinthető sikeresnek.
- 15:40:37.115 UTC-kor külön végrehajtásban a repository migrációs fájl tartalma sikeresen lefutott.
- A live `pg_default_acl` read-only katalóguslekérdezés azt mutatta, hogy a `supabase_admin` public sémára vonatkozó default ACL-jeiben az anon/authenticated jogosultságok továbbra is szerepelnek. Ez összhangban van az első, hibás kísérlet rollbackjével; a sikertelen default-privilege blokk nem része a production állapotnak.

### 10.4 A név szerint timestamp nélküli négy ledger-migráció

A következő négy rekordhoz is megvan a production management API SQL-log. A végrehajtott SQL a repository fájlokkal egyezik a megjegyzések, formázás és a management API által hozzáadott tranzakciós elválasztó figyelmen kívül hagyásával:
- `20261127205055_add_missing_foreign_key_indexes.sql` – 20:50:55.774 UTC
- `20261127205134_index_company_research_jobs_lead_id.sql` – 20:51:34.426 UTC
- `20261127205250_optimize_rls_policy_initplans_and_remove_duplicate_reads.sql` – 20:52:50.054 UTC
- `20261127205410_make_backend_only_rls_denials_explicit.sql` – 20:54:10.336 UTC

Ezzel a 13 verzióeltérés eredete, az egy production-only ledger sor SQL-forrása, valamint a négy további production ledger migráció végrehajtási naplója azonosított. A production history egyeztetése **forenzikus szempontból lezárt**; ez nem jelenti azt, hogy a repo-only feature migrációk már productionben telepítve vannak.

### 10.5 A 16 repo-only migráció minősítése

A 16 repository-only fájl nem rejtett ledger-eltérés: a 2026-11-29-i production ledgerben nincs hozzájuk bejegyzés, és a read-only katalógus/postcondition vizsgálat több hozzájuk tartozó objektum hiányát is megerősítette. Ezek ismert, még nem telepített funkcióbővítések. A dependency sorrend és a fájlonkénti precondition/postcondition a 2.2 szakaszban szerepel. Production alkalmazásuk külön release-engedélyhez kötött; a ledger repair önmagában nem telepíti a sémát.

### 10.6 Teljes repository migrációs replay

A `.github/workflows/ci.yml` `backup-restore-integration` jobja a source split előtt 40 egyedi repository migrációs fájlt hajtott végre 70 `psql --file` hívással a PostgreSQL 17 production-shape audit fixture-ben (`46305246522`, SUCCESS). A forrás-szétválasztás után a CI sorrendben, a történeti ledger-pozícióban futtatja a 41. fájlt, majd egyszer megismétli az idempotencia ellenőrzéséhez; az új lánc ezért 41 egyedi fájl és 72 `psql --file` hívás. Ennek a módosított láncnak az új CI-eredménye még kötelező; a korábbi 40/70 eredmény nem örökíthető át.

Ez a 40-file replay nem üres Supabase bootstrap; a legacy baseline korlátot a 12. fejezet részletezi. A legújabb kiegészített global catalog guardrail a jelen commit CI-jében fut először.

### 10.7 Frissített release döntés

- A 13 version/name eltérés és a korábbi production-only snapshot-read ledger sor forrása bizonyított; a repository source split most már külön fájlban reprezentált.
- A 16 repo-only migráció ismert, dokumentált, a production ledgerben nincs hozzájuk rekord, és nem tekintendők productionben alkalmazottnak.
- A 40-file/70-hívás production-shape PG17 replay és a 83.29% coverage a korábbi CI HEAD-en sikeres; a snapshot-read source split utáni 41-file/72-hívás lánc új CI-ellenőrzése kötelező.
- A `supabase_admin` default ACL latent future-object risk; a jelenlegi 34 public tábla mind RLS-enabled, anon table privilege nincs, és a jelenlegi public objektumok postgres-owned.
- A production host létrehozását a felhasználó elhalasztotta; valós production UI smoke nem végezhető és hostot nem hozunk létre.
- A release-napi production backup, független SQL review, jóváhagyott Auth/RLS smoke, migrációs jóváhagyás és konkrét GO döntés továbbra is kötelező.

**Döntés: production migráció és deploy továbbra is NO-GO.** A forenzikus migration-history reconciliation lezárható, de a 16 repo-only migráció productionbe telepítése, valamint a teljes release kapu nem.


### 10.8 Fájlonkénti precondition / postcondition / rollback mátrix – 16 repo-only migráció

| Migráció | Precondition – futtatás előtt | Postcondition – ellenőrizendő | Rollback / kompatibilitási szabály |
|---|---|---|---|
| `20261125150000_task_creation_idempotency` | `public.tasks` létezik; a meglévő sorokban a nullable operation key nem ütközik | `operation_id` oszlop és egyedi index létezik; legacy NULL sorok megmaradnak | Additív oszlop/index marad; app rollbacknél a régi create path működőképességét külön ellenőrizni kell |
| `20261125160000_atomic_task_approvals_and_operations` | Task tábla, auth helper-ek és pgcrypto elérhetők; role-katalógus előkészítve | Private approval/operation táblák, hash-elt tokenek, approval/execute RPC-k és ACL-ek léteznek | Additív private táblák és RPC-k megtartandók; nyers approval token soha nem kerül DB-be/logba; DROP helyett forward-fix |
| `20261125170000_enforce_atomic_task_write_privileges` | Minden app példány az RPC-alapú task write pathot használja; deploy és smoke már sikeres | Közvetlen authenticated task INSERT/UPDATE/DELETE visszavonva; SELECT megmarad | **Kritikus contract gate.** Régi app verzióra visszaállás csak kompatibilis RPC path mellett; ne adj vissza vakon közvetlen DML-jogot |
| `20261125180000_unique_normalized_lead_email` | Case/whitespace-normalizált duplikátumok read-only előzetes felmérése; a táblazár és index-idő elfogadott | Egyedi normalizált e-mail index létrejön; ütköző régi sor esetén a migráció fail-closed módon megáll | Az index maradjon; duplikációt adatvesztés nélkül, külön üzleti döntéssel kell rendezni; nincs automatikus DELETE |
| `20261126120000_atomic_company_lead_identity_and_contact_priority` | Leads tábla; company-name/domain normalizálás; alias-ütközések és kontaktjelöltek read-only auditja | Alias és contact-candidate táblák, normalizáló/upsert függvények és service-role ACL-ek léteznek | Additív alias/kontaktadatot meg kell tartani; rollback csak app oldali kompatibilis fallbackkel, adatösszevonás/törlés nélkül |
| `20261126130000_enforce_atomic_company_lead_writes` | Az összes app instance már az `upsert_company_lead` RPC-t használja; régi write path kiürült; ütközésvizsgálat sikeres | Közvetlen leads/company identity write privilege lockdown érvényes | **Kritikus contract gate.** Ne állítsd vissza automatikusan a direct write grantokat; hiba esetén app forward-fix és read-only ACL audit |
| `20261127110000_opportunity_scoring` | Opportunity Engine core táblák és mezők léteznek; régi score-adatok/constraint-ek felmérve | Score, confidence és státusz CHECK constraint-ek érvényesek; NULL/incomplete score nem kerül át scored állapotba | Additív mezők/constraint-ek maradnak; app rollback a régi mezőket figyelmen kívül hagyhatja |
| `20261127120000_opportunity_score_evidence` | Scoring migráció és source evidence mezők rendelkezésre állnak | Minden scored dimension hivatkozik létező company-pain evidence-re; hiányos evidence fail-closed | Constraint és oszlopok megtartandók; forward-fix az evidence producerben, nem constraint lazítás |
| `20261127130000_opportunity_assessment_approvals` | Scoring/evidence modell, auth szerepkörök és RLS tesztek készen állnak | Append-only `opportunity_assessments`, immutable trigger és megfelelő ACL/RLS létezik | Assessment history nem törölhető; app rollbacknél az új táblák maradnak, régi app nem írhatja őket közvetlenül |
| `20261127150000_intelligence_graph` | Intelligence evidence és forrás táblák léteznek; backfill mennyisége/lock hatása felmérve | Entity/relationship projection táblák, indexek, RLS és idempotens backfill ellenőrizve | Forrástáblák maradnak az igazság forrásai; graph derived projection megtartható/újraépíthető, forrásadat nem törölhető |
| `20261127190000_cross_company_pattern_discovery` | Pain/pattern core, evidence és normalizált company identity rendelkezésre áll; fingerprint ütközések felmérve | Idempotens fingerprint unique indexek és discovery mezők működnek; ugyanazon forrás nem duplikálódik | Egyedi indexet ne távolíts el automatikusan; forward-fix a fingerprint képzésben |
| `20261127200000_market_pattern_review_workflow` | Market pattern táblák, authenticated role és RLS fixture létezik | Append-only review event tábla, immutable trigger és review RPC működik | Review history megőrzendő; app rollback nem törölheti a döntési naplót |
| `20261128100000_reject_assessments_for_rejected_opportunities` | Assessment approval tábla és trigger lánc már létezik | Rejected opportunity assessment beszúrása triggerrel blokkolt; meglévő approval guard megmarad | Trigger/function forward-fix; a korábbi elutasítások és assessment history nem törölhető |
| `20261128110000_saas_opportunity_review_workflow` | SaaS opportunity és assessment alapréteg, authenticated reviewer ACL kész | Append-only SaaS review events, immutable trigger és review RPC működik | Review history megőrzendő; a shortlist/reject UI visszaállítható, az audit adat nem |
| `20261128120000_crm_owner_assignment` | CRM lifecycle/events táblák és Auth user directory olvasható; owner ID-k és eseménytípusok ütközésvizsgálata kész | Owner mezők, assignable-user RPC, assignment RPC és audit eventek léteznek | Owner history megőrzendő; rollback csak owner UI elrejtésével, az adatmezők/napló DROP-ja nélkül |
| `20261128130000_crm_inbound_reply_events` | CRM lifecycle events és inbound message identity elérhető; idempotency key uniqueness ellenőrzött | `source_message_id` és unique index biztosítja a duplikált inbound reply elutasítását; RPC append-only eventet ír | Inbound event history megőrzendő; replay/idempotencia hiba forward-fix, nem eseménytörlés |

**Közös DB rollback szabály:** ezek az alkalmazási migrációk jellemzően additívak. Sikeres commit után az app rollback nem jelent DB rollbacket. A táblákat, mezőket, audit history-t, triggereket és biztonsági constraint-eket alapértelmezésben meg kell tartani. A két privilege-lock migráció (`20261125170000`, `20261126130000`) különösen nem fordítható vissza automatikus GRANT-tal; az alkalmazás kompatibilitását kell előbb helyreállítani. DROP, adatmozgatás vagy jogosultság-visszaadás csak külön, konkrét change approval és read-only preflight után.

### 10.9 Production host és valós UI smoke – aktuális ellenőrzés

- A Railway workspace read-only listázása 2026-11-29-én egyetlen projektet adott: `VolleyForm`. JARVIS nevű Railway projekt vagy JARVIS service nincs.
- A VolleyForm service domainje nem használható JARVIS production URL-ként; nem deployoltunk és nem hoztunk létre új projektet/hostot.
- A repository korábbi deployment-konfiguráció és homepage vizsgálata nem adott igazolt JARVIS app URL-t. A Supabase API URL nem Streamlit UI host.
- **Következtetés:** a production browser smoke jelenleg külső infrastruktúra hiányában BLOKKOLT. Nincs olyan production URL, amelyen login/chat/dashboard 320/390 px smoke-ot hitelesen le lehetne futtatni. CI Playwright screenshot nem helyettesíti ezt.
- Feloldási feltétel: meglévő, ingyenes JARVIS host és URL tulajdonosi igazolása, majd külön jóváhagyott deploy/build SHA és kontrollált read-only browser smoke. Fizetős hostot vagy új Railway projektet nem hozunk létre.


## 11. 2026-11-29 – Migration ledger provenance audit (JARVIS-P0-007-A, read-only)

### 11.1 Módszer és version/name eredet

A 25 production ledger rekord, a GitHub main branch migrációs fájljai és a Supabase unified PostgreSQL log stream összevetése történt. A 13 eltérő version/name rekord végrehajtása a 2026-11-27-i naplóban visszakereshető: `application_name=mgmt-api`, `user_name=postgres`, a statementben `-- apply sql from post body`, majd `supabase_migrations.schema_migrations` insert. A version mező a management API által generált aktuális végrehajtási idő (`to_char(current_timestamp,'YYYYMMDDHH24MISS')`), a name mező a beküldött migráció neve. A version eltérés tehát végrehajtási timestamp, nem bizonyíték önmagában hibás vagy hiányzó migrációra.

### 11.2 SQL source hash egyeztetés

Az alábbi 12 végrehajtott repository-migráció SQL-je SHA-256 szinten egyezik a naplózott SQL-lel (a fájl végén lévő LF sortörés nélkül). A hash-eket a Supabase log streamből és a repository tartalomból read-only módon számoltuk:

| Repository migráció | Ledger version | Log SHA-256 (rövidítve) | Eredmény |
|---|---:|---|---|
| `20261126140000_company_research_snapshot_history` | `20261127153912` | `14be17d7…f7435ef` | eredeti forrás a `424363a` parent commitban egyezik; a main fájl később külön snapshot-read policyt olvasztott bele |
| `20261127100000_opportunity_engine_core` | `20261127153931` | `c93613f2…e1a973` | PASS |
| `20261127140000_intelligence_evidence_store` | `20261127153933` | `7d4a79d6…a5f2ed` | PASS |
| `20261127160000_lead_review_workflow` | `20261127153935` | `49d00410…25b3d7` | PASS |
| `20261127170000_lead_email_drafting_and_feedback` | `20261127153937` | `97b6d481…e9a704` | PASS |
| `20261127180000_lead_email_contact_permissions_and_queue` | `20261127153939` | `cbac7252…d0f75f` | PASS |
| `20261127210000_lead_customer_lifecycle` | `20261127153942` | `a50d9b1e…358cdd` | PASS |
| `20261120090000_expand_logs_audit_fields` | `20261127154023` | `a7c38c8d…13a4b3` | PASS |
| `20261123093000_admin_audit_access_and_hash_chain` | `20261127154025` | `77c219cc…54397f` | PASS |
| `20261124130000_shared_workspace_role_access` | `20261127154037` | `ab1c5601…ef49d6c` | PASS – successful retry |
| `20261126153000_company_research_jobs` | `20261127205028` | `97f6beb4…09d50a0` | PASS |
| `20261126170000_company_research_daily_hard_budget_cap` | `20261127205033` | `f2ef20f2…d41a27f8` | PASS |
| `20261127220000_company_research_worker_ops` | `20261127205037` | `0336060c…1fe82012` | PASS |

A snapshot-history alapmigráció pontos, eredeti fájltartalma a `424363a` commitban maradt fenn; a 2026-11-29-i `2b87a1d` commit ugyanabba az alapfájlba beemelte a snapshot-read GRANT/policy részt. Productionben a read policy külön, `authenticated_company_research_snapshot_read` néven, `20261127154043` versionnel futott le. A külön SQL és ledger-bejegyzés bizonyítéka a 19. fejezetben szerepel. A repository source split a `fix/p0-001-p0-004-release-gates` ágon végrehajtva: az alapmigráció a `424363a` eredeti tartalmára állt vissza, a külön read policy a `20261127154043_authenticated_company_research_snapshot_read.sql` fájlba került. A fájl a 2026-11-27 15:40:43.106 UTC management API SQL-logból rekonstruált történeti SQL; nem új production változtatás. A helyi Supabase CLI nem volt elérhető, és a hálózati clone kísérlet DNS-hiba miatt meghiúsult, ezért a CLI-alapú fájlgenerálást nem állítjuk. A CI pinned Supabase CLI telepítése külön migráció-history tesztet futtat, de nem generálja ezt a fájlt.

### 11.3 Shared-workspace első futás: permission-denied, majd sikeres retry

- 2026-11-27 15:40:27.540 UTC: a shared-workspace migration első management API futása `42501 permission denied to change default privileges` hibával leállt.
- 2026-11-27 15:40:37.115 UTC: a második futás sikeres, a SQL SHA-256 egyezik a jelenlegi repository migrációs fájllal. Csak ez a második futás szerepel a production ledgerben.
- A production `pg_default_acl` read-only eredménye szerint a `supabase_admin` role public schema alapértelmezett ACL-jei továbbra is hozzáférést adnak `anon` és `authenticated` szerepeknek táblákra, szekvenciákra és függvényekre. A meglévő `secure_postgres_default_privileges_public_schema` migráció csak a `postgres` role default ACL-jeit szűkíti.
- A `supabase_admin` default ACL módosítását a `postgres` szerepkörrel nem szabad újra próbálni: a log bizonyítja, hogy permission denied. Ehhez Supabase által támogatott tulajdonosi/role kontextus és külön jóváhagyott eljárás kell. Addig minden új public objektumnál explicit GRANT + RLS + katalogus postcondition szükséges.
- A jelenlegi production catalog read-only ellenőrzése: 34/34 public tábla RLS-enabled, 0 táblán van anon table privilege; mind a 34 tábla és 3 sequence `postgres` tulajdonú. Mind a 25 public függvény `postgres` tulajdonú, `supabase_admin` tulajdonú public függvény nincs. Az egyetlen anon EXECUTE jogú public függvény a `reject_logs_audit_mutation()` trigger-returning guard, nem normál RPC. A default ACL tehát jelenleg latent, jövőbeni, `supabase_admin` által létrehozott objektumokra vonatkozó kockázat, nem bizonyíték a jelenlegi táblák anon elérhetőségére.

### 11.4 Döntés

- **JARVIS-P0-007-A execution provenance:** PROVEN.
- **Snapshot-read migration source split:** OPEN – repository migrációs lánc pontosítása szükséges.
- **supabase_admin default ACL:** OPEN LATENT FUTURE-OBJECT RISK – a jelenlegi public catalog anon/RLS ellenőrzése PASS; a platform role defaultjogosultságaihoz külön támogatott owner context kell.
- **Production migration/reconciliation:** NO-GO. A ledger history-t nem módosítottuk, DDL/DML/GRANT/REVOKE/deploy nem történt.
- A CI screenshot/browser review és a production browser smoke külön bizonyíték; ez a migrációs audit egyikre sem ad állítást.


## 12. 2026-11-29 – Clean Supabase bootstrap: dokumentált technikai korlát (JARVIS-P0-007-D)

### 12.1 Mi bizonyított a jelenlegi CI-ben?

A `da9221a` HEAD-en a JARVIS CI run `46305246522` SUCCESS. A `backup-restore-integration` job 40 egyedi migrációs fájlt hajt végre, összesen 70 `psql --file` hívással, majd catalog/RBAC postconditionöket ellenőriz. A külön Company Research PostgreSQL job és a teljes Python/AppTest/Playwright tesztjob is SUCCESS. CodeQL és dependency audit ugyanezen a HEAD-en SUCCESS; coverage 83.29% (7168/8606 sor).

### 12.2 Miért nem clean bootstrap?

A jelenlegi workflow nem üres Supabase adatbázist indít. A PostgreSQL 17 audit fixture a migrációk előtt létrehozza:
- az `anon`, `authenticated`, `service_role` role-okat;
- az `auth` sémát, `auth.users` táblát és az `auth.jwt()`/`auth.uid()` lokális tesztstubokat;
- a szükséges extensionöket;
- a nyolc meglévő JARVIS alaptáblát: `leads`, `tasks`, `email_drafts`, `settings`, `logs`, `jarvis_memory`, `jarvis_proactive_state`, `posts`;
- a fenti táblák RLS-ét és egy legacy audit sort.

Ezután fut le mind a 40 repository migration fájl. A workflow tehát production-shape PostgreSQL 17 baseline feletti teljes replayt bizonyít, nem üres public sémából induló Supabase bootstrapet.

### 12.3 Reprodukálható blokkoló ok

- `supabase/migrations/20261117090000_add_leads_website.sql`: `ALTER TABLE public.leads ADD COLUMN IF NOT EXISTS website`.
- `supabase/migrations/20261117100000_add_logs_level.sql`: `ALTER TABLE public.logs ADD COLUMN IF NOT EXISTS level`.
- Mindkettő előfeltétele a korábban létrehozott legacy tábla. A jelenlegi repositoryban nincs `supabase/config.toml`, és nincs korai baseline migration, amely az eredeti JARVIS alapsémát létrehozná.
- A CI-ben telepített Supabase CLI 3.4.0 csak a külön, eldobható PostgreSQL migration-repair fixture-ben fut; `supabase start` és `supabase db reset` nem fut.

### 12.4 Korlát és feloldási terv

A jelenlegi repositoryból nem állítható, hogy egy teljesen üres Supabase local stack a 40 migrációt önállóan fel tudja építeni. Ehhez előbb a legacy baseline sémát kell a hiteles production catalog snapshotból rekonstruálni és felülvizsgálni; ezt verziózott bootstrap artefaktummá kell alakítani; hozzá kell adni a Supabase CLI konfigurációt; majd ingyenes GitHub Actions runneren `supabase db reset`-tel, a teljes migration chainnel és catalog postconditionökkel kell igazolni. Ez nem igényel production DB-t, fizetős Supabase brancht vagy hostot.

**Döntés:** `P0-007-D = DOCUMENTED TECHNICAL LIMITATION`. A 40-file production-shape replay PASS, a clean Supabase bootstrap nem teljesült. A technikai korlát dokumentálása az alternatív elfogadási feltételt teljesíti; a teljes bootstrap külön fejlesztési feladat marad.


## 13. 2026-11-29 – Global public-schema RLS/anon catalog guardrail (JARVIS-P0-007-E)

A production catalog read-only vizsgálata:
- 34/34 public tábla RLS-enabled;
- 0 public táblán van anon SELECT/INSERT/UPDATE/DELETE;
- mind a 3 public sequence anon jogosultság nélkül marad;
- 25 public function postgres-owned; az egyetlen anon EXECUTE jogú public function a `reject_logs_audit_mutation()` trigger-returning guard, nem normál RPC.

A `supabase/tests/catalog_postconditions.test.sql` most globálisan ellenőrzi a teljes public sémát, nem csak az előre felsorolt táblákat. Az első CI-futtatás a public sémába telepített pgTAP 1085 extension-owned függvényét tévesen alkalmazási RPC-ként számolta; a táblák RLS/anon és sequence ellenőrzése átment. A függvényvizsgálatot úgy pontosítottuk, hogy a `pg_depend` extension-membership alapján kihagyja az extension-owned függvényeket, de az alkalmazási non-trigger RPC-ket továbbra is ellenőrzi:
1. minden public base és partitioned table RLS-enabled;
2. anon nem kap közvetlen SELECT/CRUD jogosultságot public táblán, view-n, materialized view-n vagy foreign table-en;
3. anon nem kap sequence USAGE/SELECT/UPDATE jogosultságot;
4. anon nem hívhat public non-trigger functiont vagy procedure-t; az extension-owned rutinok nem számítanak alkalmazási RPC-nek.

A guardrail az izolált PostgreSQL 17 migration replay után fut a már meglévő CI catalog postcondition stepben. A teszt a repository migration chain által létrehozott, postgres-owned objektumokra vonatkozik; **nem javítja és nem modellezi a platform-managed `supabase_admin` default ACL-t**. A production oldali default ACL latent kockázat külön marad, és nem történt production DDL/GRANT/REVOKE.


## 14. 2026-11-29 – JARVIS-P0-007-F: broaden public relation/routine coverage

A read-only production catalog query jelenleg 34 public base table-t és 25 public functiont talált; nincs partitioned table, view, materialized view, foreign table vagy procedure. A 34 base table közül egy sem ad anon SELECT-et; a rutinok között egy anon EXECUTE jogú trigger-returning guard van, nem normál RPC.

A CI global catalog postcondition most már:
- RLS-t követel minden public base és partitioned table-en;
- anon SELECT/CRUD jogosultságot tilt public base/partitioned table-en, view-n, materialized view-n és foreign table-en;
- továbbra is tiltja anon sequence USAGE/SELECT/UPDATE jogát;
- a functionök mellett a procedure-ök EXECUTE jogosultságát is tiltja anon számára;
- extension-owned rutinokat a pg_depend extension-membership alapján kihagyja.

A production catalog változatlan maradt; ez kizárólag CI regression guardrail. A `9e946e8` CI-futásban a kibővített relation privilege scan két public relációt talált: `pg_all_foreign_keys` és `tap_funky`. Ezek extension/pgTAP diagnosztikai nézetek, nem alkalmazási API objektumok. A guard most a `pg_depend` extension-membership alapján kihagyja az extension-owned relationöket; minden nem extension-owned public relation anon SELECT/CRUD vizsgálata változatlanul kötelező.


## 15. 2026-11-30 – JARVIS-P0-007-G: SECURITY DEFINER RPC role tests

The Security Advisor highlighted eight public SECURITY DEFINER functions that authenticated users can execute. Their intended application role checks are now covered by an isolated pgTAP test after the complete migration replay.

The test covers:
- anonymous EXECUTE denial and authenticated EXECUTE presence for all eight;
- SECURITY DEFINER and fixed empty search_path catalog invariants;
- reader read-only boundary for worker operational state and denial of every mutation RPC;
- forged user_metadata.role=admin with unprivileged app_metadata.role denied for all eight;
- positive operator/admin invocation paths;
- persisted event/queue counts to prove rejected calls did not mutate data.

The suite is transactional and ends in ROLLBACK. Worker pause state changes exist only in the isolated CI database; no worker or scheduler is started. Email eligibility creates a non-sending queue audit record only; outbound delivery remains disabled. No production SQL changes are made.

The first run passed assertions 1–41. Assertion 42 observed four queue-history rows, not two, because the two suppression RPC calls each append a `suppressed` event for the existing eligibility queue row. This is the intended audit trail; the test expectation was corrected to four without changing application SQL.

**Final verification on `cc66b42608150d0194a9dca67517e2fbee908cd7`:** JARVIS CI `46321730581` SUCCESS (all three jobs); the corrected suite passed 42/42; CodeQL `46321730544` and dependency audit `46321730520` SUCCESS. Coverage artifact `15334402337` reports 83.29% (7,168/8,606 lines), above the 82% gate. Responsive screenshot artifact `15333929394` contains 36 Chromium/Firefox/WebKit images. Review found the workspace and composer fit at 320px and 390px, but a small top status/profile strip is partially occluded at 320px; keep this as a separate P0-001 visual follow-up. CI screenshots are not production UI smoke.

The SECURITY DEFINER authorization test item is complete for automated isolated-PostgreSQL coverage. No production SQL changes, host creation, deployment, merge, worker/scheduler start, or outbound email occurred.

## 16. 2026-11-30 – P0-004 végrehajtási kontrollok és source-reconciliation frissítés

**JARVIS-P0-004 státusz:** a migration-history forenzikus egyeztetése és a repository source split dokumentálva; a production release/rollback végrehajtása továbbra is BLOKKOLT / NO-GO. Ez a különbség szándékos: a forrás és a CI replay rendezése nem jogosít production változtatásra.

### 16.1 Migrációs ledger és repository egyezés

- A production ledger 25 rekordja változatlan; sem migration repair, sem production DDL/DML, GRANT/REVOKE nem történt.
- A 13 version/name eltérés eredetét a 2026-11-27-i `mgmt-api` PostgreSQL logok bizonyítják.
- A korábbi production-only `authenticated_company_research_snapshot_read` bejegyzés SQL-forrása a 2026-11-27 15:40:43.106 UTC management API logban található.
- A repository alapfájl visszaállt a `424363a` tartalmára; a történeti read policy külön `20261127154043_authenticated_company_research_snapshot_read.sql` fájlba került.
- A repository így 41 migrációs fájlt tartalmaz: 25 ledgerhez rendelt forrás + 16 ismert, productionben nem alkalmazott feature migráció. A 16 repo-only feature fájl nem része a production source reconciliation lezárásának; ezek külön release csomagot igényelnek.
- A külön snapshot-read fájl kizárólag történeti forrásreprezentáció. Productionben már alkalmazott ledger entry-hez tartozik, ezért productionben tilos újrafuttatni vagy új ledgerként felvenni.

### 16.2 CI sorrend és elfogadási kapu

- A `.github/workflows/ci.yml` a snapshot-history alapmigráció után, a CRM lifecycle migrációt követően futtatja a `20261127154043` read-policy migrációt, a történeti sorrendnek megfelelően.
- A CI kétszer futtatja az új fájlt az idempotencia igazolására, majd a snapshot Auth/RLS pgTAP tesztet.
- Elvárt replay: 41 egyedi migrációs fájl, 72 `psql --file` hívás. A source split előtti 40/70 CI nem bizonyítja az új láncot.
- A 41/72 replay csak izolált PostgreSQL 17 production-shape fixture-ben történhet; nem clean Supabase bootstrap és nem production próba.
- A runbook frissítése után a teljes JARVIS CI, backup-restore integration, Company Research PostgreSQL integration, CodeQL, dependency audit és 82% coverage gate újraellenőrzendő az aktuális HEAD-en.

### 16.3 Release és rollback preflight – kötelező STOP feltételek

1. **STOP**, ha nincs friss release-commit SHA-hoz kötött teljes CI/security/coverage bizonyíték.
2. **STOP**, ha a release-napi encrypted backup és izolált PostgreSQL 17 restore nem sikeres.
3. **STOP**, ha a 16 repo-only feature migráció bármelyikének preconditionje, postconditionje, app-kompatibilitása vagy külön jóváhagyása hiányzik.
4. **STOP**, ha a `supabase_admin` default ACL jövőbeni objektumokra vonatkozó kockázatának aktuális read-only ellenőrzése és explicit object-level RLS/GRANT ellenőrzése nincs dokumentálva.
5. **STOP**, ha nincs független SQL review és kijelölt, jóváhagyott JARVIS host.
6. **STOP**, ha az app rollback SHA/build, kompatibilitási próba, health check és felelős nincs rögzítve.
7. **STOP**, ha bármely migration postcondition, rekorddarabszám, RLS/grant vagy audit ellenőrzés eltér a várt értéktől. Ne folytasd a következő migrációval.
8. Additív migráció után elsődlegesen app rollback vagy előre irányuló javítás alkalmazandó; DB DROP/GRANT visszaállítás csak külön, konkrét change approval mellett.
9. DB restore kizárólag igazolt adat-/séma-korrupció esetén, külön explicit jóváhagyással; a restore adatvesztési kockázatát és RPO/RTO-t előre rögzíteni kell.

### 16.4 Jelenlegi döntés

- A forenzikus migration-history egyeztetés és a source split repository oldalon rendezett.
- A 41 fájlos CI replay újraellenőrzése szükséges; a korábbi 40 fájlos eredmény nem elegendő.
- A 16 repo-only feature migráció productionbe telepítése nem része ennek a feladatnak.
- A production host létrehozása a felhasználó döntése alapján elhalasztva; nem hozunk létre új/fizetős hostot.
- **Production migráció, deploy és valódi production UI smoke: NO-GO/BLOKKOLT.** A P0-004 csak a repository forenzikus reconciliation és dokumentációs részében tekinthető lezártnak; a release műveleti kapu nem zárható le host, független SQL review, release-napi backup és külön GO nélkül.

## 17. 2026-11-30 – aktuális P0 ellenőrzési eredmény és release gate

**Vizsgált HEAD:** `505845685c0a54065588da3c2773906bd66f95ab` a `fix/p0-001-p0-004-release-gates` branchen. PR #39 OPEN/DRAFT, base PR #38 branch; egyik PR sincs merge-ölve.

### 17.1 Aktuális CI

- JARVIS CI push run [46331494344](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331494344): FAIL, 1370 passed, 3 failed, 3 skipped.
- PR JARVIS CI run [46331497001](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331497001): FAIL, ugyanaz a 3 topbar browser assertion.
- A 3 bukás Chromium/Firefox/WebKit 320px-en, a topbar Streamlit 60px-es toolbar alatti elhelyezését ellenőrző assertion. A mért topbar y≈28px.
- Coverage 83.30%, a 82%-os kapu felett.
- Backup/restore és Company Research PostgreSQL integration SUCCESS mind push, mind PR runban.
- CodeQL [46331494328](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331494328) és dependency audit [46331494312](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331494312) SUCCESS.
- A felhasználó a 320px-es topbar eltérést ideiglenesen elfogadta és elhalasztotta. Ez a prioritási döntés nem alakítja át a CI FAIL eredményt PASS-szá; a release gate a jelenlegi szabályok szerint nem teljesült.

### 17.2 P0-004 migrációs forrás és replay

- A repository forenzikus source reconciliation és a 41 fájlos migrációs inventory dokumentált.
- A 5058456 HEAD-en a backup/restore integration job SUCCESS; a CI-ben futó isolated PostgreSQL migrációs és catalog tesztút sikeres.
- A production-only snapshot-read SQL kizárólag történeti forrásreprezentáció; productionben tilos újrafuttatni.
- A 16 repo-only feature migráció productionben nincs alkalmazva; külön review és release approval kell.
- A CI replay nem clean Supabase bootstrap és nem production migráció.

### 17.3 Továbbra is kötelező STOP feltételek

1. A teljes CI jelenleg nem zöld a felhasználó által elfogadott, de továbbra is failing vizuális assertion miatt.
2. Független SQL review nincs igazolva.
3. A `supabase_admin` default ACL kockázat aktuális read-only preflightja és explicit object-level ellenőrzése külön gate.
4. A 16 repo-only migráció release-sorrendje és egyedi pre/postcondition review-ja külön szükséges.
5. Release-napi encrypted backup és izolált restore újrafuttatandó.
6. JARVIS production host nincs kijelölve; a felhasználó döntése alapján hostot nem hozunk létre.
7. App rollback build SHA és tényleges production health/browser smoke nincs igazolva.

**Döntés: NO-GO.** Ez a runbook frissítés dokumentációs állapotot rögzít; nem engedélyez production migrációt, deployt, host létrehozást vagy PR merge-et.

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

