> **Frissítés – 2026-12-05, PR #64 tesztkör:** a jelen dokumentum régebbi admin/operator/reader szerepkörmátrixra hivatkozó részei történeti állapotok, és nem írják le a végleges termékmodellt. A JARVIS egyetlen közös munkaterület; nincs többfelhasználós üzleti szerepkör, user directory vagy CRM owner assignment. A Supabase Auth technikai hitelesítési réteg, az anon üzleti hozzáférése tiltott, a service_role csak szerveroldali. A legutóbbi helyi PostgreSQL/SQL tesztek és a még hiányzó ellenőrzések: [tesztbizonyítékok](TESTING_EVIDENCE_2026-12-04.md#10-kiegészített-helyi-postgresql--supabase-sql-tesztbizonyítékok--2026-12-05). A task approval két-session tesztjében mindkét kérés ugyanazt a task ID-t adta, és a DB verify négy invariánsa hiba nélkül teljesült. PR #64 továbbra is nyitott, nem merge-elt; production nem módosult.

# JARVIS MVP – készültség és hátralévő feladatok

**Frissítve:** 2026-12-03  
**Forráskód:** `main`  
**Ellenőrzött HEAD:** `f965491e3eea97d513e83fb692e5e9eaacb3dd3e`

Ez a dokumentum a JARVIS első használható MVP-jének hatókörét és elfogadási kapuit rögzíti. A státuszok nem keverik össze a kódbeli implementációt, a CI-bizonyítékot, az élő integrációt és a production aktiválást.

## 1. Javasolt MVP-definíció

A JARVIS MVP egy **ember által felügyelt, magyar nyelvű üzleti kutató- és leadkezelő asszisztens**, amely:

1. kiválasztott piacon nyilvános forrásokból cégeket kutat;
2. a kutatásból forrásolt cégdossziét és bizonyítékokat állít elő;
3. a cégeket kutatási prioritás szerint rangsorolja;
4. a leadeket emberi felülvizsgálatra és döntésre kínálja;
5. a több cégnél visszatérő problémákból piaci mintázatot és SaaS-jelöltet képez;
6. a döntéseket, feladatokat és CRM-életciklust auditálhatóan kezeli;
7. minden külső vagy visszafordíthatatlan művelet előtt emberi jóváhagyást kér.

**Az MVP nem autonóm értékesítési ügynök.** Nem küld automatikus e-mailt, nem tesz automatikusan ajánlatot, nem hoz ember helyett üzleti döntést, és nem aktivál korlátlan háttérkutatást.

## 2. Mi van már meg a main kódban?

| Terület | Jelenlegi állapot | Bizonyíték / korlát |
|---|---|---|
| Streamlit dashboard és magyar chat | Implementált | Unit/AppTest/browser tesztek a teljes CI-ben; manuális felhasználói elfogadás még kell |
| Leadkutatás és ország/piac kiválasztás | Implementált | Offline tesztek; a Gemini élő URL Context smoke korábban HTTP 503-mal bukott |
| Grounded cégdosszié és snapshot | Implementált | Izolált tesztek; valós, teljes adatútvonalat még stagingben kell végigfuttatni |
| Lead scoring, keresés és review | Implementált | Kódbeli és CI-bizonyíték; valódi admin/operator/reader Auth teszt hiányzik |
| Task és explicit jóváhagyás | Implementált | CI/DB tesztek; teljes hitelesített app E2E még hiányzik |
| CRM lifecycle és outcome elemek | Implementált | CI-ben ellenőrzött komponensek; valós CRM-adatok és tanulási ciklus nincsenek validálva |
| E-mail draft és consent/suppression kontroll | Implementált, küldés tiltott | A kimenő küldés hard-disabled; ez az MVP-ben maradjon így |
| Research worker, queue, lease, retry, dead-letter | Implementált | PostgreSQL multi-session integrációs teszt sikeres; folyamatos scheduleres működés nincs élőben igazolva |
| Opportunity / cross-company pattern / SaaS candidate | Implementált alapfolyamat | CI és adatmodell tesztek; a teljes valós lead→pain→pattern→opportunity lánc és piaci minőség nincs igazolva |
| Intelligence evidence és graph | Implementált | Kódbeli és CI-bizonyíték; production üzleti adatokkal még nem validált |
| Research Ops, költség- és pause/resume kontrollok | Implementált alapok | CI-bizonyíték; operatív, többnapos staging futás hiányzik |
| Supabase RLS és RPC kontrollok | Kódban és DB-szinten részben ellenőrzött | A 8 RLS initplan figyelmeztetés megszűnt; a teljes Auth/JWT/PostgREST élő teszt hiányzik |

## 3. Aktuális CI és adatbázis-bizonyíték

**Ellenőrzött main HEAD:** `f965491e3eea97d513e83fb692e5e9eaacb3dd3e`

- [JARVIS CI – run 47131203632](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131203632): SUCCESS.
  - Python/AppTest/browser tesztek: **1614 passed, 3 skipped**.
  - Teljes coverage: **82,17%**, a 82,00%-os minimum teljesült.
  - PostgreSQL company-research worker-integráció: SUCCESS.
  - Backup/restore integráció: SUCCESS.
- [CodeQL – run 47131203759](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131203759): SUCCESS.
- [Dependency audit – run 47131204186](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131204186): SUCCESS.

A PostgreSQL és backup/restore tesztek izolált CI adatbázisban futottak, nem a production üzleti adatbázison.

