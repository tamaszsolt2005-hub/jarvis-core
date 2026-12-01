# JARVIS Company Intelligence Vertical Slice Audit

**Dátum:** 2026-12-01  
**Vizsgált repository/ref:** `tamaszsolt2005-hub/jarvis-core` / `fix/global-research-rpc-auth-client`  
**Vizsgált HEAD:** `1a468b85f99c6cfe653a84f0da7c4a333cf9ee0b`  
**PR:** [#48 – nyitott, nem merge-ölt](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/48)  
**Vizsgálat típusa:** repository-kód, adatfolyam, UI-hívások, tesztstruktúra és workflow-konfiguráció statikus auditja.  
**Fontos korlát:** ebben az auditban nem indítottam workert, schedulert, Gemini-kérést, production adatbázis-műveletet, migrációt vagy deployt. A teszteket nem futtattam lokálisan. A GitHub Actions eredményeket a vizsgált HEAD-hez kötötten ellenőriztem.

## 1. Vezetői összefoglaló

A JARVIS már rendelkezik a központi képesség több fontos építőelemével:

- Google Search groundingra épülő cégfelderítés;
- külön, egy kiválasztott vállalatot kutató Gemini worker;
- forrás-URL-ekhez kötött vállalati tények, pain hipotézisek és lead-fit assessment;
- immutable, verziózott vállalati dossier/snapshot;
- központi evidence/provenance index;
- több vállalatból ismétlődő problémákat kereső mintázatfelismerés;
- SaaS-jelölt, emberi pattern- és candidate-review, valamint evidence-gated evaluator;
- leadenkénti, interaktív AI SaaS-termékjavaslat.

**A teljes, JARVIS által ígért vállalati intelligencia- és ajánlási folyamat azonban még nincs egyetlen, automatikusan végigfutó és tesztelt vertikális szeletté összekötve.** A legnagyobb rés a globális cégfelderítés és a mély, egyedi vállalati kutatás közötti átadás, valamint a cégspecifikus SaaS-ajánlás és a többcéges SaaS-termékötlet-generálás közötti különbség.

A jelenlegi kód tehát nem üres alap: sok építőelem megvan. Ugyanakkor a fő termékígéret – „találd meg a céget, ismerd meg mélyen, tárd fel a valós problémáit, majd válaszd ki és indokold a számára legjobb SaaS-szolgáltatást” – még csak részben teljesül.

## 2. A vizsgált tényleges adatfolyam

### A. Cégfelderítés – megvan, de első körös

**Fő modul:** `global_lead_research.py`

A `research_global_companies()` egy Google Gemini Google Search groundinggal végzett keresési kéréssel legfeljebb 15 céget keres. A találatokat ellenőrzi:
- a cégnév és domain alapú deduplikációval;
- a hivatalos weboldal domainjének grounding-listában való szereplésével;
- a támogatásként megadott pontos source URL grounding-listában való szereplésével;
- a forrásolt tények és nyilvános szakmai vezetői adatok szűrésével.

A mentési út:
- company-only Lead rekord létrehozása/upsertje;
- strukturált `research_evidence` frissítése;
- immutable `company_research_snapshots` rekord mentése;
- a kapcsolatfelvételi engedély változatlanul hamis/nincs megadva, e-mail-küldés nincs.

**Korlát:** ez a hívás egyszerre legfeljebb 15 céget talál meg és ír le. Nem egyenkénti, több körös, dokumentumokra kiterjedő mélykutatás. A prompt nem kér strukturált `pain_hypotheses` vagy `lead_fit_assessment` objektumot; ezért az ebből az útból létrejövő snapshotban ezek hiányoznak. A modell által visszaadott általános `business_need` és `business_fit_score` szöveg a Lead notes mezőbe kerül, nem a worker által használt strukturált assessment-szerződésbe.

### B. Egyedi vállalati kutatás – megvan, de külön útvonalon

**Fő modulok:**
- `company_research_execution.py`
- `company_research_config.py`
- `company_research_runtime.py`
- `company_research_worker.py`
- `company_research_store.py`

A worker egyetlen vállalatot dolgoz fel Google Search groundingot használó Gemini-kéréssel. A strukturált válasz szerződése:
- vállalati tények;
- nyilvános szakmai döntéshozói profil;
- pain hipotézisek;
- lead-fit assessment, confidence, rationale, fit/risk jelek és ajánlott következő kutatási lépés.

A dossier builder csak a grounding metadata pontos URL-jeihez illeszkedő forrásokat fogad el. A pain hipotézisekhez forráskivonatot és korlátozott confidence értéket követel. A snapshot fingerprintelt, verziózott és idempotens. A worker job queue claim/lease/heartbeat/retry/dead-letter és költségelszámolási réteggel rendelkezik.

**Korlát:** a worker jelenleg egy strukturált kutatási választ készít egy provider-hívásból. A kódban nem találtam olyan, a dossier-pipeline-ba integrált többlépcsős kutatási tervet, amely a hiányzó témák alapján újabb kereséseket indít, dokumentumokat letölt, teljes szövegeket feldolgoz, majd a hiányzó bizonyítékokat célzottan pótolja. A worker alapértelmezett kimeneti limitje 2 048 token; konfigurálható, de legfeljebb 4 096 token. A dossier legfeljebb 8 vállalati tényt és 8 pain hipotézist tart meg.

### C. Dossier és dokumentumfeldolgozás – részben megvan

A `company_dossier.py` és `company_research_store.py` a tényeket, forrás URL-eket, pain kivonatokat, döntéshozói adatokat, lead-fit assessmentet és snapshot metaadatokat strukturáltan kezeli.

A grounding metadata URL/title/snippet adataiból a kutatási adapter source recordokat ad tovább, de a dossier builder a forrásokból lényegében a pontos URL-t használja fel; a teljes oldal- vagy dokumentumtartalmat nem archiválja. A mentett tények és pain excerpt-ek modell által előállított strukturált szövegek, amelyek URL-hez kötöttek.

Található külön HTML-audit:
- `web_auditor.py`: legfeljebb 350 KB HTML-t olvas, a címet és legfeljebb az első öt bekezdést (összesen kb. 450 karaktert) adja vissza;
- `dashboard.py::_website_profile()`: egyetlen weboldal legfeljebb 180 KB-os HTML-mintájából legfeljebb 12 000 karaktert elemez, főként weboldal-teljességi jelekhez.

Ezek nem a strukturált Company Research dossier forrásgyűjtő és dokumentumarchiváló folyamatába vannak bekötve. A repository függőségei között nem találtam PDF/DOCX dokumentumkinyerő csomagot vagy külön dokumentum-ingestion modult.

**Következtetés:** jelenleg forrásolt, strukturált webes kutatási kivonat/dosszié van; nem teljes vállalati dokumentumtár vagy teljes szöveges vállalati tudásbázis.

### D. Pain-feltárás és többcéges mintázat – részben összekötve

**Fő modul:** `market_pattern_discovery.py`

A worker snapshot-persister:
1. elmenti az immutable dossier snapshotot;
2. a snapshothoz köti és elmenti a forrásolt pain hipotéziseket;
3. meghívja a `discover_market_patterns()` függvényt;
4. candidate piaci mintázatokat, pain-kapcsolatokat és draft SaaS-jelölteket hozhat létre.

A klaszterezés determinisztikus token/Jaccard heurisztika:
- azonos pain-kategória szükséges;
- legalább két közös tartalmi token;
- legalább 0,45 Jaccard hasonlóság;
- legalább két különböző vállalat;
- csak érvényes source evidence-szel rendelkező, nem elutasított pain használható.

A mintázat `candidate`, a SaaS-jelölt `draft`; nincs automatikus validálás vagy shortlist. A folyamat idempotencia- és párhuzamos beszúrás elleni védelmet tartalmaz.

**Korlát:** a tokenhasonlóság nem érti megbízhatóan a probléma üzleti okát, folyamatkörnyezetét vagy következményét. Két különböző megfogalmazású, de azonos okból fakadó probléma kimaradhat; két hasonló szavakat használó, de más üzleti problémát leíró pain összekapcsolódhat. A heurisztika emberi ellenőrzés nélkül nem alkalmas végleges termékdöntésre.

### E. SaaS-ajánlás – két eltérő funkció, egyik sem teljesíti még önmagában a fő ígéretet

**1. Többcéges SaaS-termékjelölt:** a `market_pattern_discovery.py` egy több cégnél hasonló pain alapján általános draft jelöltet hoz létre. A név a mintázat címéből készül, a summary pedig kifejezetten vizsgálatra váró hipotézis. Ez egy lehetséges újraértékesíthető termékötlet, nem a kiválasztott cég számára kiválasztott, bizonyítottan legjobb szolgáltatás.

**2. Egyedi Lead AI SaaS-termékjavaslat:** a `lead_review_dashboard.py` tartalmaz egy „AI SaaS-termékjavaslat” műveletet. A prompt egy konkrét, újraértékesíthető B2B SaaS-ötletet kér a céghez. A kontextus a notes összefoglalóját, fit/need mezőit, döntéshozói profilt és legfeljebb 10 tényt tartalmazza.

Ez közelebb áll a cégspecifikus ajánláshoz, de jelenlegi formájában:
- egyetlen szöveges generálás, nem strukturált alternatíva-összehasonlítás;
- nem építi be közvetlenül a dossier strukturált pain hipotéziseit és azok teljes bizonyítékláncát;
- nem követel meg ajánlásonkénti forrásreferenciákat és ellenbizonyítékokat;
- nem hasonlítja össze több lehetséges SaaS-ajánlat várható illeszkedését;
- a javaslat Streamlit session state-ben marad, nem tartós, verziózott ajánlási rekord;
- a prompt egy újraértékesíthető termékötletet kér, nem egyértelműen a cég problémájához legjobban illeszkedő, priorizált ajánlatot.

**3. Opportunity evaluator:** a `opportunity_evaluator.py` csak validált market pattern és shortlistelt SaaS-jelölt esetén fut. Hat dimenziót értékel, és a score evidence hivatkozásait a patternhez kapcsolt pain rekordokhoz validálja. Ez az egész többcéges termékötletet értékeli, nem egyetlen célvállalat számára rangsorol SaaS-ajánlatokat.

A `willingness_to_pay` dimenzió különösen fontos korlát: a jelenlegi evaluator a pain rekordok nyilvános webes evidence-ére támaszkodik. A repository [Customer Validation dokumentációja](OPPORTUNITY_CUSTOMER_VALIDATION.md) helyesen kimondja, hogy a nyilvános desk research nem bizonyít tényleges fizetési hajlandóságot. Ezt a score-dimenziót nem szabad valós WTP-mérésként kommunikálni.

## 3. A legfontosabb összekötési hiba

**A globális cégfelderítés és az egyedi, mély kutatási worker nincs közvetlenül összekötve.**

A jelenlegi viselkedés:
1. `research_global_companies()` megtalálja a céget, elment egy elsődleges dossier snapshotot.
2. Ez a globális út nem hívja meg a `persist_company_pain_hypotheses()` vagy `discover_market_patterns()` függvényt.
3. A mély worker útvonal külön queue-ba kerül.
4. A napi refresh planner csak hiányzó vagy alapértelmezetten 30 napnál régebbi dossier-kat választ ki.
5. A Leadkezelő „Kutatás kérése” gombja csak queue-z; nem indít azonnali worker-futtatást.
6. Mivel a globális keresés már friss snapshotot hozott létre, a frissen megtalált céget a normál refresh planner nem választja ki mély kutatásra. A manuális enqueue is ugyanezt a stale/missing planner logikát használja, ezért a friss snapshot miatt `not_eligible` eredményt adhat.

**Hatás:** egy újonnan felkutatott vállalat nem jut automatikusan a mély, pain-feltáró kutatási lépésbe. Ez késlelteti vagy megszakítja a központi termékfolyamatot, és azt is eredményezi, hogy a globális keresésből származó Lead snapshot nem tartalmazza a worker által előállítható strukturált lead-fit assessmentet és pain hipotéziseket.

## 4. Lead scoring – két adatkontraktus

A globális cégfelderítés a `business_fit_score`, `research_confidence` és `fit_evidence` adatokat notes szövegbe írja, és a tényekből `research_evidence` mezőt készít.

A Leadkezelő kutatási prioritása viszont a legfrissebb snapshot `lead_fit_assessment` mezőjéből számol. A worker kutatási promptja és dossier-szerződése előállítja ezt az assessmentet, de a globális felfedező prompt nem.

**Hatás:** a globálisan felkutatott új cégek első snapshotja a Leadkezelő strukturált pontozási útvonalán pontozatlan maradhat akkor is, ha a notes szövegben szerepel egy előzetes fit-score. Két párhuzamos, nem teljesen egyező scoring-adatkontraktus van.

A worker snapshot-persister és a Lead Review dashboard ugyanakkor már képes a snapshotban tárolt `lead_fit_assessment` használatára; a korábbi dokumentumok azon állítása, hogy a worker egyáltalán nem kapcsolódik a Lead pontozási útvonalhoz, a jelenlegi branchre nem pontos.

## 5. Tesztelési lefedettség – komponensek tesztelve, teljes vertikális szelet nincs bizonyítva

A releváns tesztek a repositoryban:
- `tests/test_global_lead_research.py`: grounding, cégduplikáció, mentés, Auth/service-role szétválasztás, kvóta/retry és kutatási minőség.
- `tests/test_company_research_execution.py`: prompt, grounded URL-ek, dossier-validálás, Gemini adapter, heartbeat/lease, token- és költségkorlát.
- `tests/test_company_research_store.py`: snapshot, fingerprint, idempotencia, pain mentés és mintázat/SaaS-jelölt kapcsolat.
- `tests/test_company_research_refresh_job.py` és `tests/test_company_research_refresh_planner.py`: stale kiválasztás, queue és worker ciklus.
- `tests/test_opportunity_discovery_e2e.py`: pain → pattern → SaaS draft → emberi shortlist → evaluator preview út.

**Fontos tesztkorlát:** a `test_opportunity_discovery_e2e.py` előre létrehozott két pain rekorddal indul. Nem futtatja végig a globális cégfelderítést, a mély Gemini kutatást, a dossier buildert, a snapshot-persistert és a queue-t egyetlen közös tesztben. A snapshot-persister teszt külön ellenőrzi a pain/pattern létrehozást, a kutatási worker tesztjei pedig külön a worker ciklust.

Így a tesztek a fő komponensek jelentős részét lefedik, de **nem bizonyítják a teljes cégfelderítés → mélykutatás → dokumentum/dossier → pain → cégspecifikus SaaS-ajánlás folyamatot**.

### CI a vizsgált HEAD-en

A `1a468b85f99c6cfe653a84f0da7c4a333cf9ee0b` commitra ellenőrzött GitHub Actions:
- JARVIS CI: run `46633782290` – SUCCESS
- CodeQL: run `46633782392` – SUCCESS
- dependency vulnerability audit: run `46633782531` – SUCCESS

Ez a repository/CI kód- és izolált tesztkörnyezetének bizonyítéka. Nem élő Gemini-provider smoke, nem teljes production E2E és nem bizonyítja, hogy a scheduled worker vagy a globális kutatási workflow a valós környezetben aktív.

## 6. Megállapítások prioritás szerint

| Prioritás | Megállapítás | Üzleti hatás |
|---|---|---|
| P0 | A globális cégfelderítés nem indítja el közvetlenül a mély, egyedi kutatást; a friss snapshot miatt a stale planner kihagyhatja a céget | A cég megtalálása után nem indul el automatikusan a valódi vállalati intelligenciaépítés |
| P0 | Nincs a dossier-pipeline-ba integrált teljes oldal-/dokumentumgyűjtés és dokumentumkinyerés | A JARVIS nem tudja még a cég nyilvános dokumentumanyagát átfogóan feldolgozni |
| P0 | A cégspecifikus SaaS-javaslat ad hoc, nem strukturált és nem bizonyíték/alternatíva-alapú döntési folyamat | Nem garantálható, hogy a javaslat a cég számára valóban a legoptimálisabb |
| P1 | A globális discovery és a Lead Review eltérő lead-fit adatkontraktust használ | A frissen felfedezett leadek pontozása hiányos lehet |
| P1 | A market-pattern klaszterezés token/Jaccard heurisztika | A problémák üzleti oka és kontextusa alapján téves csoportosítás lehetséges |
| P1 | A WTP score webes pain evidence-ből készülhet | A technikai értékelés tévesen fizetési hajlandóság benyomását keltheti |
| P1 | A teljes vertikális szeletet lefedő integrációs teszt hiányzik | A komponensenként zöld CI mellett is maradhatnak adatfolyam-megszakadások |
| P2 | A worker ütemezett, opt-in workflow; a Lead UI gombja csak queue-z | A friss kutatási kérés nem azonnali, a feldolgozás a scheduler/dispatch működésétől függ |

## 7. Ajánlott végrehajtási sorrend

### 1. lépés – Egyetlen vállalat teljes kutatási útjának összekötése

A globális discovery után a leadet célzottan át kell adni az egyedi kutatási queue-nak. Az első discovery snapshot ne akadályozza a mélykutatást: külön kutatási státusz/coverage vagy explicit `initial_deep_research_required` döntés kell, nem a snapshot életkorának megkerülése.

Elvárt eredmény: új cég → mélykutatási job → grounded dossier → strukturált lead-fit assessment és pain hipotézisek → snapshot → evidence index → pain mentés.

### 2. lépés – Valódi információ- és dokumentumgyűjtés

A kutatási terv azonosítsa a hiányzó témákat, és prioritás szerint gyűjtsön további nyilvános anyagokat:
- hivatalos termék-/szolgáltatásoldalak;
- árképzés, dokumentáció, esettanulmányok és ügyfélreferenciák;
- hírek, közlemények, éves/üzleti jelentések és nyilvános PDF-ek;
- karrieroldalak/álláshirdetések és technológiai jelzések;
- releváns nyilvános szabályzatok, tenderanyagok és egyéb dokumentumok.

Minden letöltéshez URL, cím, forrástípus, dátum, kivonat/tartalom, hash, elérhetőség és eredet szükséges. A hozzáférési korlátokat, robots/terms, adatvédelmi és SSRF-védelmet be kell tartani. A teljes anyaggyűjtés ne jelentsen korlátlan vagy duplikált letöltést.

### 3. lépés – Bizonyíték-alapú problémafeltárás

A tény, a következtetés, a pain hipotézis, az ellenbizonyíték és az ember által validált állítás különüljön el. A kutatási hiányokat és a bizonyosságot is mutassa meg. A pain-ekhez konkrét forráskivonat és visszakereshető eredet kell.

### 4. lépés – Cégspecifikus SaaS-ajánló

A rendszer egy adott vállalat esetében:
- állítson elő több lehetséges SaaS-megoldást/ajánlatot;
- mérje a problémailleszkedést, várható üzleti értéket, sürgősséget, bevezethetőséget, költség/ROI feltételezéseket, kockázatot és bizonyítékminőséget;
- hasonlítsa össze az alternatívákat;
- magyarázza meg, miért a győztes ajánlat a legjobb az adott cégnek;
- mondja ki, ha nincs elég bizonyíték a választáshoz;
- mentse az ajánlást verziózott, forrásolt rekordként emberi felülvizsgálatra.

A többcéges pattern → újraértékesíthető SaaS-ötlet ág maradjon meg, de külön, későbbi termékstratégiai rétegként kapcsolódjon a cégspecifikus ajánlóhoz.

### 5. lépés – Egyetlen teljes integrációs teszt

A CI-ben legyen egy determinisztikus, provider-mockolt teljes teszt:
`company discovery → initial lead → deep research enqueue → worker execution → dossier/snapshot → evidence/pain persistence → company-specific SaaS alternatives → recommendation preview`.

A teszt ellenőrizze a hiányzó forrás, duplikáció, ellentmondás, elégtelen bizonyíték, stale/fresh snapshot, idempotencia és provider-hiba ágakat is. A külső provider tényleges hívása külön, jóváhagyott smoke teszt legyen.

## 8. Biztonsági és release-határok

- Nem történt production adatbázis-módosítás vagy migráció.
- Nem indítottam Gemini-hívást, workert, schedulert vagy workflow-dispatchet.
- Nem történt deploy, hosting-módosítás, outbound e-mail vagy kapcsolatfelvétel.
- PR #48 továbbra is OPEN és NOT MERGED.
- A PR #49 stacked branch állapotát ez az audit nem módosítja.
- A következő kódmódosításokat célzott tesztekkel és GitHub CI-vel kell igazolni. A production E2E külön, későbbi szakasz.

## 9. Kapcsolódó dokumentumok

- [JARVIS központi termékdefiníció](JARVIS_CORE_PRODUCT_DEFINITION.md)
- [Opportunity Engine](OPPORTUNITY_ENGINE.md)
- [Lead Intelligence Center](LEAD_INTELLIGENCE_CENTER.md)
- [Opportunity Customer Validation](OPPORTUNITY_CUSTOMER_VALIDATION.md)
- [Feature-by-feature CI acceptance és live test plan](FEATURE_BY_FEATURE_CI_ACCEPTANCE_AND_LIVE_TEST_PLAN.md)
