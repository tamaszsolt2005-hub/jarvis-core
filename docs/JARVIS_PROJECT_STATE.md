# JARVIS – hivatalos projektállapot és javítási nyilvántartás

> **Ez a repository egyetlen hivatalos projektállapot-nyilvántartása.** Új beszélgetés vagy fejlesztési szakasz esetén innen kell folytatni; a korábbi chat-összefoglalók nem írhatják felül a GitHub aktuális állapotát.
>
> Utolsó dokumentációs frissítés: 2026-11-29  
> Aktuális munkareferencia: `feature/opportunity-center-readonly`  
> Aktuális PR: [#35](https://github.com/tamaszsolt2005-hub/jarvis-core/pull/35)  
> Utoljára ellenőrzött PR HEAD: `eed92a3e226a7be85780fc74b4ec75aaeb8048a7`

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

**Release státusz: NEM KIADÁSRA KÉSZ.** PR #35 nyitott és draft állapotú; zöld teljes CI nélkül nem merge-elhető.

A 2026-11-29-én ellenőrzött PR HEAD: `eed92a3e226a7be85780fc74b4ec75aaeb8048a7`.

| Ellenőrzés | Eredmény | Megjegyzés |
|---|---|---|
| JARVIS CI | FUT | A `eed92a3` HEAD-en új futás indult; eredmény még nincs |
| Coverage | 83,28% | A 82%-os minimum teljesült |
| PostgreSQL integration | SIKERES | Izolált CI adatbázis |
| Backup/restore integration | SIKERES | CI job |
| CodeQL | SIKERES | A fenti HEAD-en |
| Dependency audit | SIKERES | A fenti HEAD-en |
| Böngészős UI tesztek | FUT | A mobil scroll-root mérési javítása után újraellenőrzés alatt |
| Valós production UI ellenőrzés | NINCS IGAZOLVA | CI böngészőteszt nem egyenlő production smoke teszttel |

A hibás tesztek:
`tests/test_dashboard_browser.py::test_cross_browser_responsive_dashboard_and_analytics_interactions[chromium]`
`tests/test_dashboard_browser.py::test_cross_browser_responsive_dashboard_and_analytics_interactions[firefox]`
`tests/test_dashboard_browser.py::test_cross_browser_responsive_dashboard_and_analytics_interactions[webkit]`

Korábbi hiba: 390px szélességű mobil viewporton a teszt kb. 13px-es címpozíciót mért a 96px-es elvárással szemben. A teszt korábban csak a window scrollját nullázta, a Streamlit külön görgethető `stMain` konténerét nem. A `eed92a3` commit mindkét görgetési gyökér nullázását és ellenőrzését beépítette; az új CI futás még igazolja, hogy ez a helyes diagnózis. A korábbi CI screenshot artifact elérhető:
[CI futás és artifactok](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46164089220).

## 3. Nyitott és blokkoló feladatok

| Azonosító | Prioritás | Feladat | Állapot | Lezárási feltétel |
|---|---|---|---|---|
| JARVIS-P0-001 | P0 | Mobil üdvözlőfejléc átfedés / görgetési pozíció ellenőrzése | ELLENŐRIZENDŐ | `eed92a3` tesztjavítás után Chromium, Firefox, WebKit zöld; screenshot ellenőrizve |
| JARVIS-P0-002 | P0 | Teljes CI zöldre hozása a legfrissebb HEAD-en | ELLENŐRIZENDŐ | `eed92a3` HEAD CI futás minden kötelező jobja success |
| JARVIS-P0-003 | P0 | Release előtti security és jogosultsági review | ELLENŐRIZENDŐ | RLS, RPC, trigger, grants, migrációk és CodeQL megállapítások dokumentált lezárása |
| JARVIS-P0-004 | P0 | Release és rollback eljárás véglegesítése | NYITOTT | Backup/restore, migrációs sorrend, rollback és production ellenőrzési lépések dokumentálva |
| JARVIS-P0-005 | P0 | PR #35 merge és stabil release | BLOKKOLT | P0-001..004 lezárva, friss CI zöld, coverage legalább 82% |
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
2. Ellenőrizd a GitHub PR #35 aktuális state-jét, HEAD SHA-ját és a legfrissebb workflow futásokat.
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


## 8. 2026-11-29 – mobil fejléc / CI folytatás

- Módosított fájl: `tests/test_dashboard_browser.py`.
- Commit: `eed92a3e226a7be85780fc74b4ec75aaeb8048a7`.
- A mobil fejléc ellenőrzése előtt a teszt most a `window` és a Streamlit `[data-testid="stMain"]` scroll pozícióját is nullázza, majd mindkettőn ellenőrzi a nullás állapotot.
- A 96px-es minimális fejlécpozíció-elvárás változatlan; a tesztet nem lazítottuk.
- A commiton a JARVIS CI #4234, CodeQL #709 és dependency audit #708 elindult. A friss futás eredménye a dokumentum frissítésekor még folyamatban volt.
- Nincs helyi tesztfuttatás; a következő döntés kizárólag a CI eredménye és a feltöltött screenshot artifact alapján történhet.
