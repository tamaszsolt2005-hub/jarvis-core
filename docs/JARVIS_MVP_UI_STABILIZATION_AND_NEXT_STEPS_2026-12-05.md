# JARVIS – MVP stabilizálási jegyzőkönyv és következő prioritások

**Dátum:** 2026-12-05  
**Repository:** `tamaszsolt2005-hub/jarvis-core`  
**Vizsgált ág:** `feat/multi-sender-email-accounts`  
**Vizsgált HEAD:** `36c71624df5101c862d6ae23cb8a9720ce2f7ba4`  
**Bázis:** `fix/local-test-suite-contracts`  
**Ágkülönbség az ellenőrzéskor:** 67 commit ahead, 0 behind.  
**Hatókör:** a közös Streamlit vizuális rendszer mobil/asztali végső igazítása, a dokumentált MVP-állapot összevetése a tesztbizonyítékokkal, valamint a következő stabilizálási és termékfejlesztési prioritások.

## 1. Vezetői összefoglaló

A JARVIS első MVP-jének fő termékfunkciói és a közös felhasználói felület fejlesztési köre elkészült a vizsgált fejlesztési ágon. A mostani UI-kör a közös vizuális rendszerre épül: navigáció, oldalcímek, táblázatok, űrlapok, gombok, állapotjelzések, kártyák, grafikonok és reszponzív elrendezés.

**Fontos státuszkülönbség:**
- **MVP-funkciók:** a termék céljához tartozó fő munkafolyamatok implementálva vannak.
- **Kód- és adatbázis-bizonyíték:** több korábbi, pontos commitra rögzített unit, PostgreSQL, RLS/RPC, concurrency és backup/restore teszt sikeres.
- **A mostani UI-változások elfogadása:** a GitHub-commitok ellenőrizhetők, de a legutóbbi CSS-változásokra nem futott új teszt/CI, és nem történt friss böngészős vizuális elfogadás.
- **Üzemeltetési/production készültség:** a hosting, a teljes staging vertical slice, a folyamatos worker/scheduler működés és a provider megbízhatóság külön kiadási kapu marad.

Ezért a JARVIS **MVP-funkciók szintjén késznek tekinthető**, de a jelen dokumentum nem minősíti production kiadásra bizonyítottan késznek.

## 2. A most dokumentált UI-javítás

A közös stílusréteg fájlja: `jarvis_visual_system.py`.

A vizsgált körben az alábbi, egymásra épülő változtatások kerültek a `feat/multi-sender-email-accounts` ágra:

| Terület | Ellenőrizhető commit | Változás |
|---|---|---|
| Alap reszponzív viselkedés | [363b336](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/363b3366a7fd111055165cc58d952a621815af84) | Mobil oszlopviselkedés és vezérlők igazítása |
| Táblázatok, űrlapok, vezérlők | [43927e3](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/43927e305c24ad92c176b6a698cf38d6a45e8a1a) | Egységes komponensstílusok |
| Oldalsó navigáció | [bacc70b](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/bacc70b1707bbed010e6974b34e694bfe16a583a) | Aktív állapot, térközök, mobil érintési célok |
| Oldalcímek és szekciók | [51e0ae6](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/51e0ae62e9c862349f765786353dc5589daa6635) | Egységes címsor-hierarchia |
| Mobil viselkedés | [246bc20](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/246bc2061ad1e1162f7fa3c5edf1a16138e399df) | Tabok, táblázatok, státuszsáv és KPI-k |
| Világos téma | [1f2a907](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/1f2a907370878fefc00b3ec3bc28087fbf558b1b) | Light theme komponens- és állapotstílusok |
| Állapotok és KPI-kártyák | [ad1d32a](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/ad1d32a06934aa4a10a6fc4785b114d55aad2bfb) | Egységes állapotjelzések és metrikák |
| Táblázatok és listák | [8642dd0](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/8642dd0b8cd13821ffd7e24f2566916cfb80b8ca) | Fejlécek, sorok, elválasztók, vízszintes görgetés |
| Gombok és űrlapok | [f052c48](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/f052c4884e2a4d3051cf5b956c130ac25ab47e6d) | Fókusz, disabled állapot, mobil méretek |
| Grafikonok | [dfcf37a](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/dfcf37a34985fc07ca8b17a23df80206ef758d0b) | Grafikonkeretek, szélesség és mobil igazítás |
| Kártyák és üres állapotok | [4bca620](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/4bca620a8ceed8a5196bf645705e5708a905700f) | Egységes panel- és üresállapot-megjelenés |
| Navigációs szemantika | [84c951d](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/84c951d30a674eb2d5b10942dadf65b248a9954d) | Hozzáférhető navigációs szekciócímkék |
| Végső mobil/asztali igazítás | [36c7162](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/36c71624df5101c862d6ae23cb8a9720ce2f7ba4) | Konténerszélesség, mobil oszlopok, kis kijelzős tördelés |

A végső reszponzív kör a fő tartalmi konténer szélességét és margóit igazítja, a mobil oszlopokat egymás alá rendezi, valamint védi a grafikonokat, képeket és kódblokkokat a kilógástól.

