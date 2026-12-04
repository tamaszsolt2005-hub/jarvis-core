# Claude UI-prototípus – JARVIS integráció

**Dátum:** 2026-12-04  
**Forrás:** a felhasználó által feltöltött `jarvis-ui-prototype.zip` (`ui-prototype/README.md`, `ui-prototype/index.html`).  
**Cél:** a prototípus vizuális nyelvének és navigációs koncepciójának átemelése a meglévő Streamlit alkalmazásba, a meglévő backend és biztonsági folyamatok megőrzésével.

## A forrásprototípus tartalma

A prototípus önálló, build nélküli HTML-felület, sötét/világos megjelenéssel és a következő nézetekkel: Áttekintés, Chat, Leadkezelő, Cégkutatás, Opportunity Center, Ügyfélkapcsolatok, E-mail központ, Feladatok, Analitika, Kutatási műveletek, Audit napló, Beállítások és Design rendszer. A prototípus README-je kifejezetten jelzi, hogy mintaadatokat használ, nincs backend-kötése, és nem módosítja a meglévő `dashboard.py` alkalmazást.

A prototípus bizonyíték-nyelve három kategóriát különít el:

- forrásolt tény – kék;
- hipotézis – borostyán, szaggatott jelöléssel;
- AI-javaslat – lila.

## Beépített változások

### Megjelenés és téma

A központi `jarvis_visual_system.py` stílusrendszer bővült a prototípushoz igazított, szemantikus színváltozókkal:

- `--j-fact`: forrásolt tény;
- `--j-hypothesis`: hipotézis;
- `--j-ai`: AI-javaslat.

A meglévő sötét téma maradt az alapértelmezett. A bejelentkezett munkaterület oldalsávjába téma-váltó került; a választás a Streamlit-munkamenetben tárolódik, és a világos téma külön, világos háttér-, felület-, szöveg- és állapotszíneket használ. A meglévő reszponzív és reduced-motion szabályok megmaradtak.

### Bizonyítékok vizuális jelölése

A cégkutatási dosszié kiemelt ténykártyái `data-evidence-kind="fact"` jelölést és „Forrásolt tény” címkét kaptak. Az üzleti igényhipotézisek külön „Hipotézis · ellenőrzendő” jelölést kapnak, szaggatott borostyán kerettel. A strukturált illeszkedési értékelés indoklása külön lila „AI-javaslat · ellenőrzendő következtetés” kártyán jelenik meg. Az AI-javaslat továbbra sem forrásolt tény; a prototípus demóadataiból nem hoztunk létre új, nem létező üzleti tartalmat.

### Meglévő JARVIS oldalakhoz illesztés

A prototípus képernyői a már meglévő Streamlit oldalakhoz illeszkednek, nem különálló statikus HTML-oldalként kerülnek be:

| Prototípus-nézet | Meglévő JARVIS modul |
|---|---|
| Áttekintés | `jarvis_home_dashboard.py` |
| Chat | `dashboard.py` chat-folyamata |
| Leadkezelő | `lead_review_dashboard.py` |
| Cégkutatás | `dashboard.py` cégkutatási előzmények és kutatási műveletek |
| Opportunity Center | `dashboard.py` Opportunity Center |
| Ügyfélkapcsolatok | `lead_customer_dashboard.py` |
| E-mail központ | `lead_email_dashboard.py` |
| Feladatok | `dashboard.py` feladatnézete |
| Analitika | `jarvis_analytics.py` |
| Kutatási műveletek | `company_research_ops_dashboard.py` |
| Audit napló | `audit_access.py`-t használó auditnézet |
| Beállítások | `dashboard.py` beállítási nézete |
| Design rendszer | közös `jarvis_visual_system.py`; nincs külön demóoldal szükségképpen |

## Amit szándékosan nem másoltunk át

- A prototípusban szereplő fiktív cégek, pontszámok, forrás URL-ek, költségek és státuszok nem kerültek az adatbázisba vagy a felület valós adatai közé.
- A prototípus `data-toast` és `onclick` demó-kezelői nem lettek valódi jóváhagyási, kutatásindítási vagy e-mail-műveletekké alakítva.
- A prototípusban megjelenő lead-jóváhagyás, kutatási worker folytatás és e-mail-jóváhagyás nem helyettesíti a JARVIS meglévő Auth-, RLS-, actor/principal-, approval- és auditfolyamatait.
- A kimenő e-mail továbbra is a meglévő szerveroldali biztonsági kapcsolóktól és külön jóváhagyási folyamattól függ; a UI téma nem változtat ezen.
- Nem adtunk hozzá új backend-végpontot, adatbázis-táblát vagy migrációt.

## Érintett kód és ellenőrzés

- `jarvis_visual_system.py` – téma-választás, szemantikus bizonyítékszínek és kártyastílusok.
- `dashboard.py` – oldalsáv téma-kapcsolója, forrásolt tény és hipotézis címkézése.
- `tests/test_jarvis_visual_system.py` – téma-injektálási és bizonyítékstílus-regressziós tesztek.

A teszteket és CI-t ebben a körben nem futtattuk. A változtatások kódoldali commitok a GitHub `main` ágán; production deploy nem történt.

## Biztonsági és adatkezelési határ

A UI-integráció nem módosítja az Auth-modellt, RLS-t, `auth.uid()`-alapú identitás-kötést, approval tokent, auditot vagy service-role elkülönítést. A prototípus mintaadatai nem kerülnek megjelenítésre a valós Supabase-adatok helyett. A meglévő oldalak saját olvasási és jóváhagyási logikája marad az igazság forrása.
