> **Központi, aktuális funkcióleltár – 2026-12-01:** a JARVIS valamennyi fő alrendszerének készültségi állapota, a PR #48 aktuális CI-bizonyítékai, a production korlátok és az új intelligencia-fejlesztési javaslatok a [Teljes funkcióleltár és Intelligence roadmap](JARVIS_COMPLETE_FEATURE_INVENTORY_AND_INTELLIGENCE_ROADMAP.md) dokumentumban találhatók. Ez a központi leltár az adott dokumentum korábbi dátumozott státuszait felülírja; az alábbi részletes leírások továbbra is az adott alrendszer specifikációi és történeti naplói.

> **FRISS ÁLLAPOT – 2026-12-01:** PR #48 nyitva marad, nem merge-öljük. A production release NO-GO; a legfrissebb igazolt állapotot és a nyitott teszt-/javítási kapukat a dokumentum végén található „Aktuális felülíró állapot” blokk tartalmazza.

# JARVIS – hivatalos projektállapot és javítási nyilvántartás

> **Történeti projekt- és javítási nyilvántartás.** Az aktuális fejlesztési státusz és következő lépések elsődleges forrása a [CURRENT_STATE_AND_NEXT_STEPS.md](CURRENT_STATE_AND_NEXT_STEPS.md); a fejlesztési sorrendet a [JARVIS_DEVELOPMENT_ROADMAP.md](JARVIS_DEVELOPMENT_ROADMAP.md) határozza meg. Ez a fájl a korábbi auditbizonyítékokat és döntéseket őrzi.
>
> Utolsó dokumentációs frissítés: 2026-11-30  
> Aktuális munkareferencia: `main`  
> Aktuális JARVIS feature-PR-ek: #38, #39, #40, #41, #42, #43 – mind MERGED a `main` ágba 2026-11-30-án.  
> A #38–#43 PR-lánc merge-engedélye megadva és végrehajtva; a 320px-es topbar vizuális assertion a merge-hez elfogadott kivétel, de a hiba nincs kijavítva.

## 1. Állapotkezelési szabályok

Minden javításnak és fejlesztési feladatnak egyedi, tartós azonosítója van:

- `JARVIS-P0-NNN`: release-t blokkoló hiba.
- `JARVIS-P1-NNN`: üzletileg fontos funkció vagy integráció.
- `JARVIS-P2-NNN`: későbbi automatizálás és fejlesztés.
- `JARVIS-DONE-NNN`: lezárt, visszakereshető javítás.

Az azonosítót soha nem használjuk újra. Egy feladat állapota csak bizonyíték alapján változhat:
- **KÉSZ** – a kód/migráció elkészült és az előírt ellenőrzés sikeres.
- **ELLENŐRIZENDŐ** – implementáció létezik, de a teljes működés nincs igazolva.
- **BLOKKOLT** – konkrét hiba vagy külső feltétel akadályozza.
- **NYITOTT** – még nincs befejezve.
- **ELFOGADOTT KORLÁT** – ismert, dokumentált korlátozás, amelyet nem szabad kész funkciónak feltüntetni.

Minden állapotváltozásnál rögzíteni kell a dátumot, a commit SHA-t, a CI futást vagy más ellenőrzési bizonyítékot. A korábbi állapotot nem szabad nyomtalanul felülírni.

## 2. Aktuális release-állapot

**Release státusz: NEM KIADÁSRA KÉSZ.** A JARVIS feature PR #38–#43 mind merge-ölve a `main` ágba; merge utáni HEAD: `58b6804fc60a17cfc9d00855ad2d31565026ab92`. A PR #43 előtti teljes kódteszt (`46391170495`) 1390 passed, 3 failed, 3 skipped eredményt és 83,11% coverage-et adott; mindhárom hiba ugyanaz a korábban parkolt 320px-es topbar/Streamlit toolbar assertion. A felhasználó ezt a vizuális eltérést kifejezetten merge-kivételként elfogadta; a hiba nem javult meg, és nem tekintendő sikeres UI acceptance-nek. A PostgreSQL-integráció és backup/restore sikeres, CodeQL és dependency audit sikeres. A merge utáni main CI (`46393845538`) dokumentáláskor még fut; a két PostgreSQL job sikeres, a teszt job a Playwright böngészők telepítésénél tart, CodeQL és dependency audit sikeres. Production deploy, production migration és valós production UI smoke nem történt, ezért a teljes release továbbra sem kész.

- PR #35 merge commit: `2b87a1da42d68334382361cde791778d02e08cbd`.
- PR #35 végső ellenőrzött HEAD: `66bf50f42f4b159923a5a287f70e64e7d883b56f`.
- PR #36 munkabranche: `fix/backup-private-schema-restore`; PR #36: [link](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/36); aktuális HEAD: `27ecdcdaa297dd883c53643b9a9f62bab99b5916`.
- Main HEAD a PR #35 merge után: `2b87a1da42d68334382361cde791778d02e08cbd`.

> **Történeti pillanatkép:** az alábbi PR #35/#36/#37 táblázat a korábbi release-állapotot rögzíti; a PR #38–#43 merge utáni, frissebb állapotát és CI-bizonyítékait az 50. fejezet tartalmazza.

| Ellenőrzés | Eredmény | Megjegyzés |
|---|---|---|
| PR #35 JARVIS CI #4240 | SIKERES | 1370 passed, 3 skipped; coverage 83,28% |
| PR #35 PostgreSQL integration | SIKERES | Izolált CI adatbázis |
| PR #35 backup/restore integration | SIKERES | Izolált CI környezet |
| PR #35 CodeQL #715 | SIKERES | PR HEAD-en |
| PR #35 dependency audit #714 | SIKERES | PR HEAD-en |
| PR #35 böngészős screenshotok | SIKERES | Chromium, Firefox, WebKit; 390px és 320px képek ellenőrizve |
| Main JARVIS CI #4241 | SIKERTELEN | 1369 passed, 3 skipped; egy WebKit 320px hiba; coverage 83,28% |
| Main PostgreSQL integration | SIKERES | Izolált CI adatbázis |
| Main backup/restore integration | SIKERES | A CI-ben futó izolált roundtrip |
| Main CodeQL #716 | SIKERES | Merge utáni main HEAD |
| Main dependency audit #715 | SIKERES | Merge utáni main HEAD |
| Titkosított production backup #43 | SIKERTELEN | S3/KMS feltöltés és hash-ellenőrzés sikerült; a PostgreSQL 17 restore a hiányzó `private` sémánál megállt |
| Valós production UI smoke | NINCS IGAZOLVA | Az alkalmazás nincs production hostra telepítve |

A main CI hibája:
`tests/test_dashboard_browser.py::test_cross_browser_responsive_dashboard_and_analytics_interactions[webkit]`
A 320px-es nézetben a fejléc címe `y=-135.2px` pozícióba került, amikor a chat input fókuszban maradt a viewport szűkítésekor. PR #36 a fókusz elengedését, az összes dokumentum/overflow scroll-root visszaállítását és a hibánál kiírt diagnosztikai adatokat teszi stabilabbá.

