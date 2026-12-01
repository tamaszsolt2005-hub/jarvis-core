> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

# Opportunity Customer Validation Playbook

**Azonosító:** `JARVIS-P1-005-CUSTOMER-VALIDATION-001`  
**Cél:** a JARVIS által felismert piaci mintázatok és SaaS-jelöltek valós ügyféligényének, fizetési hajlandóságának és pilot-érettségének ellenőrzése.  
**Állapot:** módszertan, Python domain validátor és read-only Opportunity Center tab részben implementálva; SQL/RLS/RPC és adatfelvitel nyitott.  
**Kapcsolódó technikai alap:** `docs/OPPORTUNITY_ENGINE.md`, `opportunity_evaluator.py`, PR #40.

## 1. Alapelv: a hipotézis nem ügyfélbizonyíték

A jelenlegi Opportunity Engine nyilvános forrásokból és cégkutatási snapshotokból állít elő pain hipotéziseket, mintázatokat és draft SaaS-jelölteket. Ezek önmagukban nem bizonyítják, hogy:
- a célcsoport ténylegesen átéli a problémát;
- a probléma elég gyakori vagy költséges;
- a megkérdezett személy dönthet a vásárlásról;
- van elkülönített költségkeret vagy fizetési hajlandóság;
- a megoldásért valaki ténylegesen fizetne;
- a pilot technikailag és üzletileg sikeres lehet.

A webes források, AI-összefoglalók és belső hipotézisek nem számíthatók ügyfélinterjúnak, WTP-bizonyítéknak vagy pilot-eredménynek. A JARVIS score csak döntéstámogatás; nem helyettesíti a valós ügyfél-validációt.

## 2. Validációs szakaszok és bizonyítéki szintek

| Szint | Mit rögzítünk? | Mit bizonyít? | Mit nem bizonyít? |
|---|---|---|---|
| V0 – Desk research | Nyilvános forrás, cégprobléma-hipotézis | A probléma külső forrásban megjelenik | Saját ügyfél keresletet vagy WTP-t |
| V1 – Problem interview | Valós beszélgetés, konkrét múltbeli példa, gyakoriság, jelenlegi workaround | A probléma a beszélgetőpartnernél ténylegesen előfordul | Megoldás iránti keresletet vagy fizetést |
| V2 – Solution validation | Prototípus/demo visszajelzés, kipróbálási szándék, döntési folyamat | A koncepció releváns lehet | Fizetési hajlandóságot |
| V3 – Commercial intent | Konkrét ár/ajánlat, költségkeret, beszerzési folyamat, írásos szándéknyilatkozat | Erősebb kereskedelmi szándékot | Tényleges bevételt |
| V4 – Paid pilot | Aláírt/fizetett pilot, számlázási és teljesítési feltételek | Tényleges fizetési és használati elköteleződést | Automatikus termék-piac illeszkedést |
| V5 – Repeatability | Több független ügyfél fizetett pilotja/megújítása és mérhető eredménye | Ismételhető értékesítési és értékteremtési jelet | Garantált skálázhatóságot |

A státuszt csak rögzített bizonyíték alapján szabad emelni. „Érdekesnek hangzik”, pozitív demo-visszajelzés, ingyenes próba vagy AI által becsült ár nem V3/V4 bizonyíték.

## 3. Problémainterjú – végrehajtási protokoll

### Mintavétel
- Egy validációs ciklus egy szűk, előre megnevezett célcsoportot vizsgáljon; ne keverjen össze eltérő iparágat, vállalatméretet és döntéshozói szerepet.
- Első körben 8–12 független beszélgetés irányadó, nem statisztikai reprezentativitás.
- Több vállalatból és lehetőleg eltérő szerepkörből gyűjtsünk adatot.
- A résztvevőket ne csak a JARVIS által talált cégekből válasszuk; keressünk cáfoló és eltérő eseteket is.
- Egy vállalat több interjúja nem számít több független vállalatnak a piacméret vagy ismétlődés igazolásakor.

### Interjúkérdések
A beszélgetés a jelenlegi működésről szóljon, ne a JARVIS által előre megfogalmazott megoldás eladásáról.

1. Mikor fordult elő legutóbb ez a probléma?
2. Kérlek, vezesd végig a legutóbbi konkrét esetet az elejétől a végéig.
3. Milyen gyakran fordul elő, és kiket érint?
4. Mennyi időt, pénzt, bevételt vagy kockázatot okoz? Hogyan számoljátok?
5. Jelenleg hogyan oldjátok meg? Milyen eszközöket vagy külső szolgáltatót használtok?
6. Mi történik, ha nem oldjátok meg?
7. Ki érzi a problémát, ki a döntéshozó, ki kezeli a költségkeretet?
8. Próbáltatok-e már megoldást venni vagy építeni? Miért sikerült/nem sikerült?
9. Milyen feltétel mellett változtatnátok a jelenlegi folyamaton?
10. Kitől és milyen jóváhagyás kellene egy próba elindításához?

