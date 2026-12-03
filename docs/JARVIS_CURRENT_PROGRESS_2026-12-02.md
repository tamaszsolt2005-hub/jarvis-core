> **TÖRTÉNETI ÁLLAPOT – 2026-12-02:** ezt a naplót a [2026-12-03-i aktuális fejlesztési napló](JARVIS_CURRENT_PROGRESS_2026-12-03.md) váltotta fel. A 2026-12-03-i coverage- és CI-eredményeket ott kell követni.

# JARVIS – aktuális fejlesztési napló és hátralévő érdemi feladatok

**Frissítve:** 2026-12-02  
**Repository:** `tamaszsolt2005-hub/jarvis-core`  
**Teljes pytest futással ellenőrzött kódcommit:** `55356e177b54cb7f49b3adc6551fc52a4c63d450`  
**Később mainre került provider-smoke kód:** `c5f2f1b6b9e01fd4bebdf37d92bf918893fca063` (a hozzá tartozó új tesztek még nincsenek lefuttatva)  
**Állapot:** a kódtesztek zöldek; a teljes éles üzemi készültség még nincs igazolva.

> Ez a dokumentum a 2026-12-02-i fejlesztési állapot elsődleges összefoglalója. A korábbi, eltérő commitra vagy release-állapotra vonatkozó dokumentumok történeti anyagok; az itt rögzített későbbi tények az irányadók.

## 1. Legutóbbi változtatások

### Felület és közös vizuális rendszer
- Központi, egységes JARVIS vizuális rendszer került a Streamlit alkalmazásba: tipográfia, színek, kártyák, állapotjelzések, oldalcímek, űrlapok, táblázatok és reszponzív viselkedés.
- A globális stílus egyetlen közös inicializálási pontból töltődik be; a korábbi modulonkénti, egymástól eltérő stílusblokkok kivezetésre kerültek.
- A kezdőoldal, analitika, leadkezelés, kutatási műveletek, ügyfél- és e-mail modulok a közös rendszerhez igazodnak.
- A vizuális rendszer leírása: [JARVIS Visual Design System](JARVIS_VISUAL_DESIGN_SYSTEM.md).

### Dashboard és működési stabilitás
- A dashboard induló felületi végrehajtása `main()` belépési pont mögé került, így az importálás nem indítja el önmagában az alkalmazás teljes UI-folyamatát.
- A régi, egymásba ágyazott Streamlit login-form szerkezet helyett külön beviteli mező és gomb kezeli a belépést, a meglévő jelszóellenőrzés megtartásával.
- A jelenlegi alapértelmezett belépés egyetlen dashboard-jelszót használ a `JARVIS_DASHBOARD_PASSWORD` titkos konfigurációból; nem igényel Supabase Auth-felhasználói fiókot. A külön Supabase Auth-alapú belépés csak a `JARVIS_SUPABASE_AUTH_LOGIN_ENABLED` vagy `JARVIS_AUTH_RBAC_ENFORCED` konfiguráció bekapcsolásával aktív. A mostani, egyfelhasználós fejlesztési szakaszban a belépést nem kapcsoljuk ki, és az Auth-módra sem váltunk át addig, amíg az egyetlen tulajdonosi fiók és a jogosultsági folyamat nincs végigtesztelve.
- A tesztkörnyezet böngészős belépési hitelesítő adatai el vannak választva a helyi secrets konfigurációtól; ez kizárólag tesztelési izoláció, nem a JARVIS hitelesítésének gyengítése.

### Tesztelési javítások
- A chat válaszszerződés tesztjeinek regex- és whitespace-ellenőrzései stabilabbak lettek.
- A böngészős analitika-tesztek a ténylegesen látható, nem nulla méretű grafikonokat számolják, és megvárják az időszakváltás utáni újrarenderelést.
- A böngészős tesztben a lokális secrets fájl nem írhatja felül a tesztjelszót.
- A legutóbbi hibás Python idézőjelezés javítva lett a `tests/test_dashboard_browser.py` fájlban.

## 2. Tesztbizonyíték

A fejlesztő által a legutóbbi main frissítés után futtatott ellenőrzések:

| Ellenőrzés | Eredmény |
|---|---:|
| Böngészős dashboard tesztek | 3 sikeres |
| Analitika időszakválasztó / diagram AppTest | 1 sikeres |
| Teljes pytest csomag | **1563 sikeres, 3 kihagyott** |
| Python szintaktikai ellenőrzés a böngészős tesztre | sikeres |

