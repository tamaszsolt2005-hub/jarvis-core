> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **Aktuális, felülíró állapot – 2026-11-30:** a részletes, main HEAD `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12` alapján készült rendszeráttekintés és prioritásos hiánylista: [2026-11-30 teljes rendszeráttekintés](20261130_SYSTEM_AUDIT_AND_NEXT_STEPS.md). A korábbi PR/branch/CI pillanatképek történetiek; a legfrissebb igazolt JARVIS CI, CodeQL és dependency audit ezen a HEAD-en sikeres. Az éles Supabase drift és a Task approval rollout továbbra is blokkoló; a CI nem production-validáció.

## Frissített fejlesztési terv – 2026-11-28 (PR #35 HEAD: fa0fa892a14b164c4ac3173578a177d455a20731)

A mobil login/chat Playwright ellenőrzések és a Research Ops számláló/költség adatkezelés edge-case javításai elkészültek. A 8412057 commit CI-je f-string szintaktikai hibával bukott; a ca6ba391 javító commit után a friss CI-eredmény még nincs igazolva. A legfrissebb, részletes hiánylista a [2026-11-28 gap register](20261128_JARVIS_GAP_REGISTER.md), a prioritási sorrend az [implementation status and roadmap](20261128_IMPLEMENTATION_STATUS_AND_ROADMAP.md) dokumentumban van. Következő fókusz: friss CI/coverage/screenshot bizonyíték, Opportunity Discovery E2E, CRM owner/follow-up és inbound email integráció, provider hard cap és monitoring.


A teljes, aktuális funkcióleltár és prioritásos roadmap a [2026-11-28 implementation status and roadmap](20261128_IMPLEMENTATION_STATUS_AND_ROADMAP.md) dokumentumba került. A már meglévő cégkutatási, lead, CRM, e-mail, Opportunity és Intelligence funkciókat nem kell újraépíteni; a fő fókusz a teljes E2E összekapcsolás, a CRM follow-up/owner, a kapcsolattartó-duplikáció, a válaszok strukturált CRM-integrációja, az üzleti funnel analitika, a worker operáció és a staging/production bizonyíték.

A PR #35 korábbi HEAD-jén a CI 83,33% coverage-t mutatott (1340 passed, 2 tesztharness failure, 3 skipped). A két tesztfaux hibát javítottuk; a friss commit CI-jét ellenőrizni kell. A 82%-os cél elfogadott, 90%-ra emelés nem cél.

# JARVIS – fejlesztési backlog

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


> **Aktuális irányadó dokumentum:** [JARVIS Master Documentation](JARVIS_MASTER_DOCUMENTATION.md) és [CURRENT_STATE_AND_NEXT_STEPS.md](CURRENT_STATE_AND_NEXT_STEPS.md). Az alábbi dátumozott PR #26 bejegyzések részben történeti backlog-pillanatképek; az új cégkutatási fejlesztések a PR #27-ben vannak. A PR #27 jelenlegi következő technikai feladata a read-only planner DB-lekérdezéshez kötése és a hiteles follow-up események integrációja. Ne tekintsd a régi head SHA-kat aktuális CI-bizonyítéknak.

> **Aktuális munkamód – 2026-11-26:** a JARVIS még nincs telepítve; helyi Streamlit fejlesztés zajlik. A production release feladatok nem blokkolják a helyi funkciófejlesztést. A PR #26-ban az atomikus task approval/operation, audit fail-closed és a cégazonosítás tranzakciós RPC-je CI-vel tesztelt; a két-session cégclaim teszt sikeres. Az aktuális összefoglaló: [CURRENT_STATE_AND_NEXT_STEPS.md](CURRENT_STATE_AND_NEXT_STEPS.md).


**Alapág:** `main`  
**Szabály:** ez a részletes technikai backlog az [elsődleges fejlesztési útitervet](JARVIS_DEVELOPMENT_ROADMAP.md) szolgálja ki. A munkát mindig a roadmap sorrendje vezérli; a backlog nem jogosít fel későbbi területek előrehozására.

## 1. Megbízhatóság és biztonság

