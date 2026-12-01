# Opportunity Evidence Audit – teljes bizonyítéklánc

**Dátum:** 2026-12-01  
**Állapot:** read-only implementáció a PR #48 branch-en; CI-ellenőrzés folyamatban.  
**Kapcsolódó előző fejlesztés:** [Evidence Quality & Confidence Calibration](EVIDENCE_QUALITY_CONFIDENCE_CALIBRATION.md) változatlanul megmaradt és továbbra is a napi briefing része.

## Mit lát minden üzleti lehetőségnél?

Az audit minden `saas_opportunities` rekordhoz felépíti az explicit, adatbázisból származó láncot:

1. SaaS opportunity
2. Market problem pattern
3. Kapcsolt vállalat
4. Cégdosszié-pillanatkép, ha a pain rekord hivatkozik rá
5. Business pain hypothesis
6. Forrásbizonyítékok (URL, excerpt, megfigyelés dátuma, supporting/contradicting/context típus)
7. Legutóbbi ember által jóváhagyott, append-only opportunity assessment
8. Hat pontozási dimenzió bizonyíték-lefedettsége

## Ellentmondások

Külön jelzi:
- explicit `contradicting` bizonyíték;
- elutasított, de továbbra is a patternhez kapcsolt pain;
- assessment-bizonyíték, amely a lehetőség patternjéhez nem kapcsolt painre mutat;
- a pontozási dimenzióhoz rögzített ellenbizonyíték.

Nem végez automatikus szemantikai igazságvizsgálatot. Ha nincs rögzített ellenbizonyíték, azt **ellenbizonyíték-vizsgálati hiányként** jelzi, nem úgy, mintha bizonyítaná az ellentmondások hiányát.

## Hiányzó információk

Jelzi többek között:
- hiányzó pattern vagy vállalati pain kapcsolat;
- hiányzó vagy nem elérhető cégdosszié-pillanatkép;
- hiányzó forrásbizonyíték;
- két külön vállalatból származó alátámasztás hiánya;
- nem validált market pattern;
- hiányzó jóváhagyott assessment;
- hiányzó bizonyíték a probléma, üzleti érték, fizetési hajlandóság, megvalósíthatóság, újrahasznosíthatóság vagy kockázat pontozási dimenziójához.

## Integráció

- `opportunity_evidence_audit.py`: determinisztikus, read-only audit logika.
- `daily_briefing.py`: minden lekért opportunity saját láncát, bizonyítékait, explicit ellentmondásait és hiányait megjeleníti.
- `tests/test_opportunity_evidence_audit.py`: 7 célzott teszt.
- `tests/test_daily_briefing.py`: napi briefing integrációs teszt.

## Az előző Evidence Quality fejlesztés megőrzése

A napi briefing továbbra is tartalmazza az **Evidence Quality & Confidence Calibration** részt:
- forrásfrissesség és metaadat-teljesség;
- forrásdiverzitás;
- CRM-eredményekkel összevetett confidence-bucket kalibráció;
- minimum 3 pozitív/negatív döntési minta;
- nincs automatikus confidence-, reputation- vagy lead-score módosítás.

A két fejlesztés kiegészíti egymást: az Evidence Quality a forrás-metaadatok minőségét és a korábbi előrejelzések kimenetét vizsgálja; az Opportunity Evidence Audit az egyes üzleti lehetőségek konkrét bizonyítékláncát, ellentmondásait és hiányait teszi áttekinthetővé.

## Korlátok és biztonság

- Csak meglévő, explicit adatbázis-kapcsolatokat használ; nem gyárt gráféleket.
- Az adatbázisból hiányzó tábla vagy lekérdezési hiba nem minősül nulla lehetőségnek; a briefing hibát jelez.
- A lekérdezések korlátozott rekordmennyiséggel dolgoznak (250 opportunity, 500 pattern, 2 000 pain/link/snapshot, 1 000 assessment).
- Nincs DDL, migráció, production adatírás, pontszám-módosítás, új kutatás, worker/scheduler aktiválás vagy outreach.
- A teljes production üzleti validációhoz valódi opportunity, pain, evidence és approved assessment rekordok szükségesek.
