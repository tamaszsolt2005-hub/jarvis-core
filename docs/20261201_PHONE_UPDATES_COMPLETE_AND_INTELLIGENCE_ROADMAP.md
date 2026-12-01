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

## 2. Fejlesztési alapelv: ne új funkció, hanem jobb döntési rendszer

A roadmap és a jelenlegi dokumentáció alapján JARVIS már rendelkezik a fő építőelemekkel:

- grounded cégkutatás és forrásolt dossier/snapshot;
- pain hypothesis és több vállalaton átívelő market pattern;
- SaaS opportunity jelölt és bizonyítékhoz kötött, többdimenziós értékelés;
- Intelligence Evidence és származtatott Intelligence Graph;
- explicit emberi jóváhagyás, append-only audit;
- Task approval, CRM lifecycle, bejövő válasz események és outcome-rögzítés;
- kutatási worker queue, lease, retry, dead-letter, budget reservation és pause control.

Ezért a következő szakasz elsődleges célja nem új dashboard, új CRUD vagy új automatizmus hozzáadása. A cél a meglévő adatok, döntések és visszajelzések összekapcsolása úgy, hogy JARVIS pontosabban tudja megítélni: **mit érdemes kutatni, melyik bizonyíték megbízható, melyik probléma ismétlődik több cégnél, és melyik korábbi ajánlás vezetett tényleges üzleti eredményhez.**

## 3. Javasolt intelligencia-fejlesztési irányok

### I. Zárt tanulási hurok a CRM outcome-okból

**Miért:** a CRM már rögzíti a státuszokat, interakciókat, válaszokat, task outcome-okat és az emberi döntéseket. Ezek jelenleg főként operatív előzmények; a dokumentáció nem igazol teljes, mérhető visszacsatolást a kutatási és scoring döntésekbe.

**Irány:** a meglévő append-only eseményekből készüljön elemzési réteg, amely megmutatja, milyen lead-jellemzők, problémahipotézisek, forrástípusok és ajánlási indokok jártak együtt válasszal, minősítéssel, ajánlattal, pilottal, ügyféllé válással vagy elvesztéssel.

**Első eredmény:** magyarázható outcome-elemzés és scoring-kalibrációs riport. Ne módosítsa automatikusan a lead státuszát, pontszámát vagy ügyfélkapcsolati folyamatát.

### II. Evidence quality és confidence kalibráció

**Miért:** a rendszer már megkövetel forrásbizonyítékot és rationale-t, de a következő szint az, hogy a bizonyítékok minősége következetesen mérhető legyen.

**Irány:** egységes értékelési szabályok a forrás hitelességére, elsődlegességére, frissességére, függetlenségére, konkrétságára és az állítással való egyezésére. A confidence ne pusztán modell által adott szám legyen: a korábbi emberi validációk és későbbi CRM outcome-ok alapján mérjük, hogy a becsült bizonyosság mennyire volt helyes.

**Első eredmény:** evidence-quality scorecard és kalibrációs riport, amely láthatóvá teszi a bizonytalan, elavult vagy egymást másoló forrásokra épülő állításokat.

### III. Cross-company pattern intelligence mélyítése

**Miért:** a pattern discovery és SaaS candidate út már létezik. A további érték a mintázatok pontosságának és üzleti relevanciájának javítása, nem újabb jelöltlista.

**Irány:** a hasonló pain-ek összevonásánál különüljön el a valódi közös probléma a felszíni kulcsszó-egyezéstől. A rendszer vegye figyelembe az iparági kontextust, a probléma kiváltó okát, a vevői szerepkört, a gyakoriságot, a költséghatást, a workaroundot és a bizonyítékok függetlenségét. Kövesse a mintázat időbeli erősödését vagy gyengülését is.

**Első eredmény:** rangsorolt, magyarázható pattern review queue, amely megmutatja, miért tekint egy problémát több cégnél közösnek, mi cáfolja, és mi hiányzik a validáláshoz.

### IV. Kutatási prioritás és erőforrás-allokáció

**Miért:** a worker és budget mechanizmus már megvan, a scheduler szándékosan inaktív, a Gemini kvóta pedig valós korlát. A rendszernek nem több kutatást, hanem jobb kutatási sorrendet kell választania.

**Irány:** a következő kutatási feladat prioritását a várható információérték, az üzleti relevancia, az adat elavultsága, a bizonyítékhiány, a korábbi találati minőség, a várható költség és a napi keret alapján becsülje. A döntés legyen auditálható és ember által felülbírálható. A költségkeret és provider hard limit maradjon fail-closed.

**Első eredmény:** kutatási prioritási javaslat és „miért most ezt kutassuk?” indoklás, automatikus worker/scheduler aktiválás nélkül.

### V. Intelligence Graph mint konzisztencia- és magyarázhatósági réteg

**Miért:** az Intelligence Graph már létezik, és a dokumentáció rögzíti, hogy a modell által kitalált kapcsolat nem válhat automatikusan igazolt ténnyé.