1. **Backup workflow javítása és igazolása – KÉSZ.** A CLI importútvonal, S3 shell quoting és Python indentation hibák javítva PR #18–#20-ban. A `main` CI `45655131500` sikeres. A production backup workflow `45655512387` minden lépése sikeres: titkosított dump, S3/SSE-KMS feltöltés és ellenőrzés, letöltés/visszafejtés/hash, külön PostgreSQL 17 restore és táblainventár/rekordszám ellenőrzés. Ez a backup gate teljesült.
2. **Task approval race – KÉSZ a PR #26 branchben.** DB-szintű, lejáró, principal- és payload-kötött approval token, atomikus consume és konkurenciatesztek elkészültek; a PR CI-ben sikeresek.
3. **Teljes műveleti idempotencia.** A task approval/execute RPC operation ID-val és concurrency-védelemmel implementált és tesztelt. A task update/close teljes műveleti lefedettségét és a külső szolgáltatók idempotenciáját még külön igazolni kell.
4. **Audit fail-closed – a task műveleti útvonalon KÉSZ és CI-vel tesztelt.** A teljes érzékeny műveleti útvonal-leltár és az esetlegesen még nem fedett műveletek külön minőségi bővítési feladatként maradnak.
5. **Külső e-mail integritás.** SMTP unknown kimenetel után nincs bizonyított szolgáltatói idempotencia; az automatikus retry duplikált küldést okozhat. Kimenő küldés maradjon tiltott, amíg a deduplikáció és a végponttól végpontig tesztek nincsenek készen.

## 2. Supabase és jogosultságkezelés

**Aktuális állapot:** a production backup/restore gate teljesült (`45655512387`), de a schema/ledger drift továbbra is nyitott. A következő feladat friss read-only snapshot, nem migrációfuttatás.

- A két 20261117 migration ledger eltérés rendezési tervének bizonyítása.
- Production-shape PostgreSQL 17 migrációs replay és adatmegőrzési ellenőrzés.
- Audit/hash-chain/RBAC/idempotencia migrációk független SQL review-ja.
- Auth/RLS live smoke teszt meglévő, engedélyezett izolált Supabase környezetben.
- Auth session refresh, szerepkörváltozás, invalid/lejárt JWT, reader/operator/admin negatív tesztjei.
- Különválasztani és dokumentálni a user-JWT dashboard klienst és a háttérfolyamat service-role kliensét; a service-role kulcs soha ne kerüljön felhasználói kliensbe.
- [KÉSZ] A production logikai backup tényleges külön PostgreSQL 17 adatbázisba restore-ja igazolt (`45655512387`).
- A Supabase platformon kívüli mentési igények (Storage objektumok, Auth/Realtime és konfiguráció) tisztázása.

## 3. Önállóbb üzleti asszisztens

- Proaktív lead- és üzletiváltozás-figyelés minőségének és megbízhatóságának javítása.
- Lehetőségfelismerés indoklással, forrásokkal és bizonytalansági jelzéssel.
- Jóváhagyásra váró feladat- és következőlépés-javaslatok.
- Bizonyítani, hogy jóváhagyás nélkül nem történik külső vagy üzleti hatású végrehajtás.

## 4. Üzleti munkafolyamatok automatizálása

**A lead → task első két szelete elkészült a PR #26 branchben:** a `lead_workflow.py` forrásolt kutatásból feladatjavaslatot készít, a napi briefing megjeleníti, és explicit `Hozz létre javasolt feladat: <lead UUID>` paranccsal approval-ready task payload állítható elő. A dashboard újraellenőrzi a grounding forrást és a meglévő feladatokat; a task a meglévő egyszer használatos approval mechanizmuson keresztül, atomikus RPC-vel jön létre, a `tasks.lead_id` kapcsolat megőrzésével. Az RPC advisory lockkal védi az egy leadhez tartozó nyitott task duplikációját. A művelet belső task, nem outreach engedély.

Következő fejlesztési feladatok:
- A task státusz és a lead workflow-stage összekapcsolása, egyértelmű átmenetekkel és felelőssel.
- Leadkutatás → minősítés → stratégia → feladat → jóváhagyás → utánkövetés → eredménymérés folyamat állapotmodellje.
- Minden lépés bemenetének, kimenetének, felelősének, hibakezelésének és idempotenciájának meghatározása.
- Megszakítás, folytatás, audit és eredménymérés végponttól végpontig tesztelése.

