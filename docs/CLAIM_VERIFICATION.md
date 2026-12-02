# Bizonyítékellenőrzés és önkritikus állításkezelés

**Állapot:** első, read-only implementáció a feature branch-en.  
**Hatókör:** cégdosszié-tényállítások, fájdalompont-hipotézisek és lead-fit értékelések.

## Állításkategóriák

- **Tény:** a kutatási modell által tényként megjelölt, pontos Google-grounding URL-hez kötött állítás. Ez még nem jelent független igazolást.
- **Következtetés:** a lead-fit értékelés és annak indoklása.
- **Feltételezés:** a pain hypothesis; nem jelenhet meg bizonyított tényként.

## Mit ellenőriz a réteg?

- A forrás URL-je szerepel-e a provider által visszaadott grounding rekordok között.
- Elérhető-e cím és forráskivonat a grounding metaadatban.
- Hány különböző forrástartomány támasztja alá az állítást.
- A forrás kiadó-típusa: cég elsődleges forrása, nyilvános hatóság, akadémiai domain vagy egyelőre nem minősített harmadik fél.
- Hány külön, groundinggal ellenőrzött alátámasztó és ellentmondó forrás tartozik egy állításhoz.
- Az explicit ellentmondó URL-eket külön bizonyítéktípusként tárolja, és konfliktust jelez.
- Ismert-e a forrás publikációs dátuma.

## Fontos korlátok

A Google grounding URL és kivonat a forrás megtalálását igazolja, nem az állítás igazságát. A jelenlegi provider-adapter nem ad megbízható publikációs dátumot, ezért a kutatás/capture időpontját nem szabad a forrás megjelenési dátumaként feltüntetni. A kiadó-típus nem hitelességi pontszám. A szemantikus ellentmondásvizsgálatot a rendszer nem színleli: a kutatási modell által megjelölt, de exact grounding URL-lel ellenőrzött ellentmondó forrást konfliktusként jelöli, a tartalmi összevetést azonban emberi ellenőrzés nélkül nem tekinti lezártnak. Ha nincs ilyen strukturált forrás, az állapot `not_assessed`.

A rendszer nem generál mesterséges bizalmi százalékot, nem módosít lead-score-t, nem ír adatbázist, nem hív külső URL-t, nem indít workert és nem küld e-mailt. Hiányos bizonyíték esetén az állapot ezt nyíltan jelzi.

## Forráskivonatok kezelése

A dosszié a tényállításnál külön tárolja a groundingból érkező címet és snippetet. A központi `intelligence_evidence` indexbe csak a provider által ténylegesen visszaadott snippet kerülhet; a modell által megfogalmazott állítás nem használható saját forráskivonataként. A pain hypothesis modell által írt kivonatát a rendszer lecseréli a grounding snippetre, és ha ilyen nincs, a hipotézist nem emeli át a strukturált, bizonyítékhoz kötött dossziéba.

Ez tudatosan konzervatív viselkedés: egyes kutatási futásokban kevesebb tény vagy pain hypothesis jelenhet meg, de nem keletkezik hamis bizonyíték a modell saját szövegéből.
