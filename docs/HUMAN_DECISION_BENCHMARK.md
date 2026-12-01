# Human Decision Benchmark – emberi döntések és későbbi üzleti eredmények

**Állapot:** implementálva a PR #48 branch-en; production migráció még nincs alkalmazva.  
**Integráció:** napi JARVIS briefing.  
**Kapcsolódó fejlesztések:** CRM Outcome Learning, Evidence Quality & Confidence Calibration, Opportunity Evidence Audit.

## Mit rögzítünk a döntés pillanatában?

Az új, additív migráció három review eseménytáblához ad nullable `prediction_snapshot` JSONB mezőt. Egy adatbázis-trigger a review RPC tranzakciójában, szerveroldalon állítja elő a pillanatképet; a kliens által küldött JSON-t nem fogadja el.

- **Lead:** legutóbbi kutatási snapshot azonosítója és időpontja, fit score, kutatási bizonyosság, forrásolt bizonyítékok száma, valamint az alkalmazás által használt 0–100 kutatási prioritás.
- **Market pattern:** confidence, állapot, forrásolt cégek és bizonyítékok száma.
- **SaaS opportunity:** súlyozott pontszám, mind a hat értékelési dimenzió, assessment confidence, indoklás és score-evidence.
- A snapshot tartalmazza a sémaverziót, entitástípust és a review esemény időpontját.
- A nem végleges események (discussion, disposition, under_review) és a régi események snapshotja NULL marad.

A meglévő review RPC-k paraméterei és visszatérési értékei nem változnak.

## Mit mér a benchmark?

Külön kezeli az emberi döntés előrejelzését és a későbbi üzleti eredményt.

- ROC AUC és average precision a pontszámok rangsorolási képességére.
- Pozitív és negatív esetek átlagos pontszáma.
- Confusion matrix, precision, recall, F1, Brier score és ECE kizárólag akkor, ha a snapshot külön, explicit kalibrált `probability` mezőt tartalmaz.
- A különböző score-családokat (lead, market pattern, opportunity) nem vonja össze egyetlen félrevezető mutatóvá.

A későbbi CRM-eredmény a legutóbbi olyan lead review snapshothoz kapcsolódik, amelynek rögzítési ideje nem későbbi az üzleti eredmény időpontjánál. A jövőben rögzített score soha nem kerülhet vissza egy korábbi eredményhez.

## Leakage-védelem és mintakorlátok

- Minimum 10 értékelhető minta és legalább egy pozitív és egy negatív címke szükséges az értelmezhető rangsorolási benchmarkhoz.
- A kalibrációs metrikákhoz ugyanez a minimum szükséges, de csak explicit probability mezővel.
- No-response semleges, nem negatív eredmény.
- Ellentmondó CRM/task outcome kizárt.
- Hiányzó vagy későbbi időbélyegű snapshot nem kerül be az értékelésbe.
- A jelenlegi mutable score mezőket soha nem használjuk múltbeli előrejelzés helyettesítésére.

## Biztonság és rollout

- A snapshot csak normál, ember által indított review RPC tranzakció részeként készül; nincs külön worker vagy automatikus döntés.
- A benchmark read-only; nem tanít modellt, nem módosít pontszámot, nem indít outreach-et.
- A migráció kizárólag a PR #48 branch-en van; production adatbázisra nem futott le.
- A régi rekordokat nem tölti vissza becsült adatokkal; azok snapshot nélküliek maradnak.

## Tesztek

- `supabase/tests/human_decision_prediction_snapshots.test.sql`: lead, market pattern és opportunity snapshot, időbélyeg, score-típus és belső trigger jogosultság.
- `tests/test_human_decision_benchmark.py`: rangsorolási metrikák, explicit probability kalibráció, későbbi CRM outcome hozzárendelése, időbeli leakage, no-response, konfliktus, duplikáció és kis minta.
- `tests/test_crm_outcome_learning.py`: CRM outcome időpontjának meghatározása.
- `tests/test_daily_briefing.py`: a korábbi CRM Outcome Learning, Evidence Quality és Opportunity Evidence Audit szekciók megőrzése.