## 5. Tudás és hosszú távú memória

- Forrásolt, jogosultságkezelt üzleti kontextus és tartós visszakeresés.
- Leadek, ügyfelek, interakciók, döntések, feladatok és eredmények közötti kapcsolatok.
- Korábbi döntések és eredmények alapján visszakereshető tanulságok.
- Frissesség, bizonytalanság, megőrzés és törlés kezelése.
- Tények, források és modellkövetkeztetések világos elkülönítése.

## Közös mérnöki követelmények

- A tartós ág `main`; rövid életű feature ág csak integrációhoz.
- Egy változtatás = célzott kód + teszt + releváns dokumentáció.
- Production változtatás csak a külön dokumentált release gate-ek és konkrét jóváhagyás után.
- SMTP kimenő küldés maradjon tiltva, amíg az idempotencia és a végponttól végpontig tesztek nem teljesek.


## Friss audit és külső e-mail idempotencia – 2026-11-25

Production read-only audit: 8 public tábla, mind RLS enabled, 0 policy; anon/authenticated DML jog false, service_role teljes DML jog true. `private` schema, audit chain state, approval táblák/RPC és `tasks.operation_id` hiányzik; migration ledgerben 5 (20261119) bejegyzés van. Nincs production írás vagy deploy.

Provider idempotencia követelmények: stabil üzleti eseményhez kötött kulcs, request body tartós tárolása és változatlan újraküldése, provider válaszazonosító mentése, 24 órás provider-key lejárat után automatikus retry tiltása / manuális egyeztetés. Resend API hivatalosan dokumentálja az `Idempotency-Key` fejlécet, azonos payload elvárást és 24 órás időablakot: https://resend.com/blog/engineering-idempotency-keys. SMTP hard-disable maradjon aktív, amíg ez és a teljes E2E nincs tesztelve.

## ÚJ FUNKCIÓK ELŐTTI VÉGES BACKLOG – 2026-11-25

Az alábbi pontok a jelenlegi tényleges állapotot tükrözik; a már kész kódot nem kell újraimplementálni. Csak a hiányzó production integrációt, döntést és bizonyítékot kell lezárni.

### P0 – biztonságos production alap
- [ ] Későbbi release előtt app-host választása és JARVIS deploy létrehozása. Jelenleg nincs telepített JARVIS app-host; a Railway `VolleyForm` másik termék.
- [ ] PR #23 SMTP hard-disable deployja a valós app hostra, runtime ellenőrzéssel. Main CI zöld, de production runtime nincs bizonyítva.
- [ ] Production schema/ledger drift reconciliation: a két `20261117` migráció eredetének tisztázása; teljes PG17 migration replay és adatmegőrzés; független SQL review.
- [ ] A hiányzó production audit/approval/operation DB objektumok migrációs csomagja és deployja: private schema, structured audit/hash-chain, `tasks.operation_id`, approval/operation táblák és RPC-k.
- [ ] Érzékeny műveleti útvonal-leltár és audit fail-closed bizonyítása.
- [ ] RPC-alapú task write path deploy + smoke; utána `20261125170000` service_role task DML lockdown, majd negatív direct-DML és pozitív RPC teszt.
- [ ] Live Auth/JWT/session/RLS/role smoke már létező, engedélyezett izolált Supabase környezetben.
- [ ] Production release: health check, task/approval/audit/RPC smoke és rollback ellenőrzés.

### P1 – külső integritás és termék-alapok
- [ ] E-mail provider kiválasztása; stabil idempotency key, változatlan request body, provider response ID mentése, `unknown` kimenetel és retry-határ kezelése, E2E. Addig SMTP maradjon hard-disabled.
- [ ] Proaktív lead/üzleti monitor: források, bizonytalanság, minőség és duplikáció mérése.
- [ ] Teljes lead→eredmény workflow állapotmodell, megszakítás/folytatás/idempotencia és E2E.
- [ ] Forrásolt, jogosultságkezelt memória; frissesség, bizonytalanság, retention/deletion és tény/következtetés elkülönítése.