Kerüljük a vezető kérdéseket („Ugye ez sok időt visz el?”), a hipotetikus „fizetnél-e érte?” kérdést és az ár bemondását azelőtt, hogy a jelenlegi költséget megértenénk.

### Interjú után kötelező rögzíteni
- validációs ciklus és célcsoport azonosítója;
- vállalat belső JARVIS-azonosítója (ha létezik), interjú dátuma és a résztvevő szerepköre;
- a probléma saját szavaival, röviden, lehetőleg anonimizálva;
- konkrét múltbeli példa és a probléma gyakorisága;
- mért vagy becsült idő-/pénz-/kockázati hatás, a becslés módszerével;
- jelenlegi workaround és annak költsége;
- cáfoló/ellentmondó megállapítások;
- döntéshozó, költségkeret és beszerzési folyamat ismertsége;
- bizonyíték típusa, forrás helye, rögzítés időpontja és rögzítő személye;
- hozzájárulás/engedély státusza, ha jegyzet vagy felvétel tárolása releváns.

Ne tároljunk szükségtelen személyes adatot, magánelérhetőséget, különleges adatot, titkot, bizalmas ügyfélanyagot vagy teljes hangfelvételt. Alapértelmezés a minimális, anonimizált jegyzet. Felvétel csak külön, kifejezett hozzájárulással és jóváhagyott adatkezelési folyamattal.

## 4. Fizetési hajlandóság (WTP) – bizonyítéki létra

A WTP-t dimenziónként külön kell rögzíteni, nem szabad a probléma súlyosságából kikövetkeztetni.

| WTP-jel | Példa | Erősség |
|---|---|---|
| W0 – Nincs adat | Nem került szóba ár vagy költségkeret | Nincs |
| W1 – Általános érdeklődés | „Hasznos lenne”, „érdekelne” | Nagyon gyenge |
| W2 – Árteszt reakció | Konkrét, megnevezett árra adott reakció és indok | Gyenge/közepes |
| W3 – Költségkeret és folyamat | Megnevezett budget owner, keret, beszerzési lépések és időzítés | Közepes |
| W4 – Írásos kereskedelmi szándék | Konkrét scope/ár/idő mellett írásos pilot-szándék vagy LOI | Erős, de még nem bevétel |
| W5 – Fizetett pilot | Aláírt megrendelés/szerződés és beérkezett fizetés | Nagyon erős |

Minden WTP rekordhoz kötelező:
- pontosan milyen ajánlatra és árra reagált a partner (pénznem, egyszeri/ismétlődő díj, időszak, adókezelés);
- az ár közlése előtt vagy után történt-e a reakció;
- a válaszadó szerepe és vásárlási jogköre;
- budget státusz: ismeretlen / nincs / tervezett / jóváhagyott;
- következő beszerzési lépés és dátum, ha ismert;
- bizonyíték és annak minősége;
- cáfoló jel (pl. csak ingyen használná, nincs budget, nincs döntési út).

A „fizetnének érte” szabad szöveg önmagában nem WTP-bizonyíték. A WTP-pontszám nem lehet magasabb pusztán az AI által generált pricing javaslattól.

## 5. Pilot elfogadási kapu

Pilot csak akkor indulhat, ha a belső admin/operator külön jóváhagyta az alábbiakat:

- **Ügyfél és döntéshozó:** azonosított vállalat, kapcsolattartó szerepköre, döntési/beszerzési út.
- **Probléma:** legalább egy konkrét, közelmúltbeli esemény és számszerűsíthető baseline.
- **Scope:** egyetlen, korlátozott folyamat és egyértelműen kizárt feladatok.
- **Siker-mutató:** legfeljebb 1–3 mérhető KPI, kiinduló érték, célérték, mérési módszer.
- **Időkeret:** kezdés, vége, mérföldkövek és ügyféloldali felelős.
- **Kereskedelmi feltétel:** ár, fizetési ütemezés, ingyenes/fizetett státusz és a fizetős folytatás feltétele.
- **Kockázat:** adat-hozzáférés, biztonság, adatkezelés, integrációs függőség, emberi felügyelet.
- **Leállítás:** objektív stop-feltételek és visszaállítási terv.
- **Jóváhagyás:** belső döntéshozó és ügyféloldali írásos engedély.

Pilot nem indulhat pusztán „shortlist” vagy magas Opportunity Score alapján. Ingyenes pilotot külön jelöljünk; az nem WTP/paid-pilot bizonyíték.

## 6. Javasolt első validációs küszöbök

Ezek működési döntési szabályok, nem statisztikai bizonyítékok. A célcsoport és a probléma megismerése után módosíthatók, de a küszöböt az eredmények megtekintése előtt rögzíteni kell.

