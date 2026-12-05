# JARVIS Business Validation Engine

## Cél és működés

A Business Validation Engine az Opportunity Engine által felismert piaci mintázatokból és
cégproblémákból szervezett, első kézből származó ügyfélvalidációs folyamatot készít.
A rendszer nem tekinti a desk research-et ügyfélbizonyítéknak, és nem állítja, hogy egy
ötlet validált pusztán AI-pontszám vagy webes említés alapján.

A folyamat egy közös JARVIS-munkaterületen működik. Nincs felhasználónkénti üzleti
adatelkülönítés, szerepkör-kezelés vagy több-bérlős modell.

## Elkészült elemek

- `business_validation_engine.py`: determinisztikus validációs terv, interjúminta,
  különböző cégek száma, ellentmondó bizonyíték, W0–W5 fizetési hajlandósági létra,
  pilot-kapu, blokkolók és következő lépések.
- `business_validation_dashboard.py`: hitelesített, közös munkaterületen működő
  adatfelviteli és riportfelület.
- Opportunity Center / **Ügyfélvalidáció** fül:
  - validációs ciklus létrehozása meglévő SaaS-lehetőség és piaci mintázat alapján;
  - anonimizált problémainterjú rögzítése meglévő CRM-céghez;
  - W0–W5 kereskedelmi jel rögzítése a szükséges bizonyítékokkal;
  - pilot-ajánlat rögzítése 1–3 KPI-val, dátumokkal, kizárásokkal és leállítási feltételekkel;
  - a mentett rekordokból számolt, ciklusonkénti validációs terv, blokkolók és következő lépések.
- `opportunity_customer_validation.py`: a meglévő interjú-, WTP- és pilot-bemeneti
  szerződések változatlanul érvényesek; a felület mentés előtt ezeket használja.
- A validációs rekordok append-only bizonyítékok. Nincs automatikus score-frissítés,
  automatikus jóváhagyás, ügyfélmegkeresés vagy e-mailküldés.
- A felület nem tárol felvételt; csak jegyzet-összefoglalót. Felvételhez külön,
  kifejezett hozzájárulás kellene, de a jelenlegi űrlap nem tölt fel felvételt.
- A pilot csak akkor kerülhet jóváhagyott állapotba, ha a belső és az ügyféloldali
  írásos jóváhagyás a rögzítéskor mindkettőnél igazolt.

## Adatbázis

A migrációk sorrendben:
1. `20261206100000_opportunity_business_validation.sql`
2. `20261206110000_align_business_validation_workspace_access.sql`
3. `20261206120000_validation_cycle_market_pattern_link.sql`

A négy adatstruktúra:
- `opportunity_validation_cycles`
- `opportunity_customer_interviews`
- `opportunity_commercial_signals`
- `opportunity_pilot_proposals`

Az authenticated munkamenet olvashat és új rekordot szúrhat be a közös munkaterületbe.
Az anon szerepkör nem kap hozzáférést. A bizonyítékrekordok frissítése/törlése tiltott.
A szolgáltatói jogosultság kizárólag szerveroldali marad.

## Értelmezési szabályok

- Az interjú csak akkor számít, ha megfelel a validációs szerződésnek.
- Az ellentmondó ügyféljelzések blokkolóként jelennek meg.
- W2: konkrét árra adott reakció; W3: tervezett/jóváhagyott keret és beszerzési lépés;
  W4: írásos vásárlási szándék; W5: fizetési és megrendelési bizonyíték.
- A pilot-kapu 1–3 mérhető KPI-t, időtartamot, scope-ot, kizárásokat,
  leállítási feltételeket és mindkét fél jóváhagyását követeli meg.
- A `validated` állapot csak a rögzített bizonyítékokra és a beállított mintaküszöbökre
  vonatkozik; nem piacméret- vagy bevételi előrejelzés.
- A riport az aktuálisan olvasható, korlátozott rekordkészletből készül; nem helyettesít
  külső piackutatást vagy jogi/pénzügyi ellenőrzést.

## Ellenőrzési állapot és hátralévő aktiválás

A kód és a felület a fejlesztési ágon össze van kötve, de ebben a körben nem történt
helyi futtatás vagy adatbázis-migráció. A következő, számítógépen elvégezhető lépés
az izolált helyi Supabase-en a három migráció sorrendi alkalmazása, majd a fókuszált
Python-tesztek és az Opportunity Center helyi megnyitása.

Nem történt hosted/production adatbázis-módosítás, külső provider-hívás,
valós ügyfélmegkeresés, e-mailküldés, CI workflow futtatás, PR merge vagy deploy.