### P2 – későbbi üzemeltetési javítások
- [ ] Storage/Auth/Realtime és projektkonfiguráció backup scope tisztázása.
- [ ] Main branch protection / required checks audit.
- [ ] Alacsony coverage modulok célzott tesztjei, kockázat alapján.

**Lezárási szabály:** a P0 minden pontja és a külső hatásokat érintő P1 pontok teljesüljenek; az új funkciók előfeltételéül szolgáló termék-alapok elfogadási tesztjei zöldek legyenek. P2 nem lehet ürügy a végtelen halasztásra. Ne ismételjük meg a már zöld CI/backup teszteket ok nélkül, és ne találjunk ki további kapukat a fenti feltételek teljesülése után.


## Nehézségi pontszámok és csoportosítás

1–10 skála: 1 könnyű, 10 nagyon nehéz. Az **5/10 alatti** feladatokat közös munkacsomagban végzem, a biztonságos függőségi sorrendet megtartva.

| Feladat | Nehézség |
|---|:---:|
| Production host/URL felderítése | **3/10** |
| SMTP hard-disable deploy és runtime ellenőrzés | **4/10** |
| Migration drift és PG17 replay | **6/10** |
| SQL review, pre/post-check, rollback terv | **4/10** |
| Audit/approval DB integráció és fail-closed | **7/10** |
| RPC write path, service_role lockdown | **7/10** |
| Auth/JWT/session/RLS smoke | **6/10** |
| Production app release és smoke | **6/10** |
| Provider idempotencia E2E | **8/10** |
| Proaktív üzleti monitor minőségmérése | **6/10** |
| Lead→eredmény workflow E2E | **7/10** |
| Forrásolt, jogosultságkezelt memória | **7/10** |
| Backup scope és branch protection felmérése | **2–5/10** |
| Célzott coverage javítás | **4/10** |

**Egy menetben végzendő alacsony nehézségűek:** host felderítése, SMTP kódbeli/workflow ellenőrzése (production deploy külön engedéllyel), SQL review előkészítése, backup scope felmérése, branch protection audit, indokolt célzott coverage. A magasabb nehézségű feladatok külön munkafázisban maradnak.

## 2026-11-25 – összevont alacsony nehézségű feladatok: eredmény

- **Host/URL (3/10):** a production JARVIS host nem azonosítható a repository és a rendelkezésre álló Railway-információ alapján. Streamlit projekt, de igazolt URL nincs.
- **SMTP (4/10):** kódban hard-disabled, korai guarddal; a küldő workflow outbound stepje letiltott. Production deploy/runtime még hiányzik.
- **SQL review (4/10):** a migration drift, PG17 replay, pre/post-check, adatmegőrzés és rollback checklist elkészült; független review nem.
- **Service-role teszt (4/10):** izolált PostgreSQL 17 + pgTAP tesztek sikeresek; productionben a service_role közvetlen DML továbbra is engedélyezett.
- **RLS/grant (3/10):** read-only audit kész; 8/8 tábla RLS-enabled, 0 policy; service_role DML true; anon/authenticated DML false.
- **Build/health/secrets (3/10):** ismert adatok dokumentálva; production hostspecifikus konfiguráció nincs.
- **Branch protection (2/10):** audit kész: `main.protected=false`, required checks enforcement `off`, repository rulesets nincs. A beállítás még nyitott.

A fenti vizsgálatok során production DB-írás, GRANT/REVOKE, deploy, secrets-módosítás és PR merge nem történt.

## Coverage-vezérelt következő javítás

A sikeres CI coverage artifact 90,75%-os összesített line coverage-et mutatott. A `task_actions.py` 81,4%-a indokolta a célzott edge tesztek hozzáadását a PR-hoz. A `scripts/supabase_auth_rls_smoke.py` 17,3%-a külön kezelendő, mert élő Auth/Supabase smoke script; a hiányzó sorok nagy része környezetfüggő, ezért izolált fake-client tesztelés szükséges. Az új task-actions tesztek CI eredménye még nincs igazolva.

## SQL migrációs kód előzetes statikus áttekintése

