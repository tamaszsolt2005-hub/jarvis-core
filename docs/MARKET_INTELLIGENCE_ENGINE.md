# JARVIS Market Intelligence – időbeli piaci jelzések és lehetőségfeltárás

**Állapot:** a forrásolt, több vállalatra kiterjedő problémafeltárás, az időablakos trendfigyelés és a külső RSS-alapú piaci figyelés kódja bekerült az Opportunity Centerbe, az Analitikába és a napi briefingbe. Az ütemezett gyűjtés adatbázis-migráció és külön engedélyezés után aktiválható.  
**Fejlesztési ág:** `feat/multi-sender-email-accounts`

## Meglévő képességek

- A cégkutatás strukturált, forrás URL-lel és kivonattal alátámasztott üzleti problémahipotéziseket ment.
- A `market_pattern_discovery.py` különböző cégek forrásolt problémáit determinisztikusan klaszterezi.
- A klaszterekből piaci mintázatjelölt és SaaS-ötlet draft készül; ismételt futás idempotens.
- A mintázat emberi review-val validálható/elutasítható.
- Az Opportunity Engine hat dimenzióban tud értékelési előnézetet készíteni: probléma-bizonyíték, üzleti érték, fizetési hajlandóság, megvalósíthatóság, újrahasznosíthatóság és kockázat.
- A shortlist, értékelés, jóváhagyás, evidence audit és ügyfélvalidáció elkülönített kapukon halad.

## Új időbeli trendfigyelés

A `market_trend_intelligence.py` az időbélyegzett, forrásolt `business_pain_hypotheses` rekordokat két azonos hosszúságú ablakban hasonlítja össze. Alapértelmezésben az utolsó 30 napot az azt megelőző 30 nappal veti össze; az Opportunity Centerben 30/60/90 nap választható.

- Problématerületenként számolja az újonnan rögzített jelzéseket és az érintett különböző cégeket.
- Különbözteti meg az erősödő, új, stabil, gyengülő és kevés adattal rendelkező kategóriákat.
- Erősödő/új trendet csak legalább 3 aktuális jelzés és 2 különböző cég esetén értelmez.
- Elutasított, forrás nélküli, duplikált vagy dátum nélküli rekord nem növeli a trendet.
- A trend az adatbázisba újonnan bekerült kutatási jelzések változását mutatja, nem a teljes piac reprezentatív gyakoriságát. A kutatási volumen növekedése önmagában nem bizonyítja, hogy a piaci probléma gyakoribb lett.

Az Opportunity Center új **Piaci trendek** füle a kategóriákat és az összehasonlított időszakokat mutatja. A napi vezetői briefing ugyanennek a read-only riportnak az értelmezhető eredményeit is összefoglalja.

## Külső piacfigyelés

A folyamatos RSS-alapú piaci, technológiai és szabályozási adatgyűjtés külön adatfolyama, ütemezése, forrásai és biztonsági kapui: [Külső piaci intelligencia](EXTERNAL_MARKET_INTELLIGENCE.md). A versenytárskutatás nem elsődleges fókusz.

## Korlátok és következő működési kapu

- A belső trendmotor a már rögzített cégprobléma-jelzéseket hasonlítja össze; a külön külső gyűjtő 11 nyilvános RSS-forrást ellenőriz hatóránként, ha a migrációk telepítve vannak, a workflow az alapértelmezett ágra került és az adatbázis-kapcsoló engedélyezett.
- A külső gyűjtő nem teljes webes feltérképezés és nem valós idejű hírszkennelés. Feed-összefoglalókat és eredeti hivatkozásokat rögzít; a források frissessége és elérhetősége a külső szolgáltatótól függ.
- A jelzéseket kulcsszó-alapú egyezéssel veti össze a cégdossziékkal és problémahipotézisekkel, majd a kapcsolt piaci mintázatokra és SaaS-ötletekre mutat. Ez kutatási támpont, nem szemantikus AI-bizonyítás.
- A versenytárskutatás nem elsődleges cél; nincs célzott versenytárs-figyelés.
- A trend nem változtatja meg a market pattern státuszát vagy az opportunity score-t.
- A fizetési hajlandóságot továbbra is első kézből származó interjú, költségkeret-jelzés vagy pilot igazolhatja; desk research nem helyettesíti.
- Nincs automatikus modelltréning, scoring-kalibráció vagy outreach.
- A felület a meglévő közös munkaterület és adat-hozzáférési modell szerint működik; nincs felhasználónkénti üzleti adattulajdonlás.

## Tesztelés

A `tests/test_market_trend_intelligence.py` lefedi az időablakos változásbesorolást, a minimum mintaküszöböket, az elutasított/forrás nélküli/dátum nélküli rekordok kizárását, a duplikációt és az érvénytelen paramétereket. A kód GitHubra került; az új célzott tesztet még futtatni kell helyi környezetben. CI-t nem indítottunk.
