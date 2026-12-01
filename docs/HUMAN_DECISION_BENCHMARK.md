> **Point-in-time prediction snapshots – 2026-12-01:** a review-event trigger migration now captures the current Lead research priority + source snapshot, market-pattern confidence/evidence coverage, or SaaS-opportunity weighted score + six dimensions at the exact review transaction. Existing RPC signatures stay unchanged; old rows and nonterminal events remain NULL. Later CRM outcomes are linked only to the latest Lead snapshot captured no later than the outcome timestamp. Raw ranking scores are evaluated with ROC AUC/average precision; they are never mislabeled as calibrated probabilities. Brier/ECE are shown only for explicit probability fields. Migration: `20261201010000_capture_human_decision_prediction_snapshots.sql`; pgTAP coverage added. Repo/CI only; not applied to production.

# Human Decision Benchmark – emberi döntések és későbbi üzleti eredmények

**Állapot:** első, offline és read-only benchmark motor a PR #48 branch-en.  
**Integráció:** napi JARVIS briefing.  
**Kapcsolódó korábbi fejlesztések:** [CRM Outcome Learning](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md), [Evidence Quality & Confidence Calibration](EVIDENCE_QUALITY_CONFIDENCE_CALIBRATION.md), [Opportunity Evidence Audit](OPPORTUNITY_EVIDENCE_AUDIT.md).

## Cél

A benchmark két külön kérdést mér, amelyeket nem szabad összemosni:

1. **Emberi döntés egyezése:** a döntés előtt rögzített modell-előrejelzés mennyire jelezte előre az emberi jóváhagyást/elutasítást, validálást vagy shortlistelést.
2. **Későbbi üzleti eredmény:** a döntés előtt rögzített modell-előrejelzés mennyire jelezte előre a későbbi pozitív/negatív CRM eredményt.

Az emberi döntés nem feltétlenül objektív igazság, a későbbi üzleti eredmény pedig nem azonos a döntési címkével. Külön riportoljuk őket.

## Mutatók

- Confusion matrix (TP/FP/TN/FN)
- Precision, recall, specificity, F1 és accuracy
- Brier score és expected calibration error
- Valószínűségi kalibrációs sávok
- Mintaelemszám és pozitív/negatív osztályarány
- Forrásonkénti review-lefedettség
- Kizárási okok: hiányzó pillanatkép, időben későbbi score, duplikáció, nem végleges döntés, ismeretlen/ellentmondó outcome és no-response

## Leakage-védelem és minta-korlátok

A benchmark kizárólag explicit \`prediction_snapshot\` objektumot fogad el, amely tartalmazza a modell score-ját/probability értékét és időbélyegét. A pillanatképnek a döntés/outcome előtt kell készülnie. A jelenlegi mutable score mezőket soha nem helyettesíti be történelmi előrejelzésként.

Minimum 10 értékelhető minta és legalább egy pozitív és egy negatív címke szükséges az értelmezésre jogosult státuszhoz. A minimum alatti mutatók leíró jellegűek, nem teljesítményállítások. A no-response semleges; ellentmondó CRM/task outcome kizárt.

## Jelenlegi adatmodell-korlát

A jelenlegi \`lead_review_events\`, \`market_pattern_review_events\` és \`saas_opportunity_review_events\` append-only táblák rögzítik a döntést, indoklást és időpontot, de nem tartalmaznak kötelező, pontozás előtti modell-pillanatképet. A CRM outcome riport jelenleg a lead aktuális kutatási adataiból számol score-t, nem történelmi döntés előtti snapshotból.

Ezért az első implementáció:
- összeszámolja a review eseményeket és a score-pillanatképpel értékelhető részt;
- nem használ mai score-t múltbeli döntés megmagyarázására;
- jelenlegi séma mellett helyesen jelezheti, hogy nincs még összevethető benchmark minta;
- későbbi, külön jóváhagyott adatmodell-fejlesztéshez előkészíti a mérőmotort.

## Biztonság

- Nincs modelltréning, automatikus súly- vagy score-módosítás.
- Nincs adatbázis-írás, migráció vagy production adatváltoztatás.
- Nincs outreach, task létrehozás vagy workflow indítás.
- A benchmark determinisztikus és reprodukálható; a forrásrekordokat nem módosítja.

## Tesztek

\`tests/test_human_decision_benchmark.py\` lefedi a metrikákat, időbeli leakage kizárást, hiányzó/naiv időbélyegeket, no-response és konfliktus kizárását, duplikációt, kis mintát és read-only működést. A napi briefing integrációs teszt ellenőrzi, hogy az előző CRM outcome, Evidence Quality és Opportunity Evidence Audit részek is megmaradnak.