A `20261123093000`, `20261124130000`, `20261125150000`, `20261125160000` és `20261125170000` migrációk statikus olvasása alapján a fő biztonsági sorrend helyesnek tűnik: append-only audit trigger és hash-chain; trusted `app_metadata.role` alapú RLS; hashed, rövid életű approval; tranzakciós idempotens RPC; végső task DML revoke csak az RPC-enabled app deployja után. A migrációs lánc kódja nem módosult.

**Production előtti kötelező bizonyítékok:** (1) PostgreSQL 17 tiszta és production-shape replay; (2) security-definer függvények tényleges ownerének és EXECUTE-grantjeinek ellenőrzése; (3) párhuzamos azonos operation_id és token replay teszt; (4) audit insert/trigger hiba esetén task tranzakció rollback bizonyítása; (5) legacy logs sorok és settings kulcs/érték adatmegőrzés; (6) migration ledger drift explicit reconciliation. Ez az áttekintés nem helyettesít független SQL review-t és nem engedélyez production alkalmazást.


## PR #26 – frissített feladatállapot, 2026-11-25

A következő státuszok a PR #26 branchére vonatkoznak, nem a productionre és nem a main ágra. [PR #26](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/26), aktuális PR-head `a PR oldalon látható aktuális head`; a kód- és tesztváltozások CI-vel igazolt commitja `38693f2f93b790608aef37a33f190a86e611ff0d`.

1. **Approval race – kód és teszt beépítve, CI a `38693f2` kódcommiton sikeres; az aktuális dokumentációs head teljes CI-je még nincs igazolva.** A DB-szintű approval hash, principal/payload binding, expiry, atomikus consume és operation-ID lock/replay implementálva. Két párhuzamos PostgreSQL session teszteli az azonos operation ID-t.
2. **Task idempotencia – részben implementált.** A create/update/close műveletek RPC útvonalon futnak; az operation ledger a lezárt művelet eredményét tárolja. Külső szolgáltatók idempotenciája ettől külön feladat.
3. **Audit fail-closed – SQL teszt beépítve, CI eredmény függőben.** A végső audit append hibáját injektáló teszt azt várja el, hogy task, operation ledger és approval consume egy tranzakcióban rollbackelődjön.
4. **SMTP biztonság – kódban hard-disabled.** A DATA utáni bizonytalan kimenetel `send_unknown`, automatikus retry nem engedélyezett; a preflight/connect/auth hibák külön, ismert hibaként kezeltek. Production runtime proof nincs.
5. **Email idempotencia – Resend adapter implementálva, live proof nyitott.** A stabil lead+sequence operation ID a Resend Idempotency-Key fejlécébe kerül; az első kapcsolat és a legacy follow-up útvonal is átadja. A 409/429/5xx és hálózati bizonytalanság unknown, automatikus retry nincs. A Resend 24 órás kulcsmegőrzése miatt a későbbi kézi retry előtt provider-oldali egyeztetés szükséges. A RESEND_API_KEY secret/domain és a live E2E nincs igazolva; a hard-disable aktív.
6. **Migration drift – részben rendezett.** A két 20261117 ledger bejegyzés korábban egyeztetve; a 13 migration file-ból hét ledgerben, hat későbbi migration továbbra sincs productionben alkalmazva. A PG17 CI fixture teljes/replay és postcondition ellenőrzést tartalmaz.
7. **Service-role privilege lock – szándékosan blokkolt productionben.** A `20261125170000_enforce_atomic_task_write_privileges.sql` csak az RPC app deploy és sikeres production smoke után alkalmazható.

A `38693f2` kódcommiton a `45689264377` mindkét jobja sikeres; a párhuzamos `45689247826` futás megszakadt. Az aktuális dokumentációs PR-head külön CI-je még nincs zöldként igazolva. A JARVIS host továbbra sem azonosított, a production adatbázis/deploy változatlan.



## 2026-11-26 – backlog állapotkorrekció a PR #26 ellenőrzése után

A korábbi PR #26 státuszblokkokban szereplő `38693f2`, `7c8e697` és régebbi tesztszámok történeti pillanatképek. A frissebb ellenőrzött head `6ef4020bba3949e02440e97583fc907b6bcb1f00` eredménye: 838 passed, 3 skipped, 0 failed; 91.29% coverage; PostgreSQL 17 backup/restore + migration/pgTAP, CodeQL és pip-audit mind sikeres.

