> **FELÜLÍRÓ TERMÉKDEFINÍCIÓ – 2026-12-01:** a JARVIS elsődleges célja nem a CRM vagy az általános ügyfélszerzés, hanem az interneten felkutatott vállalatok mély, forrásolt feltérképezése, a releváns dokumentumok és üzleti információk összegyűjtése, a vállalati problémák feltárása, majd az adott cég számára legoptimálisabb SaaS-szolgáltatás bizonyítékokon alapuló kiválasztása és indoklása. A CRM, outreach, task, lifecycle és outcome-learning ezt a központi kutatási és ajánlási folyamatot támogatja. A részletes, elsődleges definíció: [JARVIS központi termékdefiníció](JARVIS_CORE_PRODUCT_DEFINITION.md). Az alábbi korábbi roadmap-bejegyzéseket ennek megfelelően kell értelmezni; ahol más prioritás látszik, ez a definíció az irányadó.

# JARVIS – Funkciónkénti CI-elfogadás és későbbi éles tesztelés

Dátum: 2026-12-01

## Termékcél, amelyhez a CI-elfogadás igazodik

A funkciók elfogadása a JARVIS központi feladatát szolgálja: egy interneten megtalált vállalat mély, forrásolt kutatását, a releváns dokumentumok feldolgozását, az üzleti problémák feltárását és a vállalat számára legjobb SaaS-szolgáltatás bizonyítékokon alapuló kiválasztását. A CRM/outreach és outcome-learning támogató, későbbi réteg. A teljes termékdefiníció és az elfogadási kritériumok: [JARVIS_CORE_PRODUCT_DEFINITION.md](JARVIS_CORE_PRODUCT_DEFINITION.md).

## Alapelv
A fejlesztés jelenlegi szakaszában minden új funkciót kód és automatizált CI-tesztek alapján validálunk. Egy funkció akkor dokumentálható kód szerint elfogadottként, ha a célzott tesztjei és a teljes kötelező CI zöld ugyanazon commiton. Ekkor rögzítjük a commitot, a CI-futást, a tesztelt viselkedést és a fennmaradó korlátokat.

Nem végzünk minden funkcióhoz külön éles tesztet ebben a szakaszban. Miután az összes tervezett funkció elkészült és kód szerint elfogadott, külön éles tesztelési és rollout-szakasz következik. Azt külön jóváhagyás, kontrollált tesztterv, migrációs és jogosultsági review, valamint valós adatokon végzett smoke/E2E ellenőrzés vezeti.

## CI-elfogadási bizonyíték
- PR #48: https://github.com/tamaszsolt2005-hub/jarvis-core/pull/48 (OPEN, NOT MERGED)
- HEAD: `22bf20f4ab3871b9d9287299e275234ee622d981`
- CI: https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46624510575 – SUCCESS
- Sikeres jobok: `test`, `company-research-postgres-integration`, `backup-restore-integration`.
- Ugyanezen commit CodeQL és dependency vulnerability audit: SUCCESS.
- Ez izolált CI-ellenőrzés, nem production E2E és nem deploy/migrációs jóváhagyás.

## A három elkészült intelligenciafunkció

### 1. CRM Outcome Learning
Read-only, determinisztikus elemzés a CRM lifecycle, outcome-measurement taskok, kutatási jelzések és ajánlási szakaszok összekapcsolására. A pozitív/negatív döntési eredmények elkülönülnek a „responded” és „no response” állapotoktól; ellentmondó terminális jelek kizáródnak; kis mintából nem készül következtetés. Kód/CI: elfogadott. Production outcome-validáció: későbbi szakasz, mert a jelenleg ellenőrzött production lifecycle és task táblák üresek.

### 2. Evidence Quality & Confidence Calibration
Read-only riport a bizonyítékok frissességéről, provenance- és excerpt-teljességéről, illetve a megfelelő mintaméret esetén megfigyelt emberi döntési/outcome eredményekről. A metadata-minőség nem azonos a forrás igazságértékével; automatikus score- vagy confidence-módosítás nincs. Kód/CI: elfogadott. Production kalibráció: későbbi szakasz, mert nincs éles evidence-adat.

### 3. Opportunity Evidence Audit
Read-only, determinisztikus audit az opportunity–pattern–company/pain–evidence–assessment láncról. Jelzi az explicit ellentmondásokat, a hiányzó kapcsolatokat és a score-dimenziók bizonyítékhiányát. A „nincs rögzített ellenbizonyíték” nem jelenti azt, hogy nincs ellenbizonyíték; a riport nem szemantikai igazságbizonyítás. Kód/CI: elfogadott. Production adatú validáció: későbbi szakasz, mert nincs éles opportunity rekord.

## Következő lépések minden új funkciónál
1. Implementáció és célzott unit/integrációs/regressziós tesztek.
2. Teljes CI és releváns security/migration/backup-restore ellenőrzések.
3. Hibák javítása, CI újrafuttatása az új HEAD-en.
4. Zöld eredmény után dokumentáció: státusz, commit, CI link, tesztlefedettség és korlátok.
5. Következő funkció.
6. Minden funkció elkészülte után külön production tesztelési és rollout-terv.

## Későbbi éles tesztelés – külön gate
Az éles tesztelési szakaszban funkciónként ellenőrizni kell a valós Auth/RBAC útvonalakat, RPC-ket, migrációkat, adatkapcsolatokat, read-only riportokat és a valós CRM/outcome/evidence/opportunity láncot. A production adatok tesztadatként nem használhatók; kontrollált, jóváhagyott üzleti rekordok és tesztforgatókönyvek szükségesek. Éles DDL/DML, migráció, deploy, Auth provisioning vagy automatizálás csak külön kifejezett jóváhagyással végezhető.

## Változatlan korlátok
- PR #48 nyitva és merge nélkül marad.
- Nincs production migráció vagy deploy ebben a dokumentációs/CI fázisban.
- Nincs Auth user létrehozás, worker/scheduler aktiválás, e-mailküldés vagy hosting változtatás.
- CI zöld eredményét nem szabad production E2E sikernek nevezni.
