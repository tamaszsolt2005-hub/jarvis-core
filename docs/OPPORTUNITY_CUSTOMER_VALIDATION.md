> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

# Opportunity customer validation – üzleti bizonyíték és pilot-folyamat

**Munkacsomag:** `JARVIS-P1-005-VALIDATION-001`  
**Státusz:** specifikáció / előkészítés; implementáció és valós ügyfélbizonyíték még nincs  
**Alap:** Opportunity Discovery E2E PR #40; ez a dokumentum annak folytató ága, nem production változtatás.

## 1. Mi hiányzik a jelenlegi rendszerből?

Az Opportunity Engine jelenleg forrásolt cégprobléma-hipotézisekből klaszterez mintázatot, emberi review-val shortlistel SaaS-jelöltet, majd forrásokra támaszkodó evaluator előnézetet és külön jóváhagyott assessmentet készít.

Ez technikai és desk-research bizonyíték. Nem igazolja, hogy:
- a célcég valóban átéli és prioritásként kezeli a problémát;
- a beszélgető fél vásárló vagy költségkeret-felelős;
- a cég meghatározott árat elfogadna;
- a pilotot ténylegesen elindította, használta vagy kifizette.

A jelenlegi `willingness_to_pay` dimenzió a `business_pain_hypotheses.evidence` URL/kivonat rekordjaira hivatkozik. Ez nem alkalmas a közvetlen ügyfélbeszélgetés és az árra adott konkrét reakció megbízható elkülönítésére. A jelenlegi score-t ezért nem szabad valós WTP-mérésnek nevezni.

## 2. Alapelv: külön bizonyítékrétegek

Három külön réteget kell megtartani:

1. **Desk research:** nyilvános URL + idézett kivonat + megfigyelési idő; ez a jelenlegi intelligence evidence.
2. **Customer validation:** ember által rögzített, konkrét ügyfélbeszélgetésből vagy kereskedelmi jelből származó esemény; nem nyilvános webes forrás.
3. **Pilot / kereskedelmi eredmény:** ténylegesen megkezdett vagy befejezett pilot, ajánlat, elfogadott ár, megrendelés vagy fizetés.

A három réteg nem vonható össze egyetlen confidence vagy score mezőbe. A modell nem hozhat létre interjút, WTP-jelet vagy pilot-eredményt.

## 3. Javasolt rögzítési modell

Az implementáció egy append-only `opportunity_customer_validation_events` eseménytáblát használjon. Egy rekord egy megfigyelhető esemény, nem egy szabadon szerkeszthető ügyfélprofil.

### Kötelező kapcsolatok és metaadatok

- `opportunity_id`: a shortlistelt SaaS-jelölt.
- `market_pattern_id`: a jelölthöz kapcsolt, validált mintázat; DB-ben egyezzen a jelölt tényleges mintázatával.
- `lead_id`: az eseményhez tartozó cég; csak olyan lead engedélyezett, amelynek source-backed pain rekordja a mintázathoz van kapcsolva.
- `event_type`: `discovery_interview`, `problem_confirmation`, `pricing_signal`, `pilot_proposed`, `pilot_started`, `pilot_completed`, `purchase_commitment`, `purchase_won`, `purchase_lost`.
- `observed_at`: az esemény tényleges időpontja; nem lehet a jövőben.
- `recorded_by`, `created_at`: kizárólag a szerver/auth context állíthatja be.
- `outcome`: `positive`, `mixed`, `negative`, `no_signal`; a semleges/hiányzó adat nem válik automatikusan negatívvá.

### Interjú- és problémaadatok

