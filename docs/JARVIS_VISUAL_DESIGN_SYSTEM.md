# JARVIS – vizuális rendszer és modul-felfedezhetőség

## Cél

A teljes Streamlit-felület egységes, reszponzív, sötét üzleti munkaterületté alakítása úgy, hogy a meglévő navigáció, jogosultságok és jóváhagyási kapuk változatlanul működjenek.

## Közös vizuális rendszer

A `dashboard.py` közös stílusrétege egységesíti:
- a háttérfelületeket, kontrasztot, szegélyeket és akcentusszíneket;
- az oldalcímeket és hierarchiát;
- a KPI-kártyákat, metrikákat és adat-táblákat;
- a tabokat, lenyitható paneleket, űrlapokat, beviteli mezőket és gombokat;
- a sidebar aktív állapotát és mobilnézeti térközeit;
- a mozgáscsökkentési beállítást tiszteletben tartó hover-viselkedést.

A stílus a meglévő Streamlit-komponensekre épül; nem változtatja meg az adatmodelleket vagy a backend műveleteket.

## Kezdőoldali modulindító

Az üres chat-kezdőoldal vizuális modulindítót mutat, rövid leírással és közvetlen megnyitó gombbal:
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