A tesztek zöld állapota a tesztkörnyezetben ellenőrzött kódot igazolja. Nem bizonyítja önmagában az élő Gemini/Search szolgáltatói kapcsolatot, a teljes production jogosultsági útvonalat vagy a telepített alkalmazás üzemi működését.

## 3. Production adatbázis állapota

A production Supabase projekt migrációs naplója a 2026-12-02-i ellenőrzéskor **48 alkalmazott migrációt** tartalmazott. A korábban függőben lévő két jogosultság-szűkítő migrációt azóta sikeresen alkalmaztuk:

- `20261125170000_enforce_atomic_task_write_privileges.sql`
- `20261126130000_enforce_atomic_company_lead_writes.sql`

A hét korábban egyeztetett migráció verziója és neve szintén szerepel a production ledgerben:

1. `20261201000524_fix_worker_control_auth_and_market_pattern_index`
2. `20261201010000_capture_human_decision_prediction_snapshots`
3. `20261201020000_company_saas_recommendations`
4. `20261201021000_company_saas_recommendation_reviews`
5. `20261201022000_link_email_drafts_to_saas_recommendations`
6. `20261201100000_jarvis_database_automation_controls`
7. `20261202113000_versioned_jarvis_memory`

### Ellenőrzött írási jogosultságok

- A `tasks` és `leads` táblákon az `anon`, `authenticated` és `service_role` szerepköröknek nincs táblaszintű INSERT/UPDATE/DELETE jogosultságuk.
- A SELECT jogosultság megmaradt az `authenticated` és `service_role` szerepköröknek.
- A `leads` táblán az engedélyezett operatív oszlopok UPDATE jogosultsága megmaradt; az érzékeny cégazonosító és hozzájárulási oszlopok közvetlen módosítása tiltott.
- Az `execute_approved_task_action` RPC-t a `service_role` és `authenticated` használhatja, az `anon` nem.
- Az `upsert_company_lead` RPC kizárólag a `service_role` számára végrehajtható.

### Automatizálási védőkapuk

A production adatbázisban ellenőrzött öt automatizálási kapcsoló mind kikapcsolt állapotú:

- `company_research_schedule`
- `daily_briefing`
- `email_inbox_monitor`
- `global_lead_research`
- `proactive_monitor`

Nem indult worker vagy scheduler, nem történt outbound e-mail-küldés, és nem történt alkalmazás-hosting deploy.

## 4. Mi hiányzik még – csak a valódi stabilizálási feladatok

### P0 – hitelesített alkalmazásútvonal lezárása
- Az RPC-k production SQL-szintű működése és a közvetlen írások tiltása rollback-only tesztekkel igazolt.
- Még hiányzik az `authenticated` task RPC-ág ellenőrzése valódi, bejelentkezett felhasználó JWT-jével. A production Auth korábbi ellenőrzésekor nem volt felhasználó.
- A teljes alkalmazásból induló, end-to-end Task és Lead írási folyamatot továbbra is tesztelni kell a ténylegesen használt futtatási környezetben.

### P1 – üzleti folyamat és külső szolgáltatók
- Egy teljes folyamatot kell bizonyítani: cégfelderítés → forrásolt dosszié → üzleti probléma → több cégen átívelő piaci minta → SaaS-jelölt → emberi értékelés/jóváhagyás.
- A Gemini/Google Search szolgáltatói útvonalat elkülönített tesztelési módban, valós válasszal, groundinggal és költségméréssel kell ellenőrizni.
- A pontozás és a SaaS-ötletek üzleti minőségét valós ügyfél-visszajelzéssel és fizetési hajlandósággal kell validálni. Ezt nem lehet pusztán unit tesztekkel bizonyítani.

### P2 – későbbi, most nem végzendő feladatok
- Hosting/deploy, saját webcím, monitorozás és mobilalkalmazás csak akkor kerül napirendre, amikor a funkciófejlesztés már lezárult.
- Ütemezett kutatás/briefing aktiválása külön döntést igényel, fokozatosan és költségkorláttal.
- E-mail integráció vagy automatikus küldés csak külön jóváhagyott adatvédelmi, hozzájárulási és üzleti szabályok mellett.

## 5. Készültségi ítélet

**A JARVIS kód- és tesztoldala jó állapotban van, a production adatbázis jogosultsági migrációi és az RPC-k rollback-only smoke tesztjei lezárultak.** A rendszer teljes üzleti és hitelesített alkalmazásfolyamata még nincs end-to-end igazolva; jelenleg ez a stabilizálás fő hátraléka. Új hosting vagy mobilalkalmazás fejlesztése most nem cél.