- `role_category`: `end_user`, `manager`, `budget_owner`, `procurement`, `other`, `unknown`.
- `problem_frequency`: `daily`, `weekly`, `monthly`, `rarely`, `unknown`.
- `current_workaround`: rövid, személyes adatot nem tartalmazó leírás.
- `impact_summary`: számszerűsíthető idő-, költség-, bevétel- vagy kockázati hatás; a mértékegységet is rögzíteni kell.
- `evidence_summary`: 5–2000 karakteres, redaktált, tényközlő összefoglaló; nyers transcript és személyes adat nem tárolható.
- `consent_basis`: `explicit_consent`, `business_context_no_quote`, `not_confirmed`. Ha a hozzájárulás nem igazolt, csak minimális, nem idézetszerű összefoglaló rögzíthető; ne tároljunk hangfelvételt vagy teljes beszélgetést.

### WTP / árazási jel

- `pricing_signal`: `none`, `verbal_interest`, `budget_confirmed`, `price_accepted`, `paid_pilot`, `purchase_order`, `paid_customer`, `price_rejected`.
- `price_amount`, `price_currency`, `price_period`: csak konkrét árjel esetén; currency ISO-4217, period például `one_time`, `monthly`, `annual`, `per_seat_month`.
- `budget_confirmed` nem jelent vásárlási ígéretet; a `verbal_interest` önmagában nem WTP-validáció.
- Pénzösszeg, pénznem és időszak hiányos vagy egymásnak ellentmondó megadását a DB és Python validátor utasítsa el.

### Pilot-eredmény

- `pilot_status`: `not_applicable`, `proposed`, `agreed`, `active`, `completed`, `cancelled`.
- `pilot_start_at`, `pilot_end_at`, `success_metric`, `baseline_value`, `target_value`, `observed_value`, `continuation_decision`.
- `continuation_decision`: `not_decided`, `continue_paid`, `continue_unpaid`, `revise_scope`, `stop`.
- `pilot_started` csak legalább jóváhagyott scope, felelős és kezdőnap mellett rögzíthető; `pilot_completed` eredmény és folytatási döntés nélkül nem tekinthető lezártnak.
- Fizetett pilot csak valós, rögzített fizetési jel esetén jelölhető; ajánlat vagy szóbeli érdeklődés nem azonos a bevétellel.

## 4. Bizonyíték-erősség – nem pontszám

A dashboard külön jelenítse meg a jel erősségét, de ezt ne számítsa automatikusan az Opportunity Score-ba:

| Szint | Jel | Mit bizonyít? |
|---|---|---|
| 0 | nincs / no signal | Nincs használható WTP-bizonyíték |
| 1 | verbal interest | Érdeklődés, de nem ár- vagy költségkeret-vállalás |
| 2 | budget confirmed | A költségkeret létezését megerősítették |
| 3 | price accepted | Konkrét árat elfogadhatónak jeleztek; még nem vásárlás |
| 4 | paid pilot / purchase order | Dokumentált kereskedelmi elköteleződés |
| 5 | paid customer | Tényleges fizetés rögzítve |

Ez leíró érettségi skála, nem automatikus valószínűség és nem helyettesíti a bizonyítékot. A dashboard az eseményszámot és a különböző cégek számát is mutassa; ugyanazon cégtől származó több esemény nem számíthat több független ügyfélnek.

## 5. Javasolt kísérleti kapuk

Ezek kezdeti, ember által felülvizsgálható döntési kritériumok; implementáció előtt az üzleti tulajdonosnak el kell fogadnia vagy módosítania őket.

1. **Discovery interjú:** 5–10 célcég, legalább 5 befejezett interjú. Az interjúkban a probléma gyakorisága, jelenlegi workaround, mérhető hatás, döntési szerep és a jelenlegi alternatíva rögzítendő.
2. **Probléma-validáció:** legalább 3 egymástól független cég erősítse meg, hogy a probléma ténylegesen fennáll; legalább 2 cégnél legyen számszerűsített hatás vagy konkrét workaround.
3. **WTP-validáció:** legalább 2 független cég adjon konkrét, rögzített árra vagy költségkeretre vonatkozó jelet; legalább 1 konkrét ár elfogadás vagy dokumentált pilot-ajánlatra adott válasz szükséges a fizetős pilot döntéséhez. A „jól hangzik” típusú visszajelzés nem elég.
4. **Pilot-jóváhagyás:** legyen név nélküli szerepkörrel azonosított üzleti szponzor, írásos scope, kezdő/záró dátum, baseline és mérhető sikerkritérium, felelős és explicit admin/operator jóváhagyás.
5. **Pilot-lezárás:** az előre rögzített metrikák alapján tényleges eredmény, ügyfél-visszajelzés, fizetési státusz és folytatás/leállítás döntés kerüljön rögzítésre.

