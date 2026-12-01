# JARVIS – központi termékdefiníció és fejlesztési alapelv

**Dátum:** 2026-12-01  
**Státusz:** a JARVIS termékének elsődleges, felülíró definíciója  
**Forráság:** `fix/global-research-rpc-auth-client` (PR #48; nyitott, nem merge-ölt)

## 1. A JARVIS valódi fő célja

A JARVIS elsődleges feladata, hogy az interneten felkutatott vállalatokról a lehető legteljesebb, releváns és ellenőrizhető információs képet építse fel, majd ennek alapján kiválassza és megindokolja, **melyik SaaS-szolgáltatás lenne az adott vállalat számára a legoptimálisabb ajánlat**.

A JARVIS nem elsősorban CRM, e-mailküldő, leadlista-kezelő vagy általános SaaS-ötletgenerátor. Ezek támogató alrendszerek. A termék központi értéke a vállalati intelligencia: egy adott cég megértése nyilvános forrásokból és dokumentumokból, a tényleges üzleti igényeinek/problémáinak feltárása, majd a legjobb SaaS-megoldás kiválasztása.

**A JARVIS alapvető kérdése: „Mit tudunk erről a vállalatról, milyen üzleti problémái és kielégítetlen igényei vannak, és ezekre melyik SaaS-szolgáltatás adná a legnagyobb, bizonyítékokkal alátámasztható értéket?”**

## 2. A központi end-to-end folyamat

1. **Vállalat felkutatása:** cégek megtalálása az interneten, többek között weboldalak, cégadatbázisok, hírek, szakmai és közösségi oldalak, álláshirdetések, technológiai nyomok, nyilvános dokumentumok és más releváns források alapján.
2. **Információ- és dokumentumgyűjtés:** a vállalatról elérhető releváns anyagok összegyűjtése, archiválása/hivatkozása, metaadatolása és feldolgozása. A cél a lehető legteljesebb kép, nem a vak mennyiségi gyűjtés: a relevancia, forrásminőség, frissesség, függetlenség és jogszerű hozzáférés elsődleges.
3. **Vállalati dosszié felépítése:** egységes, időbélyegzett, forrásolt cégprofil a vállalat tevékenységéről, méretéről, piacáról, ügyfélköréről, működéséről, technológiai környezetéről, folyamatairól, változásairól, céljairól és ismert kihívásairól. A tényekhez forrás, dátum és eredet tartozik.
4. **Üzleti problémák és igények feltárása:** explicit és közvetett jelzések elemzése; lehetséges szűk keresztmetszetek, költség-, idő-, bevétel-, megfelelési és hatékonysági problémák azonosítása. A közvetett következtetés hipotézis, nem bizonyított tény.
5. **Bizonyítékok összekapcsolása:** több forrás összevetése, ellentmondások, hiányzó adatok, elavult információk, duplikátumok és bizonytalanság jelzése. A forrásból származó tény, a modell következtetése és az ember által validált állítás különüljön el.
6. **SaaS-megoldások felkutatása és illesztése:** a vállalat problémáihoz illő meglévő vagy tervezhető SaaS-megoldások alternatíváinak azonosítása és összehasonlítása. Nem egy általános termékötletet kell ráerőltetni a cégre: a vállalati bizonyítékokból kell kiindulni.
7. **Optimális ajánlás kiválasztása:** rangsorolás problémailleszkedés, várható üzleti érték/ROI, sürgősség, fizetési hajlandóságra utaló jelek, bevezethetőség, integrációs/technikai megvalósíthatóság, versenyhelyzet, kockázat és bizonyítékminőség alapján. Hiányos bizonyíték esetén a rendszer mondja ki, hogy nem tud megbízható győztest választani.
8. **Ajánlási dosszié és emberi döntés:** minden ajánláshoz legyen „miért ez a cég”, „mi a probléma”, „milyen bizonyíték támasztja alá”, „mi az ellenbizonyíték/mi hiányzik”, „miért ez a SaaS és miért nem az alternatívák”, valamint várható érték és bizonytalanság. Külső kapcsolatfelvétel vagy végrehajtás csak a meglévő jóváhagyási kapukon át történhet.

## 3. Mit jelent a „minél több információ”?

Nem a nyers dokumentumszám maximalizálása a cél. A JARVIS-nak a lehető legnagyobb **hasznos információs lefedettséget** kell elérnie. Ehhez:
- különböző, egymástól független forrásokat részesít előnyben;
- rögzíti a forrás URL-jét, típusát, publikálási/lekérési dátumát és a kinyert állításokat;
- felismeri az ismétlődő, másolt vagy egymásra hivatkozó tartalmakat;
- megőrzi a releváns dokumentumok és oldalak visszakereshető eredetét;
- jelzi az elavult, gyenge, ellentmondó vagy hiányzó információt;
- a további kutatást a várható információérték és a várható költség alapján priorizálja;
- tiszteletben tartja a hozzáférési korlátozásokat, adatvédelmi és jogi követelményeket.

## 4. A támogató rendszerek helye

| Alrendszer | Szerepe a központi célhoz képest |
|---|---|
| Global Lead Research / cégfelderítés | Megtalálja a vizsgálandó vállalatokat |
| Company Research / worker / queue | Elvégzi és kezeli a mélyebb kutatást |
| Dossier / snapshots / evidence | Tárolja a vállalati tudást és annak forrásait |
| Pain hypotheses | Feltárja a vállalat problémáit és igényeit |
| Cross-company patterns | Több vállalatnál ismétlődő problémákat ismer fel |
| SaaS opportunities / evaluator | SaaS-megoldásokat generál, hasonlít össze és értékel |
| Intelligence Graph / Evidence Audit | Visszakövethetővé teszi a tényeket, kapcsolatokat és ellentmondásokat |
| Human review / approvals | Emberi ellenőrzést és döntést biztosít |
| CRM / email / tasks / lifecycle | Az elfogadott ajánlások utáni ügyfélfolyamatot kezeli |
| Outcome learning / benchmark | Később visszaméri, hogy az ajánlások és döntések mennyire bizonyultak helyesnek |
| Data Quality Guardian | A tárolt vállalati adatok és kapcsolatok minőségét ellenőrzi |

A CRM, az e-mail, a taskok és az ügyfél-életciklus fontos, de **nem ezek határozzák meg a JARVIS termékidentitását**. Ezek az elemzésből születő ajánlás hasznosítását és az eredmény későbbi visszamérését támogatják.

## 5. A fejlesztés helyes prioritási sorrendje

### P0 – Vállalati kutatás mélysége és lefedettsége
- többféle webes és dokumentumforrás felkutatása;
- forrás- és dokumentumkinyerés, normalizálás, deduplikáció;
- strukturált vállalati dosszié, időbeli változáskövetés;
- forrásproveniencia és állításszintű bizonyíték;
- kutatási hiányok és következő legjobb kutatási lépés meghatározása.

### P0 – Problémafeltárás és SaaS-illesztés
- üzleti folyamatok, fájdalompontok és kielégítetlen igények feltárása;
- tények és következtetések szétválasztása;
- több lehetséges SaaS-megoldás előállítása és összehasonlítása;
- vállalatspecifikus illeszkedési és várható érték pontozás;
- magyarázható, bizonyítékokkal alátámasztott ajánlás.

### P1 – Többvállalatos tanulás és minőség
- cross-company mintázatok;
- forrásminőség, frissesség és ellentmondáskezelés;
- kutatási prioritás és költség/érték optimalizálás;
- Data Quality Guardian és teljes evidence audit;
- emberi döntési benchmark.

### P2 – Ajánlások üzleti hasznosítása
- CRM, ügyfél-életciklus, feladatok és e-mail-folyamatok;
- jóváhagyott kapcsolatfelvétel;
- válaszok és üzleti eredmények rögzítése;
- outcome learning, amely visszacsatol a kutatási és ajánlási minőségbe.

A fenti sorrend termékprioritás, nem állítás arról, hogy az összes korábbi modul hibás vagy felesleges. A már meglévő komponenseket újra kell használni és a központi folyamatba kell integrálni.

## 6. A készültség mérésének helyes mércéje

A JARVIS legfontosabb elfogadási egysége egy teljes, vállalatspecifikus kutatási és ajánlási eset. Egy kiválasztott vállalatnál a rendszernek bizonyíthatóan végig kell mennie ezen:

- megtalálja a céget és felépíti az entitásazonosságát;
- releváns, változatos és visszakereshető forrásokat gyűjt;
- átfogó, friss és forrásolt dossziét készít;
- a fontos állításokat bizonyítékokhoz kapcsolja;
- feltárja a problémákat, igényeket és bizonytalanságokat;
- több SaaS-alternatívát mérlegel;
- kiválasztja és megindokolja a legjobb illeszkedést;
- megmutatja az ellenérveket és a hiányzó információkat;
- emberi felülvizsgálatra alkalmas ajánlási csomagot ad.

**Elsődleges minőségi mutatók:** kutatási lefedettség, releváns források száma és függetlensége, állítások bizonyítottsága, dosszié frissessége, problémák pontossága, SaaS-ajánlás relevanciája, alternatívák összehasonlításának minősége, bizonytalanság helyes jelzése és emberi elfogadási arány. A nyers forrás- vagy dokumentumszám önmagában nem minőségi mutató.

A kód/CI státuszt, a külső szolgáltatói működést és a production E2E bizonyítékot továbbra is külön kell kezelni. A CI zöld eredménye nem jelent production-validációt.

## 7. A korábbi értékelés helyesbítése

A korábbi, CRM- és teljes ügyfélszerzési vertikális folyamatot középpontba helyező 6/10-es kódhasználhatósági becslés nem megfelelő mérce a JARVIS valódi céljához, ezért azt nem tekintjük érvényes termékértékelésnek. A CRM/outreach lánc részleges készültsége nem azonos a JARVIS központi vállalati intelligencia- és SaaS-ajánló képességének készültségével.

A központi funkció készültségét külön kell auditálni a fenti teljes kutatási és ajánlási vertikális szelet alapján. Ezt a dokumentáció önmagában nem bizonyítja; a repository kódjának, tesztjeinek és később a valós kutatási eredményeknek a vizsgálata szükséges.

## 8. Fejlesztési és biztonsági szabályok

- Először a központi kutatási/ajánlási folyamat meglévő kódját és hiányzó összekötéseit kell feltérképezni; ne építsünk párhuzamos rendszert.
- Minden új funkcióhoz célzott teszt, majd teljes GitHub CI szükséges; a dokumentáció csak az azonos HEAD-en igazolt eredményt állíthatja.
- A tény, modellkövetkeztetés, hipotézis és ember által validált állítás különüljön el.
- A kutatás legyen költségtudatos, idempotens, auditálható és forrás-visszakövethető.
- A rendszer ne találjon ki adatot, dokumentumot, forrást vagy SaaS-illeszkedést.
- Külső kapcsolatfelvétel, e-mailküldés és üzleti művelet emberi jóváhagyás nélkül nem indulhat.
- Production migráció, adatírás, deploy, worker/scheduler aktiválás és hosting változtatás külön jóváhagyás nélkül tilos.
- A PR #48 és PR #49 nyitott státusza, valamint a korábban rögzített release gate-ek változatlanok.

## 9. Kapcsolódó dokumentumok

- [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md)
- [Fejlesztési roadmap](JARVIS_DEVELOPMENT_ROADMAP.md)
- [Aktuális állapot és következő lépések](CURRENT_STATE_AND_NEXT_STEPS.md)
- [Funkciónkénti CI-elfogadás és későbbi éles tesztelés](FEATURE_BY_FEATURE_CI_ACCEPTANCE_AND_LIVE_TEST_PLAN.md)
- [Data Quality Guardian](DATA_QUALITY_GUARDIAN.md)
- [Company Intelligence Vertical Slice Audit](JARVIS_COMPANY_INTELLIGENCE_VERTICAL_SLICE_AUDIT.md)
