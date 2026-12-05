# JARVIS – Analitika fül

Az Analitika oldal a JARVIS moduljainak valós, csak olvasási célú adatbázis-adatait foglalja össze.

## Fő mutatók

- **Naplózott aktivitás:** `public.logs` eseményei, időbeli trend, modulmegoszlás, hibák és figyelmeztetések.
- **E-mail:** `email_sender_accounts` és `email_sender_daily_stats`; az összesített küldésszám a feladói számlálók összege, mellette feladónként a mai küldés, függő foglalás, napi limit és a kiválasztott időszak küldése látható.
- **Leadek:** a kiválasztott időszakban létrehozott rekordok és státuszmegoszlás a `leads` táblából.
- **Feladatok:** létrehozott feladatok és státuszmegoszlás a `tasks` táblából.
- **Kutatás:** kutatási jobok és állapotok a `company_research_jobs` táblából.
- **E-mail piszkozatok:** leadhez kötött draftok állapotai a `lead_email_drafts` táblából.
- **SaaS-ajánlások:** ajánlási snapshotok a `company_saas_recommendations` táblából.
- **Emberi validáció:** döntések és dokumentált árazási jelzések a `company_saas_recommendation_reviews` táblából.

## Időszak és értelmezés

A meglévő naplóelemzés 7 nap, 30 nap, 90 nap és 1 év időszakot támogat; az üzleti KPI-k ugyanazt a kiválasztott időablakot használják. A naptári napi e-mail kvóták Europe/Budapest szerint értendők. Az e-mail kártya a mai feladói számlálókat külön mutatja a kiválasztott időszak összesített küldéseitől.

## Adatminőségi szabályok

- Az oldal csak olvas; nem módosít üzleti rekordot, küldési számlálót vagy e-mail státuszt.
- Az opcionális modul-adatforrások külön töltődnek be. Egy hiányzó vagy a felhasználói adatbázis-kapcsolat számára nem olvasható tábla nem akadályozza a többi panel betöltését; az adott panel `N/A` vagy nem elérhető állapotot mutat.
- A számlálók a lekért adatbázis-rekordokat mutatják. Nem állítanak teljes üzleti konverziót, bevételt, ügyfélelégedettséget vagy e-mail kézbesítési arányt.
- A dokumentált árazási jelzés ember által rögzített értékelés, nem automatikusan igazolt bevétel.
- A hiányzó naplóbejegyzés nem bizonyítja egy háttérmodul leállását.
- Az e-mail napi limitek forgalomelosztási és kvótakezelési adatok; nem garantálják a spam elkerülését vagy a beérkező levelek közé kerülést.

## Biztonság és korlátok

A feladói statisztika nem jelenít meg jelszót, API-kulcsot, secret prefixet, címzettet vagy levéltartalmat. Az Analitika fül nem kapcsolja be az e-mail-küldést. A `EMAIL_DELIVERY_ENABLED` globális kill switch külön, kikapcsolt állapotban marad. A production adatokhoz való hozzáférés továbbra is az alkalmazás meglévő Supabase jogosultságaitól függ.