- **Problem signal:** 8–12 interjúból legalább 5 független vállalatnál konkrét, közelmúltbeli esemény és hasonló folyamat igazolódik.
- **Pain intensity:** legalább 3 vállalat számszerűsíti a rendszeres idő-, pénz- vagy kockázati veszteséget.
- **Solution pull:** legalább 3 vállalat vállal következő lépést (workflow review, prototípus teszt vagy döntéshozói egyeztetés), nem csak pozitív véleményt ad.
- **Commercial signal:** legalább 2 vállalatnál azonosítható a budget owner és a beszerzési út; legalább 1 konkrét, árazott ajánlatra adott írásos reakció.
- **Pilot gate:** legalább 1 ügyfél elfogadja a dokumentált scope-ot, KPI-t, időkeretet és kereskedelmi feltételt; fizetett pilotnál szerződés és tényleges fizetés szükséges.

Ha a minta nem éri el a küszöböt, az eredmény „nem igazolt” vagy „cáfolt”, nem szabad a küszöböt utólag lejjebb vinni azért, hogy a jelölt átmenjen.

## 7. A jelenlegi JARVIS adatmodell hiányai és a javasolt következő implementáció

A jelenlegi `opportunity_assessments.score_evidence` minden dimenzióhoz meglévő, publikus HTTP(S) forrást vár, amelyet a pain rekordokban tárolt evidence-hez pontosan illeszt. Ez jó a desk researchhez, de nem megfelelő az első fél által gyűjtött interjúhoz, árteszthez, LOI-hoz vagy pilot eredményhez. Interjújegyzetet nem szabad kitalált publikus URL-lel „hozzáigazítani”.

A következő technikai csomagban külön, forrástípushoz illeszkedő, append-only validációs adatmodellt kell kialakítani:
1. `opportunity_validation_cycles`: opportunity/pattern kapcsolat, célcsoport, hipotézis, előre rögzített küszöbök, státusz és ciklusfelelős.
2. `opportunity_customer_interviews`: vállalat belső ID, dátum, anonimizált szerepkör, problem evidence, baseline, workaround, contradicting evidence, consent metadata.
3. `opportunity_commercial_signals`: ajánlat/ár/pénznem/fizetési periódus, budget owner státusz, beszerzési lépés, WTP evidence tier, írásos szándék vagy fizetés igazolása.
4. `opportunity_pilot_proposals`: scope, kizárások, KPI baseline/target, időkeret, kockázatok, stop feltételek, kereskedelmi feltételek és jóváhagyás.
5. Append-only eseménynapló minden döntéshez; módosítás helyett új verzió/esemény.

### Biztonsági és adatminőségi követelmények
- A nyilvános webes evidence és a first-party customer evidence külön forrástípus maradjon.
- A személyes adat minimális legyen; a résztvevő személyneve helyett elsődlegesen szerepkör/anonim azonosító.
- Minden írás hitelesített admin/operator jóváhagyáshoz kötött; reader csak a megengedett anonimizált nézetet olvashatja.
- `user_metadata` nem használható jogosultság-ellenőrzésre; csak hitelesített `app_metadata` szerepkör.
- Append-only napló, pontos actor/time, idempotencia és tranzakciós integrity.
- Nincs public/anon hozzáférés; a service_role nem válhat dashboard user írási kerülőúttá.
- Az első implementáció ne küldjön e-mailt, ne hívjon élő AI providert, ne indítson scheduler/worker folyamatot.
- A tesztek kizárólag izolált CI PostgreSQL-ben fussanak; production migráció vagy adatírás nem része a fejlesztésnek.

## 8. Végrehajtási sorrend

1. **Módszertan és mezők:** ezt a playbookot review-zni, majd a pontos mezőket és státuszátmeneteket véglegesíteni.
2. **Adatmodell:** migráció, RLS/grants, append-only eventek és role-mátrix.
3. **Python validátor:** interjú/WTP/pilot payload validálása, anonimizálásra figyelmeztetés, idempotencia.
4. **Dashboard:** Opportunity Center új „Ügyfélvalidáció” tabja; csak belső admin/operator adatfelvitel és reader számára kontrollált, anonimizált olvasás.
5. **E2E:** SQL pgTAP + Python/AppTest tesztek; jogosulatlan írás, metadata spoof, hiányos consent, hibás ár/pénznem, duplikáció, státusz-gate és append-only tesztek.
6. **CI/security:** teljes migráció replay, PostgreSQL integration, CodeQL, dependency audit és coverage gate.
7. **Valós interjúk:** csak a felhasználó által végzett/engedélyezett beszélgetésekből származó adatokkal. A JARVIS nem keres meg és nem e-mailez ügyfeleket.

## 9. Mit nem állítunk

- A desk research nem bizonyít vásárlási szándékot.
- A pozitív interjú nem bizonyít WTP-t.
- A LOI nem bevétel.
- Az ingyenes pilot nem fizetett validáció.
- Egy fizetett pilot nem bizonyít ismételhető product-market fitet.
- A technikai E2E teszt nem bizonyít üzleti sikert.