Ezek nem automatikus státuszváltások. A rendszer csak a bizonyítékokat gyűjti és összesíti; a mintázat validálása, shortlist, pilot indítása és üzleti döntés emberi jóváhagyás marad.

## 6. Jogosultság, adatvédelem és audit

- Minden írás kizárólag hitelesített admin/operator RPC-n keresztül történjen; reader csak olvashat.
- A szerepkör kizárólag `app_metadata.role` alapján ellenőrizhető; `user_metadata` nem használható jogosultsághoz.
- A rekordok append-only események legyenek; javítás új, korrekciós eseménnyel történjen, az eredeti rekord megőrzésével.
- A `recorded_by` mindig `auth.uid()`; kliens nem választhat másik audit szereplőt.
- Ne tároljunk személynevet, e-mail címet, telefonszámot, nyers interjúleiratot vagy hangfelvételt ebben a táblában.
- A lead/company kapcsolat csak a patternhez kapcsolt, source-backed cégproblémán keresztül engedélyezett.
- Elutasított vagy nem shortlistelt opportunity-ra nem rögzíthető üzleti validációs esemény.
- Minden eseményhez legyen idempotencia-kulcs a duplikált beküldés ellen.
- Nincs automatikus e-mail, ügyfélmegkeresés, provider-hívás, scheduler vagy production migráció.

## 7. Implementációs és CI tesztterv

### SQL / pgTAP – izolált PostgreSQL

- admin/operator pozitív írási utak; reader/anon tiltás; user_metadata admin spoof tiltás;
- opportunity/pattern/lead FK és kapcsolati integritás;
- nem shortlistelt vagy rejected jelölt tiltása;
- WTP ár/pénznem/időszak validáció, hiányos árkombinációk tiltása;
- pilot lifecycle mezők és státuszátmenetek ellenőrzése;
- append-only UPDATE/DELETE tiltás és korrekciós esemény;
- idempotencia és az audit actor `auth.uid()` eredete;
- legalább két cég vs. ugyanazon cég több eseménye külön számolása;
- teljes teszt rollback.

### Python

- típusos validátor és eseményséma;
- PII tiltó/normalizáló szabályok;
- WTP jelhierarchia és ármezők konzisztenciája;
- pilot státusz/mező validáció;
- duplikált idempotencia-kulcs;
- hiányzó adat soha nem alakul automatikusan negatív eredménnyé;
- az evaluator nem hívhat providert, nem írhat DB-t és nem emelhet státuszt.

### UI

- Opportunity Center új „Ügyfélvalidáció” nézete;
- események időrendben, cégszám és eseményszám elkülönítve;
- WTP-jel és pilot státusz látható, az Opportunity Score-tól elkülönítve;
- csak admin/operator számára elérhető rögzítési és korrekciós művelet;
- üres, hiba, jogosultság nélküli és hiányos bizonyíték állapotok tesztje.

## 8. Kiadási határ

Ez a dokumentum kizárólag a specifikációt rögzíti. A következő implementációs kör előtt:
1. az üzleti küszöbértékek és az adatmezők véglegesítése;
2. a migration létrehozása a Supabase CLI hivatalos `supabase migration new` parancsával;
3. izolált CI PostgreSQL-ben schema/RLS/pgTAP ellenőrzés;
4. Python és Streamlit UI tesztek;
5. CI/CodeQL/dependency audit;
6. dokumentáció és PR frissítése.

Production adatbázis, production migráció, éles ügyféladat, valódi interjú, valódi ár- vagy pilotállítás ebben a munkacsomagban nincs.