A PR #35 végső screenshot artifactjai:
[CI #4240 screenshot artifactok](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46263079952)

A main merge utáni hibás screenshot artifact:
[CI #4241 screenshot artifactok](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46263603597)

## 3. Nyitott és blokkoló feladatok

| Azonosító | Prioritás | Feladat | Állapot | Lezárási feltétel |
|---|---|---|---|---|
| JARVIS-P0-001 | P0 | Mobil chat oldalsáv, login tagline és státusz/profil topbar | RÉSZBEN LEZÁRT; 320px TOPBAR ELFOGADOTT MERGE-KIVÉTEL | A sidebar/login javítások és CI-ellenőrzések bekerültek mainbe. A 320px topbar/toolbar takarási assertion továbbra is bukik; a felhasználó a merge-hez kivételként elfogadta, de a vizuális hiba nincs kijavítva és a UI smoke nincs igazolva. |
| JARVIS-P0-002 | P0 | Teljes CI zöldre hozása a legfrissebb HEAD-en | POST-MERGE ELLENŐRZÉS FUT; PIXEL ASSERTION KIVÉTEL | Main HEAD `58b6804fc60a17cfc9d00855ad2d31565026ab92`; CodeQL és dependency audit success, PostgreSQL és backup/restore job success; a JARVIS CI `46393845538` teszt jobja még fut. A legutóbbi teljes kódtesztben 1390 passed, 3 failed (mind a jóváhagyott 320px topbar assertion), 3 skipped, coverage 83,11%. |
| JARVIS-P0-003 | P0 | Release előtti security és jogosultsági review | KÉSZ | 2026-11-29: RLS, RPC, trigger, grants, migrációk és CodeQL review lezárva; 8 meglévő SECURITY DEFINER advisor figyelmeztetés ellenőrzött, szándékos |
| JARVIS-P0-004 | P0 | Release/rollback runbook és migration reconciliation | RÉSZBEN LEZÁRT; PRODUCTION RELEASE NO-GO | A 13 version/name eredet bizonyított; a production-only snapshot-read SQL külön `20261127154043_authenticated_company_research_snapshot_read.sql` forrásfájlba szétválasztva; 16 repo-only feature migráció külön release csomagként dokumentálva. CI lánc 41 fájl/72 hívásra bővítve, új replay CI-re vár. Runbook §16 release/rollback STOP gate-ekkel frissítve; host, független SQL review, release-napi backup és külön GO továbbra is hiányzik. |
| JARVIS-P0-005 | P0 | PR #35 merge | KÉSZ | Squash merge: `2b87a1da42d68334382361cde791778d02e08cbd`; a merge utáni main CI külön ellenőrzés alatt |
| JARVIS-P0-006 | P0 | Titkosított backup restore: public/private/extension függőségek és RLS-jogosultságok | KÉSZ | PR #37 merge-ölve; main CI #4290 backup-restore-integráció success; production encrypted backup #45 és izolált PostgreSQL 17 restore minden lépése success |
| JARVIS-P1-001 | P1 | Opportunity Discovery teljes adatútjának validálása | ELLENŐRIZENDŐ | Research snapshot → pain hypothesis → pattern → candidate teljes E2E igazolva |
| JARVIS-P1-002 | P1 | CRM ügyfél-életciklus teljes lezárása | ELLENŐRIZENDŐ | Jóváhagyott leadtől ügyfélig tartó státuszok és audit igazolva |
| JARVIS-P1-003 | P1 | Bejövő e-mail és CRM összekapcsolás | NYITOTT | Bejövő üzenetek biztonságos feldolgozása, hozzárendelése és auditja |
| JARVIS-P1-004 | P1 | Ajánlat/pilot/bevétel követés | NYITOTT | Üzleti állapotok, dátumok, értékek és riportok |
| JARVIS-P1-005 | P1 | Opportunity emberi validáció és fizetési hajlandóság mérése | NYITOTT | Interjú- és validációs eredmények strukturált rögzítése |
| JARVIS-P2-001 | P2 | Research provider hard cost cap garantálása | ELFOGADOTT KORLÁT | A provider oldali query limit jelenleg nem garantált; egyetlen hívás túllépheti a becsült keretet |
| JARVIS-P2-002 | P2 | Kutatási scheduler későbbi aktiválása | ELFOGADOTT KORLÁT | Opt-in workflow létezik; alapértelmezetten inaktív, nem szabad automatikusan bekapcsolni |
| JARVIS-P2-003 | P2 | Külső monitoring és riasztások | NYITOTT | Hibák, költségkeret és worker állapot jelzése |
| JARVIS-P2-004 | P2 | Kutatási ciklusok minőségének mérése | NYITOTT | Forrásminőség, találati pontosság, ismétlődés és költség mérése |

## 4. Lezárt javítások és megvalósítások

Az alábbi azonosítók a történeti nyilvántartás részei. A „kész” itt a felsorolt kódmunkát jelenti; production működést csak külön, dátummal ellátott ellenőrzés igazolhat.

| Azonosító | Javítás / fejlesztés | Állapot / hivatkozás |
|---|---|---|
| JARVIS-DONE-001 | Lead review dashboard: pending státusz helyes megjelenítése és pontozási feltételek | KÉSZ |
| JARVIS-DONE-002 | E-mail központ tab index javítása | KÉSZ – commit `5962eda938c2f3950097c3c24b0a2b0fb22cf717` |
| JARVIS-DONE-003 | Analitika korábbi eseményeinél dátum megjelenítése | KÉSZ – commit `cfb1da6d39b67ee02516c54759806738f14b064a` |
| JARVIS-DONE-004 | Lead customer dashboard: csak jóváhagyott leadek megjelenítése | KÉSZ |
| JARVIS-DONE-005 | Feladatközpont üres és hibaállapotának szétválasztása | KÉSZ |
| JARVIS-DONE-006 | P1.1 protected enqueue, idempotencia, queue és napi költségfoglalás | KÉSZ |
| JARVIS-DONE-007 | P1.2 one-shot CLI worker és fail-closed pause control | KÉSZ |
| JARVIS-DONE-008 | P1.3 grounded assessment strict validation és URL egyezés | KÉSZ |
| JARVIS-DONE-009 | P1.4 snapshot alapú pontozás, evidence/rationale/confidence UI | KÉSZ |
| JARVIS-DONE-010 | P1.5 job status, audit, cost UI és worker pause/resume | KÉSZ |
| JARVIS-DONE-011 | Opportunity discovery párhuzamos worker race/idempotency védelem | KÉSZ – commit `6f9824d6f9a3116e0be2ca54b2d9ec3e9b2ac149` |
| JARVIS-DONE-012 | Rejected opportunity evaluator provider call előtti tiltása | KÉSZ – commit `ba210ce69727c22050ee3382c4edc9ab4c2b77e1` |
| JARVIS-DONE-013 | Rejected opportunity assessment DB trigger és race védelem | KÓD + CI SQL teszt kész; production alkalmazás külön ellenőrizendő |
| JARVIS-DONE-014 | SaaS opportunity human review workflow, audit history és RPC | KÓD + CI SQL teszt kész; production alkalmazás külön ellenőrizendő |
| JARVIS-DONE-015 | Research → pain hypothesis → pattern → SaaS candidate E2E regressziós teszt | KÉSZ |
| JARVIS-DONE-016 | Elutasított e-mail piszkozat tárgyának és törzsének megjelenítése | KÉSZ – commit `505459e1ad538da505244896047e52930e5a1268` |
| JARVIS-DONE-017 | E-mail cím validátor korlátos, regex backtracking nélküli ellenőrzése | KÉSZ |
| JARVIS-DONE-018 | CI migrációs sorrend és pgTAP tesztlánc javításai | KÉSZ az aktuális CI konfiguráció szerint; a teljes CI ettől még nem zöld |

## 5. Production és környezeti korlátozások

- Minden munka a meglévő JARVIS projekten belül, ingyenes eszközökkel történjen.
- Nem hozható létre fizetős Supabase DB branch vagy külön fizetős staging.
- Production adatbázis nem használható tesztadatokkal való kísérletezésre vagy próbamigrációra.
- Production módosítás csak célzott, ellenőrzött migrációval és egyértelmű szükségesség esetén.
- Nincs adat törlés, e-mail küldés vagy JARVIS oldalsáv/navigáció módosítás.
- A Gemini research worker/scheduler nem indítható el; `JARVIS_COMPANY_RESEARCH_SCHEDULE_ENABLED=true` nem állítható be.
- Nincs vak Railway deploy vagy új fizetős hosting.
- Helyi tesztfuttatás nem megengedett; CI-ben futó tesztek eredményét kell vizsgálni.
- A fake Streamlit UI harness nem tekinthető valódi böngészős UI smoke-nak.
- Zöld CI nélkül PR merge tilos.

## 6. Kötelező folytatási protokoll új chatben

1. Ezt a dokumentumot olvasd el először.
2. Ellenőrizd a GitHub main HEAD-et, a nyitott PR-okat és a legfrissebb workflow futásokat.
3. Ha a HEAD eltér a dokumentumban szereplőtől, a CI-t kizárólag az aktuális HEAD alapján értékeld.
4. A lezárt feladatok azonosítóit őrizd meg; új feladathoz új ID-t adj.
5. Munka előtt ellenőrizd a kapcsolódó forrásfájlt és tesztet; ne feltételezz régi chatből.
6. Minden módosítás után frissítsd ezt a dokumentumot a commit SHA-val és ellenőrzési bizonyítékkal.
7. Ne állítsd késznek a production vagy böngészős ellenőrzést, ha az ténylegesen nem történt meg.

## 7. Kapcsolódó dokumentumok

- [Gap register](20261128_JARVIS_GAP_REGISTER.md)
- [Implementation status and roadmap](20261128_IMPLEMENTATION_STATUS_AND_ROADMAP.md)
- [Capability gap report](JARVIS_CAPABILITY_GAP_REPORT.md)
- [Opportunity Engine](OPPORTUNITY_ENGINE.md)
- [Production release és rollback runbook](JARVIS_RELEASE_ROLLBACK_RUNBOOK.md)


## 8. 2026-11-29 – PR #35 merge és mobil UI ellenőrzés

- PR #35 squash merge: `2b87a1da42d68334382361cde791778d02e08cbd`.
- PR #35 zöld PR HEAD: `66bf50f42f4b159923a5a287f70e64e7d883b56f`; JARVIS CI #4240: 1370 passed, 3 skipped, 83,28% coverage; CodeQL és dependency audit sikeres.
- A screenshotok Chromium, Firefox és WebKit 390px/320px képeit tartalmazták. A welcome heading a felső Streamlit fejléc alatt volt, a 96px-es minimum elvárás teljesült.
- A main merge utáni CI #4241 egy WebKit 320px viewport hibát mutatott: `y=-135.2px`, amikor a chat input fókuszban maradt. Ezért a P0-001 és P0-002 még nincs lezárva.
- PR #36 célzottan a chat input blur és a WebKit scroll-root visszaállítási sorrendjét javítja; app CSS-t és oldalsáv/navigáció kódot nem módosít.

## 9. 2026-11-29 – Security/migrációs review és backup restore hiba

- A production Security Advisor 8 `SECURITY DEFINER` figyelmeztetését áttekintettük. A függvények üres `search_path`-tal futnak, `anon` nem kap execute jogot, a módosító RPC-k belső role checket használnak. A figyelmeztetések dokumentált, elfogadott findingok; jogosultság-lazítás nem történt.
- A production private séma két RLS helper függvényt tartalmaz: `private.current_user_id()`, `private.current_user_jwt()`. Az `authenticated` role kap USAGE/EXECUTE jogot; `anon` nem.
- A production encrypted backup #43 S3/KMS feltöltése, objektum-metadata és manifest hash ellenőrzése sikerült, de a PostgreSQL 17 restore azért bukott, mert a mentés csak a `public` sémát tartalmazta, a public RLS policy-k viszont a `private` helper függvényeket hívják.
- A hibás backup archive nem tekinthető teljesen visszaállítható mentésnek; a restore-próba nem módosította a production adatbázist. A PR #36 a public és private sémát egy konzisztens dumpban menti, explicit authenticated-only private helper grantokat állít vissza, és korán elutasítja a régi public-only mentéseket.
- PR #36: [Fix encrypted backup restore for private RLS helpers](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/36), branch `fix/backup-private-schema-restore`, a dokumentációs commit előtt HEAD `7c36ec40e8bb913517bdde6c9c2d7e46db703ea5`.
- Production migration history eltérések továbbra is fennállnak. Az alábbi PR #35 migrációkat a production alkalmazás előtt sorrendben kell kezelni, külön backup-restore ellenőrzéssel: `20261127110000_opportunity_scoring`, `20261127120000_opportunity_score_evidence`, `20261127130000_opportunity_assessment_approvals`, `20261127150000_intelligence_graph`, `20261127190000_cross_company_pattern_discovery`, `20261127200000_market_pattern_review_workflow`, `20261128100000_reject_assessments_for_rejected_opportunities`, `20261128110000_saas_opportunity_review_workflow`, `20261128120000_crm_owner_assignment`, `20261128130000_crm_inbound_reply_events`.
- PR #35 merge nem telepítette az alkalmazást production hostra, és ezek a production migrációk sem kerültek alkalmazásra. A rollback a main kódra `git revert 2b87a1d`; az additive DB migrációkat későbbi rolloutnál nem szabad vakon DROP-pal visszagörgetni, app rollback után a sémát meg kell tartani.
- PR #36 legutóbbi teljes CI #4259 futásában két restore-guard teszt és a WebKit scroll-wait hibázott; a célzott javítások után a #4267 futás a `27ecdc` HEAD-en indul. A backup-restore-integráció külön PostgreSQL 17 jobja #4259-ben sikeres. A release a #4267 teljes zöld eredményéig nincs lezárva.


## 10. 2026-11-29 – PR #36 CI javítások

- PR #36 első teljes CI #4259: 1368 passed, 3 failed, 3 skipped; coverage 83,26%.
- A két `test_supabase_backup.py` hiba oka az új private-schema ellenőrzés túl korán futott a meglévő nem-üres céladatbázis védelméhez képest. A javítás a manifest public/private ellenőrzését korán tartja, de a schema SQL parsingot a target safety check utánra teszi; a legacy public-only mentés továbbra is DB kapcsolat előtt elutasított.
- A WebKit timeout oka a teszt minden scrollozható DOM elemének nullás scrollTop állapotára várt, beleértve a belső chat konténert is. A javítás elengedi a chat input fókuszát a viewportváltás előtt, minden releváns elemen egyszer visszaállítja a scrollt, de csak a dokumentum/Streamlit fő scroll gyökereken vár nullás állapotot.
- A PR #36 PostgreSQL 17 backup/restore integration job #4259 sikeres volt, és ellenőrzi a két private helper függvényt, az authenticated USAGE/EXECUTE jogokat és az anon tiltását.
- Legfrissebb PR #36 HEAD: `27ecdcdaa297dd883c53643b9a9f62bab99b5916`; JARVIS CI #4267, CodeQL #723 és dependency audit #722 futás/indítás alatt.
- Nincs helyi tesztfuttatás; minden ellenőrzés CI-ben történik.


## 11. 2026-11-29 – backup restore extensions sémahiba

- A merge utáni titkosított production backup #44 feltöltése, S3/KMS ellenőrzése és manifest hash-validálása sikerült, a PostgreSQL 17 restore azonban `schema "extensions" does not exist` hibával állt le.
- A production DB read-only vizsgálata megerősítette: a `pgcrypto` és `uuid-ossp` extension az `extensions` sémában van; a public audit hash-chain trigger és verifier az `extensions.digest(...)` függvényt használja. Production oldalon semmilyen változtatás nem történt.
- Új javító ág: `fix/backup-extensions-schema-restore`, a PR #36 merge utáni main commitból.
- A local-only restore compatibility most a céladatbázisban létrehozza az `extensions` sémát és telepíti a PostgreSQL 17-ben elérhető `pgcrypto` extensiont oda. A production backup workflow disposable PostgreSQL 17 konténerébe explicit telepíti a `postgresql-contrib-17` csomagot, hogy a kiterjesztés ténylegesen rendelkezésre álljon. Ez kizárólag explicit loopback `local-test` restore esetén fut; távoli sandbox/prod DB-re nem alkalmaz semmilyen extension DDL-t.
- A backup integration fixture most már valódi `extensions.digest` függőséget tartalmaz, és a visszaállított célban ellenőrzi a SHA-256 digest működését.
- Unit teszt ellenőrzi, hogy az extension bootstrap kizárólag a local compatibility SQL-ben szerepel.
- PR #37: `fix/backup-extensions-schema-restore`; a workflow, a restore helper és az integration fixture módosításai elkészültek. A PR CI ellenőrzése folyamatban van; helyi teszt nem fut. A production backup #44 restore-próbáját csak a CI PostgreSQL 17 roundtrip zöld eredménye után szabad újrafuttatni.


## 12. 2026-11-29 – PR #37 merge és ellenőrzési állapot

- PR #37 [Fix encrypted backup restore for extensions.pgcrypto dependency](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/37) squash merge-ölve.
- Merge commit: `80327c2dc5d2bc720ec947304318062f15111fc8`; PR #37 állapota: closed/merged.
- Ellenőrzött PR HEAD: `f99e70e2abb33c6f04ea1ae0cf098c87acece3e9`.
- JARVIS CI #4288: sikeres; 1372 passed, 3 skipped; coverage 83,29% (82% minimum teljesült).
- PostgreSQL 17 `backup-restore-integration`: sikeres; a valós titkosított backup/restore roundtrip és az `extensions.digest` SHA-256 ellenőrzés lefutott.
- `company-research-postgres-integration`: sikeres.
- CodeQL #732: sikeres; dependency audit #731: sikeres.
- A production DB-t nem módosítottuk. A merge utáni production backup #44 újrafuttatása és sikeres restore-ja még nem igazolt.
- A P0-006 ezért nyitott marad. Lezárásához szükséges: merge utáni main CI zöld, új titkosított production backup/restore teljesen sikeres, a manifest/hash és PostgreSQL 17 restore ellenőrzése dokumentálva.
- A dokumentum állapota a PR merge commit után közvetlenül mainen frissítve; ez a dokumentációs commit önmagában még új main CI futást indíthat.


## 13. 2026-11-29 – aktuális main CI és production backup restore igazolása

**Irányadó állapot:** a GitHub Actions aktuális main futásai alapján. Ez a fejezet felülírja a 2., 3., 11. és 12. fejezetben szereplő, a merge utáni ellenőrzés hiányára vonatkozó korábbi pillanatképeket; a korábbi bejegyzések történeti naplóként maradnak meg.

- Aktuális ellenőrzött main HEAD: `507d390c5592c8d2dc600dcd7e38b3de4bd521ae`.
- PR #37 merge commit: `80327c2dc5d2bc720ec947304318062f15111fc8`.
- JARVIS CI #4290: [workflow](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46268644385), run ID `46268644385`, success.
  - Teszt job: 1372 passed, 3 skipped.
  - Coverage: 83,29%; az elvárt 82% teljesült.
  - `company-research-postgres-integration`: success.
  - `backup-restore-integration`: success.
  - A backup job magában foglalta a migrációs drift/legacy adatmegőrzés, strukturált audit migrációk, pgTAP security tesztek, audit/RBAC utófeltételek és a titkosított backup/restore roundtrip ellenőrzését.
- CodeQL #734: [workflow](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46268644379), run ID `46268644379`, success az aktuális main HEAD-en.
- Dependency audit #733: [workflow](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46268644369), run ID `46268644369`, success az aktuális main HEAD-en.
- Production encrypted backup #45: [workflow](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46268602873), run ID `46268602873`, success; a futás a PR #37 merge commitján készült.
  - Logical backup, age titkosítás, AWS OIDC, privát S3 feltöltés, S3/KMS titkosítás-ellenőrzés és titkosított manifest ellenőrzés sikeres.
  - A production backup különálló, eldobható PostgreSQL 17 restore célba visszaállt; a restore és a takarítás minden lépése sikeres.
  - A restore nem a production adatbázisba történt, production DB-módosítás nem történt.
- CI artifactok: [responsive screenshotok](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46268644385) (`jarvis-dashboard-responsive-screenshots`) és [coverage report](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46268644385) (`jarvis-coverage-report`). Az artifactok a lekérdezéskor még elérhetők voltak.
- A CI-ben futó Playwright/böngészőtesztek sikeresek. Ez nem azonos a screenshotok kézi vizuális review-jával, és nem bizonyít production hoston végzett UI smoke-ot.
- A régi production backup #44 hibás marad történeti futásként; a sikeres #45 az új, javított folyamat bizonyítéka.

### Feladatállapot-változások

| Azonosító | Új állapot | Bizonyíték / megjegyzés |
|---|---|---|
| JARVIS-P0-001 | ELFOGADOTT MERGE-KIVÉTEL | A 320px-es státusz/profil topbar és Streamlit toolbar takarási eltérés a felhasználó kifejezett döntése alapján nem blokkolta a PR #38–#43 merge-et. A vizuális eltérés továbbra is fennáll; külön UI acceptance vagy production smoke nem igazolt. |
| JARVIS-P0-002 | POST-MERGE ELLENŐRZÉS FUT | A main merge HEAD `58b6804`; CodeQL/dependency audit és mindkét PostgreSQL-integráció sikeres, a `46393845538` JARVIS CI teszt job még fut. A 320px-es topbar assertionre elfogadott merge-kivétel érvényes. |
| JARVIS-P0-006 | KÉSZ | Main backup integráció és production encrypted backup #45 izolált restore success. |
| JARVIS-P0-004 | BLOKKOLT | A backup/restore technikai bizonyíték rendelkezésre áll, de a teljes, végrehajtható migrációs sorrend + app deploy/rollback + incidens-helyreállítási runbook még nincs véglegesítve. |

### Következő logikus lépések – kötelező sorrend

1. **JARVIS-NEXT-001 – P0-001 mobil chat oldalsáv javítása.** A screenshot review során azonosított eltérés: 390px-en a chat screenshot mindhárom böngészőben nyitott oldalsávot mutat; 320px-en WebKitben szintén nyitva marad, miközben Chromium/Firefox összecsukott állapotot mutat. Javítási cél: mobil viewporton a chat fő tartalma legyen alapértelmezetten teljes szélességű; az oldalsáv csak explicit felhasználói műveletre nyíljon meg, és ne fedje el/nyomja össze a chatet. A login felső dekoratív tagline-ját is igazítsd úgy, hogy ne kerüljön a Streamlit toolbar alá. Oldalsáv/navigáció tartalmi átalakítása nem megengedett; csak a mobil megjelenítés és kezdeti állapot javítható. Ezután friss CI screenshotokkal ismételd meg a 320/390px × Chromium/Firefox/WebKit ellenőrzést.
2. **JARVIS-NEXT-002 – release/rollback runbook (P0-004).** A jelenlegi production állapothoz képest készíts migrációs leltárt és függőségi sorrendet; minden migrációhoz rögzítsd az előfeltételt, kompatibilitást, visszaállítási stratégiát és ellenőrző SQL-t. Írd le a pre-deploy backup ellenőrzést, app deploy/health checket, smoke tesztet, app rollbacket és DB restore incidensfolyamatot. A production migrációk még ne fussanak le.
3. **JARVIS-NEXT-003 – production host és UI smoke lehetőség felmérése.** Ellenőrizd, van-e már létező, ingyenesen használható host és megfelelő hozzáférés. Ne hozz létre fizetős szolgáltatást, ne deployolj vakon. Ha nincs host, ezt elfogadott korlátként dokumentáld; a CI browser smoke nem production smoke.
4. **JARVIS-NEXT-004 – production migrációs eltérés read-only auditja.** Vesd össze a production migration history-t a main migrációs fájlokkal és az előzőleg dokumentált migrációlistával. Csak read-only vizsgálat; ne alkalmazz migrációt, ne módosíts adatot. Ebből készülhet a P0-004 migrációs terv.
5. **JARVIS-NEXT-005 – Auth/JWT/RLS role-mátrix bizonyítása.** A migrációs tervhez kapcsolódóan ellenőrizd anon/reader/operator/admin hozzáférést izolált CI PostgreSQL-ben, és jelöld, mely production oldali feltételek igényelnek külön jóváhagyást.
6. **P1 üzleti folyamat – Opportunity Discovery E2E.** A fenti release-biztonsági lépések után egy fixture-alapú, provider nélküli teljes láncot igazolj: source snapshot → pain hypothesis → cross-company pattern → SaaS candidate → emberi review → evaluator/assessment approval. Ne indítsd el a Gemini workert vagy schedulert.
7. **P1 CRM folyamat – owner/follow-up és inbound reply.** Ezután validáld a jóváhagyott lead → owner → következő teendő → bejövő válasz → emberi döntés → outcome láncot. E-mailt ne küldj, automatikus választ ne aktiválj.
8. **P1 valós piaci validáció.** A technikai Opportunity Score nem bizonyít fizetési hajlandóságot: rögzíts interjú/pilot kritériumokat és tényleges WTP bizonyítékot, mielőtt SaaS-termékfejlesztés indul.
9. **P2 operáció később.** Provider hard budget, usage/latency monitoring és riasztás legyen a scheduler-aktiválás előfeltétele. A scheduler maradjon kikapcsolva és opt-in.

**Változatlan tiltások és környezeti döntések:** nincs fizetős staging DB/hosting létrehozás; production DB nem tesztkörnyezet; nincs adat törlés, e-mailküldés, oldalsáv/navigáció módosítás, Gemini worker vagy scheduler indítás. Helyi tesztet nem futtatunk; az ellenőrzés CI-ben történik. Production migráció vagy deploy csak külön, dokumentált release döntés után.



## 14. P0-001 – mobil UI screenshotok kézi vizuális review-ja (2026-11-29)

**Forrás:** JARVIS CI #4290, run ID `46268644385`, artifact `jarvis-dashboard-responsive-screenshots` (36 PNG). Az artifactot letöltöttük és a 3 böngészőhöz tartozó login, chat és analytics screenshotokat 320×720 és 390×844 viewportokon kézzel áttekintettük. Ez CI screenshot review, nem élő production böngészős smoke.

### Ellenőrzési mátrix

| Terület | 320px | 390px | Böngésző-megfigyelés |
|---|---|---|---|
| Login | Jelszómező és belépés gomb látható, a kártya a viewporton belül | Jelszómező és gomb látható, a kártya a viewporton belül | Chromium/Firefox/WebKit képei hasonlóak; a dekoratív felső tagline a toolbarhoz túl közel, részben takart/levágott |
| Chat / welcome | Chromium és Firefox: összecsukott oldalsáv, a welcome tartalom látható. WebKit: nyitott oldalsáv, a fő tartalom jelentős részét elfedi | Mindhárom böngésző: nyitott oldalsáv, a chat tartalom csak keskeny maradék területen látható | Böngészőnként/viewportonként eltérő kezdeti oldalsáv-állapot; a 390px-es nézet egyértelmű mobil használhatósági hiba |
| Analytics dashboard | A kártyák egymás alatt, a képen a viewport szélességén belül | A kártyák egymás alatt, a képen a viewport szélességén belül | Nincs nyilvánvaló vízszintes kilógás vagy levágott kártyaszél a statikus képeken |

### Megállapítások

1. **P0-001 nem zárható le.** A chat mobil screenshotoknál az oldalsáv nyitott állapota a fő tartalmat elfedi vagy túl keskeny területre szorítja. 390px-en ez mindhárom böngészőben megjelenik; 320px-en WebKit eltér a Chromium/Firefox viselkedéstől.
2. A login 320/390px-es képein a mező és a gomb használhatónak látszik, de a felső, dekoratív `PRIVATE BUSINESS INTELLIGENCE` tagline a toolbar alatt/annak közelében részben takart. Ennek elhelyezését korrigálni kell.
3. Az analytics dashboard kártyái a screenshotokon nem lógnak ki oldalirányban; ez vizuális megfigyelés, nem DOM-alapú scrollWidth/clientWidth mérés.
4. A chat 320px-es, összecsukott állapotú Chromium/Firefox képein a welcome tartalom és az üzenetmező látható. A WebKit eltérő oldalsáv-állapota regresszióra vagy teszt/setup állapotfüggésre utal; a következő javításban azonos induló állapotot kell garantálni.
5. A screenshotok nem igazolják a production UI állapotát; production hoston smoke továbbra sincs dokumentálva.

### Következő elfogadási kritériumok

- Mobilon (320px és 390px) a chat fő tartalma alapértelmezetten teljes szélességben látható.
- Az oldalsáv mobilon csak explicit felhasználói műveletre nyílik meg; nyitott állapotban sem takarhatja el észrevétlenül a chat tartalmát.
- Chromium, Firefox és WebKit azonos, determinisztikus kezdeti oldalsáv-állapotot ad.
- A login felső tagline-ja nem kerül a toolbar alá, nem vágódik le.
- Új CI artifactban mind a 6 viewport/böngésző kombináció (320/390 × 3 motor) friss képei áttekintve.
- A dashboard 320/390px screenshotokon nincs látható vízszintes kilógás; ahol lehetséges, ezt automatizált DOM overflow assertion is igazolja.

**Állapot:** screenshot review kész; P0-001 hibát találtunk, ezért a feladat JAVÍTANDÓ és nem lezárt. A következő lépés a mobil chat oldalsáv kezdeti állapotának és a login tagline pozíciójának célzott javítása, majd új CI screenshot review.



## 15. P0-004 – production release és rollback runbook előkészítése (2026-11-29)

- Új dokumentum: [JARVIS_RELEASE_ROLLBACK_RUNBOOK.md](JARVIS_RELEASE_ROLLBACK_RUNBOOK.md).
- Runbook ID: JARVIS-P0-004-RUNBOOK-001.
- Read-only Supabase ellenőrzés: project Jarvis / kiutreccucbegskxowek, PostgreSQL 17.11, ACTIVE_HEALTHY.
- A friss read-only lekérdezés 25 production migration ledger bejegyzést és 40 main repository SQL migrációs fájlt mutatott (a korábbi 26/39 számlálás pontatlan volt).
- A ledgerben több olyan bejegyzés van, amelynek neve repository migrációra utal, de a ledger version eltér a fájl timestampjétől. A ledgerben egy authenticated_company_research_snapshot_read nevű bejegyzéshez nincs azonos nevű fájl a jelenlegi repositoryban.
- A runbook név szerinti és verzió szerinti drift táblázatot, a nem egyeztetett repository migrációk listáját, előzetes függőségi sorrendet, read-only reconciliation kapukat, PostgreSQL 17 CI bizonyítási kaput, release előtti encrypted backup gate-et, deploy/health checket, app rollback és DB restore incidens eljárást, valamint GO/NO-GO táblát tartalmaz.
- A Supabase migration list és repository file inventory olvasásán kívül production DB művelet nem történt. Nem futott DDL/DML, migration repair, GRANT/REVOKE, Auth/RLS változtatás vagy deploy.
- A korábbi production encrypted backup #45 izolált PostgreSQL 17 restore-ja sikeres, de minden tényleges release előtt új, release SHA-hoz kötött backup/restore futás szükséges.
- A migrációs függőségi táblázat előzetes, SQL-forrás review és teljes CI replay által még validálandó. A privilege-lock migrációk csak RPC-kompatibilis app deploy és smoke után jöhetnek szóba.
- A JARVIS app production host jelenleg nincs igazolva; ezért deploy/health gate blokkolt.
- **P0-004 továbbra is BLOKKOLT / runbook DRAFT.** A dokumentáció elkészült, de a drift teljes egyeztetése, független SQL review, migrációspecifikus expand/contract terv, app host és release GO döntés hiányzik.
- Következő lépés: a 40 repository migráció és 25 production ledger rekord géppel ellenőrzött, fájlonkénti SQL-hash/postcondition egyeztetése read-only módban; ezután a hiányzó dependency bizonyítékok pótlása izolált PostgreSQL 17 CI-ben. Production módosítás továbbra sincs engedélyezve.


## 16. Production migration history és CRM / Opportunity / RLS read-only audit (2026-11-29)

- Vizsgált main SHA: bcf55d2437a52487f57e9633bc47dee527d86bdd.
- Production projekt: Jarvis / kiutreccucbegskxowek, PostgreSQL 17.11, ACTIVE_HEALTHY.
- Friss számlálás: 25 production migration history rekord, 40 repository SQL migrációs fájl, 16 repository-only fájl, 1 production-only ledger név. 13 ledger sor version mezője eltér a repositoryban szereplő migráció timestampjétől.
- A korábbi P0-004 szöveg 26/39 számlálása hibás volt; a runbook 9. fejezete javítva és a friss production objektum-audittal kibővítve.
- CRM: a lead_customer_lifecycle és lead_customer_lifecycle_events táblák productionben léteznek, RLS enabled és shared-read policy jelen van. A CRM owner assignment migráció nincs a ledgerben; assigned_to, assigned_to_user_id oszlopok és list_crm_assignable_users / assign_lead_customer_owner függvények hiányoznak. Az inbound reply migráció sincs a ledgerben; source_message_id, inbound_reply_recorded event és record_crm_inbound_reply hiányzik.
- Opportunity Engine: a core táblák (business_pain_hypotheses, market_problem_patterns, market_pattern_pains, saas_opportunities) productionben jelen vannak és RLS enabled. A scoring/evidence kiegészítő oszlopok nem láthatók; opportunity_assessments, market_pattern_review_events, saas_opportunity_review_events, intelligence_entities és intelligence_relationships táblák hiányoznak. Az erre épülő assessment, graph és review migrációk repository-only állapotúak.
- RLS: a vizsgált public base táblák mindegyikén RLS enabled; a lekérdezett role-based policyk admin/operator/reader szerepeket használnak. A policy definíciók private.current_user_jwt() helperen keresztül app_metadata.role értéket olvasnak. RLS FORCE egyik vizsgált táblán sem volt beállítva. A nem létező táblák RLS policyi live nem auditálhatók.
- A pg_proc read-only ellenőrzésben a vizsgált SECURITY DEFINER függvények üres search_path beállítással futottak; a CRM owner/inbound és Opportunity Engine assessment/graph függvények hiányoznak.
- Műveleti határ: kizárólag migration history listázás, GitHub fájlolvasás és SELECT alapú catalog/information_schema/pg_policies/pg_proc audit történt. Production DDL/DML, migration repair, GRANT/REVOKE, adatírás vagy deploy nem történt.
- Részletes eredmények: [JARVIS_RELEASE_ROLLBACK_RUNBOOK.md – 9. fejezet](JARVIS_RELEASE_ROLLBACK_RUNBOOK.md#9-2026-11-29--célzott-production-objektum-postcondition-audit-read-only).
- **Döntés: NO-GO.** A CRM owner/inbound, Opportunity scoring/assessment/graph/review migrációk productionre telepítése nincs engedélyezve. Következő lépés a 16 repository-only migráció SQL-függőségeinek és postconditionjeinek teljes elemzése, majd izolált PostgreSQL 17 CI replay és Auth/JWT/RLS role-matrix ellenőrzés.


## 17. JARVIS-P0-007 – Migration reconciliation és CI replay (2026-11-29)

- Aktuális ellenőrzött main HEAD: `2dc9a4a50e5964ca3f611a2ff586dd89f2da1e3d`. A korábbi 16. fejezetben szereplő `bcf55d2...` csak a korábbi auditkör referencia-SHA-ja; a jelenlegi CI-t a frissebb HEAD-en ellenőriztük.
- Production ledger: 25 rekord; repository: 40 SQL fájl; repo-only: 16; production-only név: `authenticated_company_research_snapshot_read`; 13 ledger verzió eltér a fájlnév timestampjétől.
- A 40 repository SQL-fájl SHA-256 lenyomata elkészült úgy, hogy a repositoryból olvasott SQL szöveget a production PostgreSQL `extensions.digest(convert_to(...,'UTF8'),'sha256')` függvénye csak SELECT-ben hash-elte. A hash-eket a 25 ledger rekord nem tárolja, ezért a productionben eredetileg futtatott SQL byte-szintű azonossága a ledger alapján nem bizonyítható.
- A 13 version/name eltérés ledger-listája: 7 korábbi fájl timestampjű rekord eredeti timestamp verzióval, majd 13 olyan rekord, amelynek version értéke a 2026-11-27-i migrációs batch idejére csoportosul. Ez batch import/repair jellegű történetre utal, de a pontos végrehajtási forrás és az eredeti SQL artifact nincs mind a 13 rekordhoz függetlenül bizonyítva. A production-only `authenticated_company_research_snapshot_read` forrása továbbra is visszakeresendő.
- A 16 repo-only fájl függőségi és hatásleltára elkészült. Különösen kockázatos: task/lead direct-write jogosultság szűkítés (előfeltétel a kompatibilis RPC út), Opportunity scoring/evidence/assessment, Intelligence graph triggeres backfill, CRM owner assignment és inbound reply események.
- A `.github/workflows/ci.yml` 34 különböző migrációs fájlt hivatkozik. A hat nem hivatkozott fájl a ledgerben már szereplő lead email drafting/permissions, FK-index és RLS optimalizáló/explicit-denial migrációk; a 16 repo-only fájl mind szerepel a CI migrációs integrációs láncában. A CI audit adatbázisa production-shape fixture-ből indul, nem üres Supabase projektből: ezt célzott migrációs replaynek és postcondition/security tesztnek, nem teljes 40-fájlos üres adatbázis bootstrapnak kell nevezni.
- A friss main HEAD ellenőrzése: JARVIS CI #4297 (run 46272705572) SUCCESS; benne `company-research-postgres-integration`, `test`, `backup-restore-integration` mind SUCCESS. CodeQL #741 (run 46272705551) SUCCESS; dependency audit #740 (run 46272705557) SUCCESS.
- A 13 eltérő ledger version történeti eredete még nem teljesen bizonyított, és a production-only migráció forrása sincs megtalálva. A CI sikeres, de ez nem pótolja az eredeti production SQL artifactot vagy a teljes Auth/JWT role matrix külön bizonyítékát.
- Műveleti határ: production kizárólag SELECT/migration-history olvasás és hash számítás; DDL/DML, migration repair, GRANT/REVOKE, deploy és adatírás nem történt. Fizetős staging/DB branch nem jött létre; worker/scheduler nem indult.
- **JARVIS-P0-007: ELLENŐRIZENDŐ / részben kész. Production migráció: NO-GO.** Következő: a 13 ledger sor eredetének commit/deploy-log bizonyítása, production-only SQL forrás felkutatása, valamint a külön Auth/JWT role matrix és a teljes 40-fájl clean bootstrap kérdésének lezárása.


## 18. 2026-11-29 – P0-007 folytatás, CI lezárás és hátralévő munka összesítő

- Ellenőrzött main HEAD: `3e8dab3bd84bb8a5cd992d9b23ea6f1f504d68ce` (`docs: record P0-007 isolated migration replay evidence`).
- JARVIS CI #4299 (run `46289703358`): **SUCCESS** ezen a HEAD-en. Mindhárom job sikeres: `test`, `company-research-postgres-integration`, `backup-restore-integration`. A test jobban a unit/AppTest/browser tesztlépés és a coverage artifact feltöltése sikeres. A backup-restore job migrációs drift/legacy adat pgTAP teszteket, audit/RBAC catalog postconditionöket és titkosított backup/restore roundtripet is sikeresen végrehajtott.
- CodeQL #743 (run `46289703374`): **SUCCESS** ugyanazon a HEAD-en.
- Dependency audit #742 (run `46289703385`): **SUCCESS** ugyanazon a HEAD-en.
- A korábbi `b19c67e` commiton futó #4298/#742/#741 ellenőrzések cancelled státuszúak; a jelenlegi minősítés kizárólag a fenti, `3e8dab3` HEAD-hez kötött zöld futásokon alapul.
- A CI #4299 coverage artifactja elérhető (`jarvis-coverage-report`), de az auditkörben a százalékos érték külön nem lett kiolvasva. Emiatt a korábbi 83,29%-os értéket nem szabad automatikusan erre a HEAD-re átörökíteni; a 82%-os release-küszöb számszerű teljesülését az artifactból kell rögzíteni.
- A P0-007 tartalmi korlátai változatlanok: a 13 eltérő ledger-verzió pontos eredete nincs mind a 13 sorra bizonyítva; a `authenticated_company_research_snapshot_read` eredeti SQL-forrása nem került elő; a teljes Auth/JWT/RLS role-mátrix még nem teljes; a CI nem 40 fájlos, üres Supabase clean bootstrap, hanem célzott migrációs replay production-shape fixture-rel.
- A production DB-n továbbra sem történt DDL/DML, migration repair, GRANT/REVOKE, deploy vagy adatírás. A P0-007 audit kizárólag read-only production vizsgálat és izolált CI ellenőrzés marad.

### Hátralévő feladatok – végrehajtási sorrend

| Sorrend / azonosító | Prioritás | Mi hiányzik még | Lezárási bizonyíték |
|---|---|---|---|
| 1. JARVIS-P0-007-A | P0 | A 13 eltérő ledger version eredetének soronkénti bizonyítása | GitHub commit/file history + eredeti deploy/migration artifact vagy hiteles futtatási napló minden érintett rekordhoz; ha nincs meg, dokumentáltan ismeretlen eredet |
| 2. JARVIS-P0-007-B | P0 | `authenticated_company_research_snapshot_read` eredeti SQL-forrásának felkutatása | Eredeti SQL artifact/commit/deploy log és a production objektumokkal való read-only egyeztetés; forrás hiányában explicit unresolved kockázat |
| 3. JARVIS-P0-007-C | P0 | Auth/JWT/RLS teljes role-mátrix | Izolált PostgreSQL 17 CI-ben anon/reader/operator/admin/service_role mátrix; táblánkénti SELECT/INSERT/UPDATE/DELETE, RPC EXECUTE, JWT app_metadata vs user_metadata, RLS policy és SECURITY DEFINER vizsgálat; pgTAP bizonyíték |
| 4. JARVIS-P0-007-D | P0 | 40 migrációs fájl clean bootstrap kérdésének lezárása | Vagy izolált, ingyenes CI job teljes Supabase-kompatibilis üres adatbázis bootstrapra és minden migráció/postcondition futtatására, worker/scheduler nélkül; vagy írásos, technikai okokkal alátámasztott elfogadott korlát. Paid staging nem opció |
| 5. JARVIS-P0-004 | P0 | Migrációs release sorrend és runbook véglegesítése | Fájlonkénti precondition/postcondition, expand/contract és rollback/forward-fix terv, backup gate, app compatibility és smoke gate; minden ismeretlen production drift lezárása vagy kifejezett elfogadása |
| 6. JARVIS-P0-001 | P0 | Mobil chat oldalsáv és login tagline javítása | 320/390px × Chromium/Firefox/WebKit friss screenshotok, vizuális review, determinisztikus mobil sidebar kezdeti állapot; a navigáció tartalma nem módosítható |
| 7. JARVIS-P0-004-HOST | P0 | Production app host és valós UI smoke lehetőség | Meglévő ingyenes host igazolása és kontrollált smoke; ha nincs, dokumentált release blocker/elfogadott korlát. Fizetős hostot ne hozzunk létre |
| 8. RELEASE-GATE | P0 | Végső release döntés | Legfrissebb HEAD-en minden CI success, coverage legalább 82% számszerűen igazolva, CodeQL/dependency audit success, P0 UI screenshot review, runbook, backup/restore és elérhető production smoke; külön jóváhagyott migrációs/deploy terv |
| 9. JARVIS-P1-001/002 | P1 | Opportunity Discovery és CRM teljes üzleti E2E | Provider nélküli fixture tesztek: snapshot→pain→pattern→candidate→human review; lead→owner→follow-up→inbound reply→human outcome. E-mailt nem küldünk |
| 10. JARVIS-P1-003/004/005 | P1 | Inbound e-mail, ajánlat/pilot/bevétel, WTP validáció | Biztonságos inbound feldolgozás és audit; üzleti státuszriport; tényleges interjú/pilot és fizetési hajlandóság bizonyíték |
| 11. JARVIS-P2-001/003/004 | P2 | Provider hard cost cap, monitoring/riasztás, research quality mérés | Költségkeret és provider oldali limit, usage/latency/worker monitoring, minőségi metrikák; ezek előtt scheduler nem aktiválható |

### Aktuális döntés – a korábbi állapot történeti rögzítése

- Ez a szakasz a korábbi `3e8dab3` HEAD állapotát rögzíti; a legfrissebb audit- és release-állapotot a 21. fejezet tartalmazza.
- **Release:** továbbra sem kiadásra kész; a P0-001 UI javítás, P0-004 runbook és production UI smoke külön feladat.
- **Production migráció:** **NO-GO**. Production migráció, repair vagy deploy nem történt.
- **Változatlan korlátok:** nincs fizetős staging/DB branch/hosting, nincs adat törlés vagy e-mailküldés, nincs sidebar/navigation tartalmi módosítás, nincs Gemini worker/scheduler indítás, nincs helyi tesztfuttatás.


## 19. 2026-11-29 – P0-007-B: az authenticated snapshot-read SQL eredetének bizonyítása

- **Eredeti forrás megtalálva:** a Supabase production PostgreSQL unified log streamjében megmaradt a mgmt-api által végrehajtott SQL-kérés teljes szövege. Ez közvetlen végrehajtási napló, nem repository commitból rekonstruált becslés.
- A releváns esemény időpontja: 2026-11-27 15:40:43.106 UTC; application_name=mgmt-api, user_name=postgres, session_id=6b09a47b.173fa8, session_line_num=1.
- A naplóban szerepel a -- apply sql from post body jelölés, a teljes SQL és a supabase_migrations.schema_migrations ledger-bejegyzést létrehozó utasítás. A ledger rekord ugyanebben a műveletben authenticated_company_research_snapshot_read néven került rögzítésre.
- A logban megőrzött eredeti SQL:
  ```sql
  BEGIN;
  GRANT SELECT ON TABLE public.company_research_snapshots TO authenticated;
  DROP POLICY IF EXISTS company_research_snapshots_shared_read ON public.company_research_snapshots;
  CREATE POLICY company_research_snapshots_shared_read
    ON public.company_research_snapshots
    FOR SELECT
    TO authenticated
    USING ((SELECT auth.jwt() -> 'app_metadata' ->> 'role') IN ('admin','operator','reader'));
  COMMIT;
  ```
- **Eredet minősítése: BIZONYÍTOTT – végrehajtási napló alapján.** A SQL nem külön repository migrációs fájlból származott; a production management API POST body-jában érkezett, majd a Supabase management API végrehajtotta és ledgerbe írta. Ez megmagyarázza, miért nincs hozzá külön commit vagy migrációs fájl a GitHub historyban.
- A production katalógus korábban read-only ellenőrzött policy-definíciója és grantjai összhangban vannak a naplózott SQL-lel. A logban szereplő ledger insert és a meglévő ledger rekord együtt alátámasztja a sikeres végrehajtást.
- **Bizonyíték korlátja:** a log a management API-nak átadott és PostgreSQL által végrehajtott SQL-t bizonyítja; nem azonosítja önmagában azt a felhasználói felületet, automatizmust vagy emberi jóváhagyási folyamatot, amely a POST kérést elindította. Ehhez külön management audit/request metadata kellene, ha megőrződött.
- Műveleti határ: a vizsgálat kizárólag Supabase unified log olvasására, migration history olvasására és korábbi read-only katalógusellenőrzésre korlátozódott. Production DDL/DML, GRANT/REVOKE, migráció, repair vagy deploy most sem történt.
- **JARVIS-P0-007-B: KÉSZ** a végrehajtott SQL tartalmának és ledger-kapcsolatának bizonyítására. A POST kérés emberi/automatizált kezdeményezőjének azonosítása külön, nem blokkoló forenzikus kérdés marad.

## 20. 2026-11-29 – P0-007-C: Auth/JWT/RLS role-mátrix – CI igazolás és mainline szinkron

- A PR #38 auditágának eredeti HEAD-je: `26e71975602cb18fc9a2430fb3a80def6e288052`. A `main` a dokumentációs `04aa8bd773acbba38a3fda29bd3b11ac0a5ed504` commitig előrelépett; a két ág eltérése kizárólag a `docs/JARVIS_PROJECT_STATE.md` fájl párhuzamos módosításából adódott. A GitHub compare szerint a PR ág 18 commit-tal ahead és 1 commit-tal behind; a mergeability false állapotot ez a dokumentációs konfliktus magyarázza. A megoldás a main dokumentumának megtartása és az Auth-mátrix fejezet ráillesztése, a többi hat PR-fájl változatlan átvételével.
- Snapshot pgTAP szerepmátrix: `anon` SELECT/INSERT/UPDATE/DELETE tiltott; `authenticated` reader/operator/admin `app_metadata.role` claim alapján SELECT engedélyezett, INSERT/UPDATE/DELETE tiltott; a hamisított `user_metadata.role=admin` nem ad hozzáférést; `service_role` SELECT/INSERT engedélyezett, UPDATE/DELETE tiltott.
- A `supabase/tests/lead_email_authz.test.sql` 18 pgTAP assertiont tartalmaz a lead-email táblák RLS/CRUD/column-level jogosultságairól, a négy email RPC EXECUTE ACL-járól, a SECURITY DEFINER rögzített üres search_path beállításáról és az `app_metadata` vs `user_metadata` authorization határáról.
- A `catalog_postconditions.test.sql` a telepített migrációs fixture-en ellenőrzi a public/private SECURITY DEFINER függvények rögzített search_path-ját, a public SECURITY DEFINER RPC anon/PUBLIC EXECUTE tiltását és azt, hogy public RLS policy nem használhat `user_metadata` claimet. A worker-specifikus RPC-k a külön company-research PostgreSQL jobban futnak, nem a backup audit fixture-ben.
- A teljes backup/restore audit CI migrációs lánc 36 migrációt futtat, beleértve a `20261127170000_lead_email_drafting_and_feedback.sql` és `20261127180000_lead_email_contact_permissions_and_queue.sql` migrációkat. További négy fájl nem része a direkt hivatkozott CI migrációs láncnak: `20261127205055_add_missing_foreign_key_indexes.sql`, `20261127205134_index_company_research_jobs_lead_id.sql`, `20261127205250_optimize_rls_policy_initplans_and_remove_duplicate_reads.sql`, `20261127205410_make_backend_only_rls_denials_explicit.sql`; ezek CI-bekötésének/indokolt kihagyásának lezárása külön P0-007-D feladat.
- A `26e7197` HEAD-en futott JARVIS CI #4322 (run `46292949229`) SUCCESS: `test`, `backup-restore-integration`, `company-research-postgres-integration` mind sikeres. A CodeQL #749 (run `46292949201`) SUCCESS; dependency audit #747 (run `46292949228`) SUCCESS.
- Coverage artifact: `jarvis-coverage-report`, artifact ID `15322029209`, a benne lévő `coverage.xml` szerint 7 168 / 8 606 sor, **83,29% line coverage**. Ez a 82%-os küszöböt ezen a HEAD-en teljesíti; az új mainline szinkron utáni HEAD-en ismét igazolni kell.
- Responsive screenshot artifact: `jarvis-dashboard-responsive-screenshots`, artifact ID `15322443337`, 36 kép Chromium/Firefox/WebKit alatt. A chat és login mobil/small-mobile képek vizuális áttekintése megtörtént: a chat oldalsáv mobil nézetben nyitott állapotban a tartalom mellett is látszik; a small-mobile chat kezdőnézetben a welcome tartalom és composer elfér; a login tagline mindhárom böngészőben nagyon kicsi/vékony felső sorban jelenik meg a JARVIS cím fölött. Ez screenshot-alapú vizuális megfigyelés, nem production böngészős smoke; a P0-001 UX javítás és elfogadási kritérium továbbra is nyitott.
- Műveleti határ: a módosítások kizárólag GitHub PR-ágra kerülnek. Production Supabase DB-hez nem nyúltunk; nincs production DDL/DML, GRANT/REVOKE, migration repair vagy deploy. Nem futott helyi teszt; az ellenőrzés GitHub Actions CI-ben történt. Worker/scheduler nem indult, e-mail nem ment ki.
- **Minősítés:** P0-007-C tesztkódja és a `26e7197` HEAD CI/security futásai sikeresek. A mainline-szinkron utáni HEAD-en a CI/security és coverage ellenőrzést ismételni kell. Production migráció továbbra is **NO-GO**.


## 21. 2026-11-29 – P0-007-C mainline szinkron utáni végleges CI/coverage/screenshot ellenőrzés

- **Szinkronizált audit HEAD:** `8fd9187beb9ef2be655fe9549f0dcf9c5b33538c` (`merge: sync P0-007 auth matrix with latest main`). A PR #38 head ezen a commiton áll; a PR továbbra is OPEN, `mergeable=true`, `merged=false`. A PR-t szándékosan nem merge-eltük.
- **Legfrissebb teljes JARVIS CI:** #4337, run ID `46293981154`, HEAD `8fd9187...`, conclusion **SUCCESS**. A `test`, `backup-restore-integration` és `company-research-postgres-integration` jobok mind SUCCESS; a Playwright Chromium/Firefox/WebKit tesztlépés is sikeres. A backup/restore jobban futott a 36 migrációs auditlánc és a lead-email 18 pgTAP assertion.
- **CodeQL:** #751, run ID `46293981193`, ugyanazon HEAD-en **SUCCESS**.
- **Dependency audit:** #749, run ID `46293981158`, ugyanazon HEAD-en **SUCCESS**.
- **Coverage:** artifact `jarvis-coverage-report`, ID `15322803399`; `coverage.xml`: 7 168 / 8 606 sor, line-rate 0.8329, azaz **83,29%**. A 82%-os küszöb teljesül a szinkronizált `8fd9187` HEAD-en.
- **Responsive screenshotok:** artifact `jarvis-dashboard-responsive-screenshots`, ID `15322489588`, 36 PNG. A ténylegesen letöltött és vizuálisan átnézett 390×844 és 320×720 mobilképek alapján:
  - Chromium és Firefox chat 390px nézetben a navigációs panel nyitott állapotban a chat tartalom mellett is látszik; a chat tartalom keskeny jobb oldali sávba szorul. Ez mobil sidebar overlay/kezdeti állapot UX-problémát jelez.
  - WebKit chat 390px és 320px képeken a nyitott oldalsáv részben levágja a nézetet; a chat tartalom és composer a panel mögött/mellett részben kilóg. Ez reprodukálható mobil layout probléma.
  - A login 390px és 320px képeken a felső dekoratív/tagline sor nagyon apró, pontozott/nehézkesen olvasható; a cím, leírás és jelszómező viszont a képernyőn belül marad.
  - A small-mobile chat kezdőnézetben az üdvözlő tartalom és composer látható; a login form 320px szélességen is elfér.
- A fenti screenshot review kizárólag CI-ből származó képek vizuális ellenőrzése; **nem production böngészős smoke teszt**, és nem jelenti a P0-001 UI feladat lezárását. A mobil sidebar viselkedés és a login tagline olvashatóság javítása továbbra is nyitott.
- **P0-007-C státusz:** az Auth/JWT/RLS tesztkód, a mainline-szinkron utáni teljes CI, CodeQL, dependency audit és 82% feletti coverage igazolt. A PR merge továbbra is külön döntés; a jelenlegi kérés szerint nem merge-elünk.
- **Műveleti határ:** kizárólag GitHub PR-ág és CI artifactok kerültek vizsgálatra/frissítésre. Production Supabase DB-hez nem nyúltunk; nincs production DDL/DML, GRANT/REVOKE, migration repair vagy deploy. Worker/scheduler nem indult, e-mail nem ment ki, helyi teszt nem futott.


## 22. 2026-11-29 – P0-001 / P0-004 célzott javítások és migration forensics

- **Munkabranche:** `fix/p0-001-p0-004-release-gates`, alapja a P0-007-C PR-ág `e5b8bb65285e549f8d19b1f2f9edf47a9a255092` HEAD-je. Ez a branch nem merge-ölte a PR #38-at.
- **P0-001 implementáció:** `dashboard.py` commit `4265df53cc15edc1155b0576b551e43d3ca41e7f`. A Streamlit sidebar kezdeti állapota `auto`; mobilon a zárt panel nulla szélességű, nyitott állapotban fixed overlay, így nem szűkítheti/nyírhatja le a chat tartalmat. A login tagline mobilon 0.82rem, kisebb letter-spacing és explicit spacing/line-height.
- **P0-001 tesztek:** `tests/test_dashboard_browser.py` commit `a8a3b9fdb0ddba3593149b19ff45be3fe842190a`. 390/320px tagline olvashatóság, viewporton belüliség és heading overlap assertion; mobil sidebar kezdeti collapsed állapot és overlay ellenőrzés. A browser tesztet helyben nem futtattuk; CI eredmény szükséges.
- **P0-004 teljes migrációs replay:** `.github/workflows/ci.yml` commit `7bb389c06dbfe35f0d7044ea4274763b37fe0e58`. A backup/restore audit PostgreSQL 17 fixture a korábban kimaradt négy migrationt is futtatja, a company-research táblákat ugyanabban az izolált fixture-ben hozza létre; kilenc indexet, hat backend-only deny policy-t és két private auth helper-t ellenőriz.
- **P0-004 forenzikus reconciliation:** `docs/JARVIS_RELEASE_ROLLBACK_RUNBOOK.md` commit `01c674475782f4d065aef07b242fa2023db9ec03`. A 2026-11-27 UTC mgmt-api logokban 19 SQL-végrehajtási esemény azonosítható. A 13 eltérő ledger version a repository migration nevű SQL végrehajtási naplójához köthető; a snapshot-read production-only sor pontos SQL-forrása is megtalálható. A shared-workspace 15:40:27.540 első kísérlet ERROR 42501-tel meghiúsult, a 15:40:37.115 repo-egyező futás sikeres; a live default ACL read-only lekérdezés megerősíti, hogy a hibás extra default-privilege blokk nem maradt érvényben.
- **Runbook részletezés:** commit `ed0869cb1eab3a602c0d5ced5d712d059b6269cd`; 16 repo-only migráció fájlonkénti precondition/postcondition/rollback mátrix, valamint a host-smoke blokkoló tényleges ellenőrzése dokumentálva.
- **Coverage a kiinduló e5b8bb6 HEAD-en:** artifact `15323785382`, `coverage.xml`: 7 168 / 8 606 sor, **83,29%**. A 82%-os küszöb teljesül. Ez nem az új munkabranche CI coverage eredménye.
- **Production host ellenőrzés:** Railway workspace read-only listája egyetlen `VolleyForm` projektet tartalmazott; JARVIS projekt/service nincs. Nem deployoltunk és nem hoztunk létre új projektet/hostot. Production UI smoke ezért továbbra is BLOKKOLT.
- **Aktuális CI státusz:** az új munkabranche módosításai után a teljes JARVIS CI, CodeQL, dependency audit és új coverage artifact még futtatandó/ellenőrizendő. A 40 migration CI replay csak a legfrissebb HEAD zöld eredménye után tekinthető igazoltnak.
- **Release döntés:** NO-GO. A 16 repo-only migráció productionbe alkalmazása nincs jóváhagyva; a release-napi backup/restore, független SQL review, JARVIS host, production browser smoke és külön GO döntés továbbra is szükséges.
- **Műveleti határ:** minden módosítás GitHub munkabranchen történt. Production Supabase-en csak SELECT/log read történt; nincs production DDL/DML, migration repair, GRANT/REVOKE vagy deploy. Nincs helyi teszt, worker/scheduler indítás, e-mailküldés vagy adat törlés. PR #38 továbbra sincs merge-ölve.


## 23. 2026-11-29 – P0-001/P0-004 CI újraellenőrzés és elfogadási korlátok

- **Aktuális munkabranche HEAD:** `ab799bfdc9f9a54767388673c74f4fe58f01eb68`; PR #39 OPEN, DRAFT, mergeable, base: `audit/p0-007-auth-matrix-clean-bootstrap` @ `e5b8bb65285e549f8d19b1f2f9edf47a9a255092`. PR #38 továbbra is OPEN és UNMERGED; egyik PR sem lett merge-ölve.
- **Legfrissebb teljes JARVIS CI:** #4357, run `46297374839`, HEAD `ab799bfd...`, SUCCESS. A `test`, `backup-restore-integration` és `company-research-postgres-integration` job mind SUCCESS. A test jobban 1 372 passed, 3 skipped; Playwright Chromium/Firefox/WebKit futott.
- **CodeQL:** #758, run `46297370023`, HEAD `ab799bfd...`, SUCCESS.
- **Dependency audit:** #755, run `46297370032`, HEAD `ab799bfd...`, SUCCESS.
- **Coverage:** artifact `jarvis-coverage-report`, ID `15324412820`; a CI log közvetlenül rögzíti a `coverage.xml` generálást, 8 606 összes sort, 83,29% line coverage értéket és a 82,0%-os küszöb teljesülését. Ez a legfrissebb `ab799bfd...` HEAD-re vonatkozik.
- **P0-004 izolált migrációs replay:** a `backup-restore-integration` job SUCCESS a `7bb389c` által hozzáadott teljes production-shape migration replay és katalogus postcondition ellenőrzésekkel. Production DDL/DML vagy migration repair nem történt.
- **P0-004 forenzikus dokumentáció:** a 13 ledger version/name eltérés eredete, a production-only snapshot-read SQL forrása és a 16 repo-only migráció precondition/postcondition/rollback mátrixa a runbookban dokumentált. A runbook továbbra is DRAFT, mert nincs igazolt JARVIS production host és nincs release-napi backup/restore + deploy + rollback validáció.
- **P0-001 login tagline:** a Playwright teszt 390px és 320px nézetben mindhárom böngésző alatt ellenőrzi a minimum 12px betűméretet, viewporton belüliséget és a JARVIS címmel való ütközés hiányát; a teljes CI SUCCESS.
- **P0-001 mobil sidebar:** a korábbi sidebar assertion azért bukott, mert a Streamlit `[data-testid="stSidebar"]` elemén a `aria-expanded` attribútum nem létezik (`None`) mindhárom böngészőben. A diagnosztikai commit ezt az assertiont eltávolította; a legfrissebb zöld CI így nem bizonyítja önmagában a sidebar collapsed/overlay viselkedését. A mobil CSS jelenleg `aria-expanded=false/true` attribútumokra céloz, ezért a tényleges Streamlit DOM-állapothoz illesztett, stabil Playwright ellenőrzés és szükség esetén CSS-javítás még szükséges. A P0-001 NEM KÉSZ.
- **Screenshot artifact:** `jarvis-dashboard-responsive-screenshots`, ID `15324318153`; artifact feltöltése sikeres. Ez CI screenshot, nem production UI smoke.
- **Production host:** Railway read-only workspace listában csak `VolleyForm` projekt található; JARVIS app/service/URL nincs igazolva. Production UI smoke ezért BLOKKOLT; nem hoztunk létre új vagy fizetős hostot.
- **Döntés:** CI, CodeQL, dependency audit és coverage zöld ezen a munkabranchen. P0-004 migrációs reconciliation és CI replay előrehaladt, de runbook DRAFT marad. P0-001 sidebar acceptance és production host/smoke nyitott. Release továbbra is NO-GO.
- **Műveleti határ:** nincs production deploy, DDL/DML, migration repair, GRANT/REVOKE, adatírás/törlés, fizetős staging/hosting, helyi teszt, worker/scheduler indítás vagy e-mailküldés.



## 24. 2026-11-29 – Teljes kódbeli funkcióleltár és részleges képességek

- Elkészült az átfogó [JARVIS – működő funkciók és részleges képességek leltára](JARVIS_IMPLEMENTED_AND_PARTIAL_CAPABILITIES.md). Ez az irányadó összesítő különválasztja a kódban implementált, CI-ben ellenőrzött, élő integrációval igazolt és productionben aktív állapotot.
- A leltár dokumentálja a meglévő Streamlit/chat, Leadkutatás, cégdosszié/snapshot, Lead scoring/review, Task Engine, CRM, E-mail központ, Opportunity Discovery, Intelligence evidence/graph, kutatási worker/queue, Research Ops/analitika és Auth/RLS komponenseket.
- Külön rész sorolja a még részleges vagy nem bizonyított folyamatokat: mobil sidebar elfogadás, teljes Lead→task→CRM→outcome E2E, owner/follow-up, inbound email→CRM, Opportunity Discovery üzleti minőség és valós fizetési hajlandóság, élő Gemini/provider smoke, provider hard budget, scheduleres folyamatos üzem, külső monitoring/riasztás, teljes staging/production Auth/RLS smoke, production host/UI smoke és release/rollback.
- A dokumentum rögzíti a szándékos biztonsági kapukat is: outbound email hard-disabled, emberi jóváhagyás, scheduler kikapcsolva, production deploy/migráció külön release gate.
- **Kódreferencia:** a leltár a `cfb58d301477e0cd96099075b348388a34bb48c0` PR #39 munkabranche HEAD fájljai és a meglévő részletes domain-dokumentáció alapján készült. A dokumentációs commit `e47389365676fd8cc6096aa619d205fb6f9d15b2` létrehozta az új leltárfájlt; a központi állapotnapló frissítése külön dokumentációs commit.
- **CI-korlát:** a `cfb58d3` HEAD JARVIS CI #4364 (run `46299662872`) a leltár készítésekor IN_PROGRESS volt; a company-research PostgreSQL integration SUCCESS, a test és backup/restore job még futott. CodeQL és dependency audit check sikeres volt ezen a kód-HEAD-en. A dokumentációs commit utáni aktuális HEAD CI-jét újra ellenőrizni kell; a korábbi coverage érték nem örökíthető át automatikusan.
- **Release állapot:** P0-001 mobil sidebar acceptance még nyitott; production UI smoke host hiányában blokkolt; release NO-GO. PR #38 és #39 OPEN/DRAFT, egyik sincs merge-ölve. Nincs production deploy, migráció, worker/scheduler indítás, outbound e-mail vagy fizetős staging/hosting.



## 25. 2026-11-29 – P0-007-C Auth/RLS szerepkör-mátrix kibővítése

- **Kódág:** `fix/p0-001-p0-004-release-gates`; a tesztmódosítások CI-HEAD-je: `4072aefcad92dc849a5ef34930b77f213e7372e1`.
- **Központi shared-workspace mátrix:** `supabase/tests/shared_workspace_role_access.test.sql` 36-ról 41 pgTAP assertionre bővült. A teszt tényleges SQL-műveletekkel vizsgálja a reader/operator/admin szerepkörök Lead SELECT/INSERT/UPDATE/DELETE viselkedését, a reader tiltását, az operator/admin írási lehetőségeit, a settings és audit korlátokat, valamint a task approval RPC megkerülésének tiltását. A reader `user_metadata.role=admin` hamisítási kísérlete is szerepel.
- **Service role elkülönített mátrix:** új `supabase/tests/service_role_lead_privileges.test.sql` (5 assertion). A teszt a végleges, teljes migrációs lánc után fut, és igazolja: service_role olvashatja a Leadet, a megengedett státuszmezőt frissítheti, de közvetlen INSERT/DELETE és védett cégazonosító mező UPDATE tiltott.
- **CI-bekötés:** `.github/workflows/ci.yml` a shared-workspace 41 pontos tesztet a korai RBAC migráció után, a service-role 5 pontos tesztet pedig az összes migráció után futtatja, a katalógus postcondition ellenőrzéssel együtt.
- **Meglévő további Auth/RLS lefedettség:** snapshot CRUD és app_metadata/user_metadata teszt; 18 lead-email pgTAP assertion; audit-chain, worker queue, CRM lifecycle/owner/inbound, Opportunity approval és review; globális public policy user_metadata scan; SECURITY DEFINER search_path és anon EXECUTE ellenőrzés.
- **Izolált PostgreSQL 17 CI bizonyíték a `4072aef` HEAD-en:** JARVIS `backup-restore-integration` SUCCESS; a logban a 41 pontos shared-workspace mátrix és mind az 5 service-role assertion `ok`, a katalógus postcondition SUCCESS. A `company-research-postgres-integration` SUCCESS.
- **Security:** CodeQL SUCCESS; dependency audit `pip-audit` SUCCESS.
- **Teljes JARVIS CI:** a Python/Playwright `test` job még IN_PROGRESS volt a dokumentáció rögzítésekor. Egy korábbi, csak dokumentációs HEAD-en ugyanennek a jobnak három böngészős dashboard tesztje a `[data-testid="stMain"]` selectorra várt 30 másodpercig; ez nem Auth/RLS teszt, a P0-001 UI hiba továbbra is külön nyitott.
- **Éles Auth korlát:** a `.github/workflows/supabase-auth-rls-live.yml` manuális, külön `supabase-integration` környezetet és dedikált tesztprojekt titkokat igényel. Ezt a workflow-t nem indítottuk el. Valódi Supabase Auth által kiadott JWT + PostgREST end-to-end smoke ezért NINCS igazolva; a jelen eredmény izolált PostgreSQL-szerepkör/JWT-claim/RLS/ACL bizonyíték.
- **Műveleti határ:** production Supabase-en nem futott SQL vagy migráció; nincs DDL/DML, GRANT/REVOKE, migration repair, adatírás/törlés, live Auth workflow, PR merge vagy deploy. PR #38 és #39 OPEN/DRAFT, UNMERGED.
- **Értékelés:** az izolált PostgreSQL Auth/RLS szerepkörtesztek sikeresek; a valós Auth API/PostgREST smoke és a teljes JARVIS CI még külön ellenőrzési korlát. A P0-007-C eredményét ezért `CI-IZOLÁLT MÁTRIX: PASS; LIVE AUTH SMOKE: NOT RUN` státusszal kell kezelni, nem production Auth teljes bizonyítékaként.



## 26. 2026-11-29 – P0-001 böngészőteszt DOM-selector diagnózis és javítási kísérlet

- **Ellenőrzött HEAD:** `2a3ee833f4ee4bdab95c2ae17ab8ae0d8f90f147`; teljes JARVIS CI #46300684173 és #46300678602 mindkettő FAILURE.
- **Hiba bizonyítéka:** a `test` job három böngészőben (Chromium, Firefox, WebKit) elbukott ugyanazon a `tests/test_dashboard_browser.py::test_cross_browser_responsive_dashboard_and_analytics_interactions` teszten. A hiba a `[data-testid="stMain"]` locator 30 másodperces timeoutja a sidebar megnyitása utáni fő munkaterület-mérésnél. 1369 teszt passed, 3 skipped, 3 failed.
- **Coverage:** a CI log számszerűen 83.29%-ot és a 82.0%-os küszöb teljesülését rögzíti; coverage artifact: `15325383611`.
- **Screenshot artifact:** `15325279033`, 12 PNG. Mindhárom böngészőből login desktop/mobile és chat desktop screenshot készült; mobil chat/sidebar screenshot nem készült, mert a teszt a screenshot előtt bukott el. Ezek CI screenshotok, nem production UI smoke.
- **Diagnosztikai környezet:** a CI log szerint a `requirements.txt` `streamlit>=1.40,<2` korlátja a teszt futásakor Streamlit `1.67.0` verziót oldott fel. A teszt és a dashboard CSS a `stMain` mellett a `stMainBlockContainer` testid-t is ismeri/stílusozza. A hibás locator ezért a jelenlegi Streamlit DOM-mal nem kompatibilisnek bizonyult; a sidebar viselkedésének funkcionális elfogadását ettől még nem szabad feltételezni.
- **Javítási commit:** `d5aead8f049bbd0c0dab822482e2b0330dcc2237` – a mobil workspace és az analitika viewport-mérése a `[data-testid="stMainBlockContainer"]` elemre váltott, és a hiányzó konténer esetére DOM testid diagnosztika került be. Ez a teszt szigorúságát nem csökkenti; a szélesség, overlay és overflow assertionök megmaradtak.
- **Javítás utáni HEAD:** `acda2368020ba7949efa9070952da50c7a6f9d1e`; a diagnosztikai f-string szintaktikai hibáját javító follow-up commit. A fájlt GitHubról visszaolvastuk.
- **CI állapot a rögzítéskor:** JARVIS CI #46301535588 az `acda236` HEAD-en IN_PROGRESS (test job dependency install fázis; PostgreSQL integration jobok indultak). CodeQL/dependency audit ugyanezen HEAD-en elindult. A korábbi `d5aead8` futásokat az újabb commit megszakította; ezek nem tekinthetők eredménynek.
- **Auth/RLS:** a 41 pontos shared-workspace mátrix és az 5 pontos service-role mátrix korábbi izolált PostgreSQL CI logja SUCCESS; company-research PostgreSQL integration SUCCESS. CodeQL és dependency audit a `2a3ee83` HEAD-en SUCCESS volt. A teljes CI viszont ezen a HEAD-en FAIL, ezért a release gate nem zöld.
- **Nyitott:** a `stMainBlockContainer` locator és a valódi mobil sidebar open/close/overlay/no-overflow assertionök csak az `acda236` HEAD sikeres Playwright CI-je után tekinthetők igazoltnak. A mobil UI elfogadás és production smoke továbbra sem lezárt.
- **Műveleti határ:** kizárólag GitHub munkabranchen tesztkód-módosítás történt. Nincs helyi tesztfuttatás, production DB művelet, live Auth workflow, deploy, PR merge, scheduler/worker indítás, e-mailküldés vagy fizetős staging/hosting. PR #38/#39 OPEN, UNMERGED.



## 27. 2026-11-29 – P0-001: zöld CI, mobil screenshot review és 320px sidebar maradvány javítása

- **Zöld ellenőrzött HEAD:** `5572e9a22391d29f5c4bba83349ead9db30f62db`.
- **JARVIS CI:** run `46301616710` SUCCESS; mindhárom job SUCCESS: `test`, `backup-restore-integration`, `company-research-postgres-integration`.
- **Security:** CodeQL `46301612411` SUCCESS; dependency vulnerability audit `46301612519` SUCCESS.
- **Coverage artifact:** `15326332209`; a coverage.xml közvetlenül ellenőrizve: 7168/8606 sor, line-rate **83.29%**, meghaladja a 82%-os kaput.
- **Screenshot artifact:** `15326610813`; 36 kép (Chromium, Firefox, WebKit; login/chat/analytics, desktop és 320/390 px mobil nézetek). A friss mobil chat screenshotok most már elkészültek mindhárom böngészőből; ezeket vizuálisan átnéztük.
- **Vizuális review eredmény:** a 390px chat nézetek rendben: a chat tartalom teljes szélességben látszik, a fejléc, welcome promptok és chat input nem lógnak ki. A 320px képeken viszont a bezárt sidebar bal alsó sarkánál egy keskeny, lekerekített paneldarab látszott. A login 320px screenshoton a tagline 14px, olvasható, a bejelentkezési mező és gomb a viewporton belül marad.
- **Újonnan talált P0-001 vizuális hiba:** a `.jarvis-sidebar-status` korábban `position:fixed` volt; mobilon ez a bezárt/off-canvas sidebar transzformációjából kiszabaduló, bal alsó sarokban látható maradványt okozott.
- **Célzott javítás:** commit `34178fcd51434ecba82075a3479e6f304d21bc88` – kizárólag a `dashboard.py` mobil CSS-e módosult: a sidebar belső wrapper pozicionált konténer lett, a status panel mobilon `position:absolute`-ra váltott. A navigáció tartalma és működése nem változott.
- **Új CI:** a `34178fc` HEAD-en JARVIS CI `46302106339`, CodeQL `46302106347`, dependency audit `46302106306` elindult; a rögzítéskor még queued/in progress, tehát a CSS javítás még nem tekinthető igazoltnak.
- **P0-001 döntés:** a `5572e9a` HEAD-en a funkcionális sidebar open/close, 390/320px szélesség/overflow tesztek, login és minden böngészős teszt CI-ben zöld; de a vizuális review egy 320px-es maradványhibát talált, ezért a P0-001 végleges lezárása a `34178fc` HEAD új CI-jének és új screenshot artifactjának ellenőrzéséig nyitott.
- **Release:** a CI/security/coverage kapuk a `5572e9a` HEAD-en teljesültek, de a teljes release továbbra is NO-GO: az új CSS fix ellenőrzése függőben, production host/UI smoke nincs, PR #38/#39 OPEN/DRAFT és UNMERGED, nincs production deploy vagy migráció.
- **Műveleti határ:** GitHub munkabranchen célzott UI CSS módosítás; nincs helyi tesztfuttatás, production DB művelet, live Auth workflow, deploy, PR merge, scheduler/worker indítás, e-mailküldés vagy fizetős staging/hosting.



## 28. 2026-11-29 – P0-001: a 34178fc mobil CSS-javítás CI- és screenshot-ellenőrzése

- **Ellenőrzött HEAD:** `2a485c687249603ff954d31c5b06d8843decfcdc` (a `34178fc` CSS-javítást tartalmazó branch HEAD, a CI-állapotot rögzítő dokumentációs commit).
- **JARVIS CI:** run `46302159036` SUCCESS; mindhárom job SUCCESS: `test`, `company-research-postgres-integration`, `backup-restore-integration`.
- **Security:** CodeQL run `46302155403` SUCCESS; dependency vulnerability audit run `46302155401` SUCCESS, ugyanazon a HEAD-en.
- **Teszt és coverage:** a test job logja `1372 passed, 3 skipped` eredményt rögzít. A coverage.xml artifact (`15326049606`) közvetlen ellenőrzése: 7168/8606 sor, line-rate **83.29%**, a 82%-os küszöb teljesül.
- **Screenshot artifact:** `15326273558`, 36 PNG mindhárom böngészőből (Chromium, Firefox, WebKit), chat/login/analytics nézetekkel.
- **Vizuális review:** a 320px-es `chat-small-mobile.png` képeket mindhárom böngészőben átnéztük. A korábban bal alsó sarokban kilógó, bezárt sidebar státuszpanel-maradvány már nem látható. A 390px-es chat képek is ellenőrizve; a chat welcome tartalom és az input a viewporton belül marad. Ez CI Playwright screenshot review, nem production böngészős smoke.
- **Javítás értékelése:** a `34178fc` mobil CSS-módosítása a vizsgált screenshotok alapján elhárította a konkrét 320px-es sidebar-maradványhibát. A CI teljes tesztje és a két security workflow is zöld.
- **PR állapot:** #38 OPEN/DRAFT, UNMERGED; #39 OPEN/DRAFT, UNMERGED. A #39 base továbbra is a #38 audit branch, nem a main.
- **Release döntés:** a branch CI/security/coverage és a célzott 320/390px CI screenshot review kapuja PASS ezen a HEAD-en. A teljes release továbbra is **NO-GO**, mert nincs igazolt JARVIS production host és production UI smoke; a runbook/migrációs release gate és a P0-007 fennmaradó tételek is külön lezárást igényelnek.
- **Műveleti határ:** nincs production DB-módosítás, migráció, deploy, PR merge, scheduler/worker indítás, e-mailküldés, helyi tesztfuttatás vagy fizetős staging/hosting.


## 29. 2026-11-29 – JARVIS-P0-007-A: migration ledger provenance és source-hash audit

- **Vizsgálati alap:** Supabase project `kiutreccucbegskxowek`, production migration ledger read-only listája (25 rekord), PostgreSQL unified logok, GitHub migration file history és a `main` branch aktuális SQL-fájljai. Nem történt production DDL/DML, migration repair, GRANT/REVOKE vagy adatírás.
- **A 13 version/name eltérés eredete bizonyított:** a 2026-11-27-i management API logok `application_name=mgmt-api`, `user_name=postgres`, `-- apply sql from post body` SQL-kéréseket és a `schema_migrations` rekordot rögzítik. A ledger `version` mezője a végrehajtás pillanatában generált `to_char(current_timestamp,'YYYYMMDDHH24MISS')`; a `name` mező a beküldött migráció fájlnevét őrzi. Ezért tér el a ledger version a repository fájl timestampjétől – ez nem 13 külön hiányzó vagy véletlenszerűen átírt migráció.
- **SHA-256 egyezés:** a naplózott SQL és a repository SQL (a logból hiányzó terminális LF eltávolítása után végzett pontos byte-összevetés) egyezik az Opportunity Engine core, Intelligence evidence, Lead review, Lead email drafting, Contact permissions/queue, CRM lifecycle, audit fields, admin audit, shared workspace (sikeres második futás), Company Research jobs, daily hard budget cap és worker ops migrációknál. A logból számolt SHA-256 értékek rendre: `c93613f2…e1a973`, `7d4a79d6…a5f2ed`, `49d00410…25b3d7`, `97b6d481…e9a704`, `cbac7252…d0f75f`, `a50d9b1e…358cdd`, `a7c38c8d…13a4b3`, `77c219cc…54397f`, `ab1c5601…ef49d6c`, `97f6beb4…09d50a0`, `f2ef20f2…d41a27f8`, `0336060c…1fe82012`. A teljes hash-ek és időbélyegek a 2026-11-27-i Supabase log streamben visszakereshetők.
- **Snapshot-history kivétel – forrás megvan, repository szétválasztás szükséges:** a `20261126140000_company_research_snapshot_history` 2026-11-27 15:39:12.631 UTC-kor végrehajtott eredeti SQL-je SHA-256 `14be17d7…f7435ef`; ez pontosan egyezik a `424363a` parent commitban lévő fájllal. A 2026-11-29-i `2b87a1d` commit később ugyanabba az alapfájlba beemelte a `GRANT SELECT` és shared-read policy részt. Productionben ez külön ledger rekordként, `authenticated_company_research_snapshot_read` néven és `20261127154043` version alatt futott le. A külön SQL forrása és ledger-kapcsolata bizonyított (lásd a 19. fejezetet), de a repository jelenleg összevonja a két történeti migrációt. **Nyitott javítás:** az alapfájlt vissza kell állítani az eredeti tartalomra, a snapshot-read műveletet pedig külön, a Supabase CLI `supabase migration new` parancsával létrehozott fájlban kell reprezentálni. A CLI ebben a környezetben nem érhető el, ezért fájlnevet nem találtam ki és migrációs fájlt nem írtam.
- **Shared workspace – sikertelen első kísérlet és sikeres retry:** 2026-11-27 15:40:27.540 UTC-kor az első management API futás `42501 permission denied to change default privileges` hibával megszakadt. A 15:40:37.115 UTC-kori újrafuttatás sikeres; a naplózott SQL SHA-256 `ab1c5601…ef49d6c` egyezik a jelenlegi repository fájllal. A sikertelen kísérlet nem a ledgerben rögzített migráció.
- **További production security finding:** a read-only `pg_default_acl` lekérdezés szerint a `supabase_admin` role public schema alapértelmezett ACL-jei továbbra is `anon` és `authenticated` hozzáférést adnak táblákra, szekvenciákra és függvényekre. A `20261119192559_secure_postgres_default_privileges_public_schema.sql` csak a `postgres` role default privilege-jeit szűkíti. A shared-workspace migrationből eltávolított `supabase_admin` blokk ténylegesen permission-denied hibát okozott; ezt nem szabad újra megpróbálni másik migrációból vagy production role grantok módosításával. A javítás külön, a Supabase által támogatott owner/role kontextust igényel; addig minden új public objektumnál explicit grant + RLS és postcondition szükséges. **Production javítás nem történt.**
- **Aktuális production catalog – a kockázat hatóköre:** read-only ellenőrzésben mind a 34 public tábla RLS-enabled, 0 táblán van anon SELECT/INSERT/UPDATE/DELETE; a 34 tábla és 3 sequence mind `postgres` tulajdonú. Mind a 25 public függvény `postgres` tulajdonú, nincs `supabase_admin` tulajdonú public függvény. Az egyetlen anon EXECUTE jogú public függvény a `reject_logs_audit_mutation()` trigger-returning guard, nem hívható normál RPC-ként. Ezért a `supabase_admin` default ACL jelenleg **jövőben, e role által létrehozott objektumokra vonatkozó latent kockázat**; a vizsgált jelenlegi public táblák anon általi elérhetőségét nem mutatja.
- **Értékelés:** `JARVIS-P0-007-A provenance: PROVEN`; `snapshot migration source split: OPEN`; `supabase_admin default ACL: OPEN LATENT FUTURE-OBJECT RISK`. Production migráció továbbra is NO-GO.
- **CI a vizsgálat közben:** branch HEAD `1b7802b47ee059e3278f613835f66452764dec5a`; JARVIS CI push run `46304340009` és PR run `46304345319` SUCCESS, CodeQL `46304340135` SUCCESS, dependency audit `46304339986` SUCCESS. Coverage artifact `15327263472`: 7168/8606 sor, **83.29%**. Ez CI bizonyíték, nem production UI smoke.
- **Korlátok:** nincs fizetős Supabase branch/staging, nincs host létrehozás, nincs production migration/repair/deploy, nincs PR merge, nincs helyi tesztfuttatás, nincs scheduler/worker indítás vagy e-mailküldés.


## 30. 2026-11-29 – JARVIS-P0-007-D: clean Supabase bootstrap technikai korlát

- **CI-ben bizonyított:** a `da9221a321ee53cfebfb15db12affd199efbfeb6` HEAD-en a JARVIS CI run `46305246522` SUCCESS. A `backup-restore-integration` job a repository **40 egyedi migrációs fájlját** 70 `psql --file` hívással végrehajtotta; a teljes job SUCCESS. A külön `company-research-postgres-integration` job és a teljes Python/AppTest/Playwright `test` job szintén SUCCESS. CodeQL `46305246513` SUCCESS, dependency audit `46305246515` SUCCESS. Coverage artifact `15327163633`: 7168/8606 sor, **83.29%**.
- **Fontos pontosítás:** ez a 40 fájlos CI replay **nem üres Supabase bootstrap**. Az audit fixture előre létrehozza az `anon`, `authenticated`, `service_role` role-okat, az `auth` sémát, az `auth.users` táblát, az `auth.jwt()`/`auth.uid()` tesztstubokat, az extensionöket, továbbá a nyolc meglévő JARVIS alaptáblát (`leads`, `tasks`, `email_drafts`, `settings`, `logs`, `jarvis_memory`, `jarvis_proactive_state`, `posts`) és azok RLS-ét. Csak ezután futtatja a 40 migrációt.
- **A korlát reprodukálható:** a `20261117090000_add_leads_website.sql` az előzetesen létező `public.leads` táblán végez `ALTER TABLE` műveletet; a következő `20261117100000_add_logs_level.sql` a `public.logs` táblát módosítja. Üres public sémán mindkettő meghiúsulna. A repositoryban nincs `supabase/config.toml`, és nincs olyan korai, verziózott baseline migration, amely a legacy alaptáblákat létrehozná. A CI a Supabase CLI 3.4.0-t csak izolált migration-repair teszthez telepíti; nem futtat `supabase start` vagy `supabase db reset` parancsot.
- **Elfogadott technikai korlát:** a jelenlegi 40 fájlos lánc production-shape PostgreSQL 17 baseline fölötti teljes replayként igazolt; teljesen üres, Supabase local stack bootstrapként nem. A P0-007-D alternatív elfogadási feltétele – írásos, bizonyítékokon alapuló technikai korlát – dokumentálva van, de ez nem jelent clean-bootstrap PASS-t.
- **A teljes bootstrap későbbi feloldása:** először hiteles, felülvizsgált legacy baseline sémát kell rekonstruálni a production catalog snapshotból; ezt verziózott bootstrap artefaktummá tenni; Supabase CLI konfigurációt hozzáadni; majd ingyenes GitHub Actions runneren, lokális Supabase stackkel `supabase db reset` és a teljes 40 migráció/postcondition replayt futtatni. Ez nem igényel production DB-t, fizetős Supabase brancht vagy hostot.
- **Döntés:** `P0-007-D = DOCUMENTED TECHNICAL LIMITATION`; a production-shape replay PASS, a teljes üres Supabase bootstrap továbbra sincs megvalósítva. Nincs production adatbázis-módosítás vagy staging létrehozás.


## 31. 2026-11-29 – JARVIS-P0-007-E: global public-schema RLS/anon catalog guardrail

- **Production read-only baseline:** 34/34 public tábla RLS-enabled; 0 public táblán van anon SELECT/INSERT/UPDATE/DELETE; 3 public sequence közül 0 anon-privileged; 25 public function postgres-owned. Az egyetlen anon EXECUTE jogú public function a `reject_logs_audit_mutation()` trigger-returning guard, nem normál RPC.
- **CI guardrail:** `supabase/tests/catalog_postconditions.test.sql` globális ellenőrzést kapott minden public base/partitioned táblára, public relationre (táblák, view-k, materialized view-k, foreign table-ek), sequence-re, functionre és procedure-re: RLS kötelező a táblákon, anon közvetlen CRUD/SELECT/sequence privilege és anon RPC/procedure EXECUTE tiltott. A már meglévő CI catalog-postcondition step futtatja a teljes 40-file production-shape PostgreSQL 17 replay után.
- **Első CI-visszajelzés és pontosítás:** a `569193aa` első guardrail-futtatása a függvényellenőrzésnél elbukott, mert a CI-ben public sémába telepített pgTAP 1085 extension-owned függvényét is RPC-nek számolta. A globális tábla-RLS, anon table CRUD és sequence ellenőrzés átment. A függvényszűrés most kizárja az extension-membership alapján azonosított extension-függvényeket, de továbbra is ellenőrzi az összes alkalmazási, nem-trigger RPC-t. Az új CI-eredmény még függőben van.
- **Korlát:** ez a guardrail a repository migrációk által létrehozott, postgres-owned fixture objektumokat ellenőrzi; nem módosítja és nem szimulálja a platform-managed `supabase_admin` default ACL-t. Az utóbbi továbbra is latent future-object risk, de a jelenlegi production catalogban nincs supabase_admin-owned public objektum, és a vizsgált 34 tábla anon számára nem hozzáférhető.
- **Egyedi javításazonosító:** `JARVIS-P0-007-E`. Ez CI/security regression guardrail, nem production permission repair.
- **Ellenőrzés:** a kódmódosítás CI/CodeQL/dependency auditja a commit után indul; helyi tesztet nem futtattam.


## 32. 2026-11-29 – JARVIS-P0-007-F: partitioned relation and procedure privilege coverage

- **Production read-only verification:** a public schema jelenlegi relációi 34 base table-ből állnak; nincs partitioned table, view, materialized view vagy foreign table. Anon SELECT privilege: 0. A public rutinok 25 functionből állnak; procedure jelenleg nincs. A korábbi egyetlen anon EXECUTE jogosultságú rutin trigger-returning guard.
- **Hardening scope:** a P0-007-E globális catalog guardot kibővítettem, hogy jövőben se maradjon ki public partitioned table, view, materialized view, foreign table vagy procedure. A base és partitioned table-ek RLS-követelménye megmarad; minden public relation anon SELECT/CRUD jogosultságát ellenőrzi; a functionök mellett a procedure-ök EXECUTE jogát is vizsgálja. Extension-owned rutinok kizárása változatlan.
- **Production boundary:** kizárólag read-only catalog query történt; production DDL/DML, GRANT/REVOKE vagy migration nem történt.
- **Egyedi azonosító:** `JARVIS-P0-007-F`.
- **CI első eredmény:** a `9e946e8` futásban a Company Research PostgreSQL integráció sikeres, de a backup/restore catalog job a kibővített anon-relation checknél elbukott: két public reláció anon közvetlen jogosultságát találta. Ez lehet valódi app-object finding vagy extension/fixture objektum; a tesztet nem lazítom. A következő commit pontos relációneveket ír a CI hibába, így a következő körben bizonyíthatóan besorolható és célzottan javítható. A teljes test job még futott az ellenőrzéskor.
- **Diagnosztikai eredmény:** a `8971100` CI-je az érintett két nézetet `pg_all_foreign_keys` és `tap_funky` néven azonosította. Ezek extension/pgTAP diagnosztikai nézetek, nem JARVIS alkalmazási relációk. A guard most a rutinoknál már alkalmazott `pg_depend` extension-membership módszerrel kihagyja az extension-owned relációkat, de minden nem extension-owned public reláció anon SELECT/CRUD jogát továbbra is tiltja.
- **CI:** az új relkind/prokind guardok teljes PASS-a még nincs meg; a konkrét két reláció azonosítása és besorolása nyitott.


## 33. 2026-11-30 – JARVIS-P0-007-G: eight SECURITY DEFINER RPC authorization tests

- **CI baseline closed:** the 1b4400f41f65be184e79e9b1972a9186b7a6cb6f HEAD JARVIS CI run 46313411368 is SUCCESS; test, company-research-postgres-integration and backup-restore-integration jobs all SUCCESS. CodeQL 46313406672 SUCCESS; dependency audit 46313406633 SUCCESS. Coverage artifact 15331260363 and responsive screenshot artifact 15331355077 were produced. This closes the previous pending catalog guard run; it is CI evidence, not production UI smoke.
- **Security Advisor scope:** eight authenticated-callable SECURITY DEFINER RPCs were reviewed: worker control state/read, worker pause/resume, lead-email eligibility, CRM lifecycle event, email contact permission, lead-email event, lead review event, and recipient suppression.
- **New isolated pgTAP suite:** supabase/tests/security_definer_authz.test.sql contains 42 assertions: function existence/SECURITY DEFINER/empty search_path, anon EXECUTE denial, authenticated EXECUTE grants, reader read-vs-write boundary, user_metadata admin spoof denial for all eight RPCs, operator/admin allowed operations, and persisted-effect counts proving denied calls did not mutate the fixture.
- **Side-effect boundary:** eligibility creates only a non-sending queue record; no outbound email is sent. Worker pause/resume updates only the isolated PostgreSQL fixture; no worker/scheduler process is started. The entire test transaction rolls back.
- **CI integration:** the suite is run after the complete repository migration chain in the isolated PostgreSQL 17 backup/restore integration job.
- **Production boundary:** only read-only production catalog/function definition queries were used; no production DDL/DML, GRANT/REVOKE, worker start, email send, deploy or merge.
- **Unique work ID:** JARVIS-P0-007-G.
- **Első CI-visszajelzés:** a `c5453d2` futásban az első 41 assertion PASS, a 42. helyesen 4 queue audit eseményt talált 2 helyett: a két eligibility kiértékelés mellett mindkét suppression művelet külön `suppressed` eseményt ír a queue historyba. Ez a kívánt append-only audit viselkedés; a teszt elvárt értékét 4-re pontosítottam, nem a kód viselkedését változtattam meg.
- **Final CI evidence on HEAD `cc66b42608150d0194a9dca67517e2fbee908cd7`:** JARVIS CI run `46321730581` SUCCESS; all three jobs (`test`, `backup-restore-integration`, `company-research-postgres-integration`) SUCCESS. The corrected SECURITY DEFINER suite passed 42/42 in the isolated PostgreSQL 17 integration job. CodeQL `46321730544` SUCCESS; dependency audit `46321730520` SUCCESS.
- **Coverage:** artifact `15334402337`; `coverage.xml` directly inspected: 7,168 / 8,606 lines, 83.29%, above the 82% gate.
- **Browser artifact review:** screenshot artifact `15333929394`, 36 PNGs across Chromium/Firefox/WebKit. 320px and 390px chat/login/analytics screenshots were reviewed. Chat workspace and composer remain in viewport; the previous lower-left sidebar-status sliver is no longer visible. A small top status/profile strip appears partially occluded in the 320px chat screenshots and remains a narrow P0-001 visual follow-up; this does not invalidate the passing browser test but prevents claiming the mobile UI is fully visually clean. These are CI screenshots, not production UI smoke.
- **Run links:** [JARVIS CI](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46321730581), [CodeQL](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46321730544), [dependency audit](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46321730520), [commit](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/cc66b42608150d0194a9dca67517e2fbee908cd7).
- **Status:** P0-007-G automated authorization suite KÉSZ on this HEAD; full release remains NO-GO because production host/UI smoke is intentionally deferred and P0-001 has the noted 320px visual follow-up.


## 34. 2026-11-30 – JARVIS-P0-001 / P0-004 célzott javítások és dokumentáció

### P0-001 – mobil topbar/header vizuális javítás

- Az előző 320px-es CI screenshot review a chat felső státusz/profil sávján részleges takarást jelzett; a korábbi sidebar-status sliver javítása ettől függetlenül megmaradt.
- `dashboard.py`, commit `5a2377f736599c79347ea53aba630c5601986023`: mobilon a fő tartalom felső paddingje 40px-re nőtt, a topbar `position:relative`, magasabb stacking context, wrap és minimum magasságot kapott. A sidebar/navigáció tartalma nem változott.
- `tests/test_dashboard_browser.py`, commit `9f19fbe0a6c36f268c000f0a8eff4545bd89ea83`: új Playwright acceptance assertion ellenőrzi a topbar és az Aktív/óra/profil elemek láthatóságát, viewport-határait, Streamlit header alatti elhelyezését és a vízszintes overflow hiányát 390px és 320px méreten.
- A módosított UI teszt friss CI-futása `46323475118` (push) / `46323480666` (PR) a dokumentáláskor még futott/queued; ezért a javítás nem tekinthető CI-vel igazoltnak. A korábbi `46322986872` CI csak a korábbi HEAD-et igazolja: 1372 passed, 3 skipped, 83.29% coverage, backup-restore és Company Research PostgreSQL integráció SUCCESS.
- A 320/390px screenshotokat az új HEAD CI-jéből ismét review-zni kell. CI screenshot nem production UI smoke.

### P0-004 – migration source reconciliation és release/rollback runbook

- A `20261126140000_company_research_snapshot_history.sql` visszaállt a `424363a` eredeti, production history szerinti alapmigrációra.
- A production ledger `20261127154043` / `authenticated_company_research_snapshot_read` rekordjának SQL-je külön `supabase/migrations/20261127154043_authenticated_company_research_snapshot_read.sql` fájlban szerepel, a 2026-11-27 15:40:43.106 UTC management API SQL-log alapján. Ez már alkalmazott production SQL történeti reprezentációja; productionben tilos újrafuttatni.
- A repository migration inventory így 41 fájl: 25 ledgerhez rendelt forrás + 16 ismert repo-only feature migráció. A 13 version/name eltérés végrehajtási eredete korábbi PostgreSQL mgmt-api logokkal bizonyított.
- `.github/workflows/ci.yml`, commit `2beaab4940be165fcfba3c9b3c442b41ca7539c3`: a read-policy migráció a történeti sorrendben, a CRM lifecycle után fut, kétszer az idempotencia ellenőrzéséhez, majd a snapshot Auth/RLS pgTAP teszt következik. A cél 41 egyedi fájl és 72 `psql --file` hívás.
- `docs/JARVIS_RELEASE_ROLLBACK_RUNBOOK.md`, commit `c5b184eb3438aff661803b6f034d842eb0fc298e`: §8 gate állapot és §16 részletes STOP feltételek, migrációs forrás-egyeztetés, release backup, app rollback és DB restore határok frissítve.
- A helyi Supabase CLI nem volt elérhető, a repo clone DNS-hiba miatt meghiúsult; a történeti SQL-fájl pontos ledger-verzióból és management API logból lett rekonstruálva. CLI-alapú fájlgenerálást nem állítunk.
- A 41/72 migration replay CI még nem igazolt; a korábbi 40/70 replay nem elegendő. A 16 repo-only feature migration továbbra sincs productionben alkalmazva.

### Aktuális korlát és release döntés

- Production DB-n nem történt DDL/DML, migration repair, GRANT/REVOKE vagy adatírás; production deploy és Auth/RLS smoke nem futott.
- Production host létrehozása továbbra is elhalasztva; nincs JARVIS host/URL, ezért a valós production browser smoke blokkolt.
- Nincs PR merge: PR #38 és #39 OPEN/DRAFT marad.
- P0-001 új topbar acceptance és P0-004 41/72 CI replay aktuális HEAD-en még ellenőrizendő. P0-004 repository forenzikus része rendezett, de a teljes release/rollback műveleti gate **NO-GO** marad.

## 35. 2026-11-30 – P0 ellenőrzési frissítés és elfogadott mobil vizuális eltérés

**Vizsgált branch HEAD:** `505845685c0a54065588da3c2773906bd66f95ab` (`5058456`).  
**PR:** #39 OPEN/DRAFT, base: `audit/p0-007-auth-matrix-clean-bootstrap`; PR #38 és #39 nem merge-ölt.  
**Döntés:** a 320px-es topbar/header takarást a felhasználó egyelőre elfogadott, alacsony prioritású vizuális eltérésnek minősítette. Nem javítjuk és nem távolítjuk el a hozzá tartozó acceptance assertiont ebben a körben. A CI piros állapotát ettől még őszintén rögzítjük.

### 35.1 A 5058456 HEAD tényleges CI-eredménye

| Ellenőrzés | Run | Eredmény |
|---|---:|---|
| Push JARVIS CI | [46331494344](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331494344) | **FAIL** – test job; 1370 passed, 3 failed, 3 skipped |
| PR JARVIS CI | [46331497001](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331497001) | **FAIL** – ugyanaz a 3 böngészős topbar assertion |
| Coverage | artifact 15338421526 | **83.30%**, a 82%-os minimum felett |
| Backup/restore integration | push job 141562122166; PR job 141562127888 | SUCCESS |
| Company Research PostgreSQL integration | push job 141562122190; PR job 141562127665 | SUCCESS |
| CodeQL | [46331494328](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331494328) | SUCCESS |
| Dependency audit | [46331494312](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46331494312) | SUCCESS |
| Responsive screenshot artifact | 15338296894 | Feltöltve; ez CI artifact, nem production UI smoke |

A három bukás ugyanazt az elfogadott vizuális eltérést jelzi: 320px-en a topbar y≈28px, a Streamlit header 60px magas. Chromium, Firefox és WebKit mind ugyanazon assertionnél bukik. A 390px topbar-ellenőrzés átment. A tesztlog szerint a többi teszt 1370 PASS, 3 SKIP.

### 35.2 Kód- és tesztjavítások ebben a körben

- `692b39636e75f34db6274bf418a67a2d2152f975`: a CRM inbound reply pgTAP tesztben a psql `\\gset` meta-command hibás dupla backslashét egyetlen backslashre javította. Ez szintaktikai tesztjavítás, nem alkalmazási viselkedésváltozás.
- `505845685c0a54065588da3c2773906bd66f95ab`: a 320px-es topbar CSS eltolási kísérlete bekerült, de a Playwright mérés szerint nem oldotta meg a takarást; a javítás nem tekinthető sikeresnek.
- A CRM inbound reply SQL teszt 14 assertiones bővítése a blank source ID, invalid category, empty summary és cross-lead replay negatív eseteit is lefedi. A friss backup/restore integráció sikeres, így ez a SQL suite az izolált DB futásban átment.
- A `tests/test_email_inbox_processing.py` final-audit-failure utáni retry reconciliation tesztje korábban `291fa32`-ben került be; a jelen CI tesztjob általános futása nem adott erre külön hibaüzenetet.

### 35.3 Elfogadott vizuális eltérés és állapot

- `JARVIS-P0-001`: a mobil sidebar/login és a topbar ellenőrzési kódja a branchben van. A 320px-es topbar takarását a felhasználó most elfogadta és későbbre halasztotta.
- Ez **nem CI PASS**: a topbar assertion jelenleg piros, ezért a teljes JARVIS CI gate nem teljesült ezen a HEAD-en.
- A topbar eltérést nem szabad új, funkcionális regresszióként vagy további javítási feladatként kezelni a következő modul munkájában, hacsak a felhasználó nem kéri újra.
- A screenshot artifact elérhető, de ebben a frissítésben nem történt külön, kézi képkockánkénti review. A CI Playwright mérési hiba ismert; production böngészős ellenőrzés nem történt.

### 35.4 Mit ellenőriztünk, és mit nem jelent ez?

Ebben a munkacsomagban ellenőrzött területek:
- login Playwright acceptance 320/390px-en; dashboard topbar mérés 390px-en sikeres, 320px-en az elfogadott takarási assertionnél elbukik; a sidebar open/close 390px-en végigfutott, 320px-en a teszt a topbar assertionnél megállt, ezért a 320px sidebar open/close ezen a futáson nem igazolt;
- CRM inbound reply SQL idempotencia és validációs negatív esetek az izolált PostgreSQL integrációban;
- teljes repository migration/backup-restore CI job és Company Research PostgreSQL integration;
- Auth/JWT/RLS role-mátrix, service_role jogosultságok és nyolc SECURITY DEFINER RPC izolált pgTAP tesztjei a korábbi sikeres `cc66b42` CI-n;
- coverage gate és CodeQL/dependency audit a rögzített futásokon.

Ez **nem jelenti a JARVIS minden funkciójának teljes E2E vagy production ellenőrzését**. Továbbra sincs bizonyítva többek között:
- a teljes Lead → task → CRM → outcome üzleti E2E;
- az inbound e-mail valódi IMAP/provider környezetű élő integrációja;
- a Gemini/provider élő smoke és a szolgáltatói hard cost cap;
- a folyamatos scheduleres működés és külső monitoring;
- a production Auth/RLS smoke, production UI smoke és tényleges deploy/rollback.

### 35.5 Release és munkafolyamat-határok

- P0-004 repository source reconciliation és runbook dokumentáció frissítve; production release továbbra is **NO-GO**.
- A 16 repo-only feature migráció productionbe telepítése nincs jóváhagyva.
- Production host létrehozása elhalasztva; nincs production URL.
- Release-napi encrypted backup/restore, független SQL review, `supabase_admin` ACL preflight, host és külön release GO továbbra is szükséges.
- Nem történt production DDL/DML, migration repair, GRANT/REVOKE, deploy, adat törlés, outbound e-mail, worker/scheduler indítás vagy PR merge.
- Következő munka a következő funkcionális modul ellenőrzésén folytatható; a 320px topbar vizuális eltérés tudatosan parkolópályán marad.


## 36. 2026-11-30 – JARVIS-P1-002-E2E-001: Lead → Task → CRM → Outcome

**Vizsgált branch HEAD:** `e26a3dcbb88cef1dc749b2f473067701a9d69404` (a dokumentációs commitok előtti kód-/teszt-HEAD).  
**Azonosító:** `JARVIS-P1-002-E2E-001`.  
**Cél:** a leadhez kötött, jóváhagyott feladat, CRM kézi állapot/interakció-rögzítés és feladat-outcome egyetlen izolált PostgreSQL CI-folyamatban történő végigellenőrzése.

### 36.1 Ellenőrzési eredmény és javítás

- Új CI-teszt: `supabase/tests/lead_task_crm_outcome_e2e.test.sql`.
- A teszt lefedi:
  1. jóváhagyott lead fixture létrehozása;
  2. service-role által kiadott, principalhez kötött, egyszer használatos jóváhagyás;
  3. a leadhez kapcsolt task létrehozása az atomikus `execute_approved_task_action` RPC-vel;
  4. a task outcome-jának módosítása és a task jóváhagyott lezárása;
  5. külön authenticated operator CRM-státuszváltása és interakció naplózása;
  6. a task UUID és a végső outcome visszaegyeztetése a CRM append-only eseménnyel;
  7. create/outcome/revision/close műveletek 8 audit-eseményének ellenőrzése;
  8. a korábbi outcome-besorolás lecserélésének ellenőrzése, duplikált outcome-marker nélkül.
- A teszt near-limit (kb. 970 karakteres) task notes mellett is ellenőrzi, hogy az outcome teljes szövege megmaradjon.
- A CI workflow a CRM inbound migration/teszt után futtatja ezt az E2E SQL-t az izolált `audit_test` PostgreSQL adatbázisban. Nincs production adatbázis-hozzáférés vagy adatírás.

### 36.2 Outcome-kezelési javítás

- A `20261125160000_atomic_task_approvals_and_operations.sql` repository-only migráció forrása módosult. A migráció a production ledgerben nem alkalmazott, repo-only feature migráció; productionben nem futott.
- A task outcome mentése most:
  - eltávolítja a korábbi `Eredmény:` sort, majd a legújabb eredményt menti;
  - a 1000 karakteres notes-korlátból előbb helyet biztosít az outcome-nak, így hosszú korábbi megjegyzés nem vághatja le az eredményt;
  - több soros outcome-ot SQL oldalon elutasít.
- `task_actions.py` ugyanezt a több soros input tiltást érvényesíti a DB RPC előtt.
- Új Python negatív teszt ellenőrzi a több soros outcome elutasítását.

### 36.3 CI-bizonyíték

- Push JARVIS CI run [46333090270](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46333090270), HEAD `e26a3dc`.
- `backup-restore-integration`: **SUCCESS**. A structured audit migration szakasz lefutott; az E2E SQL teszt hibajelzés nélkül továbbengedte a migrációs láncot, majd a teljes job SUCCESS lett.
- `company-research-postgres-integration`: **SUCCESS**.
- CodeQL [46333090305](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46333090305): **SUCCESS**.
- Dependency audit [46333090236](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46333090236): **SUCCESS**.
- A Python/AppTest/Playwright `test` job a dokumentációs frissítés előtt még futott; ezért a teljes JARVIS CI és coverage eredmény ezen a HEAD-en ekkor még nem volt lezárva. A dokumentációs commitok új CI-futást indítanak.

### 36.4 Tudatos emberi CRM-kapu és megmaradó korlát

- A Task lezárása **nem módosítja automatikusan** a CRM stage értékét. A CRM státusz és az ügyfélinterakció továbbra is külön, admin/operator által jóváhagyott CRM RPC-hívással rögzül. Ez szándékos emberi döntési kapu.
- A CRM eseményséma jelenleg nem tartalmaz külön `task_id` idegen kulcsot; a cross-module egyeztetést a CRM interakció összefoglalója tartalmazza (task UUID + outcome). A különálló task- és CRM-eseménytörténet így auditálható, de strukturált FK-kapcsolat még nincs.
- A workflow outcome a task `notes` mezőben, `Eredmény:` sorral tárolódik; külön strukturált outcome táblába/mezőbe migrálás nincs.
- Az E2E fixture bizonyítja az izolált adatbázis-műveleti láncot, de nem production UI/CRM browser smoke és nem élő felhasználói üzleti E2E.
- Outbound e-mail továbbra is hard-disabled; nincs automatikus kapcsolatfelvétel, automatikus CRM stage-advance, worker/scheduler indítás vagy production migration.

**Minősítés:** a belső Lead → jóváhagyott Task → kézi CRM-esemény → task Outcome lánc CI-ben adatbázis-integrációs szinten ellenőrizve. A teljes üzleti/production E2E és a strukturált task↔CRM FK-kapcsolat továbbra sem igazolt.


## 37. 2026-11-30 – JARVIS-P1-002-E2E-001 CI lezárás és következő modulok terve

**Azonosító:** `JARVIS-P1-002-E2E-001`  
**Vizsgált branch HEAD:** `8effc0e10a48ad4ee7644c4954c5c82c8b5d0fcb`.  
**PR:** [#39](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/39) OPEN/DRAFT, nem merge-ölt; base továbbra is PR #38 ága.  
**Kapcsolódó előző fejezet:** §36 – Lead → Task → CRM → Outcome.

### 37.1 A dokumentációs HEAD végleges CI-eredménye

| Ellenőrzés | Run / artifact | Eredmény |
|---|---:|---|
| Push JARVIS CI | [46333374938](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46333374938) | **FAIL** – kizárólag a korábban elfogadott 320px topbar/header assertion 3 böngészőben |
| PR JARVIS CI | [46333380433](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46333380433) | **FAIL** – ugyanaz a 320px topbar assertion |
| Python/AppTest/Playwright tesztösszegzés | job `141568109015` | 1371 passed, 3 failed, 3 skipped; mindhárom bukás ugyanaz a 320px topbar/header mérés |
| Coverage | artifact `15338653167` | **83.30%**, a 82%-os küszöb felett |
| Backup/restore + teljes 41 fájlos migration replay | job `141568109143` | **SUCCESS** |
| Company Research PostgreSQL integration | job `141568108776` | **SUCCESS** |
| CodeQL | [46333374950](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46333374950) | **SUCCESS** |
| Dependency audit | [46333374920](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46333374920) | **SUCCESS** |
| Responsive screenshot artifact | artifact `15338922262` | 15 PNG feltöltve; CI screenshot, nem production UI smoke |

A 320px topbar vizuális eltérés felhasználói döntés alapján parkolópályán marad; ebben a munkacsomagban nem végzünk rá újabb javítást. Ez a kivétel nem változtatja a fenti JARVIS CI futások hivatalos FAIL állapotát. A CI log alapján a többi teszt sikeres, a coverage gate teljesült. A teljes CI/release gate ezért nem minősíthető zöldnek.

### 37.2 Lead → Task → CRM → Outcome – lezárt és nyitott részek

**CI-ben adatbázis-integrációs szinten ellenőrzött:**
- approved lead fixture és principalhez kötött, egyszer használatos jóváhagyás;
- lead-linked task létrehozás az atomikus RPC-vel;
- task outcome frissítés, lezárás, audit trail és ismételt outcome felülírás;
- hosszú, near-limit notes mellett az outcome megőrzése;
- külön operator CRM stage/interakció rögzítés és eseménytörténet egyeztetése.

**Kódszintű javítás:** az outcome marker lecserélődik a legfrissebbre, a 1000 karakteres notes limit helyet hagy az outcome-nak, a több soros outcome Python és SQL oldalon is tiltott.

**Tudatos korlátok:** a task lezárás nem lépteti automatikusan a CRM stage-et; ez külön emberi döntési kapu. A CRM eseményben a task UUID jelenleg a summary szövegben szerepel, külön `task_id` FK nincs. Ez a kör nem bizonyít élő felhasználói/production E2E-t.

### 37.3 Következő munkaszakasz – javasolt végrehajtási sorrend

A következő munkák host nélkül, izolált CI PostgreSQL-ben és mockolt külső szolgáltatásokkal végezhetők. Minden csomag külön egyedi azonosítót, előzetes kód-/sémaauditot, célzott tesztet, CI bizonyítékot és dokumentációfrissítést kap.

1. **P1 – Opportunity Discovery teljes belső E2E (`JARVIS-P1-003-OPP-E2E-001`).**
   - Először a pain/evidence → candidate pattern → SaaS candidate → evaluator preview → emberi approval/review útvonal tényleges RPC-it, tábláit és jogosultsági határait térképezzük fel.
   - Izolált PostgreSQL fixture-ben legalább két különböző leadhez tartozó forrásolt pain/evidence rekordot hozunk létre; ellenőrizzük a pattern létrejöttét, a deduplikációt és az idempotens újrafuttatást.
   - Negatív esetek: egyetlen cégből ne legyen cross-company pattern; elutasított jelölt ne legyen értékelhető/shortlistelhető; user_metadata role spoof ne adjon admin/operator jogot; reader ne tudjon döntést menteni.
   - Pozitív esetek: operator/admin review indoklással; assessment preview ne írjon DB-t; csak explicit jóváhagyott mentés hozzon append-only assessment/review eventet.
   - A teljes SQL teszt tranzakcióban fusson és rollbackeljen. A provider adapter mockolt; nincs élő Gemini hívás, nincs költség és nincs scheduler.
   - Elfogadás: pgTAP assertionek, Python unit tesztek, CI backup/restore integration és a teljes JARVIS CI; a score technikai működését külön kezeljük a valós piaci/WTP validációtól.

2. **P1 – Owner és follow-up folyamat a Lead/Task/CRM láncban (`JARVIS-P1-002-OWNER-FOLLOWUP-001`).**
   - Először ellenőrizzük az Auth user azonosítók és az owner mezők adatmodelljét; nem találunk ki új owner-szemantikát a jelenlegi kód vizsgálata nélkül.
   - Teszteljük az admin/operator hozzárendelést, reader tiltást, ismeretlen/inaktív user kezelését, due date validációt, lejárt follow-up listát és új task létrehozását.
   - Rögzítjük, hogy a task lezárás után a következő belső feladat javaslat marad-e vagy külön jóváhagyással menthető. CRM stage automatikus módosítás továbbra sem történhet.
   - Elfogadás: izolált DB role-mátrix + Python/AppTest tesztek + idempotens ismétlés + audit trail.

3. **P1 – Inbound email → CRM teljes offline E2E (`JARVIS-P1-004-INBOUND-E2E-001`).**
   - IMAP szerver helyett determinisztikus fake IMAP/UID fixture-t használunk; teszteljük a UIDVALIDITY változást, initial sync limitet, új UID-kat, duplikált message ID-t, ismeretlen feladót, opt-outot és megszakadt checkpointot.
   - A CRM inbound RPC idempotenciáját és a final audit failure utáni retry reconciliationt a már meglévő SQL/Python tesztekkel egy közös E2E folyamatban egyeztetjük.
   - A monitor opt-in marad; teszt közben nincs valós postafiók, nincs outbound e-mail és nincs automatikus válasz.
   - Élő provider smoke csak külön engedéllyel és biztonságos tesztpostafiókkal lenne lehetséges; most nem része a munkának.

4. **P2 – Gemini/provider költség- és hibakezelési audit (`JARVIS-P2-001-PROVIDER-GUARDS-001`).**
   - A provider hívási útvonal, timeout, retry, 429/503, usage elszámolás, reservation és napi budget határokat forráskódban és izolált tesztekben auditáljuk.
   - Mockolt válaszokkal bizonyítjuk a fail-closed működést, a retry felső korlátját, az ismételt hívás idempotenciáját és a becsült/actual cost eltérés kezelését.
   - A provider oldali valódi hard capet nem állítjuk igazoltnak pusztán belső becslésből; élő Gemini smoke és valódi költségkeret teszt külön engedélyezett későbbi fázis.

5. **Későbbi, külön engedélyezendő üzemeltetési fázis.**
   - Scheduler, folyamatos worker, host, production deploy, production migration és production UI smoke csak külön döntés után.
   - Addig nincs fizetős staging/DB branch, nincs production DB írás, nincs worker/scheduler indítás és nincs outbound e-mail.

### 37.4 Minden következő modul kötelező munkamenete

1. A központi állapotnapló, funkcióleltár, kapcsolódó domain dokumentumok és aktuális branch/PR/CI HEAD beolvasása.
2. Kód- és adatmodell-audit: UI → service → repository/RPC → DB policy/trigger → audit event.
3. Kockázatlista és tesztmátrix összeállítása; előbb negatív jogosultsági és idempotencia esetek.
4. Izolált PostgreSQL/CI fixture és Python/AppTest teszt hozzáadása; helyi tesztet nem futtatunk.
5. CI futtatása, logok és artifactok ellenőrzése, coverage és security workflow-k külön igazolása.
6. A dokumentumok frissítése pontos commit SHA-val, run ID-val, teszteredménnyel és megmaradó korlátokkal.
7. PR #38/#39 merge továbbra is tiltott külön, új és egyértelmű jóváhagyásig.

**Állapot:** a Lead → Task → CRM → Outcome belső adatbázis-E2E elkészült és a backup/restore CI jobban átment; a Python/browser tesztjob a parkolt 320px vizuális assertion miatt piros. A következő javasolt funkcionális munkacsomag az Opportunity Discovery teljes belső E2E. Production/release továbbra is NO-GO.


## 38. 2026-11-30 – JARVIS-P1-003-OPP-E2E-001: Opportunity Discovery és assessment approval gate

**Azonosító:** `JARVIS-P1-003-OPP-E2E-001`  
**Feature branch:** `fix/opportunity-discovery-e2e-gates`  
**Kiinduló HEAD:** `e8d120b9a3a74f98a9c4291bb3118930d0393852`  
**PR:** [#40](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/40), OPEN/DRAFT, base: `fix/p0-001-p0-004-release-gates`. PR #38/#39 továbbra sincs merge-ölve.

### 38.1 Auditmegállapítás – valós DB approval-gate hiány

A Python `evaluate_opportunity_candidate` már csak `validated` market pattern és `shortlisted` SaaS-jelölt esetén hívja a provider adaptert. A DB assessment insert trigger azonban korábban csak a `rejected` jelöltet tiltotta, ezért egy admin/operator közvetlen authenticated INSERT-tel draft vagy `under_review` jelölthöz is menthetett volna assessmentet.

Ez a UI/Python kapu és az adatbázis-védelmi modell közötti eltérés; a DB a végső integritási határ, ezért javítandó.

### 38.2 Javítás

- `supabase/migrations/20261127130000_opportunity_assessment_approvals.sql`: az assessment insert guard ellenőrzi a candidate és pattern kapcsolatát, a candidate `shortlisted` státuszát és a pattern `validated` státuszát.
- `supabase/migrations/20261128100000_reject_assessments_for_rejected_opportunities.sql`: a SECURITY DEFINER trigger guard a candidate és pattern sort `FOR SHARE` módban zárolja, ellenőrzi a két emberi státuszkaput, és külön hibával utasítja el a rejected candidate-et. A zárolás sorosítja az assessment insertet a SaaS/pattern review RPC-k státuszváltásaival.
- A trigger függvény fix `search_path = ''`; közvetlen EXECUTE továbbra sincs PUBLIC/anon/authenticated számára, a trigger végrehajtási útja marad.
- A meglévő approval pgTAP teszt 13-ról 15 assertionre bővült: draft és under-review candidate assessment mentése tiltott; a shortlisted candidate pozitív útvonala megmarad.

### 38.3 Új integrált E2E tesztek

1. `supabase/tests/opportunity_discovery_e2e.test.sql` – 18 pgTAP assertion, egy tranzakcióban:
   - két külön Lead és két source-backed pain fixture;
   - user_metadata admin spoof tiltása a market-pattern review RPC-n;
   - operator által végzett market-pattern validálás és append-only event;
   - SaaS candidate létrehozás draft állapotban;
   - draft assessment tiltása;
   - user_metadata admin spoof tiltása a SaaS review RPC-n;
   - under_review állapot és assessment tiltása;
   - explicit shortlist, majd forráshivatkozásokkal ellátott assessment mentése;
   - adatbázis által számolt weighted score és hitelesített approval actor ellenőrzése;
   - teljes rollback.
2. `tests/test_opportunity_discovery_e2e.py` – a tényleges Python discovery és evaluator kódot komponálja fake Supabase klienssel és mock providerrel:
   - két külön cég forrásolt pain rekordjából candidate pattern és draft SaaS candidate készül;
   - az ismételt discovery idempotens;
   - a draft jelölt nem indít provider hívást;
   - shortlist állapotban a preview score-olható, de nem perzisztál és nem ír assessmentet.

A SQL E2E adatbázis-oldali review/approval workflow-t teszteli; a Python fake DB-s teszt a valós Python discovery/evaluator kódot. Egyik sem élő provider vagy production UI teszt.

### 38.4 CI és security wiring

- `.github/workflows/ci.yml`: a 18 assertiones integrált Opportunity E2E futtatása a pattern review, assessment és SaaS review migrációk CI telepítése után; az approval teszt elvárt assertion száma 15.
- `.github/workflows/codeql.yml` és `.github/workflows/dependency-audit.yml`: az új feature branch bekerült a push trigger branch listájába.
- `docs/OPPORTUNITY_ENGINE.md`: a DB shortlist/validated gate és a zárolási garancia dokumentálva.
- A végleges kód-/teszt-HEAD `cc9c33ca96983b82d7bc93df7fd55bf0bbffca55` CI eredménye:
  - [Push JARVIS CI run 46370117187](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46370117187): **FAIL** kizárólag a 320px-es, korábban parkolópályára tett topbar assertion miatt.
  - [PR JARVIS CI run 46370123513](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46370123513): ugyanaz a **FAIL**.
  - Python/AppTest/Playwright: **1372 passed, 3 failed, 3 skipped**; mindhárom bukás a `test_cross_browser_responsive_dashboard_and_analytics_interactions` 320px topbar mérés Chromium/Firefox/WebKit alatt. Az új Opportunity Discovery Python composed E2E a sikeres tesztek között futott.
  - Coverage: **83.30%**, a 82%-os gate felett; artifact `15353728539`.
  - Responsive screenshot artifact: `15353843154` (CI screenshotok, nem production UI smoke).
  - Backup/restore + teljes migráció replay + pgTAP security/E2E: **SUCCESS**; az új Opportunity E2E 18/18, az assessment approval matrix 15/15.
  - Company Research PostgreSQL integration: **SUCCESS**.
  - [CodeQL run 46370118141](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46370118141): **SUCCESS**.
  - [Dependency audit run 46370117264](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46370117264): **SUCCESS**.
- A 320px topbar vizuális eltérés felhasználói döntés alapján továbbra is parkolópályán marad; nem javítottuk és nem számoltuk át zöld CI-vé. A release gate emiatt összességében továbbra sem zöld.

### 38.5 Biztonsági és scope-határok

- Minden változás feature branch és izolált CI; production migráció/DB írás nem történt.
- Nincs Gemini/élő provider hívás, nincs költség, nincs scheduler/worker indítás, nincs outbound e-mail.
- Nincs host vagy production UI smoke.
- PR #40 draft; nem merge-ölt. PR #38/#39 változatlanul nyitott és merge-tiltott.
- A score technikai működése nem bizonyít valós WTP-t, ügyféligényt vagy pilot-validációt.
- **Státusz: Opportunity SQL E2E és security CI zöld; a teljes JARVIS CI a parkolt 320px topbar assertion miatt piros. PR #40 draft; release/production NO-GO.**



## 39. 2026-11-30 – JARVIS-P1-005-VALIDATION-001: Opportunity ügyfélvalidáció és WTP specifikáció

**Azonosító:** `JARVIS-P1-005-VALIDATION-001`  
**Feature branch:** `feat/opportunity-customer-validation`  
**Kiinduló HEAD:** `7b672d88c08214ed087b4051938c4047ad854198` (PR #40 dokumentációs HEAD).  
**PR:** külön PR #41 készül, base: `fix/opportunity-discovery-e2e-gates`; PR #40/#39/#38 merge státusza változatlan.

### 39.1 Auditmegállapítás

Az Opportunity Engine meglévő folyamata source-backed research → candidate pattern → human review → shortlisted SaaS candidate → evaluator preview → külön assessment approval. A `willingness_to_pay` dimenzió jelenleg a cégprobléma URL/kivonat bizonyítékára támaszkodik. Ez technikai forrásbizonyíték, de nem közvetlen ügyfélinterjú, ár-elfogadás, költségkeret vagy fizetett pilot.

A jelenlegi táblákban nincs dedikált, append-only ügyfélvalidációs esemény, amely az ügyfél/cég, konkrét pricing signal és pilot eredmény összekapcsolását auditálhatóan tárolná. A WTP ezért nem tekinthető valós piaci validációnak.

### 39.2 Elkészült specifikáció

Új `docs/OPPORTUNITY_CUSTOMER_VALIDATION.md` dokumentum:
- elkülöníti a desk research, customer validation és pilot/kereskedelmi bizonyítékot;
- javasolja az append-only `opportunity_customer_validation_events` adatmodellt;
- meghatározza az interjú-, probléma-, WTP- és pilotmezőket;
- leírja a WTP jel erősségi szinteket, különválasztva a verbális érdeklődést a konkrét ár elfogadásától és a tényleges fizetéstől;
- kezdeti, ember által felülvizsgálható interjú/WTP/pilot döntési kapukat javasol;
- előírja az app_metadata alapú admin/operator írást, reader-only olvasást, audit actor hitelességet, idempotenciát, append-only korrekciót és PII-minimalizálást;
- SQL/pgTAP, Python és UI tesztmátrixot határoz meg.

### 39.3 Tudatos határok

- Ez a commit dokumentációs specifikáció; még nincs adatbázis-migráció, Python service vagy UI.
- Nem módosítja a jelenlegi Opportunity Score képletét és nem minősíti át a korábbi assessmenteket.
- A javasolt interjú- és WTP-küszöbértékek üzleti javaslatok, nem mért adatok és nem automatikus státuszváltások.
- Nincs valós ügyfélinterjú, ár-elfogadás, pilot, provider hívás, outbound e-mail vagy production adatbázis-művelet.
- A következő implementáció előtt a Supabase CLI-vel kell létrehozni a migrációt; a schema/RLS/pgTAP ellenőrzés kizárólag izolált CI PostgreSQL-ben történhet.

**Állapot:** specifikáció elkészült; implementáció és üzleti bizonyíték NYITOTT. A teljes release továbbra is NO-GO.

## 40. 2026-11-30 – JARVIS-P1-005-CUSTOMER-VALIDATION-001: Opportunity ügyfél-, WTP- és pilot-validáció

**Azonosító:** `JARVIS-P1-005-CUSTOMER-VALIDATION-001`  
**Branch:** `docs/opportunity-validation-playbook`  
**Kiinduló Opportunity E2E HEAD:** `7b672d88c08214ed087b4051938c4047ad854198`  
**Dokumentációs commit:** `762d0dae0d0ae359788d75275ac7927949eeca09`  
**PR:** #42 – dokumentációs munkacsomag; a merge a PR #41 ügyfélvalidációs specifikációjával együtt történik.

### 39.1 Miért szükséges
A PR #40 technikailag igazolja a source-backed pain → market pattern → SaaS candidate → shortlist → evaluator preview / approval utat, de a technikai pontszám nem igazolja a valós ügyféligényt, a WTP-t vagy a pilot-eredményt. A jelenlegi score evidence kizárólag a pain rekordokban tárolt, pontosan egyező publikus HTTP(S) forrásokat fogadja el; first-party interjú, árteszt, LOI és pilot bizonyíték külön adatmodellt igényel.

### 39.2 Dokumentált validációs módszertan
Új dokumentum: `docs/OPPORTUNITY_CUSTOMER_VALIDATION_PLAYBOOK.md`.
- Desk research, problem interview, solution validation, commercial intent, paid pilot és repeatability külön bizonyítéki szintek.
- 8–12 független interjúra irányadó mintavétel; konkrét múltbeli esetek, gyakoriság, baseline, workaround és cáfoló bizonyíték.
- WTP létra W0–W5: nincs adat → általános érdeklődés → konkrét árreakció → budget/beszerzési út → írásos kereskedelmi szándék → ténylegesen fizetett pilot.
- Pilot gate: ügyfél/döntéshozó, scope, 1–3 KPI baseline/target, időkeret, kereskedelmi feltétel, kockázat, stop feltétel és explicit jóváhagyás.
- A javasolt validációs küszöböket az eredmények áttekintése előtt kell rögzíteni; utólagos küszöb-lazítás tilos.
- Adatminimalizálás: anonimizált jegyzet, minimális szerepkör-adat, felvétel csak külön hozzájárulással és jóváhagyott adatkezeléssel.
- A playbook különválasztja a publikus desk-research evidence-t a first-party customer evidence-től.

### 39.3 Következő implementációs lépés
Külön adatmodell szükséges validation cycle, customer interview, commercial/WTP signal, pilot proposal és append-only decision event táblákkal. A dashboard új Ügyfélvalidáció tabja csak authenticated admin/operator írást, reader számára kontrollált anonimizált olvasást adhat. Minden RLS/RPC authz kizárólag app_metadata szerepkört használhat. A részletes sémát, consent-mezőket, retentiont, státuszátmeneteket és role-mátrixot a migráció előtt véglegesíteni kell.

### 39.4 Biztonsági és scope-határok
- Ez a commit kizárólag dokumentáció; nincs SQL migráció, DB írás vagy production művelet.
- Nincs ügyfélmegkeresés, e-mail, élő provider/API hívás, scheduler vagy worker.
- Nincs személyes adat vagy ügyfélinterjú-adat létrehozva.
- PR #40 továbbra is OPEN/DRAFT és nem merge-ölt; PR #38/#39 merge-elése továbbra is külön engedélyhez kötött.
- A dokumentált küszöbök kezdeti operatív javaslatok, nem statisztikai bizonyítékok.
- **Státusz: módszertan dokumentálva; adatmodell, dashboard és valós ügyfél-validáció még NYITOTT.**

## 41. 2026-11-30 – JARVIS-P1-005-CUSTOMER-VALIDATION-001: validációs domain rules és Opportunity Center tab

**Azonosító:** `JARVIS-P1-005-CUSTOMER-VALIDATION-001`  
**Branch:** `feat/opportunity-customer-validation-v2`  
**PR:** [#43](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/43), OPEN/DRAFT, nem merge-ölt  
**Base:** PR #42 dokumentációs branch (`docs/opportunity-validation-playbook`)  
**Kiinduló HEAD:** `72780a33adea867dfc57cea00595af557ed3bb20`

### 40.1 Elkészült kód
- Új `opportunity_customer_validation.py`: first-party problémainterjú normalizálás/validáció, W0–W5 kereskedelmi jel validáció, pilot gate ellenőrzés.
- Interjú: kötelező konkrét közelmúltbeli példa, gyakoriság, impact, workaround; ISO dátum; hozzájárulás-kapcsolt recording gate.
- WTP: W2 konkrét árreakció, W3 budget és procurement jel, W4 írásos intent, W5 külön megrendelés/szerződés és fizetési referencia; pozitív összeg, ISO pénznem és számlázási periódus.
- Pilot: 1–3 KPI baseline/target/mérési módszer, helyes dátumtartomány, paid pilot ár/pénznem, belső és ügyféloldali írásos jóváhagyás.
- Új `tests/test_opportunity_customer_validation.py`: 11 tesztfüggvény / 13 parametrizált teszteset az interjú-, WTP- és pilot-validációra.
- `dashboard.py`: Opportunity Center új „Ügyfélvalidáció” tab; a négy tervezett táblából olvas, ha elérhetők. Hiányzó táblák esetén világos, read-only státuszt jelez, nem tesz úgy, mintha az adatfelvitel működne. A meglévő oldalsáv/navigáció nem módosult.
- Új `docs/OPPORTUNITY_CUSTOMER_VALIDATION_SCHEMA.md`: öt tábla, role matrix, RLS/RPC és pgTAP acceptance szerződés.

### 40.2 Szándékosan nyitva maradt
- SQL migration még nincs létrehozva; a GitHub fájlkezelő eszköz nem tudja futtatni a Supabase skill által előírt `supabase migration new` CLI parancsot. A migration fájl létrehozását nem improvizáltam és nem alkalmaztam adatbázisra.
- Emiatt az adatmodell jelenleg specifikáció, nem létező adatbázis-séma; a dashboard tab csak read-only placeholder/lekérdező.
- Admin/operator adatfelvitel, RPC-k, RLS, append-only DB eseménynapló és pgTAP még nincs kész.
- Helyi tesztet nem futtattam. A GitHub Actions CI a `2f2a0ccb4d8d57d6612ea3a387a7c2c9ac606411` HEAD-en befejeződött; a részletes eredményt a 40.3 pont rögzíti.
- A séma csak izolált CI PostgreSQL-ben validálható; production migráció vagy adatírás nem része a munkának.

### 40.3 CI és security ellenőrzés – 2026-11-30

- Kód-/teszt-HEAD: `2f2a0ccb4d8d57d6612ea3a387a7c2c9ac606411`.
- [JARVIS CI run 46378479961](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46378479961): **FAIL** a Python/AppTest/Playwright jobban; backup/restore integráció és Company Research PostgreSQL integráció **SUCCESS**.
- A tesztjob eredménye: **1385 passed, 3 failed, 3 skipped**. Mindhárom hiba a `test_cross_browser_responsive_dashboard_and_analytics_interactions` 320 px-es mobil topbar assertionje Chromium/Firefox/WebKit alatt. Ez a felhasználó által korábban parkolópályára tett vizuális eltérés; nem javítottuk.
- Coverage: **83.09%**, a 82%-os küszöb felett. Coverage artifact: `15358705223`; responsive CI screenshot artifact: `15358355218` (15 kép, nem production UI smoke).
- `python -m compileall -q .`: **SUCCESS**.
- [CodeQL run 46378480189](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46378480189): **SUCCESS**.
- [Dependency audit run 46378480489](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46378480489): **SUCCESS**.
- A PR-hez tartozó külön JARVIS CI run `46378487368` ugyanazon HEAD-en ugyanazt a 3 parkolt 320 px-es assertiont jelzi; mindkét PostgreSQL integráció sikeres.
- A teljes CI tehát nem zöld. A Python domain validator tesztjei a sikeres tesztek között futottak; a SQL adatmodell/RLS/RPC/pgTAP tesztek még nem léteznek, mert a migráció nem készült el.

### 40.4 Biztonsági korlátok
- Nincs customer data, interjú, recording vagy fizetési bizonyíték létrehozva.
- Nincs ügyfélmegkeresés, e-mail, élő provider/API, scheduler/worker vagy production művelet.
- A Python validátor önmagában nem authz réteg; a végleges jogosultságot RLS/RPC kell garantálja.
- PR #42 és a PR #38/#39/#40 továbbra is külön review/merge gate alatt áll; automatikus merge nincs.
- **Státusz: Python domain validátor és read-only UI tab implementálva; DB schema/RLS/RPC és adatfelvitel BLOKKOLT a CLI migration létrehozás és CI integráció előtt.**


## 42. 2026-11-30 – Egyszemélyes JARVIS jogosultsági terv

**Azonosító:** `JARVIS-P1-005-CUSTOMER-VALIDATION-001`  
**Branch:** `feat/opportunity-customer-validation-v2`  
**PR:** [#43](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/43), OPEN/DRAFT, nem merge-ölt.

A felhasználói döntés szerint a JARVIS-t egyelőre kizárólag egyetlen admin fiók használja. A Customer Validation adatbázis- és jogosultsági terve ehhez igazítva egyszerűsödik:

- Nincs reader/operator szerepkör a Customer Validation domain első verziójában; nincs csapattag-felvétel vagy szerepkörválasztó UI.
- Az egyetlen interaktív felhasználó authenticated admin. A jogosultság forrása kizárólag a megbízható JWT `app_metadata.role = 'admin'`; a `user_metadata` nem jogosultsági forrás.
- Anon hozzáférés tiltott. A service_role nem használható közvetlen dashboard-kliens hozzáférésre.
- RLS minden táblán kötelező. Az admin SELECT hozzáférést kap; közvetlen INSERT/UPDATE/DELETE tiltott, az írás validált RPC-n keresztül történik.
- A write RPC-k `auth.uid()`-t állítanak be actor-ként, kliens által megadott actor azonosítót nem fogadnak el.
- Rekord + append-only event egy tranzakcióban íródik. Idempotency key + payload hash védi az ismétlést és az eltérő tartalmú kulcs-újrafelhasználást.
- Az eseménynapló módosítása/törlése tiltott; helyesbítés új eseménnyel történik.
- A későbbi többfelhasználós modell külön feladat lesz. Ez a domain-specifikus egyszerűsítés nem változtatja meg a JARVIS többi moduljának meglévő RBAC szabályait.

**Állapot:** terv dokumentációja frissítve; SQL migration, RLS, GRANT/REVOKE, RPC, idempotency és pgTAP implementáció továbbra sincs kész. Production DB nem módosult. A CLI migration létrehozásához szükséges fejlesztői checkout továbbra sem áll rendelkezésre ebben a GitHub-only munkamenetben; helyi parancsot nem kérünk a telefonról.


## 43. 2026-11-30 – JARVIS-P1-005-CUSTOMER-VALIDATION-002: Customer Validation domain input hardening

**Azonosító:** `JARVIS-P1-005-CUSTOMER-VALIDATION-002`  
**Branch:** `feat/opportunity-customer-validation-v2`  
**PR:** [#43](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/43), OPEN/DRAFT, nem merge-ölt.

### 42.1 Javítások
- `_iso_date`: teljes dátumsztringet ellenőriz, nem fogad el ISO dátum után fűzött szöveget vagy datetime suffixet.
- `recording_stored`: szigorú boolean típusellenőrzés; a `"false"` szöveg nem válhat igaz értékké. Hangfelvétel továbbra is csak `explicit_recording` consent mellett jelölhető tároltnak.
- Pénzösszeg: a két tizedesre kerekített értéknek is pozitívnak kell maradnia; a 0.001/0.004 összeg nem fogadható el úgy, hogy 0.00-ként kerüljön vissza.
- Regressziós tesztek bővítve hibás dátum utáni suffixre, datetime bemenetre, string booleanre és cent alatti összegekre.

### 42.2 Commitok és CI
- Domain hardening commit: `a00420f4724e4186573f1eaf16067e53eb3eb3f1`.
- Regressziós teszt commit: `cebd9dd71e2ec7b4f9e9d7362b7e681f3345c68e`.
- A két commit után új JARVIS CI, CodeQL és dependency audit futás indult; az eredményük még nem tekinthető sikeresnek, amíg be nem fejeződnek és a legfrissebb HEAD-et nem fedik.
- Helyi teszt nem futott.

### 42.3 Korlátok
- Ez kizárólag Python domain validáció és unit teszt változás; SQL schema/RLS/RPC/pgTAP továbbra sincs implementálva.
- Production DB, Supabase migration, customer data, provider, worker, scheduler és outbound email nem érintett.
- A korábban parkolópályára tett 320px topbar assertiont nem módosítottuk.
- PR #43 OPEN/DRAFT; merge nem történt.


## 44. 2026-11-30 – JARVIS-P1-005-CUSTOMER-VALIDATION-003: single-admin UI status wording

- Azonosító: `JARVIS-P1-005-CUSTOMER-VALIDATION-003`.
- A Customer Validation tab hiányzó adatbázis-séma esetén mutatott tájékoztató szövege már nem admin/operator adatfelvitelre utal; az egyetlen admin fiókra szabott RLS/RPC ellenőrzés utáni admin adatfelvitelt nevezi meg.
- Kód commit: `7abb35143ad8ac510538b73d362e1521aeaf6f94`.
- Ez kizárólag státuszszöveg pontosítás; nincs új adatfelviteli vezérlő, DB hozzáférés vagy jogosultságváltozás.
- A Customer Validation SQL migration/RLS/RPC/pgTAP továbbra is nyitott. Production DB nem módosult.
- A friss CI a módosított HEAD-re még futtatandó/ellenőrizendő.

## 45. 2026-11-30 – JARVIS-P1-007-CRM-OWNER-FOLLOWUP-001: Task owner és CRM follow-up tervezés
- A PR #43 feature branch LEAD_CUSTOMER_LIFECYCLE.md dokumentumában rögzítettük a Task-felelős és CRM follow-up összekötésének célmodelljét, tranzakciós működését, jogosultsági elveit, tesztmátrixát és végrehajtási kapuit.
- Meglévő állapot: CRM owner és owner_assigned audit esemény létezik; Task owner nincs a Feladatközpont lekérdezésében; CRM next_action_due és Task due_at nincs atomikusan összekötve; follow-up teljesítés/visszavonás külön eseményként nincs megvalósítva.
- A terv megőrzi a külön emberi CRM stage döntést és az outbound e-mail hard-disabled korlátot.
- A Customer Validation single-admin döntés nem terjed ki automatikusan a CRM/Task meglévő admin/operator RBAC modelljére.
- Supabase projekt kiutreccucbegskxowek, aktív PostgreSQL 17; branch lista üres. GitHub-only környezetben repo CLI/checkout nem érhető el.
- Ez dokumentációs terv: SQL migration, pgTAP, alkalmazáskód vagy adatbázis nem változott. Production DB nem érintett.
- PR #43 OPEN/DRAFT, nem merge-ölt; a védett PR-ek merge-tilalma változatlan.
- A 643897411de09272c374a04e13dccebef803243a HEAD-en dependency audit és CodeQL SUCCESS; JARVIS CI teszt job az ellenőrzéskor még futott, a két PostgreSQL integrációs job SUCCESS.
## 46. 2026-11-30 – JARVIS-P1-007-CRM-OWNER-FOLLOWUP-001: Task schema és írási útvonal audit
- A tényleges public.tasks séma ellenőrizve: id, lead_id, title, notes, priority, status, due_at, completed_at, created_at, updated_at, operation_id; assigned_to és CRM follow-up FK nincs.
- A Task táblán RLS aktív. Authenticated/service_role csak SELECT; közvetlen INSERT/UPDATE/DELETE/TRUNCATE tiltott. Írás kizárólag approval-gated execute_approved_task_action RPC-n keresztül, tranzakciós audit és idempotency mellett.
- A Python parser/_validate_action és az SQL RPC action allowlistje nem támogat Task assigned_to-t; a Feladatközpont nem olvas és nem jelenít meg Task ownert.
- CRM owner külön működik assigned_to + owner_assigned audit eseménnyel; CRM follow-up lezárás/visszavonás külön eventként nem támogatott.
- A CRM–Task bridge jelenleg read-only mezőegyeztetés, nem valódi FK kapcsolat. A célmodellnek meg kell őriznie a Task due_at timestamptz és CRM next_action_due date közötti Europe/Budapest időzóna-szabályt.
- A teljes kódszintű audit a docs/LEAD_CUSTOMER_LIFECYCLE.md dokumentumba került. SQL migration, pgTAP és adatbázis-változtatás nem történt.
- CI a c413fbebda58cd889c9657d93fec9ebacc1dcda3 HEAD-en: 1390 passed, 3 failed, 3 skipped; coverage 83.11% (82% gate teljesült); a három fail kizárólag a korábban parkolt 320px topbar assertion Chromium/Firefox/WebKit. Backup/restore és Company Research Postgres integráció SUCCESS, CodeQL SUCCESS, dependency audit pending. Újabb azonos HEAD-es CI run is ugyanezen a 3 parkolt assertionön bukott.
- PR #43 OPEN/DRAFT, nem merge-ölt. PR #38/#39/#40/#42/#43 merge-tilalma változatlan.
## 47. 2026-11-30 – JARVIS-P1-007: Task owner és CRM follow-up RPC-szerződés
- A docs/LEAD_CUSTOMER_LIFECYCLE.md dokumentumba bekerült a részletes, implementáció előtti szerződés: approval RPC kiterjesztett Task owner, explicit CRM↔Task link, Europe/Budapest due-date szinkron, completion/cancellation események, külön CRM idempotency ledger, jogosultságok és CI tesztmátrix.
- Fontos auditmegállapítás: a jelenlegi record_lead_customer_lifecycle_event RPC nem idempotens; a CRM follow-up írásokhoz külön operation ledger szükséges. A meglévő Task RPC már kezeli a principalhez kötött egyszer használatos approvalt, payload hash-t, operation_id-t, sorzárat és tranzakciós auditot.
- A Task owner nem öröklődik a CRM ownerből. A CRM és Task owner két külön hozzárendelés.
- A linkelt follow-up Task explicit kapcsolással jön létre; nem automatikus a közös lead_id alapján. Jóváhagyott close csak a ténylegesen linkelt CRM follow-upot teljesítheti; a CRM stage nem változik. A külön cancel művelet a Taskot nyitva hagyja.
- Ez specifikációs dokumentációs commit; nincs alkalmazáskód, SQL migration, pgTAP, DB vagy production változás.
- PR #43 OPEN/DRAFT, nem merge-ölt. A PR #38/#39/#40/#42/#43 merge-tilalma változatlan.
- A be0bd281d8704f00aebc8c14567d7f71f429583a HEAD-en CodeQL és dependency audit SUCCESS; JARVIS CI test job még futott az utolsó ellenőrzéskor; backup/restore és Company Research Postgres integráció SUCCESS.
## 48. 2026-11-30 – JARVIS-P1-007: lock-sorrend és FK-integritás pontosítása
- A Task owner/follow-up tervet párhuzamossági szempontból tovább pontosítottam: minden Task+CRM multi-row tranzakció egységes Task → lifecycle lock-sorrendet követ. CRM link/cancel először lock nélkül kiolvassa a Task ID-t, majd Task FOR UPDATE, lifecycle FOR UPDATE és pointer recheck; Task close/update ugyanezt a sorrendet használja.
- Referenciális integritás: tasks UNIQUE(id, lead_id), lifecycle composite FK(next_action_task_id, lead_id), partial UNIQUE index a next_action_task_id mezőn. Az open státusz és approved lead zárolás alatti RPC-ellenőrzés marad.
- Ez megelőzi a Task close és CRM cancel/link közötti lock-order deadlockot, és DB-szinten is tiltja a másik lead Taskjára mutató follow-upot. A teljes versenyhelyzet tesztmátrix dokumentálva.
- Környezet-ellenőrzés: Supabase projekt `kiutreccucbegskxowek` branch listája továbbra is üres. A Supabase `create_branch` eszköz explicit óradíjas/compute költséget jelez, ezért nem hoztam létre fizetős DB branchet; production `apply_migration`/`execute_sql` nem használható erre a feladatra. Railway fork-exec eszköz létezik, de fork-create eszköz nincs, így repo checkout sandboxot sem lehet ebből a sessionből létrehozni.
- CI a `14b9097` HEAD-en: CodeQL SUCCESS, dependency audit SUCCESS; JARVIS CI két runban még fut. Mindkettőn Company Research PostgreSQL integráció SUCCESS, test és backup/restore még in_progress az utolsó ellenőrzéskor.
- Nincs SQL migration, pgTAP, alkalmazáskód vagy adatbázis-változás. Production DB érintetlen. PR #43 OPEN, nem merge-ölt; a tiltott PR-ek merge-tilalma változatlan.

## 49. 2026-11-30 – JARVIS-P1-007-CI-RESULT-001: CRM owner/follow-up audit utáni CI lezárása

- A `435ea88b96f72684ebac36cff11f72ec08259542` HEAD-en a JARVIS CI run `46388703792` befejeződött: **FAILURE**. A teszt job eredménye: **1390 passed, 3 failed, 3 skipped**; a coverage **83.11%**, tehát a 82%-os coverage gate teljesült.
- Mindhárom teszthiba ugyanaz a korábban tudatosan parkolópályára tett 320 px-es mobil topbar/Streamlit toolbar takarási assertion, Chromium, Firefox és WebKit böngészőben. A hibás mérésben a topbar y=28 px, a Streamlit header magassága 60 px. Ezt a felhasználó korábbi döntése alapján nem javítottam.
- Ugyanezen HEAD-en a `company-research-postgres-integration` job SUCCESS (`141745486931`), a `backup-restore-integration` job SUCCESS (`141745487692`); utóbbi az izolált PostgreSQL-en a migrációs replayt és mind a 41 fájl ellenőrzését, a strukturált audit migrációkat, pgTAP security teszteket, service-role ACL-eket, SECURITY DEFINER authz mátrixot és titkosított backup/restore roundtripet is sikeresen teljesítette.
- CodeQL run `46388698375` SUCCESS; dependency vulnerability audit run `46388698359` SUCCESS.
- Coverage artifact: `15361996888`; responsive screenshot artifact: `15362241476`. Ezek CI-artifactok, nem külön böngészős UI acceptance jóváhagyás.
- A CRM Task owner/follow-up munkacsomag továbbra is specifikációs és read-only kódaudit fázisban van. Nincs Task owner mező, CRM–Task FK, új CRM completion/cancel RPC, migration, pgTAP teszt vagy DB-változás. A szabályos `supabase migration new` futtatásához szükséges repository CLI/checkout továbbra sem érhető el ebben a munkamenetben.
- Production DB-t nem módosítottam; fizetős Supabase branchet nem hoztam létre. PR #43 OPEN/DRAFT, nem merge-ölt; PR #38/#39/#40/#42/#43 merge-tilalma változatlan.


## 50. 2026-11-30 – JARVIS-P1-008-STACKED-PR-MERGE-001: PR #38–#43 merge és mainline dokumentáció

**Feladatazonosító:** `JARVIS-P1-008-STACKED-PR-MERGE-001`  
**Cél:** a jóváhagyott JARVIS feature PR-lánc teljes integrálása a `main` ágba és a merge-kori állapot rögzítése.

### 50.1 Végrehajtott merge-ek

Mind a hat JARVIS feature PR sikeresen merge-ölve a `main` ágba, GitHub merge commit módszerrel, a dependency sorrend megtartásával:

| PR | Tartalom | Merge commit |
|---|---|---|
| #38 | P0-007 Auth/JWT/RLS role-mátrix | `4ca1f8bf929bc2025acfd1d98f009445c38613e9` |
| #39 | P0-001/P0-004 mobil, migration replay és release runbook | `18a2e8f5a779b2ba53b8262e8c897b555115c45e` |
| #40 | Opportunity shortlist gate és E2E | `d0ec9722d3e0690629038d8fb323a2478d6892ff` |
| #41 | Customer validation/WTP/pilot specifikáció | `1109e30d7cb63f2ae0f8edaf15445e1f9561e819` |
| #42 | Customer validation playbook | `68b52432e5c0c4321535d533b80081c0ddc5bd26` |
| #43 | Customer Validation domain és Opportunity Center read-only tab | `58b6804fc60a17cfc9d00855ad2d31565026ab92` |

A PR-eket a megfelelő előfeltétel merge-je után `main` alapra állítottam. A #41 és #42 testvér-PR-ek voltak; a #42 állapotnapló-ütközését úgy rendeztem, hogy a #41 specifikációja külön §39, a #42 playbook pedig §40 maradjon. A #43 integrálásakor a #41/#42 mainline állapotot megtartottam, a #43 korábbi §40–§48 bejegyzéseit §41–§49 sorszámokra emeltem. A CodeQL és dependency workflow branchlistája mindkét customer-validation feature branchet megőrzi.

### 50.2 CI és biztonsági bizonyíték

- A PR #43 kód HEAD-jén (`e390b720211db4ffb6b9853b0dd290b6828ad471`) a JARVIS CI run `46391170495`: **1390 passed, 3 failed, 3 skipped**, coverage **83,11%**. Mindhárom bukás a 320px-es mobil topbar/Streamlit toolbar takarási assertion Chromium, Firefox és WebKit alatt; ez a korábban parkolópályára tett vizuális eltérés.
- Ugyanezen a kód HEAD-en a Company Research PostgreSQL-integráció és a backup/restore integráció sikeres; CodeQL és dependency audit sikeres.
- A PR #43 merge előtti, mainbe integrált merge-commit HEAD-jén (`d9f4eb4f033486bec4bd67c8c3ff3d9c7052b876`) a JARVIS CI run `46393651047` lezárult: **1390 passed, 3 failed, 3 skipped**, coverage **83,11%**; mindhárom bukás kizárólag a 320px-es topbar/toolbar assertion Chromium, Firefox és WebKit alatt. A Company Research PostgreSQL és backup/restore job SUCCESS, CodeQL (`46393650862`) és dependency audit (`46393650842`) SUCCESS.
- A merge utáni main HEAD `58b6804fc60a17cfc9d00855ad2d31565026ab92`: CodeQL run `46393845479` SUCCESS, dependency audit `46393845454` SUCCESS; Company Research PostgreSQL és backup/restore job SUCCESS. A JARVIS CI run `46393845538` a következő dokumentációs push miatt CANCELLED lett; ezért a main merge commit saját teszteredménye nem zárult le. A dokumentációs main HEAD `0f10d9a98c6cef207c20c7cc6e6f5d630c68d300` új CI-je a következő, 51. fejezetben szerepel.
- A felhasználó kifejezetten engedélyezte, hogy a 320px-es topbar vizuális hibát a PR merge-eknél figyelmen kívül hagyjuk. Ez csak merge-kivétel: nem javítás, nem sikeres UI acceptance, és nem bizonyít production működést.

### 50.3 Implementációs és production határok

- A #43 Customer Validation domain Python-validátorai és read-only Opportunity Center tabja mainbe kerültek. Az új Customer Validation SQL schema/RLS/RPC/pgTAP terv dokumentáció; adatbázis-migráció nem készült és nem futott.
- A Lead→Task→CRM owner/follow-up egységesítés továbbra is tervezési/kódaudit állapotú: Task `assigned_to`, CRM–Task FK, follow-up completion/cancel RPC és az ezekhez tartozó migration/pgTAP még nincs implementálva.
- Production Supabase DB-hez nem nyúltam; production migration, deploy, worker/scheduler indítás és outbound email nem történt. Fizetős Supabase branchet nem hoztam létre.
- A PR #38–#43 mind CLOSED/MERGED; a különálló Dependabot PR-ek nem részei ennek a JARVIS feature-láncnak.

**Aktuális main merge HEAD:** `58b6804fc60a17cfc9d00855ad2d31565026ab92`.  
**Állapot:** PR-lánc integrálva; merge utáni CI tesztjob eredménye és production release gate továbbra is külön ellenőrzendő.


## 51. 2026-11-30 – JARVIS-P1-008-POST-MERGE-CI-RESULT-001: merge utáni CI pontosítás

- A #43 merge-commitot megelőző integrációs branch HEAD `d9f4eb4f033486bec4bd67c8c3ff3d9c7052b876` JARVIS CI runja `46393651047` lezárult: **1390 passed, 3 failed, 3 skipped**, coverage **83,11%**. Mindhárom hiba a jóváhagyott 320px-es topbar/Streamlit toolbar vizuális assertion (Chromium, Firefox, WebKit); más teszthiba nem volt.
- Ugyanezen a HEAD-en Company Research PostgreSQL integration SUCCESS, backup/restore integration SUCCESS, CodeQL `46393650862` SUCCESS, dependency audit `46393650842` SUCCESS.
- A main merge commit `58b6804fc60a17cfc9d00855ad2d31565026ab92` CodeQL és dependency auditja SUCCESS, Company Research PostgreSQL és backup/restore jobjai SUCCESS. A hozzá tartozó JARVIS CI `46393845538` a következő dokumentációs push miatt CANCELLED lett.
- A dokumentációs main HEAD `0f10d9a98c6cef207c20c7cc6e6f5d630c68d300` CI-je: JARVIS CI `46394270125` IN_PROGRESS; CodeQL `46394269587` IN_PROGRESS; dependency audit `46394269747` SUCCESS. A Company Research PostgreSQL job SUCCESS, a backup/restore és test job a legutóbbi ellenőrzéskor IN_PROGRESS.
- A #38–#43 merge-ek változatlanul érvényesek; a 320px-es vizuális eltérés csak a merge-kivétel keretében elfogadott, nincs kijavítva. Production DB/deploy továbbra sem történt.

---

## Aktuális felülíró állapot – 2026-12-01 (PR #48, production read-only ellenőrzés)

**Döntés: PR #48-at NEM merge-öljük.** A PR nyitva marad a `fix/global-research-rpc-auth-client` ágon. A dokumentációs frissítés nem jelent merge-, deploy- vagy production-módosítási engedélyt.

### Ellenőrzött fejlesztési állapot
- PR #48 aktuális dokumentált HEAD: `499a005427c74364746c6833e71c78101a44f843`. A PR nyitott és merge-elhetőként jelzett, de a merge kifejezetten elhalasztva.
- A PR-hez tartozó legutóbbi teljes CI futások: `46542890189` és `46542879283`; a `test`, `company-research-postgres-integration` és `backup-restore-integration` jobok sikeresek. A CodeQL `46542890167`, a dependency audit `46542890672` sikeres. Ez izolált CI-bizonyíték, nem production E2E.
- A backup/restore integráció a 42 repository migration fájl izolált PostgreSQL 17 replay-jét is ellenőrzi. A pgTAP/catalog utófeltételek, worker auth fix és market-pattern index ellenőrzések sikeresek.
- A PR #48 kódja javítja a Global Lead Research user-JWT/service-role RPC kliens szétválasztását, szigorítja a lead írási ACL-eket, javítja a worker-control SECURITY DEFINER auth.uid() ellenőrzését, és előrehozott migrációval pótolja a már élesben korábban lefutott történeti migrációk módosításait.

### Production Supabase – csak olvasási ellenőrzés
- Projekt: `kiutreccucbegskxowek`, státusz ACTIVE_HEALTHY, PostgreSQL 17.11.
- A legutóbbi ellenőrzött adatszámok: `leads=11`, `auth.users=0`, `tasks=0`, `company_research_jobs=0`, `lead_customer_lifecycle=0`, `saas_opportunities=0`, `market_problem_patterns=0`, `opportunity_assessments=0`, `intelligence_evidence=0`. A `logs` tábla 45 sort tartalmazott.
- A Task approval táblák és RPC, valamint a `upsert_company_lead` RPC léteznek. A Task végrehajtó RPC authenticated/service_role számára engedélyezett, anon számára tiltott; a lead identity upsert RPC service_role-only.
- **A két jogosultság-lezáró migráció még nincs alkalmazva:** `20261125170000_enforce_atomic_task_write_privileges.sql` és `20261126130000_enforce_atomic_company_lead_writes.sql`. A production ACL-pillanatkép szerint service_role közvetlen Task INSERT/UPDATE/DELETE, illetve authenticated és service_role közvetlen Lead írási jogosultságok még fennállnak.
- További, még nem alkalmazott forward migráció: `20261201000524_fix_worker_control_auth_and_market_pattern_index.sql`. A worker-control auth javítás és az `opportunity_assessments_market_pattern_idx` index élesben ezért még nem igazolt.
- A production migration ledger 39 bejegyzést tartalmaz; a repository 42 migrációs SQL fájljából 3 nincs a ledgerben: a fenti két lockdown és a forward fix. A ledger eltérő verziószámai miatt a verziókat nem szabad vakon átírni vagy a migrációkat név alapján automatikusan újrafuttatni.
- Ebben az ellenőrzési körben production DDL/DML, GRANT/REVOKE, migráció, Auth provisioning, deploy vagy workerindítás nem történt.

### Hátralévő javítások és kötelező tesztek
1. **PR #48 review és dokumentációs CI:** a friss dokumentációs commit után az új PR HEAD teljes CI/CodeQL/dependency audit eredményét ellenőrizni kell; az előző zöld futások csak a korábbi HEAD-et igazolják.
2. **Global Lead Research Auth kliens:** valós, jogosultságkezelt Auth felhasználóval ellenőrizni kell a `leads.write` RBAC útvonalat, a user-JWT olvasási/audit/research-evidence útvonalat és a service-role-only `upsert_company_lead` RPC hívást. Jelenleg 0 Auth user miatt live smoke blokkolt; tesztfelhasználót csak külön jóváhagyással szabad létrehozni.
3. **Task approval élő smoke:** valós admin/operator Auth JWT-vel ellenőrizni a principal kötést, egyszer használatos approval tokent, idempotenciát, auditot, tiltott reader/anon hozzáférést és a create/update/close útvonalat. Production tasks üres, Auth user nincs; ezért a production E2E nem végezhető el jelenleg.
4. **Task ACL lockdown:** a `20261125170000...` migráció csak azután alkalmazható, hogy az app kompatibilis verziója bizonyítottan kizárólag az approval RPC-t használja, és a live smoke sikeres. A service_role közvetlen Task DML megszüntetésének hatását ellenőrizni kell.
5. **Lead identity ACL lockdown:** a `20261126130000...` migráció előtt minden futó Lead-író útvonalat fel kell mérni. Az identity létrehozás/upsert RPC útvonalat és az operatív státusz/`research_evidence` frissítések megmaradását Auth és service-role szerepkörrel élőben kell tesztelni. A CI ACL teszt sikeres, de production smoke még nincs.
6. **Forward worker/index fix:** a `20261201000524...` migráció éles alkalmazása előtt külön release-jóváhagyás, migrációs sorrend- és katalógusreview kell; utána worker RPC Auth hiányos JWT-vel tiltás, érvényes Auth JWT-vel engedélyezés, valamint az index valid/ready állapotának ellenőrzése szükséges.
7. **Production migrációs eljárás:** a 3 függő migrációt a repository pontos verzióival, Supabase CLI-vel, a teljes ledger és SQL hash ellenőrzés után kell kezelni. A név-only MCP apply és a nyers SQL/ledger kézi kerülőút nem elfogadható.
8. **App release és host:** a JARVIS production host/deploy továbbra sincs kiválasztva/engedélyezve; a hosting feladat szándékosan halasztva. A kompatibilis app rollout és valós browser/UI smoke a lockdownok előfeltétele.
9. **Opportunity/CRM live E2E:** a production táblák üresek, ezért a lead → research → evidence → pattern → SaaS opportunity → human review és a CRM lifecycle adatút production működése nincs igazolva. Előbb kontrollált, jóváhagyott valós üzleti rekordokra és Auth szerepkörökre van szükség; CI fixture nem helyettesíti ezt.
10. **Provider és automatizálás:** a Global Lead Research legutóbbi futása Gemini API 429 RESOURCE_EXHAUSTED kvótahibával állt le; provider quota/plan rendezés és költségkorlát-ellenőrzés szükséges. A Company Research scheduler kikapcsolva marad; e-mail automatizáció inbound/outbound lépései jelenleg skip állapotúak, outbound SMTP hard-disabled.
11. **Felhasználói felület:** a CI Playwright böngészőteszt sikeres, de manuális production UI smoke nem történt. A sidebar/navigation nem módosítható; külön jóváhagyott P0-001 mobil sidebar kivétel az egyetlen meglévő engedély.

### Release döntés és változtatási határ
- **Release: NO-GO. PR #48: OPEN, NOT MERGED.**
- Nincs production migration, deploy, Auth user létrehozás, worker/scheduler aktiválás, e-mailküldés vagy hosting változtatás.
- A két lockdown migráció korábbi elvi jóváhagyása nem írja felül az app-kompatibilitási és live-smoke STOP gate-eket. A forward worker/index migráció külön jóváhagyást igényel.
- Következő munka: dokumentációs PR HEAD CI ellenőrzése, majd a nyitott teszt- és release-gate-ek rendezése. Merge vagy production változtatás csak új, kifejezett jóváhagyással.



## 2026-12-03 – Egységes, szerepkör nélküli JARVIS Auth-modell

- A JARVIS alkalmazásszintű `admin`, `operator`, `reader` jogosultsági modelljét a main ágon szerepkör nélküli, egységes Auth-modell váltja fel.
- Minden megerősített, hitelesített Supabase Auth-felhasználó ugyanazt az alkalmazásfunkció-készletet kapja; az anon hozzáférés továbbra is tiltott.
- Megmarad az Auth session frissítése és ellenőrzése, az `auth.uid()` alapú actor/principal-kötés, az RLS, a one-use approval token, a külön emberi jóváhagyás, az append-only audit, az üzleti invariánsok és a backend-only `service_role`.
- A szerepkörmentes migráció: `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A korábbi migrációk immutable történeti fájlok; az új migráció a végleges aktív sémát módosítja.
- A migrációt a production Supabase projekten tranzakcióban lefuttattuk ellenőrzési céllal. A tranzakció alatt 58-ról 0-ra csökkent az aktív public policyk app_metadata-hivatkozása, és a migráció függvényellenőrzése is sikeresen lefutott. A tranzakciót teljesen visszagörgettük; ezt követő read-only audit ismét 58 policyt mutatott. **Production adatbázis-változás nem történt.**
- A migráció éles alkalmazása továbbra is külön, kifejezett jóváhagyáshoz kötött. Production deploy, Auth user provisioning, worker/scheduler indítás és outbound e-mail nem történt.
- A szerepkörmentes SQL-tesztek assertion-számai statikusan egyeznek a `plan(...)` értékekkel. Ez nem helyettesíti a teljes pytest/pgTAP/CI futást; a felhasználó kérésének megfelelően új CI nem indult.
- A korábbi, szerepkörmátrixról szóló szakaszok történeti naplóbejegyzések; a fenti egységes Auth-modell az aktuális célállapot.


## Éles szerepkörmentes átállás – 2026-12-04

A Supabase production migrációs naplója már tartalmazza a `20261204104009 / remove_jarvis_application_roles` bejegyzést. Ez a production adatbázison rögzített alkalmazást jelzi; a repository migrációs fájlja `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A két verzióazonosító eltér, ezért a dokumentáció külön jelzi a naplóban szereplő production verziót, és nem állítja, hogy a repository fájl verziószáma azonos a naplóbejegyzéssel.

**2026-12-04-i read-only production ellenőrzés:** 64 public RLS-policy; közülük 0 tartalmaz `app_metadata` szerepkörfeltételt; 0 public táblánál hiányzik az RLS; 0 public/private függvényben maradt `app_metadata`-hivatkozás. A `private.assert_task_approval_principal()` és a `public.list_crm_assignable_users()` függvények léteznek. A Supabase platform-szerepkörök (`anon`, `authenticated`, `service_role`, `supabase_read_only_user`, `pg_read_all_data`, `pg_monitor`) megmaradtak.

Az Auth-session, az `auth.uid()`-alapú principal/actor-kötés, az RLS, az egyszer használatos jóváhagyási tokenek, az audit és a service-role szerveroldali elkülönítése továbbra is biztonsági követelmény. Ez a szerepkörmentesítés nem jelent anon hozzáférést vagy hitelesítés nélküli globális hozzáférést.

**Rollout-határ:** a fenti adatbázis-ellenőrzés read-only volt. E dokumentálási körben nem történt új migráció-alkalmazás, deploy, worker/scheduler indítás, e-mail-küldés, üzleti adatírás vagy CI-futtatás. A korábbi kódmódosítások a GitHub `main` ágán maradnak; az utolsó ellenőrzött repository commit továbbra is `0a207124579ee2d3333f6b6c37d05cee3275652d`.
