> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **FRISS ÁLLAPOT – 2026-12-01:** PR #48 nyitva marad, nem merge-öljük. A production release NO-GO; a legfrissebb igazolt állapotot és a nyitott teszt-/javítási kapukat a dokumentum végén található „Aktuális felülíró állapot” blokk tartalmazza.

> **Aktuális, felülíró állapot – 2026-11-30:** a részletes, main HEAD `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12` alapján készült rendszeráttekintés és prioritásos hiánylista: [2026-11-30 teljes rendszeráttekintés](20261130_SYSTEM_AUDIT_AND_NEXT_STEPS.md). A korábbi PR/branch/CI pillanatképek történetiek; a legfrissebb igazolt JARVIS CI, CodeQL és dependency audit ezen a HEAD-en sikeres. Az éles Supabase drift és a Task approval rollout továbbra is blokkoló; a CI nem production-validáció.

# JARVIS – production és release gate-ek

> **AKTUÁLIS, FELÜLÍRÓ ÁLLAPOT – 2026-11-27 (PR #34).** Ez a blokk felülírja a dokumentum alábbi részeiben szereplő korábbi PR-, branch-, CI-, budget-cap-, worker- és scheduler-státuszokat. Aktív fejlesztési ág: `feature/daily-hard-budget-cap`. PR: [#34](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/34), továbbra is **open + draft, merged=false**. Ellenőrzött PR HEAD: `52713c448a370b505ed700995eea2b231752a86b`. A `main` ellenőrzött SHA-ja: `477d73afa7d6ebd12eb7d1da7a2e52b68ff2abc0` (változatlan).
>
> **Kódban elkészült és CI-ben ellenőrzött:** napi hard budget ceiling per reservation; tranzakciós/advisory-lock alapú admission és actual-cost settlement; túlköltés esetén dead-letter és további foglalások megállítása; hiányzó, nem mérhető költségadatnál fail-closed viselkedés; közös modellhez kötött token- és Google Search grounding-árazási konfiguráció; prompt token-count ellenőrzés és output-token limit; Search query költség becslése és actual-cost elszámolása; paginált stale-lead refresh planner/queue/runtime; bounded refresh worker és napi GitHub Actions workflow. A provider- és job-retry egy próbálkozásra korlátozott, amíg a sikertelen próbák költsége nem mérhető megbízhatóan.
>
> **CI-állapot:** a PR HEAD-hez tartozó JARVIS CI, PostgreSQL integrációs/race tesztek, compileall, unit, AppTest, böngészős tesztek, CodeQL és dependency audit sikeres. Ez izolált CI-ellenőrzés, nem production-validáció.
>
> **Még nincs beállítva / élesben igazolva:** a tényleges Gemini modellhez tartozó tokenárak és Search grounding ár; napi költségkeret és rate/domain/concurrency limitek GitHub Secrets/Variables értékei; élő, nem production Gemini staging smoke; production migration, deploy és scheduler-aktiválás. A napi workflow csak a PR merge-je után, main ágon, a kötelező konfigurációval válhat aktívvá. A Search query allowance foglalási becslés, nem szolgáltatói hard cap; a tényleges költség elszámolása és túllépéskezelése a DB settlement feladata.
>
> **PC-N ELVÉGZENDŐ – NE CHATBEN:** GitHub → Settings → Secrets and variables → Actions alatt a Gemini API kulcs és Supabase service-role kulcs meglétének ellenőrzése, majd a pontos modellnévhez tartozó input/output tokenár, Search grounding ár, napi hard budget, óránkénti joblimit, domainenkénti napi limit, párhuzamos joblimit, valamint Search query allowance beállítása. Titokértéket ne másolj chatbe, és árakat ne becsüljünk. A beállítás után először csak konfiguráció-validálás és külön jóváhagyott, korlátozott staging smoke következhet; production futtatás/deploy/migráció külön döntést igényel.
>
> **Következő sorrend:** (1) PR #34 kód- és dokumentációs review; (2) PC-s GitHub Secrets/Variables konfigurálás; (3) konfiguráció-validálás és staging smoke, valós usage/grounding költség ellenőrzéssel; (4) Auth/JWT/RLS snapshot-hozzáférés és production migration drift külön felülvizsgálata; (5) csak ezek után release-döntés. PR merge nem történt, és nem történhet explicit kérés nélkül. Production DB/infrastruktúra nem módosult, Gemini éles hívás és scheduled workflow dispatch nem történt.


> **Aktuális állapot – 2026-11-26 (a korábbi státuszblokkokat felülírja).** A PR #26, #27 és #28 mind merge-ölve van a `main` ágba. A legutóbbi main commit: `9ceb2f7fdd0130240c15dc4e1701d3fba1bdb53c`. A PR #28 HEAD-hez tartozó CI #3187 (run `45900450820`) mindhárom jobja sikeres: Python/AppTest/browser tesztek, izolált PostgreSQL 17 worker-integráció, valamint backup–restore/security. A PR #26 HEAD-en a JARVIS CI, CodeQL és dependency audit sikeres; a PR #27 HEAD-en a JARVIS CI sikeres. A merge commiton külön post-merge workflow/státusz nem jelent meg, ezért a merge utáni újrafuttatás nem tekinthető igazoltnak.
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


> **Aktuális fejlesztési ág:** PR #27 (`feature/company-research-phase-1`), a PR #26-ra épül. A teljes állapotot a [JARVIS Master Documentation](JARVIS_MASTER_DOCUMENTATION.md) és az [aktuális állapot](CURRENT_STATE_AND_NEXT_STEPS.md) tartalmazza. A dátumozott PR #26 release pillanatképek történetiek; ne használd őket aktuális CI-igazolásként.

 > **Hatókör:** ez a dokumentum kizárólag a későbbi production telepítés és production módosítás feltételeit írja le; nem tiltja a helyi funkciófejlesztést. A JARVIS app jelenleg nincs telepítve, nincs kiválasztott app-host/URL. Az aktuális helyi fejlesztési állapot: [CURRENT_STATE_AND_NEXT_STEPS.md](CURRENT_STATE_AND_NEXT_STEPS.md). A PR #26 aktuális CI-státuszát a PR Checks oldalon, az aktuális head SHA alapján kell ellenőrizni; a korábbi sikeres futás nem igazolja az újabb dokumentációs commitot.


Ez a dokumentum csak azt határozza meg, mi kell egy production változtatás vagy élesítés előtt. A fejlesztési teendők a [fejlesztési backlogban](DEVELOPMENT_REVIEW_AND_RECOMMENDATIONS.md) vannak.

## Jelenlegi döntési állapot

**Aktualizálási szabály:** az alábbi dátumozott main/PR #21/23/25 pillanatképek történeti bejegyzések. A jelenlegi fejlesztési ág a PR #27, amely a PR #26-ra épül; aktuális merge/deploy/CI státusz kizárólag a PR aktuális headjéből olvasható ki. A JARVIS alkalmazás nincs production hostra telepítve.

**Production Auth/RBAC: OFF. Production migráció: blokkolt. Production deploy: nincs jóváhagyva. A produkciós logikai backup és izolált PostgreSQL 17 restore 2026-11-25-én igazoltan sikeres.**

A `main` aktuális commitja `71d6a1cdc755607a9598bf9b2c19c50730f5e036` (PR #21 squash merge). A PR #21 két workflow minden jobja sikeres. Ez kódintegráció, nem production release.

## Kötelező kapuk

**2026-11-25 friss bizonyíték:** [backup+restore workflow #45655512387](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45655512387) minden lépése sikeres. A mentés ellenőrzési kapuja teljesült; a többi kapu ettől függetlenül nyitott.


### 1. Repository és CI
- [x] A pontos main commit (`2e2a97e`) CI-je befejezett és sikeres (`45655131500`).
- [x] A backup workflow teljes, friss futása sikeres (`45655512387`): dump, age titkosítás, S3 feltöltés, SSE-KMS/KMS key ellenőrzés, letöltés, visszafejtés és manifest SHA-256 ellenőrzés.
- [x] A tényleges production archívum külön, izolált PostgreSQL 17 konténerbe restore-olása sikeres; 8 public tábla és kijelölt rekordszámok ellenőrizve.
- A sikertelen vagy futó workflow nem tekinthető sikeresnek.

### 2. Migration drift
- Friss read-only production schema és remote ledger snapshot készült.
- A két 20261117 verzió ledger-eltérése dokumentáltan és függetlenül rendezett.
- Az öt visszanyert történeti migráció és a repository migrációk tartalma/postconditionjei ellenőrzöttek.
- A teljes migrációs sorrend production-shape izolált PostgreSQL 17 környezetben sikeres.
- A pontos SQL-készletet független review és külön, konkrét production jóváhagyás fedi.

### 3. Auth/RLS
- A live Auth/JWT/RLS smoke csak már létező, kifejezetten engedélyezett izolált Supabase környezetben sikeres.
- Admin Auth user, szerepkörök, session refresh, invalid/lejárt token és admin/operator/reader jogosultságok ellenőrzöttek.
- A production RLS/GRANT utófeltételek és visszaellenőrző lekérdezések előre definiáltak.
- Auth/RBAC flag csak a migráció után, külön jóváhagyással kapcsolható be.

### 4. Üzemeltetés
- RPO/RTO, retention, riasztás, kulcsrotáció, hozzáférés és incidenskezelés dokumentált.
- Restore runbook és felelősök kijelölve.
- A logikai DB backup határain túli igények (Storage objektumok, Auth/Realtime platformadatok, projektkonfiguráció) kezelése tisztázott.

## Kifejezetten tiltott külön jóváhagyás nélkül

- Production DDL/DML és adatírás.
- `supabase db push`, `supabase migration repair`, migration ledger kézi átírása.
- GRANT/REVOKE, RLS policy és Auth user módosítás.
- Production Auth/RBAC feature flag bekapcsolása.
- AWS production deploy vagy backup infrastruktúra változtatása.
- Új Supabase projekt vagy branch létrehozása.

A backup sikeres, de ez nem jelenti a Supabase migration drift vagy az élesítés lezárását. A production állapot részletes, időponthoz kötött tényállása: [Production állapot és migrációs terv](PRODUCTION_STATE_AND_MIGRATION_PLAN.md).


## Friss audit és CI állapot – 2026-11-25

- PR #21 squash merge-elve: main commit `71d6a1cdc755607a9598bf9b2c19c50730f5e036`.
- Mindkét PR #21 workflow minden jobja sikeres: [45656372633](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45656372633), [45656331519](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45656331519).
- A production read-only audit szerint a `private` schema, a structured logs mezők, a `tasks.operation_id`, az audit-chain state, a private approval táblák és a task/approval RPC-k hiányoznak. Nyolc public tábla RLS-enabled, de policy nélküli; a remote ledger 5 migrációt tartalmaz, a két 20261117 verzió hiányzik.
- A két 20261117 migráció sémabeli hatása látható (`leads.website`, `logs.level`), de a ledger eltérése nincs rendezve. A CI fixture ezt modellezi és teszteli, nem javítja a production ledgert.
- A kimenő SMTP-küldés a PR #23 kódmódosításával hard-disabled: az `EMAIL_DELIVERY_ENABLED` konstans `False`, nem környezeti változóból származik; a közvetlen küldő API Auth/DB/secret elérés előtt leáll, a scheduled outbound workflow-lépés `if: false`. A bejövő IMAP monitor külön működhet. SMTP provider idempotencia és live E2E továbbra sincs igazolva; újraengedélyezés külön review-hoz kötött.
- A production DDL/DML, migration repair, grants, RLS, Auth provisioning és deploy továbbra is tiltott külön jóváhagyás nélkül.

A release gate-ek **nem teljesültek** pusztán attól, hogy a PR CI zöld: előbb drift-egyeztetés, teljes PG17 replay, SQL review, külön production jóváhagyás, majd deploy és RPC smoke szükséges.


A PR #23 kimenő e-mailt letiltó kódmódosítása után az SMTP-küldés nem aktiválható GitHub secret vagy runtime környezeti változó átállításával. Ez csak a PR merge és a CI sikeres lezárása után tekinthető a main ágban érvényesnek.


## 2026-11-25 17:06 UTC – friss audit és main állapot

- PR #23 SMTP hard-disable merge-elve a mainbe: `c1364e8aaf0741ba2c8ef33360799c744bf1b688`. Merge utáni main CI `45661201562`: backup–restore sikeres, test job futott az utolsó ellenőrzéskor.
- Production read-only: 8/8 public táblán RLS enabled, 0 policy; anon/authenticated közvetlen DML jog false; service_role teljes DML true. Private schema, audit chain state, approval táblák és task RPC hiányoznak; tasks.operation_id hiányzik; migration ledger 5 (20261119). Advisor 8 INFO policy nélküli RLS miatt.
- SMTP main kódban hard-disabled, de production runtime deploy nem történt. Secrets nem módosultak, e-mail nem ment ki.
- Production migráció, ledger repair, GRANT/REVOKE, Auth provisioning és deploy továbbra is blokkolt külön jóváhagyásig.

## ÚJ FUNKCIÓK ELŐTTI KÉSZÜLTSÉGI KAPU – 2026-11-25

A dokumentum célja egyértelmű: mi az a véges, ellenőrizhető munka, amely nélkül új JARVIS funkció nem kezdhető. A PR #25 utáni `main` commit: `c5cf1ded6d5ee3ef5635ef5dbad743073bff73e1`; a main CI `45663296144` mindkét jobja sikeres.

### Kötelező P0/P1 lista
- [ ] **Production célpont:** a tényleges JARVIS app host és URL azonosítása. Repo-ban nincs deploy workflow/app URL; a hozzáférhető Railway projekt VolleyForm, nem JARVIS. Ismeretlen célpontra deploy tilos.
- [ ] **SMTP hard-disable élesítése:** mainből a valós production appba deploy, majd runtime bizonyíték, hogy semmilyen outbound SMTP útvonal nem küld. Addig a kimenő küldés tiltott.
- [ ] **Production schema/ledger drift:** a két 20261117 hiányzó ledger bejegyzés reconciliációja; teljes migration lánc PG17 replay és adatmegőrzés; productionben hiányzó audit/approval objektumok migrációs csomagja.
- [ ] **SQL review és engedélyezés:** független review, pre/post-check és rollback terv; production DDL/DML/ledger/grants/RLS/Auth művelet kizárólag külön konkrét jóváhagyás után.
- [ ] **Audit és approval:** structured audit/hash chain, `private.task_approvals`, `private.task_action_operations`, `tasks.operation_id`, `execute_approved_task_action` és kapcsolódó RPC-k production működése; audit hiba fail-closed minden érzékeny útvonalon.
- [ ] **Task jogosultság:** RPC-alapú alkalmazás deploy + smoke; csak utána a `20261125170000` service_role közvetlen task DML lockdown; utána pozitív RPC és negatív direkt DML teszt.
- [ ] **Auth/JWT/RLS:** live smoke már létező, engedélyezett izolált Supabase környezetben; expired/invalid JWT, session refresh és role negatív esetek. Production Auth/RBAC külön jóváhagyás.
- [ ] **Provider idempotencia:** külső provider kiválasztása (még nincs döntés), stabil idempotency key, request payload stabilitás, provider ID mentés, `unknown` kezelés, retry határ és E2E. SMTP hard-disable marad.
- [ ] **Production alkalmazás ellenőrzés:** deploy után health check, DB/RPC/audit/task/approval smoke és rollback útvonal.

### P2 – nem blokkolja önmagában az új funkciók specifikációját
- [ ] Storage/Auth/Realtime és projektkonfiguráció backup scope tisztázása a már sikeres PostgreSQL logikai backupon túl.
- [ ] Main branch protection / required checks állapotának ellenőrzése.
- [ ] Alacsony coverage modulok célzott tesztjei, csak ahol a kockázat indokolja.

### Jelenlegi production tényállás
- 8/8 public tábla RLS-enabled, 0 policy; anon/authenticated DML grant tiltása igazolt; service_role teljes DML joga megvan.
- `private` schema, audit-chain state, approval/operation táblák, `tasks.operation_id` és task RPC hiányzik.
- Migration ledger 5 darab 20261119-es bejegyzést tartalmaz; a két 20261117 sémahatás jelen van, ledger bejegyzés hiányzik.
- Production deploy, DDL/DML, ledger repair, GRANT/REVOKE és Auth provisioning nem történt.
- Backup+restore sikeres; ez nem pótolja a migration/release kapukat.

**Nem szabad összekeverni:** a zöld CI, a mainben lévő kód, a production DB séma és a futó production app négy külön állapot. Mindegyikhez saját bizonyíték szükséges.


## Feladatonkénti nehézség és végrehajtási csoportosítás

Skála: **1 = könnyű, 10 = nagyon nehéz**; becslés, nem időígéret. Az **5/10 alatti** pontokat közös munkacsomagban végzem, a függőségek betartásával. Az 5/10-es és magasabb feladatok külön, sorrendben haladnak. Production változtatás csak külön konkrét jóváhagyással.

| Feladat | Nehézség |
|---|:---:|
| Production host/URL felderítése | **3/10** |
| SMTP hard-disable deploy és runtime ellenőrzés | **4/10** |
| Schema/ledger drift, migrációs replay és adatmegőrzés | **6/10** |
| SQL review, pre/post-check és rollback terv | **4/10** |
| Audit/approval DB objektumok és fail-closed működés | **7/10** |
| RPC task write path deploy, majd service_role lockdown és teszt | **7/10** |
| Auth/JWT/RLS élő smoke | **6/10** |
| Provider kiválasztás és idempotencia E2E | **8/10** |
| Production alkalmazás health/smoke/rollback ellenőrzés | **6/10** |
| Storage/Auth/Realtime backup scope | **5/10** |
| Main branch protection / required checks | **2/10** |
| Célzott coverage javítás | **4/10** |

**Közös, 5/10 alatti munkacsomag:** host/URL felderítés, SMTP kódbeli és workflow ellenőrzés (deploy külön jóváhagyással), SQL review előkészítő ellenőrzőlista, backup scope felmérés, branch protection audit és indokolt célzott coverage. A migrációs replay, DB security és provider-integráció nem kerül ebbe az összevont csomagba, mert nagyobb kockázatú és függőségei vannak.

## Frissített állapot a 2026-11-25-i összevont alacsony-nehezségű audit után

A 7 feladatból több csak részben zárható le: a kódszintű ellenőrzés és izolált teszt nem helyettesíti a production deployt vagy a production jogosultságváltozást.

### Lezárt ellenőrzések
- [x] SMTP hard-disable kódbeli és workflow-szintű ellenőrzése: konstans `False`, korai fail-closed guard, outbound workflow step letiltva.
- [x] Service-role task jogosultsági teszt izolált PostgreSQL 17 + pgTAP CI-ben: sikeres.
- [x] RLS/grant read-only felülvizsgálat: 8/8 public tábla RLS-enabled; 0 policy; service_role DML true; anon/authenticated DML tiltás igazolt.
- [x] Ismert build/secret/health-check adatok dokumentálása: Python 3.11, Streamlit indítóparancs, health self-diagnostics és secretnevek (értékek nélkül).
- [x] GitHub main branch protection audit: `protected=false`, required checks enforcement `off`, repository rulesets nincs.

### Továbbra is nyitott feladatok
- [ ] A valódi JARVIS production host/URL azonosítása; hosthoz kötött környezeti konfiguráció és futó példány ellenőrzése.
- [ ] SMTP hard-disable deploy a tényleges production appba és runtime bizonyíték.
- [ ] Független SQL review, migrációs pre/post-checkek és rollback/recovery terv jóváhagyása.
- [ ] Két 20261117 migration-ledger eltérés reconciliation terve és jóváhagyása.
- [ ] Teljes production-shape PostgreSQL 17 migration replay, adatmegőrzés és migrációs postconditionök.
- [ ] Productionben hiányzó private schema, audit/hash-chain, approval/operation táblák és RPC-k migrációs csomagjának véglegesítése.
- [ ] Audit fail-closed útvonal-leltár és minden érzékeny művelet negatív tesztje.
- [ ] Task RPC write path alkalmazás deployja és smoke tesztje; csak utána külön jóváhagyott service_role task DML lockdown.
- [ ] Lockdown után production negatív direct-DML és pozitív RPC teszt; jelenleg productionben service_role DML még engedélyezett.
- [ ] Live Auth/JWT/session/RLS/role smoke engedélyezett izolált Supabase környezetben.
- [ ] Production migrációk szakaszos alkalmazása külön konkrét jóváhagyás után.
- [ ] Production app deploy, health check, DB/RPC/task/approval/audit smoke és rollback ellenőrzés.
- [ ] Storage/Auth/Realtime/platform backup scope tisztázása a már sikeres PostgreSQL backup/restore mellett.
- [ ] Main branch protection és required checks beállítása, majd újraellenőrzése.
- [ ] Külső e-mail provider kiválasztása és idempotens API-integráció E2E tesztekkel; SMTP maradjon hard-disabled.
- [ ] Proaktív lead/üzleti monitor forrás-, minőség-, bizonytalanság- és duplikációmérése.
- [ ] Leadkutatás→minősítés→stratégia→task→approval→utánkövetés→eredménymérés E2E workflow.
- [ ] Forrásolt, jogosultságkezelt memória: frissesség, bizonytalanság, retention/deletion és tény/következtetés elkülönítése.
- [ ] Jóváhagyás nélküli külső/üzleti hatású végrehajtás kizárásának negatív tesztjei.
- [ ] Kockázat alapján célzott coverage javítás.

A hét feladat közül az URL felderítése továbbra sem sikerült, az SMTP csak kódszinten igazolt, a SQL review elő van készítve, a service-role teszt csak izolált CI-ben zöld, a branch protection audit eredménye pedig azt mutatja, hogy a main jelenleg nincs védve.

## Új coverage ellenőrzési eredmény

A CI coverage artifact összesített line coverage-e 90,75% (3729/4109). A `task_actions.py` 81,4%-on állt, ezért célzott edge tesztek kerültek a PR-ba: hibás parser bemenetek, tiltott payload mezők, approval validáció, hibás RPC válaszok és singleton lista válasz. Az új tesztek CI-eredménye még függőben van.

A `scripts/supabase_auth_rls_smoke.py` 17,3%-os coverage-e nem tekinthető önmagában kódminőségi hibának: ez élő Supabase/Auth integrációs smoke script, amelyhez elkülönített tesztprojekt és érvényes Auth konfiguráció szükséges. Később izolált fake-client/contract tesztekkel érdemes lefedni, nem production hívásokkal.

## SQL migrációs kód előzetes statikus áttekintése

A `20261123093000`, `20261124130000`, `20261125150000`, `20261125160000` és `20261125170000` migrációk statikus olvasása alapján a fő biztonsági sorrend helyesnek tűnik: append-only audit trigger és hash-chain; trusted `app_metadata.role` alapú RLS; hashed, rövid életű approval; tranzakciós idempotens RPC; végső task DML revoke csak az RPC-enabled app deployja után. A migrációs lánc kódja nem módosult.

**Production előtti kötelező bizonyítékok:** (1) PostgreSQL 17 tiszta és production-shape replay; (2) security-definer függvények tényleges ownerének és EXECUTE-grantjeinek ellenőrzése; (3) párhuzamos azonos operation_id és token replay teszt; (4) audit insert/trigger hiba esetén task tranzakció rollback bizonyítása; (5) legacy logs sorok és settings kulcs/érték adatmegőrzés; (6) migration ledger drift explicit reconciliation. Ez az áttekintés nem helyettesít független SQL review-t és nem engedélyez production alkalmazást.


## 2026-11-25 – produkciós host felderítés eredménye

A repository Streamlit appot dokumentál, de a GitHub repo homepage üres, Pages nincs bekapcsolva, és a repo konfigurációjában nem található ellenőrizhető JARVIS deployment URL. A hozzáférhető Railway workspace kizárólag a `VolleyForm` projektet és annak `volleyform-api` szolgáltatását tartalmazza; ez nem JARVIS, ezért domainje nem használható JARVIS production URL-ként. A Supabase URL adatbázis/API, nem dashboard host.

**Nyitott / külső input szükséges:** add meg a tényleges alkalmazás-host szolgáltatóját/projektjét vagy annak dashboard URL-jét. Addig production app deploy, runtime SMTP ellenőrzés és host-specifikus health check nem végezhető el biztonságosan.


## Aktuális release állapot – PR #26, 2026-11-25

A fenti korábbi main/PR #21–25 állapotjelentések történeti feljegyzések. A jelenlegi kódváltozás a [PR #26](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/26) fejlesztési ágán van (`a korábbi státuszfelvételkor aktuális PR-head (történeti adat; a friss állapotot a dokumentum legutolsó 2026-11-26-i blokkja rögzíti)`); a PR nyitott és nem merge-ölt. A kód- és tesztváltozások CI-vel igazolt commitja `38693f2f93b790608aef37a33f190a86e611ff0d`.

| Kapu | Jelenlegi állapot | Bizonyíték / hiány |
|---|---|---|
| SMTP hard-disable kód | Implementálva | `EMAIL_DELIVERY_ENABLED = False`; production runtime/deploy nem igazolt |
| SMTP bizonytalan kimenetel | Implementálva, CI-vel tesztelve | `EmailDeliveryOutcomeUnknown`, `send_unknown`, automatikus retry kizárása; kimenő küldés hard-disabled marad |
| Belső email operation ID | Implementálva | Stabil lead+sequence kulcs; SMTP provider oldali deduplikációt nem biztosít |
| Approval + task RPC | Implementálva a branchben | DB approval, principal/payload binding, expiry, atomic consume és operation replay; production migráció/deploy nincs |
| Audit fail-closed | Implementálva, CI-vel tesztelve | Audit insert hiba esetén a task/operation/approval tranzakció rollbackel |
| Approval replay/revoke | SQL teszt és CI sikeres | Replay és revoke viselkedés igazolva az izolált PostgreSQL tesztben |
| Párhuzamos approval végrehajtás | Két-session SQL teszt és CI sikeres | Azonos operation ID-ra egy task/egy műveleti eredmény |
| Migration drift | Izolált CI fixture bővítve | A két korábbi ledger gap reconciliation már megtörtént; hat későbbi migration productionben nincs alkalmazva |
| Service-role privilege lock | Blokkolt | Csak RPC app deploy + production smoke után alkalmazható; production DML jog jelenleg nem tekinthető visszavontnak |
| JARVIS app-host | Nincs telepítve / nincs kiválasztva | Helyi Streamlit fejlesztés folyik; a VolleyForm Railway projekt nem JARVIS |
| Production deploy/migration | Nem történt | Külön jóváhagyás szükséges; semmilyen production DB/app módosítás nem történt |

**Történeti CI-pillanatkép:** a `38693f2` commiton futott `45689264377` és `45689247826` runok a korábbi dokumentációs állapothoz tartoznak; nem ezek az aktuális PR-head checkjei. A mindenkori CI-státuszt a [PR #26 checks oldalán](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/26/checks) kell ellenőrizni.

**Kiadási döntés:** a megbízhatósági és biztonsági munkacsomag még nem minősíthető lezártnak. A PR merge, production migration, service-role GRANT/REVOKE, Auth/RBAC aktiválás, app deploy és SMTP engedélyezés nem része az automatikusan végrehajtható CI munkának; ezek külön döntési kapuk maradnak.


## E-mail provider és idempotencia – történeti Resend-terv / aktuális Gmail SMTP

A korábbi Resend adapter- és secret-checklist a kódban megmaradt alternatív adapterhez tartozik, nem a jelenlegi aktív konfigurációhoz. A kiválasztott út Gmail SMTP (`EMAIL_PROVIDER=smtp`), `smtp.gmail.com:587` STARTTLS-szel. A GitHub workflow az `EMAIL_USER` és `EMAIL_PASSWORD` secretneveket használja; a nevek meglétét ellenőrizték, a secretértékek és az SMTP kapcsolat nem validált.

A belső lead+sequence operation ID és az unknown állapotkezelés implementált. Ez önmagában nem ad provider-oldali deduplikációt a Gmail SMTP-hez. A `send_unknown` / `followup_unknown` állapot automatikusan nem retry-zható; kézi egyeztetés szükséges.

A kimenő küldés hard-disabled marad: `EMAIL_DELIVERY_ENABLED = False`, a workflow outbound lépése `if: false`. Nincs valódi SMTP-kapcsolatpróba vagy live küldés. Feloldás csak külön security review és konkrét jóváhagyás után történhet.



## Legfrissebb CI bizonyíték – 2026-11-25

A d83b016 commit push és PR workflow-ja minden jobbal sikeres: Python/AppTest/browser tesztek 806 passed, 3 skipped, 91,19% coverage; PostgreSQL 17 migration drift, audit/approval security, privilege postcondition és encrypted backup/restore job sikeres. [Push run](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45692894757) · [PR run](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45692878860).


## Állapotkorrekció – PR #26 aktuális head, 2026-11-25

Ez a friss szakasz felülírja a dokumentum korábbi PR #26 CI-pillanatképeit és a Resendet aktív providerként megjelölő elavult checklistet.

**Aktuális PR-bizonyíték**
- PR #26: [nyitott, nem merge-ölt](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/26).
- Teljesen ellenőrzött CI/CodeQL/audit commit: `7c8e6970a733884f4423821cddf3731f58e5b392`; az azóta következő commitok dokumentációs módosítások, ezekre új futás még nincs visszaigazolva. A mindenkori PR-head a [PR #26](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/26) oldalon látható.
- JARVIS CI [45697839295](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45697839295): `test` + `backup-restore-integration` sikeres.
- CodeQL [45697839266](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45697839266): Python Analyze sikeres.
- pip-audit [45697839307](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/45697839307): sikeres a `requirements-test.txt` (runtime + test) csomaglistán.
- Dependabot heti Python és GitHub Actions update konfiguráció bekerült.

**E-mail provider helyesbítése**
- Aktív konfigurációs választás: Gmail SMTP, `EMAIL_PROVIDER=smtp`, `smtp.gmail.com:587` STARTTLS.
- A GitHub workflow `EMAIL_USER` és `EMAIL_PASSWORD` secretet használ; a secretnevek meglétét ellenőrizték, de a titkos értékek és a tényleges SMTP kapcsolat nem validált.
- A Resend adapter kódban marad alternatíva; nem aktív provider. A korábbi Resend secret/domain/live E2E checklist nem alkalmazandó a jelenlegi Gmail SMTP választásra.
- Kimenő küldés továbbra is tiltott: `EMAIL_DELIVERY_ENABLED = False`, outbound workflow step `if: false`. Nincs SMTP kapcsolatpróba vagy live küldés.

**Továbbra is nyitott release gate-ek**
- Production app host/URL azonosítása és runtime ellenőrzés.
- Friss, read-only Supabase schema + migration ledger snapshot; a korábbi dokumentált snapshot nem tekinthető frissnek.
- Migration drift reconciliation, teljes PostgreSQL 17 replay és független SQL review.
- Production audit/approval/RPC objektumok és RPC app path deployja külön jóváhagyás után; utána service_role task DML lockdown.
- Auth/JWT/RLS smoke és production release/rollback bizonyíték.
- CodeQL/Dependabot egyedi riasztáslisták áttekintése külön Security áttekintésben; a sikeres workflow nem egyenlő a riasztásmentesség bizonyításával.

**Biztonsági határ:** production DB/app változtatás, secrets módosítása, Auth/RBAC aktiválás, GRANT/REVOKE, SMTP-küldés és PR merge továbbra sem történt; ezekhez külön, konkrét jóváhagyás kell.



## 2026-11-26 – ellenőrzött PR #26 állapot és pontosított nyitott kapuk

Ez a friss blokk felülírja a korábbi, elavult PR-head/CI állításokat ebben a dokumentumban. Ellenőrzött head: `6ef4020bba3949e02440e97583fc907b6bcb1f00`; PR #26 nyitott, nem merge-ölt.

**Automatikus ellenőrzések – mind sikeres:**
- JARVIS CI: **838 passed, 3 skipped, 0 failed**, coverage **91.29%**.
- PostgreSQL 17 backup/restore és izolált migrációs/pgTAP integráció: sikeres.
- CodeQL: sikeres.
- pip-audit: sikeres.

### Global research concurrency – lezárva a PR #26 branchben

A korábbi alkalmazásszintű `_load_existing_company_keys()` előszűrés önmagában nem védte a párhuzamos írásokat. A PR #26 közös tranzakciós `upsert_company_lead` RPC-je a `global_lead_research.py` és `lead_gen.py` útvonalakat közös alias-lockolt íróprotokollra állította át. A két PostgreSQL sessionös concurrency teszt sikeres. Ez branch-szintű lezárás; production migráció és deploy nem történt.

### Release gate státusz – 2026-11-26 korrekció

- [x] PR #26 branch automatikus CI/CodeQL/dependency audit zöld a `2a27a19078e6183c143e775ca9d89ccc776c7bf8` headen.
- [x] Global lead research cégazonosítási konkurenciavédelem: közös `upsert_company_lead` RPC, mindkét writer integrálva, két-session PostgreSQL teszt sikeres.

- [x] Izolált PostgreSQL 17 migration/pgTAP és backup/restore tesztek zöldek.
- [ ] Későbbi release előtt JARVIS app-host kiválasztása, első deploy és runtime health bizonyítása (jelenleg nincs telepített app-host).
- [ ] Friss, read-only production schema + migration ledger snapshot és eltérések egyeztetése.
- [ ] Független SQL review és engedélyezett Auth/JWT/RLS smoke.
- [ ] RPC app write path deploy/smoke; csak utána privilege-lock migráció külön jóváhagyással.
- [x] Global lead research DB-szintű konkurencia-protokoll és két-session teszt a PR #26 branchben; production telepítése későbbi release kapu.
- [ ] E-mail provider live E2E; addig hard-disable marad.

**Biztonsági határ:** a jelenlegi munkában nem történt production DB-írás/migráció, GRANT/REVOKE, Auth/RBAC módosítás, deploy, secret-változtatás vagy e-mailküldés. A PR merge külön, konkrét jóváhagyást igényel.

## 2026-11-26 – aktuális PR-head ellenőrzés

- A PR #26 aktuális, dokumentációs frissítések előtti headje: `79dfb5b85afaa3ae21405b295bb23880019ec54d`.
- Ehhez a commit SHA-hoz tartozó JARVIS CI sikeres: **838 passed, 3 skipped**, 91,29% coverage; a `backup-restore-integration` job is sikeres.
- Ugyanezen a headen a CodeQL és a dependency vulnerability audit sikeres.
- A korábbi global lead research név/domain race kockázatot a PR #26 közös, tranzakciós `upsert_company_lead` RPC-je kezeli; mindkét writer integrálva, két-session teszt sikeres. A production rollout külön release feladat.
- 2026-11-26-án friss, read-only Supabase production ellenőrzés történt (`kiutreccucbegskxowek`, PostgreSQL 17.11): a remote migration ledger 7 verziót tartalmaz (a két 20261117 migráció már szerepel); 8/8 public tábla RLS-enabled, 0 policy; `anon` és `authenticated` közvetlen táblajogosultság nélkül, `service_role` teljes DML-joggal rendelkezik; `private` schema és public/private alkalmazási RPC-k nincsenek; `auth.users` száma 0; a `leads` táblában 11 rekord és 0 normalizált email-duplikációs csoport van. A `leads_email_normalized_uidx` index hiányzik, mert a 20261125180000 migráció nincs a remote ledgerben. A régi 2026-11-25-i snapshot történeti adat; a JARVIS app még nincs telepítve, app-host nincs kiválasztva.
- Security Advisor: 8 INFO `rls_enabled_no_policy`; Performance Advisor: 7 INFO unused-index; Health Advisor: nincs találat. A production lekérdezések kizárólag olvasási műveletek voltak. Production DDL/DML, ledger repair, grants/RLS/Auth változtatás, deploy és merge nem történt. A PR nyitva marad.


## 2026-11-26 – atomikus cégazonosítás és email-prioritás implementálva és CI-vel igazolva

A felhasználói üzleti szabály: **egy céghez egy CRM lead tartozik; több emailjelölt közül a legnagyobb várható válaszadási esélyű cím legyen kiválasztva.** A példában a személyes, névhez kötött `xy@gmail.com` előnyt élvez az általános `info@cukraszda.hu` címmel szemben.

A PR #26 ágban elkészült:

- `20261126120000_atomic_company_lead_identity_and_contact_priority.sql`: normalizált cégnév- és webdomain-alias registry, atomikus tranzakciós advisory lock mindkét aliasra, duplikált/ellentmondó régi azonosság esetén fail-closed manuális felülvizsgálat.
- `upsert_company_lead` SECURITY DEFINER RPC fix `search_path`-tal. A rollout kétfázisú: az első migráció létrehozza az RPC-t, miközben a régi app kompatibilitásához átmenetileg megtartja a lead INSERT-jogot; az új RPC-s app telepítése és smoke ellenőrzése után a második migráció újra-backfill-el, majd visszavonja a service_role közvetlen INSERT/DELETE jogait. Az alias- és kontaktjelölt-táblák közvetlenül nem érhetők el API-szerepkörből.
- A CSV-import és a global research is ugyanazt az RPC-t használja. A global research továbbra sem gyűjt személyes emailt és nem ad hozzájárulást.
- `lead_contact_candidates` megőrzi az összes külön-külön, időbélyeges hozzájárulással igazolt emailjelöltet. A prioritás egy determinisztikus heurisztika: általános szerepkörös címek (`info@`, `contact@`, `office@`, `sales@` stb.) 10 pont; névhez kötött üzleti domain 90 pont; személyes webmail-domainen lévő, nem szerepkörös cím 120 pont. Ez kezdeti heurisztika, nem mért válaszarány-előrejelzés; később valós kampányadatok alapján kalibrálható.
- Hozzájárulás emailcímenként külön kötelező; egy cím engedélye nem öröklődik másik címre. Ha már történt küldés, bejövő válasz, opt-out vagy kommunikációs állapotváltozás, a kiválasztott cím nem cserélhető automatikusan.
- A migráció lockolja a `leads` táblát az aliasok backfillje alatt; nem töröl és nem egyesít meglévő leadet. Az ütköző legacy név/domain/email adatok megállítják a migrációt.
- PostgreSQL tesztek lefedik a prioritást, consent fail-closed viselkedést, már megkezdett outreach utáni címfagyasztást, idempotens migrációt és két párhuzamos session cégclaimjét.

A `96d4aa48a312b1942e61bb7c659dce6cdd790b0f` commiton a teljes Python/AppTest/browser tesztjob, a PostgreSQL 17 migráció replay, a két-session concurrency teszt, a backup–restore integráció, a CodeQL és a dependency audit sikeres. A cégszintű konkurenciavédelem branch-szinten implementált és ellenőrzött. A production rollout továbbra is nyitott: első migráció → RPC-t használó app deploy → régi worker-ek leállítása és smoke → második, write-lockdown migráció. Production migráció/deploy nem történt; a production állapotot ez a PR-ág nem változtatta meg.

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

## Gemini kvóta és költségvédelem – 2026-12-01

- A Global Lead Research korábbi futása Gemini API `429 RESOURCE_EXHAUSTED` kvótahibával állt le. A konkrét Google-projekt tierje, kvótametrikája és billing állapota a repositoryból nem olvasható ki.
- PR #48 kódoldali védelme: a hard quota exhaustion üzenettel érkező 429 nem retry-olható; az átmeneti kapacitás/rate-limit 429 és az 5xx továbbra is korlátozott retry-t kaphat.
- A Gemini research generált kimenete legfeljebb 8 192 tokenre korlátozott. A workflow concurrency groupja megakadályozza az átfedő futásokat; a scheduled workflow naponta egyszer fut. Ezek kódoldali korlátok, nem pénzben meghatározott havi budget.
- A Google AI Studio Usage/Rate Limit felületén ellenőrizendő a tényleges modell, RPM, TPM, RPD, projekt tier és a 429 válasz `QuotaFailure` részében szereplő `quotaMetric`/`quotaId`.
- Fizetős projektnél külön havi Project spend cap állítható be AI Studio → Spend oldalon. A Google dokumentáció szerint ez kísérleti és kb. 10 perc feldolgozási késés miatt túllépés előfordulhat; invoiced/offline billing fiókoknál nem érhető el. Free tier esetén nincs ilyen spend cap.
- **Nincs engedélyezve billing tier váltás, automatikus feltöltés, kreditvásárlás vagy fizetési mód módosítása.** A Google AI Studio Billing/Spend konfiguráció csak a fiók tulajdonosának jóváhagyásával módosítható.
- A kódvédelmek PR #48 CI ellenőrzésre várnak; a Google oldali kvóta/billing rendezése külön fiókellenőrzést igényel, nem tekinthető késznek.

### Gemini hard-quota retry audit – 2026-12-01 kiegészítés

A Global Lead Research útvonal mellett a különálló company_research_execution.GeminiGoogleSearchCompanyResearchProvider adapter retry-kezelését is ellenőrizni kellett. Ebben az adapterben a korábbi 429-kezelés minden 429-et átmenetinek vett, ezért a kvótakimerülésre is újra próbálkozott. A PR #48 javítása most a hard quota markereket (exceeded your current quota, quota exceeded, generate_content_free_tier_requests, limit: 0, billing/plan figyelmeztetés) mind HTTP-státusszal, mind státuszmetaadat nélküli kivételüzenetben felismeri, és egyetlen próbálkozás után továbbadja a hibát. A normál kapacitás/rate-limit 429 és az átmeneti 5xx továbbra is bounded retry-ra jogosult. A provider adapter alapértelmezett maximuma továbbra is 1 billable attempt; az explicit retry beállítás sem lépi túl a konfigurált plafont.

A provider adapter generált kimeneti plafonja 2 048 token; a Global Lead Research külön útvonala 8 192 tokenes plafont használ. Mindkét korlát kódoldali usage guard, nem Google oldali pénzügyi spend cap. Új tesztek fedik a hard quota 429-et HTTP 429 státusszal, quota metrikával és státusz nélküli kivételüzenettel; a CI-nek az aktuális PR HEAD-en kell ezeket igazolnia.


## 2026-12-03 – kötelező coverage és CI release gate

A teljes repository pytest coverage minimuma **82,00%**; ezt nem szabad csökkenteni. A 2026-12-02-i teljes CI napló 81,90%-ot és explicit pytest coverage hibát mutatott, miközben a workflow összesített státusza success volt. Ezért a korábbi success státusz nem fogadható el teljes tesztbizonyítékként. A 2026-12-03-i célzott edge-case tesztek és a legfrissebb CI állapot a [JARVIS aktuális fejlesztési naplójában](JARVIS_CURRENT_PROGRESS_2026-12-03.md) követhető. Release gate csak akkor zárható, ha a teljes pytest sikeres, a coverage legalább 82,00%, és a workflow helyesen propagálja a teszthibát.
