# JARVIS MVP – aktuális állapot és hátralévő feladatok

**Dátum:** 2026-12-05  
**Repository:** `tamaszsolt2005-hub/jarvis-core`  
**Ág:** `fix/local-test-suite-contracts`  
**Dokumentációs alap HEAD:** `2a8f89da75aac40c65e8190a2173bd67cd417429`  
**PR:** [#64 – Fix stale local test-suite contracts](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/64) – nyitott, nincs merge-elve.

Ez a dokumentum a 2026-12-05-i izolált helyi Supabase Auth/PostgREST és manuális JARVIS smoke eredményeket egészíti ki. A korábbi tesztjelentésekben „nem teszteltként” szereplő Auth/UI elemeket az alábbi friss bizonyítékok felülírják; a korábbi CI/SQL bizonyítékok továbbra is érvényesek a saját rögzített commitjukra.

## 1. Termékcél és hatókör

A JARVIS egyetlen közös munkaterületet biztosító, magyar nyelvű, ember által felügyelt üzleti kutató- és leadkezelő asszisztens.

- Nincs több-bérlős vagy többfelhasználós üzleti adatelkülönítés.
- Nincs JARVIS-on belüli user directory, admin/operator/reader üzleti szerepkör vagy CRM owner assignment.
- A Supabase Auth technikai hitelesítési rétegként szolgálhat; a bejelentkezési fiók nem jelent külön üzleti munkaterületet.
- Az anon szerepkör nem kaphat üzleti adat-hozzáférést.
- A service_role / secret kulcs kizárólag szerveroldali.
- Külső, fizetős vagy visszafordíthatatlan művelethez külön jóváhagyás szükséges.

## 2. Késznek tekintett részek

### Automatizált kód- és adatbázis-ellenőrzések

- Helyi Python suite: **1558 passed, 4 skipped**, **84,05% coverage** (82%-os küszöb teljesült) a dokumentált teszt-worktree commiton.
- GitHub CI, CodeQL és dependency audit: a korábban dokumentált futások sikeresek.
- PostgreSQL 17 migrációs, RLS, RPC, idempotencia, audit, worker és backup/restore integrációs ellenőrzések: a korábbi tesztbizonyítékokban dokumentáltan sikeresek.
- Helyi PostgreSQL/SQL tesztek: a `docs/TESTING_EVIDENCE_2026-12-04.md` 10. fejezete részletezi.

### Valódi, izolált Supabase Auth/JWT/PostgREST

A felhasználó által 2026-12-05-én futtatott tesztek alapján:

- A helyi Supabase stack elindult; a helyi GoTrue Auth, Postgres, Kong és PostgREST szolgáltatások működtek.
- A JARVIS public/publishable kulccsal valódi helyi Auth signupot és password-token kérést végzett.
- Az Auth által kiadott JWT-vel az `/auth/v1/user` végpont sikeres választ adott.
- Ugyanezzel a JWT-vel a PostgREST `/rest/v1/leads?select=id&limit=1` kérés sikeres HTTP-választ adott.
- Az anon hozzáféréshez tartozó public táblajogosultságok visszavonása után az anon PostgREST kérés HTTP 401 választ adott; a DB grant ellenőrzés szerint anon nem olvashat és nem írhat leadet.
- A `authenticated` szerepkörön a szükséges CRUD jogosultságok megmaradtak, a TRUNCATE, REFERENCES és TRIGGER jogosultságok vissza lettek vonva.
- A JARVIS Auth login bekapcsolásával a felhasználó sikeresen belépett, és visszajelzése szerint a dashboard működik.
- A felhasználó a leadkezelés létrehozási/mentési útvonalát késznek fogadta el.

**Korlát:** ez izolált helyi Supabase környezet. Nem production Auth, nem production adatbázis és nem production deploy. A lead mentés részletes, külön automatizált CRUD- vagy refresh utáni tartóssági jegyzőkönyve nincs ebben a körben rögzítve; a felhasználói elfogadás tényét rögzítjük, nem állítunk ezen túl nem látott részletes bizonyítékot.

## 3. MVP állapot röviden

| Terület | Státusz | Megjegyzés |
|---|---|---|
| Python tesztek és coverage | Kész – korábbi rögzített commiton | 1558 passed, 4 skipped, 84,05% |
| PostgreSQL/RLS/RPC/backup CI | Kész – korábbi rögzített futások | Izolált CI DB |
| Valódi helyi Supabase Auth signup/login/JWT | Kész | Auth-issued JWT igazolva |
| JWT-s PostgREST hozzáférés | Kész – alap smoke | Lead endpoint HTTP-kérés sikeres |
| Anon üzleti hozzáférés tiltása | Kész – ellenőrzött | HTTP 401 és grant-ellenőrzés |
| JARVIS dashboard Auth belépés | Kész – felhasználó elfogadta | Helyi stack |
| Leadkezelés alapfolyamata | Kész – felhasználó elfogadta | Részletes külön CRUD-jegyzőkönyv nincs |
| Teljes kutatási/üzleti vertical slice | Nyitott | A kutatástól az emberi assessmentig kell egy teljes valós staging útvonal |
| Külső provider megbízhatóság és költségkapu | Nyitott | Gemini korábbi HTTP 503; új fizetős hívás csak külön jóváhagyással |
| Operátori workflow teljes manuális elfogadása | Részben nyitott | Dashboard és lead alapútvonal elfogadva; további fő funkciók és mobil nézet még nincsenek teljes körűen elfogadva |
| Production release/deploy | Nincs végrehajtva | Külön release-döntés és engedély kell |

## 4. Mi maradt az első használható MVP kiadásához?

### P0 – kiadás előtt szükséges

1. **Egy teljes, izolált staging vertical slice:** kutatási kérés → provider válasz → forrásolt dossier/evidence → snapshot → pain hypothesis → cross-company pattern → draft SaaS opportunity → emberi assessment. Szintetikus vagy engedélyezett adatokkal, idempotencia- és fail-closed ellenőrzéssel.
2. **Provider-kapu:** a korábbi Gemini URL Context HTTP 503 problémát csak külön jóváhagyott, limitált, nem production staging hívással vizsgáljuk újra. A válasz groundingját, usage/költségelszámolását és hibakezelését is ellenőrizni kell. Fizetős hívás automatikusan nem engedélyezett.
3. **A fő operátori útvonalak rövid manuális elfogadása:** task létrehozás/jóváhagyás, CRM státusz/outcome, opportunity/pattern review, Research Ops pause/resume és hibaállapotok. A már elfogadott belépést és lead alapfolyamatot nem kell újra végigtesztelni.
4. **Session lezárási próba:** kijelentkezés és újbóli belépés helyi környezetben, valamint annak ellenőrzése, hogy kijelentkezés után a korábbi session nem használható. Ez a mostani sikeres login smoke kiegészítése.
5. **Release konfiguráció és biztonsági kapu:** production környezeti változók és titkok szerveroldali kezelése, publishable/secret kulcs szétválasztása, RLS/grants/policies és SECURITY DEFINER felületek végső áttekintése, migrációs kompatibilitás, backup/restore és rollback terv, monitoring és fokozatos rollout.

### P1 – az első MVP utánra tehető

- Folyamatos, többnapos scheduler/worker üzem és külső riasztások.
- Idősoros provider-költség, queue latency, dead-letter és adatminőség-monitoring.
- Több valós vállalati esetből származó pattern minőségének validálása.
- Ügyfélinterjúk, fizetési hajlandóság és SaaS-ötletek piaci validációja.
- CRM outcome alapján történő scoring-kalibráció.

### Tudatosan nem része az első MVP-nek

- Többfelhasználós JARVIS üzleti szerepkörök vagy több munkaterület.
- Automatikus outbound e-mail / ügyfélnek küldött üzenet.
- Emberi jóváhagyás nélküli ajánlat, kapcsolatfelvétel vagy üzleti döntés.
- Korlátlan autonóm kutatás, autonóm SaaS-fejlesztés és deploy.

## 5. Következő végrehajtási sorrend

1. Röviden lezárni a helyi session logout/re-login ellenőrzést.
2. A staging vertical slice-t végrehajtani szintetikus/engedélyezett adatokkal.
3. A provider smoke-ot csak külön jóváhagyás után elvégezni.
4. A még hátralévő operátori funkciókat célzottan elfogadni.
5. Release konfiguráció, backup/rollback és production kompatibilitás felülvizsgálata.
6. Külön döntés a PR #64 merge-ről, majd külön döntés a production deployról.

## 6. Release státusz és korlátozások

**Státusz: a helyi Auth/JWT/PostgREST és alap dashboard/lead smoke sikeres; az MVP release még nincs kiadásra késznek bizonyítva.**

- PR #64 nyitott, nem merge-elt.
- CI workflow-t ebből a dokumentációs lépésből nem indítottunk.
- Production adatbázist nem módosítottunk.
- Production deploy, worker/scheduler aktiválás és outbound e-mail nem történt.
- Fizetős provider smoke nem történt ebben a lépésben.
- A dokumentum nem ad felhatalmazást merge-re, production módosításra, provider-hívásra vagy deployra.
