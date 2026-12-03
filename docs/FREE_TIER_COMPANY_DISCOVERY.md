# Ingyenes globális cégfelderítés

## Működési útvonal

1. A Tavily Basic Search legfeljebb 12 nyilvános webes találatot ad jelölt URL-ként.
2. A Gemini 3.8 Flash URL Context eszközzel lekéri a jelölt oldalakat.
3. A JARVIS kizárólag a Gemini URL Context által sikeresen visszaigazolt URL-ekből fogad el forrást.
4. A cégdosszié, a bizonyítékok és a Lead-mentés meglévő validációs útvonala változatlanul működik.
5. A kutatás nem ad kapcsolatfelvételi engedélyt, nem gyűjt privát elérhetőséget, és nem küld e-mailt.

A Google Search grounding eszköz nincs bekapcsolva. Nincs fizetős fallback, automatikus upgrade vagy újrapróbálkozás a Tavily keresésnél.

## Ingyenes Tavily-kulcs

A Tavily Researcher csomag jelenlegi ajánlata 1 000 API-kredit havonta, bankkártya nélkül. A Basic Search kérés 1 kreditet használ; a csomag keretének elfogyása után a kérések leállnak, kivéve ha a fiók tulajdonosa külön fizetős csomagot vagy pay-as-you-go szolgáltatást kapcsol be.

- Regisztráció és API-kulcs: https://www.tavily.com/
- Aktuális csomagok: https://www.tavily.com/pricing
- A JARVIS által olvasott titok neve: `TAVILY_API_KEY`

## Kulcs beállítása

**GitHub Actions:** repository → Settings → Secrets and variables → Actions → Repository secrets → New repository secret. Név: `TAVILY_API_KEY`. Az érték a Tavily Dashboardban létrehozott API-kulcs.

**Streamlit/Codespaces futtatás:** add meg a `TAVILY_API_KEY` értéket a futtatási környezet titkos változójaként vagy a helyi, nem verziókezelt `.streamlit/secrets.toml` fájlban. A kulcsot soha ne commitold, ne írd naplóba, és ne küldd el chatben.

Ha a kulcs hiányzik, a globális cégfelderítés fail-closed módon leáll; Gemini-kliens sem jön létre. A már ismert domainre futó URL Context célzott kutatás ettől független.

## Költségvédelmi határok

- Tavily: kizárólag `search` végpont, `basic` mélység, egy keresési kérés futásonként.
- Tavily: nincs retry, crawl, extract vagy fizetős fallback.
- Gemini: kizárólag URL Context; Google Search grounding nincs engedélyezve.
- Gemini: legfeljebb egy generálási kérés futásonként; automatikus retry nincs, hogy hiba esetén se sokszorozzuk a kvótahasználatot.
- A globális leadkutatási automatizmus adatbázis-kapcsolója továbbra is kikapcsolt állapotban marad, amíg külön döntés nem születik.
- A kód és az izolált tesztek nem bizonyítják a külső fiók kulcsának meglétét vagy a szolgáltatói kvóta aktuális állapotát.
