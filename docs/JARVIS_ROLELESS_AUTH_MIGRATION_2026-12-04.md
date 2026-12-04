# JARVIS – production szerepkörmentes Auth átállás és változásnapló

**Dátum:** 2026-12-04  
**Repository:** `tamaszsolt2005-hub/jarvis-core`  
**Supabase production project:** `kiutreccucbegskxowek` (eu-west-1)  
**Repository állapot:** `main`, utolsó ellenőrzött commit: `0a207124579ee2d3333f6b6c37d05cee3275652d`

## Vezetői összefoglaló

A JARVIS alkalmazásszintű `admin`, `operator` és `reader` szerepkörei kikerültek az aktív alkalmazásmodellből. Minden megerősített, hitelesített Supabase Auth-felhasználó ugyanazt az alkalmazásfunkció-készletet kapja. Ez nem jelent hitelesítés nélküli hozzáférést: az Auth-session és az adatbázis-biztonsági kontrollok megmaradnak.

A Supabase production migrációs naplója a következő bejegyzést tartalmazza:

- **Version:** `20261204104009`
- **Name:** `remove_jarvis_application_roles`

A repositoryban található migrációs fájl neve: `supabase/migrations/20261203140000_remove_jarvis_application_roles.sql`. A két verzióazonosító eltér. A production migrációs napló szerinti alkalmazottságot dokumentáljuk, de a verzióeltérést nem fedjük el, és nem állítjuk, hogy a két azonosító egyezik.

## Production audit – 2026-12-04

A migrációs napló ellenőrzése és az alábbi SQL-auditok csak olvasási műveletek voltak.

| Ellenőrzés | Eredmény |
|---|---:|
| Public RLS-policyk száma | 64 |
| Public policy, amely `app_metadata` szerepkörfeltételt tartalmaz | 0 |
| Public/private függvény, amely `app_metadata`-re hivatkozik | 0 |
| Public tábla RLS nélkül | 0 |
| `private.assert_task_approval_principal()` jelen van | igen |
| `public.list_crm_assignable_users()` jelen van | igen |

A platform-szerepkörök jelenlétét is ellenőriztük: `anon`, `authenticated`, `service_role`, `supabase_read_only_user`, `pg_read_all_data` és `pg_monitor` megmaradtak. Ezek Supabase/PostgreSQL platform-szerepkörök, nem JARVIS alkalmazásszerepkörök; nem törlendők.

## Mi változott a kódban

Az aktív Python runtime-ból kikerültek az alkalmazásszerepkör-ellenőrzések és a hozzájuk tartozó jogosultsági felület. Az érintett területek:

- Auth és közös segédfüggvények, dashboard és audit-hozzáférés;
- e-mail segédek és lead e-mail dashboard;
- memória és hosszú távú üzleti memória;
- leadkutatás, cégkutatás és CRM dashboardok;
- task műveletek, automatizációs vezérlés és rendszervezérlő dashboard;
- kutatási, review- és ügyfélkezelési folyamatok.

Az audit segéd neve `audit_access.py`; a régi `audit_admin.py` alkalmazásszintű modul kikerült. A role-specifikus tesztfájlok Auth-központú elnevezést kaptak, és a tesztek az egységes hitelesített felhasználói modellt ellenőrzik. A történeti migrációs fájlok változatlanok maradtak; a végállapotot új migráció írja le.

## Adatbázis- és biztonsági változások

A `20261203140000_remove_jarvis_application_roles.sql` migráció célja:

1. A public RLS-policykben az alkalmazásszerepkör-claim feltételeinek eltávolítása, a további sor- és üzleti feltételek megtartásával.
2. A public/private függvényekből az alkalmazásszerepkör-ellenőrzések eltávolítása.
3. A CRM hozzárendelhető felhasználókat listázó RPC szerepkörszűrés nélküli, hitelesített használatra állítása.
4. A task approval principal ellenőrzésének megtartása: authenticated hívásnál az `auth.uid()` és a `auth:<uid>` principal egyezése kötelező; a service-role út kizárólag szerveroldali trusted út.
5. A migráció végén fail-closed ellenőrzés: ne maradjon alkalmazásszerepkör-claim a public policykben vagy a public/private függvényekben.

Megmaradó kontrollok:

- valódi Supabase Auth-session szükséges;
- `auth.uid()`-alapú principal/actor identity binding és audit;
- RLS minden public táblán;
- one-use approval tokenek és explicit emberi jóváhagyás;
- üzleti invariánsok, owner binding és tenant/principal scope;
- `service_role` kizárólag szerveroldalon, kliensbe nem kerülhet;
- anon vagy globális bypass nincs.

## Repository- és tesztelési állapot

A korábbi közvetlen `main` commitok többek között a runtime role-gate eltávolítását, a tesztnevek és tesztszerződések frissítését, a migráció javítását és a dokumentáció frissítését tartalmazzák. A legutóbbi ellenőrzött commit:

[`0a207124579ee2d3333f6b6c37d05cee3275652d`](https://github.com/tamaszsolt2005-hub/jarvis-core/commit/0a207124579ee2d3333f6b6c37d05cee3275652d)

A korábbi munkában a SQL tesztcsomagok `plan(...)` számlálásait statikusan összevetettük az assertion-ök számával. A teljes pytest/pgTAP tesztfuttatás nem történt meg, és új CI-t sem indítottunk. A korábbi zöld CI egy korábbi commitot igazol, nem a teljes jelenlegi állapotot.

## Rollout és műveleti korlátok

A jelen dokumentálási körben:

- nem futtattunk új migrációt;
- nem történt production deploy;
- nem indítottunk workert vagy schedulert;
- nem küldtünk e-mailt;
- nem írtunk production üzleti adatot és nem hoztunk létre leadet vagy Auth-felhasználót;
- nem indítottunk CI-t.

A production állapotot a Supabase migrációs naplója és a 2026-12-04-i read-only SQL-audit alapján dokumentáltuk. A migrációs naplóban szereplő `20261204104009` és a repository migrációs fájljának `20261203140000` verziója közötti eltérés külön nyomon követendő; további módosítás előtt egyeztetni kell a migrációs history-t.

## Kapcsolódó dokumentumok

- [README](../README.md)
- [JARVIS projektállapot](JARVIS_PROJECT_STATE.md)
- [Aktuális állapot és következő lépések](CURRENT_STATE_AND_NEXT_STEPS.md)
- [JARVIS fejlesztési napló](JARVIS_CURRENT_PROGRESS_2026-12-03.md)
- [Rendszerkézikönyv](JARVIS_CURRENT_SYSTEM_REFERENCE_2026-12-02.md)
- [Parancs- és kifejezéskalauz](JARVIS_COMMAND_GUIDE.md)
