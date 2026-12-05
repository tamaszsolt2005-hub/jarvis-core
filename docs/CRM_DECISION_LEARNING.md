# JARVIS – CRM döntési tanulás és üzleti eredmény-visszacsatolás

**Állapot:** read-only motor és benchmark korábban elkészült; külön Analitika-panel most bekötve.  
**Fejlesztési ág:** `feat/multi-sender-email-accounts`  
**Hatókör:** CRM outcome besorolás, emberi döntési snapshotok, pontozási benchmark és magyarázható csoportelemzés.

## 1. Mit csinál?

A JARVIS a már rögzített emberi döntéseket és későbbi CRM-eredményeket kapcsolja össze. Nem a chatbeszélgetésekből találgat, hanem strukturált CRM-státuszokat, lezárt eredménymérési feladatokat és az emberi review pillanatában elmentett pontszámokat használ.

A fő komponensek:
- `crm_outcome_learning.py`: lead outcome osztályozás és összehasonlítható csoportok.
- `human_decision_benchmark.py`: a döntés előtti score-pillanatképek rangsorolási/kalibrációs benchmarkja.
- `supabase/migrations/20261201010000_capture_human_decision_prediction_snapshots.sql`: adatbázis-trigger által rögzített, változatlan score-pillanatkép a lead, market pattern és SaaS opportunity review eseményeknél.
- `daily_briefing.py`: napi vezetői jelentésben már korábban megjelenítette a CRM outcome, benchmark és evidence-quality visszacsatolást.
- `jarvis_analytics.py`: mostantól külön Analitika-panelen is megjeleníti ezeket az eredményeket.

## 2. Outcome kategóriák

| Kategória | Jelentés | Tanulási kezelés |
|---|---|---|
| Pozitív | Minősített, ajánlat, pilot, ügyfél vagy explicit pozitív lezárt mérés | Pozitív |
| Negatív | Elvesztett lead vagy explicit negatív lezárt mérés | Negatív |
| Engagement | Válasz/kapcsolatfelvétel, de még nincs üzleti eredmény | Külön, nem konverzió |
| No response | Nem érkezett válasz | Semleges, nem negatív |
| Unknown | Nincs megbízható eredményjel | Kizárva |
| Conflict | CRM és feladat eredménye ellentmond egymásnak | Kizárva és látható |

A rendszer az eredménymérési feladatok közül csak a lezárt, strukturált `[JARVIS_STAGE:outcome_measurement]` jelölésű feladatot veszi figyelembe. A szabad szövegű, nem egyértelmű megjegyzésekből nem következtet pozitív/negatív eredményre.

## 3. Csoportos elemzés

A CRM outcome motor a jelenlegi adatokból iparág, kutatási bizonyosság és korábbi belső ajánlási szakasz szerint csoportokat készít. A csoport csak akkor minősül tanulásra alkalmasnak, ha legalább 3 pozitív/negatív döntési esetet tartalmaz.

A csoportok pozitív aránya megfigyelt múltbeli arány, nem jövőbeli siker-valószínűség. Kis elemszámnál nem szabad üzleti következtetést levonni.

## 4. Emberi döntési benchmark

A review eseményekhez adatbázis-trigger rögzíti a döntés pillanatában érvényes score-t és a hozzá tartozó bizonyíték-metaadatokat. A későbbi CRM-outcome csak a kimenet időpontja előtt vagy azzal egy időben rögzített lead snapshothoz kapcsolható.

- ROC AUC és average precision: rangsorolási minőség.
- Brier score és ECE: csak külön, explicit kalibrált `probability` mező esetén.
- Eltérő pontozási családok nem kerülnek közösített metrikába.
- Legalább 10 minta és pozitív/negatív osztály is kell az értelmezhető benchmarkhoz.
- Jövőbeli score, hiányzó snapshot, no-response, ismeretlen vagy ellentmondó eredmény nem használható fel.

## 5. Analitika felület

Az Analitika oldal „Döntési tanulás” panelje megjeleníti:
- pozitív és negatív üzleti eredmények számát;
- válasz nélküli és ellentmondó esetek számát;
- összehasonlítható CRM-csoportokat és pozitív arányukat;
- review események és értékelhető score-pillanatképek számát;
- score-családonkénti ROC AUC és average precision mutatókat;
- a későbbi CRM-outcome benchmark mintanagyságát és pontszám-összehasonlítását.

A hiányzó adatforrás nem nulla értékként jelenik meg. A panel a meglévő adatbázis-jogosultságokat használja, korlátozott lekérdezési méretekkel, kizárólag olvasási műveletekkel.

## 6. Biztonsági és termékhatárok

- Nem történik automatikus modelltréning.
- Nem módosul automatikusan lead-, pattern- vagy opportunity-score.
- Nem változnak automatikusan a scoring súlyok vagy küszöbértékek.
- Nem indul automatikus e-mail vagy ügyfélkapcsolat.
- A JARVIS egyetlen közös munkaterület modellje változatlan.
- A CRM-státusz és az eredmény rögzítése ember által vezérelt.
- A jövőbeli scoring-kalibráció csak külön javaslatként jelenhet meg, és csak kifejezett emberi jóváhagyással válhat új scoring-verzióvá.

## 7. Ellenőrzési bizonyíték

Kapcsolódó tesztek:
- `tests/test_crm_outcome_learning.py`
- `tests/test_human_decision_benchmark.py`
- `tests/test_daily_briefing.py`
- `supabase/tests/lead_task_crm_outcome_e2e.test.sql`
- `supabase/tests/human_decision_prediction_snapshots.test.sql`

A jelen Analitika-panel bekötéséhez új célzott tesztek kerültek a `tests/test_jarvis_analytics.py` fájlba, amelyek ellenőrzik a review-pillanatkép és a későbbi CRM-outcome összekapcsolását, a read-only működést és a hiányzó adatforrások kezelését.

**Korlát:** a GitHub-kód és a tesztforrások megléte nem bizonyítja, hogy a panel az aktuális production adatbázisban aktív vagy hogy elegendő valós üzleti minta gyűlt össze. A teljes tesztkör és a tényleges UI vizuális elfogadása az új commiton külön ellenőrzendő.
