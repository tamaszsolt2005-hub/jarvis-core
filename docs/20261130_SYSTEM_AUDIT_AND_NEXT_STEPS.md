# JARVIS – teljes rendszeráttekintés és következő lépések

**Állapotfelvétel:** 2026-11-30 · **Repo/ág:** `tamaszsolt2005-hub/jarvis-core` / `main` · **Auditált kódalap:** `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12` · **Auditdokumentum előző HEAD:** `ef3bcbb9fb86981c9ebde2ebdc52d1f896416493`  
Ez a jelentés a korábbi dátumozott státusz-pillanatképeket felülírja, de a modul- és runbook-dokumentációkat nem helyettesíti.

## Vezetői összefoglaló

A kód és a CI állapota jó: a legutóbbi main commiton a JARVIS CI mindhárom jobja, a CodeQL és a dependency vulnerability audit sikeres. A mobil 320 px-es topbar javítás PR #44-ben mainbe került. A legutóbbi két commit a task approval token- és principal-validációt szigorította, negatív tesztekkel.

**A JARVIS nem production-ready.** A fő blokkoló az éles Supabase migration-ledger és séma eltérése, a Task approval RPC-k hiánya, a service-role közvetlen Task írási grantok, az Auth/JWT smoke hiánya, valamint a valós provider és üzleti E2E igazolás hiánya. A hivatalos CLI-alapú teljes éles migrációegyeztetés még nem történt meg. Hiányzó migrációt nem szabad vakon újrajátszani.

## 1. Repo és CI

- A vizsgált kódalap: `5b97520e0a9fafd11363ecc5cd5ac529d3b30e12`; a 2026-11-30-i dokumentációs frissítés előtti `main` HEAD: `ef3bcbb9fb86981c9ebde2ebdc52d1f896416493`.
- A repo fájfájában 316 blob fájl, 41 SQL migráció és 31 docs dokumentum található.
- Legutóbbi commitok: `b2e5351` (approval token/principal validáció szigorítása), `5b97520` (hibás token/principal negatív tesztek).
- A kódalap CI-ja: [JARVIS CI run 46476623383](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46476623383), mindhárom job SUCCESS.
- A legutóbbi dokumentációs HEAD `ef3bcbb` CI-ja: [JARVIS CI 46486280684](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46486280684), [CodeQL 46486280561](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46486280561) és [dependency audit 46486280697](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/46486280697): mind SUCCESS.
- A CI izolált PostgreSQL 17 és tesztkörnyezet; nem bizonyít production sémát, Auth/JWT jogosultságot, élő provider-kapcsolatot vagy telepített UI-t.
- A nyitott PR-listában a #33 Dependabot dependency update látható. A régi #34/#35/#44 fejlesztési PR státuszok nem aktuális blokkolók.
- Lokális tesztet nem futtattunk; a minősítés a GitHub Actions eredményeire és repo-szintű áttekintésre támaszkodik.

## 2. Funkcióterületek

| Terület | Kód/CI állapot | Még nem igazolt / hiány |
|---|---|---|
| Streamlit dashboard, chat, mobil UI | Kódban megvan; mobil Chromium/Firefox/WebKit CI zöld | Kézi smoke a telepített builden; app-host/deploy bizonyíték |
| Leadkutatás, dossier, evidence | Grounded provider adapter, dossier/snapshot és lead pipeline; izolált tesztek | Élő Gemini/Search provider smoke és költségellenőrzés |
| Company Research worker | Queue, claim/lease, heartbeat, retry/dead-letter, quota/hard-budget; PG17 CI | Folyamatos scheduleres futás és többnapos operációs bizonyíték |
| Task Center/approval | RPC-kliens, token-validáció, SQL migrációs szerződés és CI-tesztek | Éles approval táblák/RPC-k hiányoznak; direct-write grantok maradtak |
| CRM/lifecycle | Owner assignment, inbound reply és lifecycle kód/migráció megvan | Production táblák/oszlopok/RPC-k egy része hiányzik; Auth user állomány korábbi snapshot szerint üres |
| Opportunity Engine | Core, scoring, evidence, approval/review kód és izolált SQL tesztek | Teljes élő pain→pattern→candidate→assessment folyamat és üzleti validáció |
| Intelligence Graph | Evidence store és graph projection kódban, izolált tesztek | Éles graph táblák hiányoznak a korábbi katalógusvizsgálat szerint |
| E-mail | Draft, permission, suppression, queue és eligibility gate | Küldés hard-disabled; automatikus küldés nincs |
| Audit/backup | Audit és backup/restore CI sikeres | Éles restore-próba és operációs elfogadás |
| Memória/briefing/analitika | Modulok és tesztek a repóban | Valós felhasználói/production smoke és adatminőség |

## 3. Éles Supabase – ismert blokkolók

Az alábbiak korábbi read-only production katalógus- és SQL-vizsgálatokból származnak; a teljes hivatalos CLI-egyeztetés még hátravan.

