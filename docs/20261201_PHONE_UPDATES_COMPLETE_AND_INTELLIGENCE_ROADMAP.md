> **FELÜLÍRÓ TERMÉKDEFINÍCIÓ – 2026-12-01:** a JARVIS elsődleges célja nem a CRM vagy az általános ügyfélszerzés, hanem az interneten felkutatott vállalatok mély, forrásolt feltérképezése, a releváns dokumentumok és üzleti információk összegyűjtése, a vállalati problémák feltárása, majd az adott cég számára legoptimálisabb SaaS-szolgáltatás bizonyítékokon alapuló kiválasztása és indoklása. A CRM, outreach, task, lifecycle és outcome-learning ezt a központi kutatási és ajánlási folyamatot támogatja. A részletes, elsődleges definíció: [JARVIS központi termékdefiníció](JARVIS_CORE_PRODUCT_DEFINITION.md). Az alábbi korábbi roadmap-bejegyzéseket ennek megfelelően kell értelmezni; ahol más prioritás látszik, ez a definíció az irányadó.

> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

# JARVIS – telefonos frissítési szakasz lezárása és intelligencia-fejlesztési irányok

**Dátum:** 2026-12-01  
**Dokumentációs alap:** a `fix/global-research-rpc-auth-client` ág, PR #48; a projekt roadmap, aktuális állapot, release gate, Lead/CRM lifecycle és 2026-11-30 rendszeráttekintő dokumentumai.  
**Státusz:** a telefonról irányított GitHub-alapú frissítési és automatizált ellenőrzési munkacsomag lezárva. Ez nem production release és nem teljes manuális mobil UI smoke.

## 1. Lezárt telefonos frissítési munkacsomag

A következő munkák GitHubon keresztül elkészültek, és a PR-ekhez tartozó automatizált ellenőrzések sikeresek:

- PR #48 – Lead Auth/RPC útvonal, RPC-only identitásírási védelem, worker-control Auth javítás és a market-pattern index forward migrációja, Gemini kvótahiba retry-kezelése, kapcsolódó pgTAP és dokumentáció.
- PR #48 aktuális ellenőrzése: JARVIS CI, CodeQL és dependency vulnerability audit mind SUCCESS.
- PR #33 – 11 Python-függőség frissítése; JARVIS CI, CodeQL és dependency vulnerability audit mind SUCCESS.
- A kutatási snapshot → pain hypothesis → cross-company pattern → SaaS candidate folyamat idempotenciáját lefedő integrációs teszt már létezik; nem indokolt duplikált tesztet létrehozni.
- A backup/restore, worker lifecycle, kvóta, konkurencia és jogosultsági tesztek az izolált CI PostgreSQL környezetben futnak.

**PR-állapot az ellenőrzés időpontjában:** PR #48 és PR #33 nyitott, egyik sincs merge-ölve. A PR #48 HEAD: `87e20e7b2746bc3dcf847910925126cf6b9a74f7`; PR #33 HEAD: `05c0f9eed1c0d2d4a5ee1f420eaf9616c51d81f7`. Mindkettőnél a három felsorolt workflow sikeres. A PR-ek nyitva tartása szándékos.

### Mit jelent itt a „telefonos frissítések kész” állapot?

Lezártnak tekintjük a telefonról irányított GitHub-kódfrissítési, dokumentációs, PR- és CI-ellenőrzési szakaszt. Nem állítjuk, hogy a teljes Streamlit alkalmazást kézzel, telefonos böngészőben végigteszteltük; a Playwright CI eredmény nem azonos a manuális mobil UI smoke teszttel.

### Nyitva maradó release gate-ek

- A production Supabase Auth projektben az ellenőrzéskor 0 Auth-felhasználó volt, ezért valós JWT-s admin/operator/reader smoke teszt nem végezhető.
- A két korábban jóváhagyott lockdown migráció még nincs alkalmazva productionben.
- A `20261201000524_fix_worker_control_auth_and_market_pattern_index.sql` forward migráció még nincs alkalmazva productionben.
- A production üzleti táblákban nincs elegendő adat a teljes Lead → Task → CRM → Outcome és research → pattern → opportunity folyamat élő validálásához.
- A PR-ek merge-je, production migráció, deploy, worker/scheduler indítás és outbound email külön jóváhagyási kapu alatt marad.

A CI kizárólag az izolált tesztkörnyezetet igazolja; nem production E2E bizonyíték.

## 2. A JARVIS központi termékcélja – helyesbítés

A JARVIS elsődleges feladata az interneten felkutatott vállalatok mély, forrásolt megismerése: a lehető legtöbb releváns dokumentum, adat és információ összegyűjtése, strukturált vállalati dossziévá alakítása, a vállalat üzleti problémáinak és kielégítetlen igényeinek feltárása, majd a számára legoptimálisabb SaaS-szolgáltatás kiválasztása és bizonyítékokkal alátámasztott ajánlása.

A korábbi, CRM outcome feedback loopet első következő projektként kijelölő szöveg túlzottan a támogató CRM-rétegre helyezte a hangsúlyt. Ez a prioritás helyesbítve: a CRM és outcome learning későbbi visszacsatolási réteg, nem a JARVIS fő termékcélja. A részletes, irányadó definíció: [JARVIS központi termékdefiníció](JARVIS_CORE_PRODUCT_DEFINITION.md).