A felület vizuális és használhatósági ellenőrzését a tulajdonos végzi; ez a dokumentáció nem állítja, hogy az asszisztens manuálisan átvizsgálta a felületet.



## 6. Működési korlátok

A dokumentáció frissítése nem változtatott production adatot vagy jogosultságot. Nem módosított titkot, nem indított automatizálást, workert vagy schedulert, nem küldött e-mailt, és nem telepítette az alkalmazást.


## 7. Jogosultság-lezáró migrációk előzetes production ellenőrzése – 2026-12-02

A két függőben lévő migráció előfeltételeit read-only módon ellenőriztem a production Supabase projekten:

- Projektállapot: `ACTIVE_HEALTHY`, PostgreSQL 17.11.
- Production adatok: `leads=11`, `tasks=0`, `auth.users=0`.
- A lead név-, domain- és normalizált e-mail duplikációs csoportjainak száma külön-külön 0; a migráció saját, táblazár alatti preflightja ettől függetlenül kötelező.
- A productionben az `execute_approved_task_action` RPC létezik, SECURITY DEFINER, EXECUTE engedélyezett `service_role` és `authenticated` számára, `anon` számára nem.
- A productionben az `upsert_company_lead` RPC létezik, SECURITY DEFINER, EXECUTE kizárólag `service_role` számára.
- Jelenlegi ACL: a `tasks` táblán a `service_role` közvetlen INSERT/UPDATE/DELETE joggal rendelkezik; az `authenticated` csak SELECT-et kap. A `leads` táblán jelenleg az `authenticated` és `service_role` közvetlen DML-joggal rendelkezik.
- A main alkalmazáskódban a task-végrehajtás az `execute_approved_task_action` RPC-t használja; a lead létrehozó kutatási útvonalak a `lead_identity.upsert_company_lead()` wrapperen keresztül az `upsert_company_lead` RPC-t hívják.
- A lead táblán több meglévő üzleti folyamat továbbra is közvetlen, nem identitásjellegű UPDATE-et használ (küldési státusz, follow-up, bejövő válasz, kutatási bizonyíték). A migráció ezekhez a nem tiltott oszlopokra UPDATE-jogot hagy meg; az identity/consent oszlopokat tiltja.

**Döntés:** egyik migráció sem lett lefuttatva. A productionben nincs Auth-felhasználó, és nincs igazolt production alkalmazás-deploy vagy a ténylegesen futó példányon végzett RPC smoke teszt. A migrációk kommentjei kifejezetten megkövetelik az RPC-kompatibilis alkalmazásverzió futását/telepítését a lockdown előtt. A DB-előellenőrzés és a kódszintű RPC-használat szükséges, de nem helyettesíti annak bizonyítását, hogy minden jelenleg futó példány a kompatibilis verziót használja.

**Production változás ebben az ellenőrzésben:** nem történt DDL, DML, GRANT/REVOKE, Auth user létrehozás vagy automatizálás-indítás. Csak read-only lekérdezések futottak.

## 8. Production jogosultsági migrációk lezárása (2026-12-02)

A production Supabase projekten (`kiutreccucbegskxowek`) sikeresen alkalmazva:
- `20261125170000_enforce_atomic_task_write_privileges.sql`
- `20261126130000_enforce_atomic_company_lead_writes.sql`

A Supabase production migration ledger a két alkalmazást a végrehajtási idő szerinti verzióval tartja nyilván:
- `20261202181005` → `enforce_atomic_task_write_privileges`
- `20261202181010` → `enforce_atomic_company_lead_writes`

Ellenőrzés:
- Mindkét migráció megjelent a production migrációs naplóban; a napló 48 migrációt tartalmaz.
- A `tasks` és `leads` táblákon az `anon`, `authenticated` és `service_role` szerepköröknek nincs táblaszintű INSERT/UPDATE/DELETE jogosultságuk.
- A `tasks` és `leads` táblák SELECT jogosultsága megmaradt az `authenticated` és `service_role` szerepköröknek.
- A `leads` táblán a megengedett operatív oszlopok UPDATE jogosultsága megmaradt; a cégazonosító és hozzájárulási bizonyítékot tartalmazó érzékeny oszlopok UPDATE jogosultsága mindkét szerepkörtől el lett véve.
- RPC jogosultságok ellenőrizve: `execute_approved_task_action` elérhető a `service_role` és `authenticated` szerepkörnek, de nem az `anon` szerepkörnek; `upsert_company_lead` kizárólag a `service_role` számára végrehajtható.

