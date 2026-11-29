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

A Supabase list_migrations eredménye 26 ledger bejegyzést adott. Több rekord verziószáma eltér a repository SQL-fájljának timestampjétől. Ezt driftként kell kezelni; nem szabad automatikusan újrafuttatni vagy migration repair-rel átírni.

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
| 20261127154043 | authenticated_company_research_snapshot_read | nincs azonos nevű fájl a jelenlegi repo migrációs listában |
| 20261127205028 | 20261126153000_company_research_jobs | eltérő ledger version; azonos nevű repo fájl |
| 20261127205033 | 20261126170000_company_research_daily_hard_budget_cap | eltérő ledger version; azonos nevű repo fájl |
| 20261127205037 | 20261127220000_company_research_worker_ops | eltérő ledger version; azonos nevű repo fájl |
| 20261127205055 | add_missing_foreign_key_indexes | azonos timestampű repo fájl |
| 20261127205134 | index_company_research_jobs_lead_id | azonos timestampű repo fájl |
| 20261127205250 | optimize_rls_policy_initplans_and_remove_duplicate_reads | azonos timestampű repo fájl |
| 20261127205410 | make_backend_only_rls_denials_explicit | azonos timestampű repo fájl |

A ledgerben 26 sor van, a repo 39 migrációs fájlt tartalmaz. A név alapján megfeleltetett, eltérő version értékű rekordokat nem szabad hiányzó migrációként újrafuttatni. Előbb SQL hash/DDL postcondition és eredetellenőrzés kell. A repo nélküli authenticated_company_research_snapshot_read ledger sor eredetét tisztázni kell.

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
2. A 26 ledger sor és a 39 repository fájl pontos egyeztetése: verzió, név, SQL SHA-256, létrejött objektumok és postcondition.
3. A ledgerben eltérő verzió alatt szereplő migrációk eredetének tisztázása.
4. A repo nélküli authenticated_company_research_snapshot_read migráció forrásának visszakeresése.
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
| CI / security | Zöld azonos release SHA-n | A korábbi main SHA-n zöld; a legfrissebb dokumentációs commit saját futásait külön ellenőrizni kell |
| Migration drift | Minden ledger/file eltérés magyarázott és review-zott | NO-GO – ledger version eltérések és repository-only fájlok |
| PostgreSQL replay | Teljes production-shape PG17 replay és adatmegőrzés | CI integráció rendelkezésre áll; a teljes aktuális 39 fájlos release-sorozatot rögzített release SHA-n kell igazolni |
| Backup | Release napi encrypted backup + isolated restore sikeres | Korábbi #45 sikeres; release előtt újra futtatandó |
| SQL review | Független review és security postcondition | NO-GO |
| App host | JARVIS production host és deploy útvonal jóváhagyva | NO-GO – nincs igazolt JARVIS host |
| Auth/RLS smoke | Jóváhagyott tesztkörnyezetben bizonyított | NO-GO / külön kapu |
| Rollback | App rollback kompatibilitás és DB recovery döntési terv | Részben dokumentált; migrációspecifikus expand/contract terv szükséges |
| Production change approval | Konkrét release/migráció engedély | NINCS |

**Jelenlegi döntés: NO-GO.** Production migrációt és app deployt nem szabad elindítani, amíg a migration drift nincs feloldva, a host nincs kijelölve, a teljes CI/replay és az SQL review nincs bizonyítva, és nincs konkrét release jóváhagyás.