A production Supabase read-only audit külön dokumentuma: [Supabase security audit – 2026-12-03](JARVIS_SUPABASE_SECURITY_AUDIT_2026-12-03.md). A production migrációs ledger és a main migrációs fájljai 50/50 egyeznek; a nyolc RLS initplan figyelmeztetés eltűnt. A 19 authenticated SECURITY DEFINER advisor jelzés további runtime jogosultsági tesztet igényel, nem szabad vakon revoke-olni.

## 4. MVP előtt kötelező – P0

### P0.1 – Egyetlen teljes vertical slice stagingben

Egy izolált, nem production Supabase projektben, dedikált tesztadatokkal bizonyítani kell:

`kutatási kérés → provider válasz → forrásolt dossier → snapshot → pain hypothesis → cross-company pattern → draft SaaS opportunity → emberi assessment`

Elfogadási feltételek:
- a forrás URL és a bizonyíték minden szinten visszakövethető;
- hiányos vagy nem igazolt grounding esetén a rendszer fail-closed módon nem gyárt tényt;
- a többszöri futtatás idempotens, nem duplikál üzleti rekordot;
- hiba esetén nincs részleges, félrevezető sikerállapot;
- a jóváhagyás kizárólag engedélyezett admin/operator identitással lehetséges;
- reader nem tud írni, anon nem fér hozzá;
- a teljes útvonal tesztje automatikusan futtatható és reprodukálható.

### P0.2 – Valódi Auth/JWT/RLS útvonal

Dedikált tesztprojektben ellenőrizni kell a valós Supabase Auth által kiadott JWT-t és a PostgREST/RPC hívásokat:
- admin, operator, reader és anon szerepkörmátrix;
- `app_metadata.role` használata, user által írható `user_metadata` elutasítása;
- minden érzékeny RPC pozitív és negatív tesztje;
- RLS SELECT/INSERT/UPDATE/DELETE korlátozások;
- approval principal, actor binding és idempotencia.

A production Auth smoke korábban tiltva lett; production felhasználókkal vagy szintetikus production adatokkal nem tesztelünk.

### P0.3 – Provider megbízhatóság és költségkontroll

- Tavily Basic smoke korábban sikeres volt.
- A Gemini URL Context smoke HTTP 503-at adott; az ok nem bizonyított, a stabil élő működés nincs igazolva.
- A provider smoke explicit egyetlen HTTP-kísérletet használ, automatikus retry nincs.
- Egyetlen korlátozott, jóváhagyott staging tesztben ellenőrizni kell a tényleges választ, groundingot, usage/költségelszámolást, kvótát és hibakezelést.
- Újabb fizetős provider hívás csak külön engedéllyel történhet.

### P0.4 – Operátori UI elfogadás

Manuálisan végig kell kattintani:
- belépés és session lejárat;
- Lead lista, keresés, szűrés és dossier részletező;
- approve/reject indoklással;
- task létrehozás és jóváhagyás;
- CRM státusz és esemény;
- Opportunity/pattern review;
- Research Ops pause/resume és hibás job megtekintése;
- mobil nézet 320/390 px-en.

A CI browser tesztjei önmagukban nem helyettesítik a tulajdonosi UX elfogadást.

## 5. MVP-hez szükséges, de az első kiadás utánra tehető – P1

1. Több egymást követő napi scheduler ciklus és külső riasztás.
2. Idősoros provider-költség, queue-latency, dead-letter és adatminőség-monitoring.
3. Több valós cégből származó pattern minőségének emberi felülvizsgálata.
4. Ügyfélinterjúk és fizetési hajlandóság rögzítése; a SaaS scoring nem helyettesíti a piaci validációt.
5. CRM outcome minták gyűjtése, majd későbbi score-kalibráció.
6. Production hosting, deploy, release backup/rollback gyakorlat és fokozatos rollout.

Az MVP első változata kézi/explicit indítású kutatással is kiadható; a teljes autonóm scheduler nem előfeltétel, ha a kézi workflow megbízható és dokumentált.

## 6. Tudatosan nem része az MVP-nek

- Automatikus outbound e-mail vagy automatikus válaszadás.
- Emberi jóváhagyás nélküli lead-contact, ajánlat vagy ügyfélnek küldött üzenet.
- Teljesen autonóm SaaS-termékfejlesztés és deploy.
- Nem korlátozott, folyamatos provider-kutatás.
- Production tesztadatok létrehozása.
- Nem igazolt score-ok vagy AI-hipotézisek tényként kezelése.

## 7. Ajánlott végrehajtási sorrend

1. P0.1 teljes staging vertical slice és teszt.
2. P0.2 Auth/JWT/RLS szerepkörmátrix és negatív tesztek.
3. P0.3 egyetlen, jóváhagyott provider staging smoke és költségellenőrzés.
4. P0.4 manuális dashboard- és mobil UX elfogadás.
5. P1 üzemeltetési/monitoring feladatok és valós üzleti validáció.
6. Külön release-döntés: hosting, production migráció/kompatibilitás, backup/rollback és fokozatos bekapcsolás.

## 8. Kiadási döntés

**Jelen állapot: fejlesztési/CI kapu zöld, MVP release még nem igazolt.**

A kódminőség CI-kapuja teljesült a rögzített HEAD-en. A kiadást jelenleg a teljes staging vertical slice, valós Auth/JWT/RLS integráció, Gemini/provider megbízhatóság és a manuális UI elfogadás hiánya blokkolja. Production deploy, worker/scheduler aktiválás és outbound e-mail nincs engedélyezve vagy igazolva.

A dokumentum státuszát minden új main commit és új CI-futás után frissíteni kell.
