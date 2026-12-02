# JARVIS – prémium vizuális rendszer és üzleti munkaterület

## Cél

A teljes Streamlit-felület egységes, reszponzív, sötét B2B cégintelligencia-munkaterületté alakítása. A kezdőképernyő középpontjában immár az üzleti áttekintés áll, a chat pedig állandóan elérhető asszisztensi vezérlőként marad meg. A meglévő navigáció, jogosultságok, adatmodellek és jóváhagyási kapuk változatlanok.

A vizuális rendszer két önálló, prezentációs rétegből áll:
- `jarvis_visual_system.py`: egységes tipográfia, színek, felületek, KPI-k, táblák, tabok, űrlapok, gombok, fókuszállapotok és reszponzív szabályok.
- `jarvis_home_dashboard.py`: kizárólag olvasó üzleti kezdőlap, amely a vállalati portfóliót, kutatási dossziékat, bizonyítékokat, SaaS-ajánlásokat és kutatási sort összegzi.

## Közös vizuális rendszer

A `dashboard.py` közös stílusrétege egységesíti:
- a háttérfelületeket, kontrasztot, szegélyeket és akcentusszíneket;
- az oldalcímeket és hierarchiát;
- a KPI-kártyákat, metrikákat és adat-táblákat;
- a tabokat, lenyitható paneleket, űrlapokat, beviteli mezőket és gombokat;
- a sidebar aktív állapotát és mobilnézeti térközeit;
- a mozgáscsökkentési beállítást tiszteletben tartó hover-viselkedést.

A mutatók egységes, reszponzív CSS Grid-alapú kártyákat használnak. A kártyák
165–180 px közötti minimális szélességgel, automatikus tördeléssel alkalmazkodnak
a rendelkezésre álló helyhez; az analitika külön, öt elemes KPI-rácsot használ
trendvonalakkal. A Leadkezelő, Ügyfélkapcsolatok, Kutatási műveletek, Rendszervezérlő,
e-mail, adatminőségi, feladat- és cégkutatási összesítők ugyanazt a megosztott
kártyakomponenst használják, így nem szorulnak keskeny oszlopokba.

A dinamikus címkék és értékek HTML-escapinggel kerülnek a kártyákba. A fő- és
másodlagos képernyők osztályneveinek CSS-lefedettségét, a mobilnézeti tördelést,
valamint a megosztott fejléc- és üresállapot-segédeket regressziós tesztek védik.

A stílus a meglévő Streamlit-komponensekre épül; nem változtatja meg az adatmodelleket vagy a backend műveleteket.

## Üzleti vezérlőpult és modulindító

A kezdőlap nem üres chat-képernyőként jelenik meg. A felső hero alatt adatvezérelt áttekintés látható:
- felderített vállalatok;
- forrásolt cégdossziéval rendelkező vállalatok;
- indexelt bizonyítékok;
- elmentett cégspecifikus SaaS-ajánlások;
- legutóbbi kutatások, kutatásra váró vállalatok és worker-sorállapot.

A számok kizárólag olvasott Supabase-rekordokból származnak. A hozzá nem férhető vagy nem telepített tábla `—` értéket kap, nem hamis nullát. A kezdőlap 60 másodperces, munkamenet-szintű cache-t és kézi frissítést használ; nem futtat AI-szolgáltatót, kutatást, RPC-műveletet, háttérmunkát, adatbázis-írást vagy e-mail-küldést.

A modulindító három munkafolyamatba csoportosítja a közvetlen megnyitó gombokat:
- **Cégintelligencia:** Cégfelderítés és Leadek, Mély cégkutatás, Cégspecifikus SaaS-ajánló, Piaci lehetőségek
- **Ügyfél- és napi működés:** Ügyfélkapcsolatok, E-mail központ, Feladatközpont, Üzleti analitika
- **Felügyelet és adminisztráció:** Kutatási műveletek, Audit és biztonság, Rendszerbeállítások

A sidebar navigáció megmarad, nem kerülnek be új globális menüpontok. A modulindító gombja csak a meglévő oldalak közötti navigációt végzi.

## Biztonsági és működési korlátok

- A kezdőoldali modulindító nem indít kutatást, nem hív külső AI-szolgáltatást, nem ír adatbázist és nem küld e-mailt.
- A Kutatási műveletek csempe csak a meglévő Auth + `research.read` jogosultság esetén jelenik meg.
- A meglévő oldal- és műveleti jogosultságellenőrzések, valamint emberi jóváhagyási kapuk változatlanok.
- Nem változik a navigáció sorrendje vagy a meglévő oldal-hozzáférés.
- Nincs production adatbázis-módosítás, migráció, deploy vagy host-módosítás.

