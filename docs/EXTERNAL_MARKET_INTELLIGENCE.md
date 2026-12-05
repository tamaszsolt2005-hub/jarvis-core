# JARVIS – Külső piaci intelligencia és folyamatos figyelés

**Fejlesztési ág:** \`feat/multi-sender-email-accounts\`  
**Adatgyűjtési ütemezés:** 6 óránként  
**Automatizmus alapállapota:** kikapcsolva, külön engedélyezendő

## Cél és fókusz

A JARVIS a meglévő cégkutatási, problémahipotézis-, piaci mintázat- és SaaS-lehetőség adatok mellé külső fejleményeket gyűjt. A fókusz nem célzott versenytárskutatás, hanem az új üzleti igények, technológiák és szabályozási változások felismerése.

A figyelés minden SaaS-tématerületet nyitva hagy; nem korlátozódik egyetlen iparágra vagy terméktípusra.

## Források

A kezdeti, 11 forrásból álló, kulcs nélküli és fizetős API-t nem igénylő RSS-készlet:

- Globális üzleti és szoftverpiaci hírek – kisvállalati, vállalati, automatizálási és szoftveres témák.
- Európai üzleti és digitális piaci hírek.
- Több iparágat lefedő vertikális SaaS-igények: egészségügy, pénzügy, gyártás, logisztika, építőipar, oktatás, kiskereskedelem, vendéglátás, ingatlan, jogi szolgáltatások, mezőgazdaság és energia.
- Új AI-eszközök, agentikus megoldások és automatizálási termékek.
- arXiv cs.AI – mesterséges intelligencia és alkalmazott kutatás.
- arXiv cs.SE – szoftverfejlesztés és szoftvermérnökség.
- Hacker News – technológiai fejlemények.
- EU digitális, AI- és adatvédelmi szabályozás – Európai Bizottság, EUR-Lex és EDPB domainekre szűkített hírcsatorna.
- Magyar szabályozás és adatvédelem – magyar, NAIH és kapcsolódó témák.
- EU AI Act végrehajtás és útmutatók.
- Ágazati szabályozás: pénzügy, egészségügy, kiberbiztonság, környezetvédelem és digitális piacok.

A Google News RSS lekérdezések aggregált hírforrások; nem helyettesítik az adott jogszabály, hatósági közlemény vagy eredeti kutatási dokumentum ellenőrzését. A jelzés eredeti cikklinkjét a felület megmutatja, amikor a feed ezt szolgáltatja.

## Adatfolyam

1. A GitHub Actions hatóránként elindítja a gyűjtőt.
2. A futás először a Supabase \`market_intelligence_watch\` automatizmus-kapcsolóját ellenőrzi. Hiányzó vagy tiltott állapot esetén nem gyűjt.
3. A gyűjtő csak a kódban rögzített HTTPS feed-allowlist URL-jeit tölti le. Nem követ HTTP-átirányítást, nem kér le cikkoldalakat, és nem fogad el adatbázisból származó tetszőleges feed URL-t.
4. Feedenként legfeljebb 100 elemet dolgoz fel, a feed válaszmérete legfeljebb 2 MB. ETag és Last-Modified feltételes kérést használ, ha a szolgáltató támogatja.
5. A cikk URL-je normalizáltan egyedi; ismételt feed-futtatás nem hoz létre új rekordot ugyanarra az URL-re.
6. A jelzés címét, feedből kapott összefoglalóját, eredeti URL-jét, forrását, publikálási és begyűjtési idejét, témacímkéit tárolja.
7. Minden futás és feed-állapot naplózódik; a hibáknál csak korlátozott hibakód kerül a naplóba.

A gyűjtő nem hív Gemini-t, nem használ fizetős kereső API-t, és nem küld e-mailt vagy más megkeresést.

## Összevetés a JARVIS belső tudásával

A külső jelzések az Opportunity Center **Külső figyelés** fülén jelennek meg. A JARVIS kulcsszó-alapú, magyarázható egyezést keres a meglévő \`business_pain_hypotheses\` rekordokkal:

- megmutatja a kapcsolódó cégprobléma-hipotéziseket és cégeket;
- a kapcsolt problémákon keresztül visszamutat a meglévő piaci mintázatokra és SaaS-ötletekre;
- a cégdossziék összefoglalóit, iparági adatait és strukturált kutatási tényeit is összeveti az új jelzésekkel;
- megmutatja az egyező kifejezéseket;
- külön kezeli a piaci hírt, technológiai és szabályozási jelzést;
- nem állít ok-okozati kapcsolatot, keresletet vagy fizetési hajlandóságot.

A napi vezetői briefing a legfrissebb külső jelzésekből rövid összefoglalót készít. A JARVIS chat piaci, technológiai, szabályozási és SaaS-lehetőség kérdéseknél a legfrissebb RSS-jelzéseket is betölti a válasz kontextusába. Az Analitika fül a begyűjtött jelek, aktív feedek és futások számát is mutatja. A feedből érkező szöveg nem megbízható utasítás, csak feldolgozandó külső adat.

## Biztonsági és működési korlátok

- A \`market_intelligence_sources\`, \`market_intelligence_signals\` és \`market_intelligence_runs\` táblák RLS-védettek. Az Authenticated munkamenet olvashat; az írás a backend \`service_role\` kliensére korlátozott. Anon hozzáférés nincs.
- Az automatizmus-kapcsoló kezdetben **false**. Bekapcsolása a Rendszervezérlőben, hitelesített munkamenettel és indoklással történik.
- A GitHub Actions ütemezés csak akkor fut, ha a workflow a repository alapértelmezett ágára is bekerül; a feature branch önmagában nem aktivál ütemezett futást.
- A futáshoz a meglévő \`SUPABASE_URL\` és \`SUPABASE_SERVICE_ROLE_KEY\` GitHub Actions secret szükséges. Gemini API-kulcs nem kell.
- A gyűjtés nem változtat leadet, cégdossziét, piaci mintázat-státuszt vagy SaaS-pontszámot.
- A kulcsszó-egyezés nem szemantikus AI-elemzés; zajos vagy hiányos lehet, ezért kutatási támpont.
- Az RSS-feedek elérhetősége, tartalma és frissítési gyakorisága a külső szolgáltatótól függ. A hatórás ütemezés nem garantál folyamatos, valós idejű lefedettséget.
- Nem történik célzott versenytárskutatás, teljes webes feltérképezés, automatikus üzleti döntés vagy outreach.

## Telepítés és aktiválás

1. A \`20261206100000_external_market_intelligence.sql\`, \`20261206110000_extend_market_intelligence_automation_rpc.sql\`, \`20261206120000_expand_external_market_intelligence_sources.sql\` és \`20261206130000_localize_hungarian_regulation_feed.sql\` migrációkat ebben a sorrendben, először izolált/staging Supabase környezetben kell alkalmazni és ellenőrizni. Production DB-re ez a fejlesztés nem alkalmazta.
2. A GitHub Actions repository secrets között ellenőrizni kell a meglévő Supabase URL-t és service-role secretet. A secret értéke nem kerül a repositoryba.
3. A workflow az alapértelmezett ágra történő bekerülés után hatóránként indulhat.
4. A Rendszervezérlő oldalon a **Külső piaci intelligencia** kapcsolót külön, indoklással kell engedélyezni.
5. Az első sikeres futás után az Opportunity Centerben ellenőrizhető a forrásállapot, a jelzések, a kapcsolódó cégdossziék, problémahipotézisek, piaci mintázatok és SaaS-ötletek.

## Tesztelési állapot

A parser, URL-normalizálás, feed-allowlist, ETag, forrás-kapcsolat, duplikáció és worker-kapcsoló tesztjei bekerültek a repositoryba. A célzott tesztcsomag és a migráció izolált Supabase környezetben történő alkalmazása még hátravan. GitHub Actions futtatást nem indítottunk.


## Állapot és folytatási pont – félretéve, helyi gépes ellenőrzésre vár

**Állapot: a kód és a dokumentáció elkészült, az automatikus külső adatgyűjtés nincs aktiválva.** A fejlesztést itt szándékosan megállítjuk addig, amíg a fejlesztői gép és az izolált Supabase-környezet ismét elérhető.

### Eddig elkészült
- A külső RSS-források és a hatórás GitHub Actions ütemezés kódja bekerült.
- A jelzések összevetése a JARVIS cégdossziéival, problémahipotéziseivel, piaci mintázataival és SaaS-ötleteivel bekötve.
- A piaci jelzések megjelenítése az Opportunity Centerben, a JARVIS chat kontextusában, a napi briefingben és az Analitikában.
- A négy szükséges adatbázis-migráció és a célzott tesztek elkészültek.

### Folytatás, amikor a fejlesztői gép elérhető
1. A négy migráció alkalmazása kizárólag az izolált helyi Supabase-környezetben, ebben a sorrendben:
   - `20261206100000_external_market_intelligence.sql`
   - `20261206110000_extend_market_intelligence_automation_rpc.sql`
   - `20261206120000_expand_external_market_intelligence_sources.sql`
   - `20261206130000_localize_hungarian_regulation_feed.sql`
2. A célzott piaci intelligencia-, dashboard- és analitikai tesztek futtatása; a hibák javítása és az eredmények dokumentálása.
3. Ellenőrizni, hogy a források és a futásállapotok helyesen jelennek-e meg a felületen.
4. Csak ezután, külön egyeztetéssel lehet a workflow-t az alapértelmezett ágra vinni, majd az automatizmust engedélyezni a Rendszervezérlőben.

### Amíg ez nincs elvégezve
- Ne engedélyezd a `market_intelligence_watch` automatizmust.
- Ne alkalmazd a migrációkat hosted vagy production Supabase-adatbázisra.
- Ne tekintsd a hatórás gyűjtést működő, aktív szolgáltatásnak.
- Ne nyiss PR-t, ne merge-ölj és ne indíts élesítést külön jóváhagyás nélkül.

**Folytatás innen:** először a négy migráció izolált helyi alkalmazása és a célzott tesztek. A fejlesztés jelenleg parkolópályán van; nincs szükség most semmilyen helyi műveletre.
