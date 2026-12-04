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


## 7. Tavily és Gemini provider smoke – 2026-12-03

- A kód- és kliensoldali Gemini hardening commit: [de8170491ff3397aca856132018fbb167d8906ba](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/de8170491ff3397aca856132018fbb167d8906ba).
- A kliens explicit egyetlen SDK HTTP-kísérletet használ; a smoke modellnév-normalizálást is alkalmaz. Ez a retry-viselkedést teszi kiszámíthatóvá, de a provider szerveroldali 503 válaszát nem javítja meg.
- Fizetős, egyszeri provider smoke: [run 47113791230](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47113791230).
  - Tavily Basic: **SUCCESS**.
  - Gemini URL Context generate_content: **FAILED – HTTP 503 ServerError**, fázis: gemini_url_context_generate.
  - A Gemini SDK 2.34.0 települt és a kliens inicializálása sikeres volt.
  - Pontosan egy Tavily Basic és egy Gemini URL Context kérés futott; DB-írás nem történt.
- Értelmezés: a hiba a Gemini szolgáltatói kérésnél jelentkezett, nem a Tavily lépésnél. A 503 átmeneti kapacitás-/elérhetőségi problémával összeegyeztethető, de az adott modell/projekt pontos oka nem bizonyított.
- Döntés: a Gemini javítását későbbre halasztjuk; a Tavily marad az aktív, sikeresen tesztelt provider. Újabb fizetős Gemini/Tavily teszt csak külön jóváhagyással indulhat. API-kulcsot, secretet, billinget és kvótát nem módosítunk.

## 8. Teljes CI eredmény – run 47113627955

- [GitHub Actions – teljes CI](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47113627955).
- A Python/AppTest/browser tesztlépés eredménye: **1602 passed, 3 skipped**, tényleges tesztbukás nem látható.
- A job mégis **FAILURE**, mert az összesített coverage **81,47%**, a kötelező küszöb pedig **82,00%**. A coverage-kapu tehát továbbra sincs teljesítve.
- A company-research-postgres-integration és a backup-restore-integration jobok **SUCCESS** eredménnyel zártak.
- A compileall, függőségtelepítés, CloudFormation-validáció és Playwright böngészőtelepítés sikeres volt.
- Ezért a teljes CI-t nem tekintjük zöldnek; a következő kódoldali feladat a coverage-küszöb célzott, üzletileg értelmes tesztekkel történő elérése.

## 9. Következő tesztelési szakasz: Supabase Auth/JWT/RLS