### UI-ellenőrzés státusza

**GitHubon ellenőrzött:** a fenti commitok elérhetők a vizsgált ágon; a végső HEAD a dokumentáláskor `36c7162`.

**Még nem igazolt:** a teljes UI-körre nem futott új AppTest/browser/CI a végső HEAD-en, és nem történt friss, kézi ellenőrzés tényleges telefonon és asztali böngészőben. A CSS-változás önmagában nem bizonyítja, hogy minden Streamlit-komponens minden viewporton megfelelően jelenik meg.

## 3. Teszt- és működési bizonyítékok – a dokumentumok alapján

### 3.1 Korábbi teljes automatizált tesztkör

A `docs/TESTING_EVIDENCE_2026-12-04.md` a `fix/local-test-suite-contracts` ág egy korábbi, rögzített commitjára dokumentálja:
- 1558 sikeres teszt, 4 kihagyott teszt, 0 sikertelen;
- 84,05% coverage, a 82%-os küszöb felett;
- sikeres CI test, PostgreSQL company-research integráció és backup/restore integráció;
- sikeres CodeQL és dependency audit.

Ezek **a dokumentumban megnevezett commitra** érvényes bizonyítékok. Nem szabad automatikusan a későbbi 67 commitra vagy a mostani UI-HEAD-re kiterjeszteni őket.

### 3.2 Izolált Supabase Auth/JWT/PostgREST

A `docs/JARVIS_MVP_STATUS_2026-12-05.md` frissebb bejegyzése felülírja a korábbi tesztjelentések „Auth nem tesztelt” állapotát:
- helyi Supabase stackben valódi Auth signup és password token login sikerült;
- Auth-issued JWT-vel az Auth user endpoint sikeres volt;
- ugyanazzal a JWT-vel a PostgREST lead SELECT smoke sikeres volt;
- anon üzleti hozzáférés tiltása grant-ellenőrzéssel és HTTP 401 válasszal igazolt;
- a helyi dashboard Auth-belépését és a lead alapfolyamatot a felhasználó elfogadta.

Ez izolált helyi tesztkörnyezet volt, nem production. A JARVIS termékmodell továbbra is egyetlen közös munkaterület: nincs több-bérlős üzleti adatelkülönítés vagy JARVIS-on belüli user-management.

### 3.3 Multi-sender email

A `docs/EMAIL_MULTI_SENDER_TEST_EVIDENCE_2026-12-05.md` szerint:
- a három feladó közötti kvótafoglalás és rotációs SQL-viselkedés sikeres;
- a napi limit kimerítése blokkolt;
- a `failed` eredmény felszabadította a foglalást;
- az ismételt operation ID tiltott;
- a célzott Python tesztek eredménye 9 passed.

A globális `EMAIL_DELIVERY_ENABLED` kill switch továbbra is `False`. Valós SMTP/Resend provider-hívás és valódi e-mailküldés nem történt. A feladói napi limitek nem garantálják a spam elkerülését vagy a kézbesítést.

### 3.4 Analitika

A `docs/JARVIS_ANALYTICS_DASHBOARD.md` szerint az üzleti analitika csak olvasási célú adatbázis-lekérdezéseket használ; a hiányzó adatforrásokat külön kezeli, és nem jelenít meg becslést nem mért mutatókra. A feladói számlálók, leadek, feladatok, kutatási jobok, draftok, SaaS-ajánlások és emberi validáció külön mutatócsoportot alkotnak.

### 3.5 Kiadási és működési nyitott pontok

A `docs/JARVIS_MVP_STATUS_2026-12-05.md`, `docs/JARVIS_MVP_READINESS_2026-12-03.md` és `docs/JARVIS_RELEASE_ROLLBACK_RUNBOOK.md` alapján:
- a teljes kutatás → dossier/evidence → pain → cross-company pattern → SaaS opportunity → emberi assessment staging vertical slice nincs teljes körűen igazolva;
- a Gemini/provider megbízhatóság és tényleges költségelszámolás külön ellenőrzést igényel; korábbi Gemini URL Context próbán HTTP 503 jelent meg;
- a worker/scheduler többnapos folyamatos üzeme nincs igazolva;
- a tartós JARVIS hosting és production deploy nincs lezárva;
- a backup/restore és rollback kiadási runbookot az aktuális release-hez kell frissíteni és végrehajtási bizonyítékkal alátámasztani;
- a kimenő e-mail küldés maradjon kikapcsolva, amíg külön jóváhagyás és provider-ellenőrzés nem történik.

## 4. Ajánlott következő feladatok – MVP utáni stabilizálás

A további munkát nem új nagy funkciók építésével, hanem az elkészült MVP biztonságos és kiszámítható használatával érdemes folytatni.

### P0 – Stabilizálás, mielőtt szélesebb használatba kerül