**Irány:** a gráf ne pusztán vizualizáció legyen, hanem a Lead → Evidence → Pain → Pattern → Opportunity → Assessment → CRM outcome kapcsolatok visszakövethető konzisztencia-rétege. Minden élhez legyen forrás, eredet, időbeliség és ellenőrzött státusz. Az ellentmondásokat és hiányzó kapcsolatokat jelölje, ne töltse ki feltételezéssel.

**Első eredmény:** provenance/contradiction audit és döntési magyarázat egy-egy opportunity teljes bizonyítékláncára.

### VI. Emberi döntésekből épülő értékelési benchmark

**Miért:** a rendszerben már van explicit approval és append-only assessment history. Ezekből kialakítható egy stabil minőségi mérce a modellek és promptok összehasonlítására.

**Irány:** a korábbi elfogadott/elutasított értékelések, indoklások és későbbi üzleti outcome-ok alapján verziózott, determinisztikus benchmark készüljön. Új modell- vagy promptverzió csak ezen mérhető össze a korábbi változattal. A benchmark adatai ne legyenek automatikusan visszaírva production üzleti rekordokba.

**Első eredmény:** offline evaluation suite, amely mérheti a relevanciát, bizonyítékfegyelmet, téves pozitív arányt, pattern pontosságot és confidence kalibrációt.

## 4. Javasolt sorrend

| Sorrend | Irány | Miért ezzel kezdjük? | Kimenet |
|---|---|---|---|
| 1 | CRM outcome feedback loop | Már létező eseményadatokra épül | Outcome-elemzés |
| 2 | Evidence quality és confidence | Minden későbbi döntés alapja | Evidence scorecard |
| 3 | Pattern intelligence | A meglévő opportunity pipeline értékét növeli | Magyarázható pattern review |
| 4 | Offline benchmark | Objektívvé teszi a javulást | Verziózott evaluation |
| 5 | Kutatási prioritás | Csökkenti a pazarló kutatást és kvótakockázatot | Auditálható prioritási javaslat |
| 6 | Intelligence Graph konzisztencia | Összeköti és ellenőrzi a teljes döntési láncot | Provenance/contradiction audit |

## 5. Javasolt első következő projekt

**JARVIS Intelligence Feedback Loop – Outcome → Evidence → Pattern → Scoring kalibráció.**

Első lépésként nem új funkciót implementálnék, hanem a meglévő adatmodellek és események read-only feltérképezését:

1. CRM lifecycle és inbound reply események, task outcome-ok és opportunity assessment history mezőinek katalógusa.
2. Annak meghatározása, mely esemény tekinthető megbízható pozitív, negatív vagy még nem eldönthető outcome-nak.
3. A lead/pain/pattern/opportunity rekordok és evidence források összekapcsolhatóságának vizsgálata.
4. Adatminőségi és mintanagyság-korlátok meghatározása; kevés adatból ne tanuljon túl.
5. Read-only riport és offline benchmark terv.
6. Csak az eredmények és a tesztelési stratégia review-ja után következhet bármilyen kódmódosítás.

**Sikerfeltétel:** JARVIS képes legyen megmagyarázni, mely korábbi bizonyítékok és döntések alapján ajánl valamit, a későbbi üzleti eredmények mennyire támasztották alá az ajánlást, és milyen bizonytalanság maradt. Nem cél az önálló, emberi kontroll nélküli döntéshozatal.

## 6. Változatlan biztonsági és működési korlátok

- A PR #48 és PR #33 nyitva marad; merge csak külön jóváhagyással.
- Production migráció, deploy, worker/scheduler aktiválás és outbound email nem része ennek a dokumentációs lezárásnak.
- Éles adatbázis nem használható kísérleti vagy tesztadatokhoz.
- Első körben read-only elemzés és izolált CI tesztelés; production írás csak külön, célzott engedéllyel.
- Minden modell által generált állítás hipotézis marad, amíg forrás vagy emberi validáció nem támasztja alá.
- Az automatizált ajánlás nem jelent automatikus végrehajtást.
- A rendszernek a bizonytalanságot, hiányzó adatot és ellentmondást láthatóvá kell tennie, nem elrejtenie.

## 7. Döntési összefoglaló

A telefonról irányított frissítési munkacsomag lezárult. A következő fejlesztési szakasz fókusza a meglévő JARVIS-rendszerek intelligenciájának növelése: visszacsatolás, bizonyítékminőség, mintázatfelismerés, kalibrált scoring, kutatási prioritás és teljes döntési provenance.

**Első ajánlott munka:** a CRM outcome feedback loop read-only adat- és eseményauditja. Ez adja a legjobb alapot ahhoz, hogy JARVIS ne csak kutasson és javasoljon, hanem a korábbi ajánlások tényleges eredményeiből mérhetően jobb következő döntéseket hozzon.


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
