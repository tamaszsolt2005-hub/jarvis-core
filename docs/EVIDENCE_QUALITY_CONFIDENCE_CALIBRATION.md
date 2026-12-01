# Evidence Quality & Confidence Calibration

**Dátum:** 2026-12-01  
**Állapot:** első, read-only implementáció elkészült; CI-ellenőrzés folyamatban  
**Branch:** `fix/global-research-rpc-auth-client`  
**Biztonsági modell:** nincs adatbázis-írás, automatikus score-módosítás vagy outreach.

## Cél

A JARVIS tegye átláthatóvá:
1. a forrásbizonyítékok metaadat-minőségét és frissességét;
2. a leadhez kapcsolt, egymástól független forrástartományok számát;
3. azt, hogy a korábban magas/közepes/alacsony bizonyosságúnak jelölt kutatások milyen CRM-kimenetekkel jártak együtt;
4. hogy egy forrástartományhoz kapcsolt leadek későbbi CRM-eredményei mit mutatnak – kizárólag elegendő minta esetén.

## Implementáció

- `evidence_quality_calibration.py`: determinisztikus, tiszta függvények; nincs Supabase kliens és nincs hálózati hívás.
- `daily_briefing.py`: a meglévő napi briefing külön „Evidence Quality & Confidence Calibration” szakaszában jeleníti meg a riportot.
- `tests/test_evidence_quality_calibration.py`: frissesség, metaadat-teljesség, dátum nélküli/jövőbeli forrás, confidence-bucket kalibráció, kis minták, forráskimenetek és hibás paraméterek tesztjei.
- `tests/test_daily_briefing.py`: briefing integrációs teszt.

## Pontozási dimenziók

A jelenlegi, magyarázható metadata score három egyenlő súlyú részből áll:
- **Frissesség:** observed_at alapján 30 napig 100, 90 napig 80, 180 napig 60, 365 napig 35, ennél régebben 15. Hiányzó, hibás vagy jövőbeli dátum 0.
- **Proveniencia teljessége:** source_kind, entity_type, entity_id, snapshot_id, observed_at és captured_at mezők megléte.
- **Kivonat teljessége:** excerpt hossza alapján egyszerű teljességi heurisztika.

Ez a pontszám **nem igazságérték, nem kiadói megbízhatósági rangsor és nem valószínűség**. A tartalmi állítások helyességét nem lehet pusztán URL-ből vagy excerpt-hosszból megállapítani.

## Outcome-alapú kalibráció

- A meglévő CRM Outcome Learning pozitív/negatív címkéit használja.
- Csak pozitív/negatív, nem ellentmondásos döntési eredményeket számol.
- A high/medium/low confidence kategóriák megfigyelt pozitív arányát mutatja.
- Forrástartományonként a kapcsolt leadek későbbi pozitív/negatív CRM-eredményeit összesíti.
- Legalább 3 döntési eset szükséges egy csoport megjelenítéséhez kalibrálhatóként.
- A forrás-domain kimenete **kapcsolt üzleti eredmény**, nem bizonyíték arra, hogy maga a domain igazat ír vagy okozta a konverziót.

## Korlátok és következő iteráció

A 2026-12-01-i korábbi production read-only auditban az `intelligence_evidence`, strukturált research, CRM lifecycle és task táblákban nem volt érdemi tanulási minta. Emiatt az éles kalibráció jelenleg nem bizonyítható. A napi briefing helyesen jelzi az üres mintát, és nem gyárt nullából következtetést.

Későbbi iterációk – valós adatok megjelenése után:
1. forráselsődlegesség és kiadói típus kézi validált taxonómiája;
2. állításonkénti, egymástól független megerősítés és ellentmondás detektálása;
3. emberi tényellenőrzési címkék és időbeli visszamérés;
4. Brier score / reliability diagram csak megfelelő számú, valóban valószínűségként értelmezett predikció esetén;
5. domain-outcome elemzés torzításainak kontrollja (iparág, leadmix, ajánlás, mintavétel).

## Biztonsági korlátok

- Read-only; nem ír adatbázisba.
- Nem változtatja meg a confidence-ot, lead score-t vagy source reputation-t.
- Nem indít kutatást, workert, schedulert vagy e-mailt.
- Kis minta esetén nem következtet.
- Nem tekinti a no-response eredményt negatívnak.
- Nem állít production-validációt a CI eredményeiből.