## Ellenőrzés

A `tests/test_dashboard_app.py` AppTest lefedi a modulindító megjelenését, a fő modulok elérhetőségét és azt, hogy az oldal megnyitása nem indít háttérműveletet. A teljes Python/AppTest/browser ellenőrzést GitHub CI végzi; a CI eredményét külön kell megvárni, mielőtt késznek minősítjük.

## Cégkutatási dosszié-nézet

A Cégkutatás oldal verziózott, bizonyítékközpontú vállalati dosszié-munkaterület:
- vezetői áttekintés strukturált üzleti illeszkedési értékeléssel;
- cégadatok és tények, minden megállapításhoz ellenőrzött forráslinkkel;
- üzleti igényhipotézisek, külön jelölve a bizonyosságot és az alátámasztó forrásokat;
- nyilvános döntéshozói profil;
- egyedi forrásjegyzék és pillanatkép-metaadatok.

A verziók, tények és hipotézisek megkülönböztetése megmarad. A kutatási pontszám nem vásárlási szándék vagy kapcsolatfelvételi engedély. A korábbi Auth/RLS-korlát változatlan; a felület nem használ service-role kerülőutat.

## SaaS-ajánlatok összehasonlítása

A Lead Review cégspecifikus SaaS-ajánlójában az alternatívák önálló kártyaként jelennek meg. A kártyák együtt mutatják a súlyozott illeszkedést, a pontozási dimenziókat, a valós ügyféloldali fizetési jelet, a modell bizonyosságát és a hasonló esetek számát. Az ellenérvek, nyitott kérdések, árazási kontextus, alátámasztó források és ellenbizonyítékok külön lenyitható részben láthatók. A modell szerinti győztes továbbra is csak előzetes ajánlás; emberi validáció nélkül nem lesz elfogadott SaaS-ajánlat.

## Minden modul közös felületi szabályai

A közös stílusréteg minden modul és minden natív Streamlit-tab felületén érvényes: Leadkezelő, cégkutatás, Opportunity Center, ügyfélkapcsolatok, e-mail központ, feladatközpont, analitika, kutatási műveletek, Guardian, audit és beállítások. A metrikák, tabok, táblázatok, expander panelek, adatbeviteli elemek, gombok és üres állapotok egységes, reszponzív megjelenést kapnak. A mobilnézetben a KPI-rácsok, tabok, modul-kártyák és felső sáv a rendelkezésre álló helyhez igazodnak; a mozgáscsökkentési és billentyűzetes fókuszbeállítások érvényesek.

## Mobil- és tesztelési finomítások

Ebben a vizuális körben:
- a mobil státuszsáv rögzített pozícióban, a Streamlit 60 px-es felső eszköztára alatt jelenik meg, így a chat automatikus görgetése sem tolja ki a képernyőről;
- a mobil fő tartalom felső térköze biztosítja, hogy a rögzített sáv ne fedje el az oldalcímeket;
- a modulindító AppTestje nem feltételez előre létrehozott adatbázis-klienst; a navigáció mellékhatásmentességét üres chatállapottal, hiányzó DB sessionnel és nulla SMTP-hívással ellenőrzi.

A böngészős regressziós teszt külön ellenőrzi, hogy a státuszsáv a mobil felső eszköztár alatt, a viewporton belül maradjon. A CI első vizuális körében ez a teszt három böngészőben jelezte a normál dokumentumfolyamban maradó fejléc felcsúszását; a javítás erre a konkrét esetre reagál.


A SaaS-ajánló belépési pontja külön is látható, de a meglévő Leadkezelő oldalon nyílik meg, ahol a kiválasztott céghez tartozó alternatívák és emberi validálás található. A Piaci lehetőségek külön csempe az Opportunity Centerbe vezet, amely több cégen átívelő piaci mintákat és újrahasznosítható SaaS-jelölteket kezel. Ez a két külön feladat a kezdőoldalon is külön útvonalat kap.

## További komponens- és navigációs finomítások

- Az űrlapok, beviteli vezérlők, rádiógombok, jelölőnégyzetek, fájlfeltöltők, csúszkák és fókuszállapotok is egységes stílust kaptak.
- A kezdőoldali modulok három munkafolyamat szerint csoportosulnak: Cégintelligencia; Ügyfél- és napi működés; Felügyelet és adminisztráció.
- A Cégspecifikus SaaS-ajánló külön gyorselérési csempe, de a meglévő Leadkezelőbe navigál. A Piaci lehetőségek csempe az Opportunity Centerbe vezet. Így nem mossuk össze az egyedi céges ajánlást a több vállalatból épített piaci mintákkal.
- Az AppTest külön ellenőrzi mindkét útvonalat.