## 3. A központi vállalati kutatási és ajánlási folyamat

1. Cégfelderítés nyilvános internetes forrásokból.
2. Releváns weboldalak, dokumentumok, hírek, álláshirdetések, technológiai és üzleti információk felkutatása és feldolgozása.
3. Forrásolt, időbélyegzett, deduplikált vállalati dossier és kutatási snapshot létrehozása.
4. Üzleti folyamatok, problémák, költség-/időveszteségek és kielégítetlen igények feltárása.
5. Tények, következtetések, hipotézisek, bizonyítékok és ellentmondások elkülönítése.
6. Több lehetséges SaaS-megoldás felkutatása és összehasonlítása.
7. A vállalat számára legjobb SaaS-illeszkedés rangsorolása, várható üzleti értékkel, kockázattal és bizonytalansággal.
8. Forrásokkal alátámasztott ajánlási dosszié emberi felülvizsgálatra.

A „minél több információ” releváns és független információs lefedettséget jelent, nem a duplikált vagy gyenge minőségű anyagok mennyiségi gyűjtését.

## 4. A már meglévő komponensek szerepe

- **Cégfelderítés, Global Lead Research:** megtalálja a vizsgálandó vállalatokat.
- **Company Research, worker/queue:** kutatási feladatokat futtat és kezeli a retry/lease/költségkereteket.
- **Dossier, snapshot, evidence:** rögzíti a vállalati tudást és annak eredetét.
- **Pain hypotheses és cross-company patterns:** feltárja az egyedi és több vállalaton átívelő problémákat.
- **SaaS opportunities és evaluator:** alternatívákat és értékelt ajánlásokat készít.
- **Intelligence Graph, Evidence Audit és Data Quality Guardian:** ellenőrzi a kapcsolatok, források és adatok követhetőségét/minőségét.
- **Human review:** kontrollt ad a következtetések és ajánlások elfogadása felett.
- **CRM, tasks, email, lifecycle:** az elfogadott ajánlások utáni ügyfélfolyamatot támogatja.
- **Outcome learning és benchmark:** később visszaméri, hogy az ajánlások mennyire bizonyultak helyesnek.

A következő fejlesztés során ezeket kell a teljes kutatási és SaaS-ajánlási folyamatba összekötni; nem szabad a már meglévő kutatási vagy CRM-modulokat ok nélkül újraépíteni.

## 5. Helyes fejlesztési sorrend

| Sorrend | Fókusz | Elvárt eredmény |
|---|---|---|
| P0 | A meglévő kutatási kód és adatfolyam auditja | Pontos kép arról, mi működik és hol szakad meg a vállalati kutatás |
| P0 | Forrás- és dokumentumgyűjtés, feldolgozás, deduplikáció | Mély, visszakereshető, friss vállalati dossier |
| P0 | Probléma- és igényfeltárás | Bizonyítékokkal alátámasztott vállalati pain/need profil |
| P0 | SaaS-alternatívák és optimális illesztés | Magyarázható, vállalatspecifikus SaaS-ajánlás |
| P1 | Evidence quality, ellentmondások, Data Quality Guardian | Megbízhatóbb és auditálhatóbb döntési alap |
| P1 | Cross-company pattern intelligence és kutatási prioritás | Több cégnél visszatérő problémák és jobb kutatási sorrend |
| P2 | CRM/outcome feedback és benchmark | A korábbi ajánlások üzleti eredményének visszamérése |

## 6. Első következő projekt – nem CRM-modul

**JARVIS Company Intelligence Vertical Slice Audit.**

Első lépésként a repository meglévő kódját kell végigkövetni egyetlen vállalat teljes kutatási útján:

1. Hogyan találja meg és azonosítja a céget?
2. Milyen keresési/provider forrásokat használ, és milyen dokumentumokat tud összegyűjteni?
3. Hogyan tölti le/olvassa ki, normalizálja és deduplikálja az anyagokat?
4. Milyen strukturált dossier, snapshot és állításszintű evidence keletkezik?
5. Hogyan tárja fel a cég problémáit és különíti el a tényeket a hipotézisektől?
6. Hogyan lesz a problémából SaaS-alternatíva, összehasonlítás és végső ajánlás?
7. Hol hiányzik összekötés, adatmező, teszt, minőségi kapu vagy magyarázat?

**Sikerfeltétel:** egy kiválasztott vállalatról a JARVIS olyan visszakövethető kutatási és ajánlási csomagot tudjon készíteni, amelyből egy ember megérti a vállalatot, látja a bizonyítékokat és az ellenérveket, és meg tudja ítélni, miért az adott SaaS-szolgáltatás a legjobb választás.

## 7. Biztonsági és CI-szabályok

- Először kód- és tesztalapú audit, majd célzott implementáció és teljes GitHub CI.
- A CI csak a tesztkörnyezetet igazolja; production E2E-nek nem nevezhető.
- Production migráció, adatírás, deploy, worker/scheduler aktiválás, Auth provisioning és outbound e-mail továbbra is külön jóváhagyást igényel.
- PR #48 nyitott és merge nélkül marad; PR #49 továbbra is stacked draft, amíg az alap PR és a CI kapui nem rendeződnek.
- A hosting továbbra sincs napirenden.
- Minden ajánlás legyen forrásolt és magyarázható; a bizonytalan következtetést hipotézisként kell jelölni.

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
