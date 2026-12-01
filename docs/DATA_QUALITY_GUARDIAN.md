# JARVIS Data Quality Guardian

## Cél és biztonsági szerződés

A Guardian a JARVIS üzleti adatainak konzisztenciáját ellenőrzi, és súlyosság szerint rendezett, visszakövethető jelzéseket készít. A modul kizárólag olvas: nem használ INSERT/UPDATE/DELETE/TRUNCATE műveletet, RPC-t, automatikus összevonást vagy javítást.

A Guardian nem minősít üzleti állítást igaznak vagy hamisnak. A forrásból származó támogató és ellentmondó evidence-jelölések együttélése emberi felülvizsgálati jelzés, nem automatikus döntés.

## Ellenőrzési területek

- Kapcsolatok: árva Lead-, dossier snapshot-, pain-, piaci mintázat-, SaaS opportunity-, assessment-, CRM- és Intelligence Graph-kapcsolatok.
- Duplikációk: normalizált cégnév, webdomain, e-mail, piaci mintázat-cím, valamint szemantikailag azonos evidence-rekordok.
- Státuszok: engedélyezett pain/SaaS/CRM státuszértékek, a CRM eseménylánc folytonossága és a jelenlegi CRM állapot egyezése.
- Kutatási minőség: 90 napnál régebbi utolsó snapshot, hibás dossier/evidence-lista.
- Ellentmondások: ugyanahhoz az entitáshoz és forrás-URL-hez egyszerre supporting és contradicting jelölés.
- Pontozás: scored SaaS opportunity csak teljes score-dimenziókkal és confidence értékkel fogadható el.

## Működés

- Python API: `run_data_quality_guardian(db)` — legfeljebb 5000 sort olvas táblánként, 1000 soros oldalakon, kifejezetten kiválasztott oszlopokkal.
- Tiszta elemző: `analyze_data_quality(tables, table_status, now=...)` — adatbázis- és hálózatfüggetlen, determinisztikus tesztelésre.
- Dashboard: az **Opportunity Center** belső Adatminőség-figyelő nézete; megnyitáskor vizsgálatot futtat, nyitott nézet mellett 15 percenként automatikusan frissít, kézzel is újrafuttatható, megmutatja a jelzéseket és a táblánkénti lefedettséget. A globális oldalsáv és navigáció változatlan.
- A hiányzó tábla/oszlop külön schema/coverage jelzés; az adott ellenőrzés kimarad, nem számít tiszta eredménynek.
- A sorlimit elérésekor a riport nem teljes körűként jelzi a vizsgálatot.
- A scored mezők külön opcionális oszloplekérdezésből érkeznek, így egy még nem telepített scoring migráció nem teszi olvashatatlanná a core SaaS rekordokat.

## Ütemezés és élesítés

Ez az első kódszintű verzió az Opportunity Center belső Guardian nézetének megnyitásakor, kézi frissítésre és a nyitva tartott nézeten 15 percenként fut. A futtató API későbbi, külön jóváhagyott worker/ütemező számára is használható, de tartós háttérütemező nincs elindítva és nincs aktiválva. Ha a dashboard nincs megnyitva, a 15 perces ellenőrzés sem fut.

A PR/CI ellenőrzi a szabályokat izolált tesztadatokon. Ez nem bizonyít production adatminőséget. Production adatbázisba nem kerül új tábla, trigger, index, RPC vagy migráció; nincs éles adatjavítás vagy deploy.

## Severity

- `critical`: árva, alapvető kapcsolat vagy sérült pontozott állapot.
- `high`: duplikáció, státusz- vagy evidence-ellentmondás.
- `medium`: elavult/hiányos kutatás, hiányzó séma vagy korlátozott vizsgálati lefedettség.
- `low`: fenntartott jövőbeli kategória.