- A következő még nem igazolt külső integrációs szakasz a [Supabase Auth/RLS live workflow](https://github.com/tamaszsolt2005-hub/jarvis-core/blob/main/.github/workflows/supabase-auth-rls-live.yml).
- A hozzá tartozó offline contract tesztek a pytest suite részei; a teljes futásban nem jelent meg teszthiba. Ez **nem** bizonyítja a valós Auth-issued JWT és PostgREST/RLS végpontok működését.
- A live smoke dedikált, nem production Supabase tesztprojektet követel meg. A script ideiglenes Auth usereket hoz létre, szintetikus lead/settings fixture-ket ír és töröl, valamint append-only audit eseményeket hagyhat hátra.
- **Most nem futtattuk**, mert ez tényleges Supabase-adatírást és ideiglenes Auth provisioningot végezne; ezekhez külön, friss jóváhagyás szükséges. Production projektet a script explicit módon tilt.
- Következő engedélyezett előkészítés: a tesztprojekt konfigurációjának és a workflow izolációs guardjainak read-only ellenőrzése. A live futtatás csak a külön jóváhagyás után következhet.

## 10. Változatlan működési korlátok – frissítés

- Közvetlen munka a main ágon; branch nem készült.
- Production deploy, worker/scheduler futtatás, outbound e-mail, lead létrehozás és production adatbázis-módosítás nem történt.
- A Gemini one-shot fizetős smoke a fenti, már befejezett, kifejezetten engedélyezett teszt volt; újabb provider API-kérés nincs engedélyezve.
- A Supabase Auth/RLS live workflow és minden más Supabase DML/DDL futtatás külön jóváhagyásig tiltott.


## 11. Friss, felülíró állapot – ellenőrzött main HEAD

**Ellenőrzés ideje:** 2026-12-03  
**Main HEAD:** `f965491e3eea97d513e83fb692e5e9eaacb3dd3e`

A korábbi, a dokumentum elején szereplő 2154914 commitra és még futó CI-re vonatkozó pillanatkép történeti állapot; ezt az alábbi, későbbi ellenőrzés váltja fel.

- [JARVIS CI – run 47131203632](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131203632): **SUCCESS**.
- Python/AppTest/browser tesztek: **1614 passed, 3 skipped**.
- Coverage: **82,17%**; a kötelező 82,00%-os minimum teljesült.
- PostgreSQL company-research worker-integráció: **SUCCESS**, izolált PostgreSQL környezetben.
- Backup/restore integráció: **SUCCESS**, izolált környezetben.
- [CodeQL – run 47131203759](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131203759): **SUCCESS**.
- [Dependency audit – run 47131204186](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131204186): **SUCCESS**.

Ez a jelenlegi main commit CI-állapota. Nem bizonyítja a valós Supabase Auth/JWT/PostgREST működést, a Gemini stabil élő működését, a teljes üzleti vertical slice-t vagy production deployt.

## 12. MVP-következő lépések

Az MVP pontos hatókörét, kész/részleges funkcióit, P0/P1 feladatait és kiadási feltételeit az új [JARVIS MVP readiness és release gate dokumentum](JARVIS_MVP_READINESS_2026-12-03.md) rögzíti. A következő technikai cél a teljes, izolált staging vertical slice: kutatás → dossier/evidence → snapshot → pain → cross-company pattern → draft SaaS opportunity → emberi assessment, majd a valódi Auth/JWT/RLS tesztmátrix.


## 2026-12-03 – Egységes, szerepkör nélküli JARVIS Auth-modell

- A JARVIS alkalmazásszintű `admin`, `operator`, `reader` jogosultsági modelljét a main ágon szerepkör nélküli, egységes Auth-modell váltja fel.
- Minden megerősített, hitelesített Supabase Auth-felhasználó ugyanazt az alkalmazásfunkció-készletet kapja; az anon hozzáférés továbbra is tiltott.
- Megmarad az Auth session frissítése és ellenőrzése, az `auth.uid()` alapú actor/principal-kötés, az RLS, a one-use approval token, a külön emberi jóváhagyás, az append-only audit, az üzleti invariánsok és a backend-only `service_role`.
- A szerepkörmentes migráció: `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A korábbi migrációk immutable történeti fájlok; az új migráció a végleges aktív sémát módosítja.
- A migrációt a production Supabase projekten tranzakcióban lefuttattuk ellenőrzési céllal. A tranzakció alatt 58-ról 0-ra csökkent az aktív public policyk app_metadata-hivatkozása, és a migráció függvényellenőrzése is sikeresen lefutott. A tranzakciót teljesen visszagörgettük; ezt követő read-only audit ismét 58 policyt mutatott. **Production adatbázis-változás nem történt.**
- A migráció éles alkalmazása továbbra is külön, kifejezett jóváhagyáshoz kötött. Production deploy, Auth user provisioning, worker/scheduler indítás és outbound e-mail nem történt.
- A szerepkörmentes SQL-tesztek assertion-számai statikusan egyeznek a `plan(...)` értékekkel. Ez nem helyettesíti a teljes pytest/pgTAP/CI futást; a felhasználó kérésének megfelelően új CI nem indult.
- A korábbi, szerepkörmátrixról szóló szakaszok történeti naplóbejegyzések; a fenti egységes Auth-modell az aktuális célállapot.


## Éles szerepkörmentes átállás – 2026-12-04

A Supabase production migrációs naplója már tartalmazza a `20261204104009 / remove_jarvis_application_roles` bejegyzést. Ez a production adatbázison rögzített alkalmazást jelzi; a repository migrációs fájlja `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A két verzióazonosító eltér, ezért a dokumentáció külön jelzi a naplóban szereplő production verziót, és nem állítja, hogy a repository fájl verziószáma azonos a naplóbejegyzéssel.

**2026-12-04-i read-only production ellenőrzés:** 64 public RLS-policy; közülük 0 tartalmaz `app_metadata` szerepkörfeltételt; 0 public táblánál hiányzik az RLS; 0 public/private függvényben maradt `app_metadata`-hivatkozás. A `private.assert_task_approval_principal()` és a `public.list_crm_assignable_users()` függvények léteznek. A Supabase platform-szerepkörök (`anon`, `authenticated`, `service_role`, `supabase_read_only_user`, `pg_read_all_data`, `pg_monitor`) megmaradtak.

Az Auth-session, az `auth.uid()`-alapú principal/actor-kötés, az RLS, az egyszer használatos jóváhagyási tokenek, az audit és a service-role szerveroldali elkülönítése továbbra is biztonsági követelmény. Ez a szerepkörmentesítés nem jelent anon hozzáférést vagy hitelesítés nélküli globális hozzáférést.

**Rollout-határ:** a fenti adatbázis-ellenőrzés read-only volt. E dokumentálási körben nem történt új migráció-alkalmazás, deploy, worker/scheduler indítás, e-mail-küldés, üzleti adatírás vagy CI-futtatás. A korábbi kódmódosítások a GitHub `main` ágán maradnak; az utolsó ellenőrzött repository commit továbbra is `0a207124579ee2d3333f6b6c37d05cee3275652d`.


## UI-frissítés – Claude prototípus integráció

A feltöltött Claude UI-prototípus vizuális irányából bekerült a sötét/világos téma kapcsoló, valamint a forrásolt tények (kék), üzleti hipotézisek (borostyán, szaggatott) és AI-értékelések (lila) eltérő, szemantikus jelölése. A meglévő Streamlit oldalak és biztonsági/adatkezelési útvonalak maradtak az alapok; a prototípus fiktív adatai és demó-gombjai nem kerültek át. Részletek: [Claude UI integrációs napló](docs/JARVIS_CLAUDE_UI_INTEGRATION_2026-12-04.md). A változtatásokhoz tesztek készültek, de ebben a körben nem futott pytest vagy CI, production deploy sem történt.