1. **UI vizuális elfogadás.** A végső CSS-HEAD-en ellenőrizni a főoldalt, Leadeket, CRM-et, E-mail központot, Feladatokat és Analitikát legalább 320/375/390 px mobil, tablet és desktop nézeten. Ellenőrizni: vízszintes túlcsordulás, táblázatgörgetés, tabok, gombok érintési mérete, űrlapok, üres/hiba állapotok, világos és sötét téma.
2. **Teljes automatizált tesztkapu az aktuális HEAD-en.** A teljes pytest/coverage, AppTest, browser, PostgreSQL migration replay, backup/restore, CodeQL és dependency audit eredményét ugyanahhoz a commit SHA-hoz kell kötni. A korábbi zöld eredményeket ne tekintsük az újabb commitok bizonyítékának. CI indítása külön döntés szerint.
3. **Egy staging vertical slice.** Szintetikus vagy engedélyezett tesztadatokkal, dedikált nem production környezetben végigvinni a fő értékfolyamatot a kutatástól az emberi assessmentig. Ellenőrizni a forrás-visszakövethetőséget, hiányos grounding esetén a fail-closed működést, az idempotenciát és a részleges hibák kezelését.
4. **Provider-kapu és költségmérés.** Először offline konfiguráció-validálás; élő, esetleg fizetős provider smoke csak külön jóváhagyással. Egy kontrollált próbán ellenőrizni a provider-választ, groundingot, usage/költségelszámolást, kvótát, timeoutot és hibakezelést.
5. **Session és hozzáférés elfogadás.** A helyi Auth/JWT/PostgREST smoke már megtörtént; ne ismételjük meg indokolatlanul. A még hiányzó logout/re-login, session-lejárat, érzékeny RPC-k pozitív/negatív jogosultsági tesztjeit dedikált izolált környezetben zárjuk le.
6. **Üzemeltetési minimum.** Válasszunk fenntartható, költségkorlátos hostot; legyen health check, log/hibafigyelés, backup, visszaállítási próba és dokumentált kézi újraindítás. Az ingyenes host nem jelent 0–24 SLA-t; a worker futtatását és az alkalmazás elérhetőségét külön kell mérni.

### P1 – Az első stabil MVP használat után

7. **Valós felhasználói visszajelzések.** Rövid használati napló: hol akad el a felhasználó, melyik képernyőn kell túl sok kattintás, melyik adat hiányzik a döntéshez. Csak ezekből indítsunk új UI-fejlesztést.
8. **Adatminőség és kutatási minőség.** Kövessük a forrásfrissességet, duplikált cégeket, hibás domain/email adatokat, hiányos bizonyítékokat és az ember által elutasított AI-hipotéziseket.
9. **Üzleti validáció.** A SaaS-jelöltekből készítsünk emberi interjú- és fizetési hajlandósági folyamatot. A scoring és a piaci minta nem helyettesíti a valós ügyfél-visszajelzést.
10. **Üzemeltetési analitika.** Adjunk külön, mérhető mutatókat a queue-korhoz, worker sikerességhez, provider hibaarányhoz, napi költséghez, dead-letter sorhoz és adatforrás-elérhetőséghez.
11. **Email fokozatos bevezetése.** A feladói fiókok és kvótakezelés maradjanak előkészítve, de a kill switch kikapcsolt állapotban maradjon. Éles küldés előtt domain-authentication (SPF/DKIM/DMARC), leiratkozás/suppression, visszapattanás-kezelés, idempotencia és szűk próbalimit szükséges, külön jóváhagyással.

### Tudatosan ne építsük most

- Többfelhasználós vagy több-bérlős JARVIS termékmodellt.
- Újabb nagy dashboard-modulokat, ha a meglévő MVP-folyamatok még nincsenek valós használattal validálva.
- Emberi jóváhagyás nélküli automatikus ügyfélkapcsolatot vagy automatikus SaaS-ajánlatot.
- Korlátlan autonóm kutatást vagy automatikus költést.
- Olyan metrikákat, amelyekhez nincs megbízható adatforrás.

## 5. Javasolt végrehajtási sorrend

1. Ezt a dokumentumot és az aktuális commitot tekintsük a UI-stabilizálási kör nyilvántartásának.
2. Vizuális ellenőrzés a tényleges telefonos és desktop felületen.
3. A jelenlegi HEAD teljes tesztkapujának megtervezése és külön jóváhagyás után futtatása.
4. A staging vertical slice és provider-validáció külön, kontrollált lépésekben.
5. Hosting, monitoring, backup/restore és rollback véglegesítése.
6. Csak ezután külön release-döntés.

## 6. Változáskezelési és biztonsági korlátok

- Ez a dokumentum csak dokumentáció; alkalmazáskódot, adatbázist, production konfigurációt vagy felhő-erőforrást nem módosít.
- A dokumentálás során nem futott teszt, CI vagy workflow dispatch.
- Nem történt PR merge, deploy, production migráció, worker/scheduler aktiválás vagy e-mailküldés.
- A production DB és a hosted Supabase nem volt a UI-ellenőrzés tesztkörnyezete.
- Külső fizetős provider-hívás, éles e-mailküldés, production módosítás, release és PR merge továbbra is külön kifejezett jóváhagyást igényel.
- A JARVIS egyetlen közös munkaterületű termékmodellje változatlan.