Korlát:
- A migrációk után nem történt üzleti tesztírás, lead létrehozás, task létrehozás vagy e-mail küldés. Az authenticated felhasználói útvonal tényleges bejelentkezett felhasználóval továbbra sem volt tesztelhető, mert a production Auth korábbi ellenőrzésekor nem volt felhasználó.
- Nem indítottunk workert, schedulert vagy automatizmust; nem történt hosting deploy vagy secret módosítás.

## 9. RPC működési smoke tesztek productionön (2026-12-02)

A felhasználó megerősítette, hogy a JARVIS-ban látható rekordok tesztadatok, és kérte a működési tesztek folytatását.

Rollback-only production smoke tesztek:
- `upsert_company_lead`: a `service_role` szerepkörrel végrehajtott RPC sikeresen létrehozott egy izolált teszt leadet a tranzakción belül (`outcome=created`). A tranzakciót azonnal visszagörgettük.
- `execute_approved_task_action`: a `service_role` JWT claimet és egy kizárólag a tranzakción belül létrehozott, rövid lejáratú tesztjóváhagyást használva a create RPC sikeres választ adott (`ok=true`, `status=success`). A task, audit log, approval és operation rekordok mind a tranzakció részei voltak; az egész tranzakció rollbackkel zárult.
- Negatív jogosultsági teszt: `service_role` és `authenticated` szerepkörrel is megpróbáltunk közvetlen INSERT-et a `tasks` és `leads` táblákra. Mind a négy próbálkozást a várt jogosultsági hiba blokkolta.
- Utóellenőrzés: a teszt lead, aliasok, task, task audit sor, approval és operation rekordok száma egyaránt 0; semmilyen tesztadat nem maradt a production adatbázisban.

Korlát:
- A tesztek közvetlenül a production PostgreSQL RPC-ket és ACL-eket ellenőrizték tranzakciós rollbackkel. Nem történt teljes böngészős Streamlit workflow teszt, mert a Codespaces UI-t a felhasználó ellenőrzi.
- Az `authenticated` task RPC ága valós Auth-felhasználói JWT-vel nem lett végigtesztelve; a production Auth korábbi ellenőrzésekor nem volt felhasználó.
- Nem indult automatizmus, worker, scheduler vagy e-mail küldés.

## 10. Opportunity Engine production rollback-only E2E (2026-12-02)

A production adatbázison egy teljes, mesterséges adatokkal végzett SQL-útvonalat ellenőriztem, kizárólag egyetlen tranzakción belül:

1. Két külön tesztcég létrehozása a `upsert_company_lead` RPC-vel, `service_role` alatt.
2. Két külön céghez kötött, forrás URL-lel és kivonattal ellátott pain hipotézis beszúrása.
3. Közös piaci mintázat és a két pain-kapcsolat létrehozása.
4. Mintázat validálása az `authenticated` adatbázis-szerepkör alatt, operátor app-metadata claimmel, a `review_market_pattern` RPC-n keresztül.
5. SaaS-jelölt létrehozása, majd `under_review` és `shortlisted` emberi review átmenetek a `review_saas_opportunity` RPC-vel.
6. Evidence-hez kötött assessment mentése az authenticated insert útvonalon. Az adatbázis a súlyozott pontszámot **76.50** értékre számolta.

**Tranzakción belüli eredmény:** 2 lead, 2 pain, 1 validált market pattern, 1 shortlistelt SaaS-jelölt és 1 approved assessment. A tesztértékelés mock payloadot használt; nem történt Gemini/API-hívás.

**Rollback és utóellenőrzés:** a teljes tranzakciót visszagörgettem. Külön read-only utóellenőrzés mind a tíz érintett adattípusnál 0 visszamaradt sort talált: leadek, aliasok, pain-ek, patternök, pattern-kapcsolatok, pattern review események, SaaS-jelöltek, SaaS review események, assessmentek és intelligence evidence rekordok.

### A teszt bizonyító ereje és korlátai

