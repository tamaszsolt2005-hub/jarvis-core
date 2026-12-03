# JARVIS – aktuális fejlesztési napló és lefedettségi javítás

**Frissítve:** 2026-12-03  
**Repository:** `tamaszsolt2005-hub/jarvis-core`  
**Legutóbbi tesztjavító main commit:** `21549148779152992e4aa614bb46abdaed0408ec`  
**Állapot:** a lefedettség javítása folyamatban; a 82%-os kapu még nem igazoltan teljesült.

Ez a dokumentum a 2026-12-03-i állapot elsődleges forrása. A korábbi dátumozott státuszok történeti pillanatképek; a [2026-12-02-i fejlesztési napló](JARVIS_CURRENT_PROGRESS_2026-12-02.md) nem tükrözi a mostani teszt- és coverage-állapotot.

## 1. Lefedettségi javítás – cél és módszer

A kötelező teljes tesztlefedettségi küszöb **82,00%**, ezt nem csökkentjük. A leghatékonyabb, legkisebb kockázatú megközelítésként a már magas lefedettségű, determinisztikus `global_lead_research.py` modul kevésbé fedett ágaira készültek célzott offline tesztek. Nem a nagy Streamlit UI-modulok felszínes tesztelése a cél.

A célzott tesztelési esetek:
- a kutatási piac beállításainak adatbázis-hibája esetén biztonságos Hungary alapérték és warning riport;
- nem támogatott ország elutasítása adatbázis-írás előtt;
- hibás keresési eredmény-formátum elutasítása Gemini-hívás előtt;
- Worldwide piac esetén a korlátozás nélküli prompt ellenőrzése.

Ezek kizárólag izolált, mockolt unit tesztek. Nem indítanak Tavily/Gemini külső kutatást, nem írnak production adatbázist, nem aktiválnak workert vagy schedulert.

## 2. Commit- és CI-előzmény

| Commit | Változás | Ellenőrzés |
|---|---|---|
| `3415959854b067889ab9c808f306dcd669b94eb6` | URL Context grounding, JSON parsing és domain normalizálás edge-case tesztek | A teljes CI naplójában 1592 passed, 3 skipped; coverage **81,90%**, tehát a 82%-os küszöb nem teljesült. A workflow mégis success státuszt adott; ezt nem tekintjük elfogadottnak. |
| `0466433452d89aad2deb3edbeab1213c5866abfb` | Első célzott coverage-tesztek | Provider workflow a következő commit után lecserélődött/cancelled. |
| `e15eef7949f0976f651ef09fc66f6371f2fdc4e3` | Kiegészítő edge-case tesztek | Provider teszt: **110 passed, 1 failed**. A Worldwide teszt hibásan a config objektumban kereste a promptot. |
| `7c929578dcbe11566547728fbd78856469d23a95` | A promptvizsgálatot a tényleges klienskérésre helyezte át, de a teszt `client` változója hiányzott | Provider teszt: **110 passed, 1 failed** (`NameError: client is not defined`).
| `21549148779152992e4aa614bb46abdaed0408ec` | A teszt létrehozza és átadja a `FakeClient` példányt, majd annak tényleges promptját vizsgálja | Provider unit tesztek: **111 passed**, success; teljes CI még fut. |

### Aktuális workflow-k

- [Provider unit tesztek – 7c92957](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47102981762)
- [Teljes CI – 7c92957](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47102981774)
- [CodeQL – 7c92957](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47102981708)
- [Dependency audit – 7c92957](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47102981746)

A legutóbbi tesztjavító commit futásai: [Provider unit tesztek – 2154914](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47103277652), [Teljes CI – 2154914](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47103277492), [Dependency audit – 2154914](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47103277571). A provider workflow sikeres: [111 passed](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47103277652). A teljes CI még fut; a coverage-százalék még nem ismert. A 82%-os kapu teljesítését csak a teljes CI pytest naplójának ellenőrzése után lehet kijelenteni.

## 3. Ismert CI-jelentési probléma

A 3415959 commit teljes CI pytest naplója ezt mutatta:
- 1592 sikeres teszt, 3 kihagyott;
- összesített coverage: **81,90%**;
- explicit hiba: `Required test coverage of 82.0% not reached`.

A workflow összesített státusza ennek ellenére success lett. Ez hibás vagy félrevezető CI-jelentés. A teljes CI workflow tesztlépésének hibakód-kezelését külön felül kell vizsgálni; a zöld workflow státusz önmagában nem elég, amíg a pytest kimenete és a coverage-küszöb is egyezik.

## 4. Fennmaradó feladatok és elfogadási feltételek

1. A 7c92957 provider unit teszt eredményének ellenőrzése.
2. A 7c92957 teljes CI befejezésének megvárása.
3. A teljes pytest naplóból a pontos coverage százalék és a pytest exit code ellenőrzése.
4. Ha coverage <82,00%, további célzott, üzletileg értelmes tesztek hozzáadása kisebb, tiszta logikai modulokhoz.
5. Ha pytest elbukik, de a workflow success, a workflow hibakód-propagációjának javítása.
6. Csak akkor tekinthető lezártnak, ha a teljes pytest sikeres, a coverage legalább 82,00%, és a workflow helyesen failure státuszt ad teszthiba esetén.

## 5. Változatlan működési korlátok

- Közvetlen fejlesztés a `main` ágon; új branch nem készült.
- Production deploy, production séma- vagy adatváltoztatás nem történt a coverage-javítás miatt.
- Nem indult Tavily/Gemini élő kutatás.
- Worker, scheduler, automatizmus és outbound e-mail nem indult.
- Titok vagy API-kulcs nem módosult.
- A Streamlit UI-t az asszisztens nem vizsgálta; a vizuális elfogadás a tulajdonos feladata.

## 6. Kapcsolódó dokumentáció

- [README](../README.md)
- [Teljes rendszerkézikönyv](JARVIS_CURRENT_SYSTEM_REFERENCE_2026-12-02.md)
- [Ingyenes globális cégfelderítés](FREE_TIER_COMPANY_DISCOVERY.md)
- [Funkciónkénti CI-elfogadási terv](FEATURE_BY_FEATURE_CI_ACCEPTANCE_AND_LIVE_TEST_PLAN.md)
- [Korábbi fejlesztési napló – 2026-12-02](JARVIS_CURRENT_PROGRESS_2026-12-02.md)