1. **Migration ledger:** 26 ledger bejegyzés és 41 repo migrációs fájl volt összevetve; 15 fájl hiányzott a ledgerből. Ez nem jelenti automatikusan, hogy mind a 15 migráció alkalmazatlan, mert több objektum már létezik a sémában.
2. **Verzió/név eltérés:** `20261125150000_task_creation_idempotency` mellett a ledgerben `20261130154738` szerepelt. Ne módosítsuk kézzel a ledgert és ne replay-eljük vakon a fájlt.
3. **Task approval:** hiányzott a `private.task_approvals`, `private.task_action_operations`, és az `issue_pending_approval`, `consume_pending_approval`, `revoke_pending_approval`, `execute_approved_task_action` RPC-k.
4. **Task ACL:** RLS aktív, de `FORCE ROW LEVEL SECURITY` nem volt bekapcsolva; a `service_role` közvetlen INSERT/UPDATE/DELETE/TRUNCATE grantjai megmaradtak. A lockdown migráció csak az RPC-alapú app telepítése és smoke-ja után jöhet.
5. **Opportunity/Intelligence/CRM:** korábbi vizsgálat szerint hiányzott többek között `opportunity_assessments`, `intelligence_entities`, `intelligence_relationships`, `lead_company_aliases`, `lead_contact_candidates`, `market_pattern_review_events`, `saas_opportunity_review_events`, továbbá több CRM/Task RPC és a lifecycle `assigned_to` mező.
6. **Auth:** a legutóbbi ismert read-only számlálás `auth.users = 0`; valós Auth-issued JWT role-mátrix smoke nem igazolt.
7. **SECURITY DEFINER/RLS:** a célzott audit 10 public SECURITY DEFINER függvényt talált; mind rögzített search_path-tal rendelkezett, és egyik sem volt anon/PUBLIC számára végrehajtható. A 8 authenticated execute függvényben JWT role guard volt. Ez nem helyettesíti a teljes üzleti ACL tesztet.
8. **E-mail:** az eligibility RPC csak kézi felülvizsgálati állapotig készíti elő a queue elemet; nem küld levelet.

### Kötelező hivatalos CLI-egyeztetés

1. CLI verzió és támogatott parancsszintaxis rögzítése.
2. `supabase migration list` eredmény archiválása.
3. Távoli schema diff/pull csak olvasó vagy dry-run módban, az adott CLI-verzió dokumentált opcióival.
4. Minden eltérő verzió SQL- és katalógus-postcondition összevetése: alkalmazott hatás, részleges alkalmazás, ténylegesen hiányzó objektum.
5. Verzió/név eltérés külön dokumentálása, változtatás nélkül.
6. Függőségi és adatmegőrzési terv elkészítése. Éles DDL/DML, GRANT/REVOKE vagy migrációalkalmazás csak külön konkrét jóváhagyással.

**Tilos:** vak migráció-replay, `db push`, `migration repair`, kézi ledger-átírás, illetve a hivatalos CLI workflow megkerülése.

## 4. Prioritásos hátralévő munka

### P0 – release blokkolók
- [ ] Hivatalos Supabase CLI-vel teljes ledger/schema drift egyeztetés, read-only módban.
- [ ] Minden eltéréshez tételes postcondition és adatmegőrzési kockázat.
- [ ] Task approval RPC/táblák rendezési terve; a `20261125160000` és `20261125170000` sorrend megtartása.
- [ ] Auth/JWT/RLS admin/operator/reader/anon mátrix bizonyítása izolált környezetben.
- [ ] App–DB kompatibilitási mátrix, backup/rollback és smoke terv.

### P1 – üzleti végpontok
- [ ] Lead → dossier/evidence → pain → cross-company pattern → SaaS candidate → shortlist → assessment/approval E2E.
- [ ] CRM owner/follow-up/inbound reply/lifecycle/Task összekötés valós jogosultságokkal.
- [ ] Gemini/Search staging smoke valós usage, grounding és költségelszámolással.
- [ ] Ügyfélinterjú, pilot és fizetési hajlandóság mérése.
- [ ] Worker operációs megfigyelés; scheduler csak külön jóváhagyással.

### P2 – üzemeltetés és termékminőség
- [ ] App-host kiválasztása, deploy, health check, log/alert és restore gyakorlat.
- [ ] E-mail provider és kézbesítési folyamat külön jóváhagyott tervvel.
- [ ] Dependabot PR #33 dependency update review és CI.
- [ ] Telepített build kézi UI smoke; CI screenshot nem helyettesíti.

## 5. Változtatási határ

Az állapotfelmérés alatt nem történt production adatbázis-írás, migrációalkalmazás, GRANT/REVOKE, Auth user létrehozás, deploy, e-mailküldés vagy worker/scheduler indítás. A dokumentációfrissítés nem változtatja meg ezeket a release-kapukat.