### Elkészült és automatikusan igazolt a PR #26 branchben
- Task action parser/payload validáció és jóváhagyásos, operation ID-alapú RPC útvonal regressziós és PostgreSQL tesztekkel.
- Audit fail-closed, approval replay/revoke és párhuzamos műveleti tesztek.
- Email provider/SMTP hibakimenetelek konzervatív kezelése; kimenő küldés hard-disabled.
- CSV import LIKE escape és normalizált email egyediség migráció izolált CI teszttel.
- Global research piac-validáció, grounding ellenőrzés és teljes meglévő leadlista lapozott beolvasása.
- Kiegészítő fake DB regressziós tesztjavítások; 838 teszt sikeres.

### Lezárt technikai kockázat – global research race (PR #26)

A korábban alkalmazásszintű cégnév/domain deduplikáció helyett a PR #26 közös tranzakciós `upsert_company_lead` RPC-t vezetett be. A `global_lead_research.py` és `lead_gen.py` ugyanazt a protokollt használja; normalizált név/domain aliasok advisory lockkal védettek, két PostgreSQL sessionös concurrency teszt igazolja a versenyhelyzet kezelését. Ez a fejlesztési branchre igaz; production migráció/deploy nem történt.

### Státusz-szétválasztás

A fenti CI eredmények a PR branch izolált tesztjeit bizonyítják, nem production telepítést. A production host, friss schema/ledger snapshot, Auth/JWT/RLS smoke, RPC app rollout, privilege-lock és e-mail provider live E2E nyitott. Production változtatás nem történt; PR merge külön jóváhagyás nélkül tilos.


---

## 2026-11-26 – funkcióleltár frissítése

A korábbi backlog tételek egy része a PR #26-ban már implementálásra került. Az alábbi állapotfelülírás a jelenlegi fejlesztési ág tényleges kódját veszi alapul; a régi bekezdések történeti állapotok.

### Elkészült funkciószeletek a PR #26 branchben
- [x] Forrásolt globális leadkutatás és kutatási eredmény validálása.
- [x] Közös tranzakciós cégazonosító RPC; CSV és global research közös íróút; cégnév/domain alias deduplikáció és concurrency védelem.
- [x] Lead scoring és read-only belső workflow task ajánlás.
- [x] Leadhez kapcsolt task előkészítése explicit UUID paranccsal és DB approval flow-val.
- [x] Task create/update/close approval, operation ID idempotencia, audit fail-closed teszt és leadenkénti nyitott task race védelem.
- [x] Dashboard Feladatközpont: read-only task lista, szűrők, rendezés, mutatók.
- [x] Consent-aware read-only follow-up queue, opt-out/reply/count/date fail-closed szűrés.
- [x] Outcome-driven következő belső task ajánlás explicit pozitív/negatív/nincs válasz besorolással; ismeretlen eredménynél kézi besorolás.
- [x] Explicit hosszú távú memória save/list/forget kategóriákkal és érzékeny adat szűréssel.
- [x] Napi briefing, analitika, audit és hibakezelési komponensek.

### Továbbra is nyitott fejlesztési munka
- [ ] A teljes lead → task → follow-up → outcome folyamat E2E állapotmodellje és tesztje.
- [ ] Általános célú idempotens worker/scheduler és DB claim/lease protokoll.
- [ ] Forrásolt, jogosultságkezelt, összekapcsolt üzleti tudásréteg és memória lifecycle.
- [ ] A dashboard minden navigációs oldalának funkcionális teljessége; a dekoratív/placeholder menüpontokat ne dokumentáljuk működőként.
- [ ] Production migration drift, Auth/JWT/RLS smoke, app host, deploy és rollback – külön release fázis, nem helyi funkciófejlesztési blokkoló.

### Korlátozások
A follow-up queue és az outcome recommendation read-only javaslat. A leadkutatás külön approvalt kér. A task műveletek külön approvalt kérnek. A kimenő e-mail hard-disabled. Production DB/infra/Auth/secret/deploy módosítás nem történt.