- Ez production adatbázis-szintű bizonyíték arra, hogy a két-company evidence gate, a market-pattern review, a SaaS review és az assessment mentési guard együtt működik.
- Az `authenticated` SQL-szerepkört és az alkalmazás-metaadat claimet szintetikus JWT-claimmel állítottam be; ez **nem** valódi Supabase Auth felhasználó által kiadott JWT-s bejelentkezési teszt.
- A cégkutatási provider, a valós Google Search grounding és a Streamlit UI nem vett részt ebben a tranzakciós tesztben.
- A Python oldali komponált tesztek külön ellenőrzik a snapshot-persister → pain persistence → pattern discovery idempotens útvonalat, valamint a discovery → shortlist gate → nem perzisztáló evaluator preview folyamatot.
- A GitHub main ágon a teljes Python tesztcsomag korábban **1563 passed, 3 skipped** eredményt adott; ebben a komponált Opportunity teszt is szerepelt. A production SQL teszt nem helyettesíti a valós szolgáltatói vagy UI smoke tesztet.

### Friss production adatszámok (read-only, 2026-12-02)

| Tábla | Sor |
|---|---:|
| `leads` | 11 |
| `company_research_snapshots` | 0 |
| `business_pain_hypotheses` | 0 |
| `market_problem_patterns` | 0 |
| `market_pattern_pains` | 0 |
| `saas_opportunities` | 0 |
| `market_pattern_review_events` | 0 |
| `saas_opportunity_review_events` | 0 |
| `opportunity_assessments` | 0 |
| `intelligence_evidence` | 0 |
| `intelligence_entities` | 11 |
| `intelligence_relationships` | 0 |

A production adatbázisban tehát a séma és a review/assessment tranzakciós útvonal igazolt, de még nincs benne valós cégkutatási eredmény, amiből tényleges Opportunity-folyamat indulhatna. A következő valódi hiány a valós providerrel végzett, korlátozott költségű cégkutatási smoke és annak ellenőrzése, hogy a mentett dossier/pain rekordok automatikusan megjelennek-e az Opportunity Engine-ben.

**Nem maradt production tesztadat. Nem indult worker, scheduler vagy automatizálás; nem történt e-mail-küldés, hosting deploy vagy titokmódosítás.**

## 11. One-shot élő Gemini/Google Search provider smoke előkészítése (2026-12-02)

Létrejött a `company_research_provider_smoke.py` és a hozzá tartozó tesztfájl. A futtató pontosan egy Gemini-provider kísérletet végez, ellenőrzi a prompt tokenkorlátot, a Google Search grounding metaadatát, a dosszié-validációt és a tényleges token-/keresési költség elszámolhatóságát.

**Biztonsági tulajdonságok:**
- Nem használ Supabase-klienst, nem ír adatbázist, nem hoz létre leadet vagy queue jobot.
- Nem indít workert, schedulert vagy automatizálást; nem küld e-mailt.
- Egyetlen provider próbálkozásra korlátozott; a konfigurált input/output tokenlimitet előzetesen ellenőrzi.
- A konfigurált egykéréses költségfoglalási plafonnak bele kell férnie a beállított napi budgetbe.
- Ha a Google Search grounding külön díjköteles, a CLI explicit `--acknowledge-variable-search-cost` kapcsolót követel meg, mert a szolgáltatói keresésszámnak nincs igazolt kérésenkénti hard limitje.
- A kimenet csak összesített, nem tartalmi metrikákat mutat; nem írja ki a promptot, a dossziét, a forráskivonatokat vagy a titkokat.

A kézi indítású GitHub Actions workflow: [JARVIS One-shot Company Research Provider Smoke](../.github/workflows/company-research-provider-smoke.yml). Alapértelmezett tesztcég: MOL Group (`molgroup.info`). A workflow nem ütemezett, csak kézi `workflow_dispatch` indítással fut. A fizetős provider-kérés előtt automatikusan lefuttatja az új smoke-runner három egységtesztjét; hiba esetén nem jut el a Gemini-hívásig.

**Fontos:** az élő provider smoke még nincs lefuttatva. A GitHub Actions futtatáshoz szükséges Gemini-kulcs és árazási/budget titkok a repository beállításaiban maradnak; értéküket nem olvastuk ki. A workflow-t a csatlakoztatott GitHub eszköz nem tudja elindítani, ezért a tényleges fizetős teszt egy kézi Run workflow műveletet igényel. A keresési költség változékonyságát a checkboxszal csak akkor kell elfogadni, ha a konfigurált Search-díj pozitív.

A script és a workflow mainre kerülése önmagában nem szolgáltatói tesztbizonyíték. A futás eredményét és költségét csak a workflow sikeres befejezése után szabad igazoltnak tekinteni.
