# R4SixStylesLib - seria 2: pełna biblioteka części w 6 stylach (eksperyment artystyczny)

**Status:** propozycja do przeglądu artystycznego. Nic nie jest podpięte pod grę: prefaby, mechanika, balans, parametry części
i publikacja pozostają bez zmian i do osobnej decyzji. Wszystko leży w tym jednym katalogu, na gałęzi `art/r4-six-styles-s1`
(PR #1305, draft). Biblioteki źródłowe (`R4Blocks`, `R4ConnectorRods1182`, `R4Weapons938`, `R4Movement940`, `R4Wheels`,
`R4ModulesSleek1x1`) i seria 1 (`R4SixStyles1`) są nietknięte.

Style w stałej kolejności: 01 Clean Futuristic, 02 Brutal Industrial, 03 Arcade Low-Poly, 04 Gritty Industrial, 05 Comic Outline,
06 R41 Modular Tech. Żaden styl nie jest wybrany ani łączony z innym.

## Stan (04.12.2026)

**148 realnych typów części × 6 stylów = 888 modeli, wszystkie z wynikiem `BLENDER_PASS` w QA źródłowym** (siatka, wymiary,
komórki, porty i łaty kontaktu, osie i pivoty, przemiatanie animacji, topologia, UV, eksport + ponowny import FBX/GLB, budżety trójkątów).
Unity nie było uruchamiane (`UNITY_NOT_RUN`). Do tego: 8 pojazdów demonstracyjnych × 6 stylów (48 złożeń, wszystkie PASS),
test montażu 51 bloków × 6 stylów, tiery T1/T2/T3 (zestawy materiałów) i eksperymentalny zestaw otoczenia P7 (12 elementów × 6 stylów).

| kategoria | typów | 01 CleanFuturistic | 02 BrutalIndustrial | 03 ArcadeLowPoly | 04 GrittyIndustrial | 05 ComicOutline | 06 R41ModularTech |
|---|---|---|---|---|---|---|---|
| P0_block | 30 | 30/30 | 30/30 | 30/30 | 30/30 | 30/30 | 30/30 |
| P0_connector | 20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| P1_weapon | 8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| P2_movement | 11 | 11/11 | 11/11 | 11/11 | 11/11 | 11/11 | 11/11 |
| P2_wheel | 12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| P3_module | 46 | 46/46 | 46/46 | 46/46 | 46/46 | 46/46 | 46/46 |
| P4_deployer | 15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| P4_trap | 6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| **razem** | **148** | **148/148 (100%)** | **148/148 (100%)** | **148/148 (100%)** | **148/148 (100%)** | **148/148 (100%)** | **148/148 (100%)** |

Styl 06 = R41 Modular Tech: klocki przebudowane bez sprzęgów na ścianach, moduły i pułapki zbudowane w słowniku R41 tym samym
zestawem, a łączniki, bronie, napęd i koła to **zaakceptowane oryginały R41** (biblioteki źródłowe, bez zmian i bez kopii tutaj).


## Jak to jest zbudowane: warstwa stylu nad istniejącymi skryptami

Nie pisałem nowych odpowiedników narzędzi. Każda kategoria jest budowana **tym samym skryptem, który zbudował zaakceptowany
oryginał** (te same wymiary, komórki, porty, węzły, pivoty, klipy animacji, kolidery, QA i eksport). Styl wchodzi jako warstwa:

| kategoria | skrypt źródłowy (bez zmian) | jak wchodzi styl |
|---|---|---|
| klocki (30) | `R4Blocks/scripts/build_blocks.py` #963 | kopia `r4lib.py` + `scripts/s7layer.py` (paleta, prymitywy), `scripts/s7face.py` (język ścian) |
| łączniki (20) | `R4ConnectorRods1182/scripts/build_connectors.py` #1182 | jw. |
| bronie (8) | `R4Weapons938/scripts/build_*.py` #939 | `s7layer.py` + `s7qa.py` (kontur 05, lżejsze rendery QA) |
| napęd (11) | `R4Movement940/scripts/build_*.py` #941 | jw. |
| koła (12) | `R4Wheels/scripts/build_wheelvar.py` | jw. |
| moduły i pułapki (67) | `R4ModulesSleek1x1/scripts/modules.py` + `build_modules.py` | `scripts/s7mkit.py` podstawiony jako `mkit.py` (to samo API), materiały stylu w `s7modpatch.py` |

Kopie skryptów powstają w folderze roboczym (`s7setup.py`), z zapisem każdej łatki tekstowej i liczbą trafień. Oryginały się nie zmieniają.

Warstwa stylu zmienia tylko to, co nie dotyka funkcji: geometria może się wyłącznie **zmniejszyć** względem prymitywu źródłowego
(fazy, wielokąty wpisane), więc każdy luz, zasięg obrotu i linia strzału pozostaje ważny. Wyjątek z tej reguły zrobiłem świadomie
dla 03: wycinaki (otwory) i pierścienie zachowują liczbę ścian źródła, bo wielokąt wpisany zmniejszyłby otwór.

## Język konstrukcyjny stylów

| | 01 Clean | 02 Brutal | 03 Arcade | 04 Gritty | 05 Comic | 06 R41 |
|---|---|---|---|---|---|---|
| krawędź | zaokrąglona, 2 segmenty na dużych bryłach | szeroka faza 1,55×, jasna obrobiona krawędź | szeroka faza 1,6×, granatowa | faza źródłowa, goła stal (wytarcie) | zaokrąglona 1,2×, tusz | źródło |
| fasety | źródło | źródło | wielokąty o połowie ścian, płaskie cieniowanie | źródło | źródło | źródło |
| ściany | cienki szew V z fazowanymi narożnikami, granatowy pasek z jarzącą szczeliną | głęboka rama, śruby w gniazdach, pomarańczowy znak | jasna ramka kafla (inkrustacja płaska) | wymienione płyty w innych kolorach, spaw, pas nitów, łata | linia tuszu + kreskowanie w rogu | szwy źródła |
| śruby | płaskie kapsle | podkładka + łeb 6-kątny | pękate kołki | mieszane: śruby, nity, brakujące | okrągłe nity | źródło |
| paleta | biel, grafit, srebro, granat, cyjan | grafit metaliczny, stal, pomarańcz BHP, żółty | turkus, żółty, granat, niebieski, limonka | czerwony tlenek, oliwka, podkład, goła stal, mało rdzy | pomarańcz, żółty, granat, fiolet, tusz | zablokowana paleta R41 |
| kontur | - | - | - | - | odwrócona powłoka 10 mm jako osobne obiekty `*_Outline` | - |

Zwykłe klocki konstrukcyjne nie mają okrągłych sprzęgów na ścianach (decyzja właściciela z 25.11): porty zostają logiczne
(`Port_*`, test kontaktu), a ściany niosą tylko język paneli stylu. Łączniki zachowują znak sprzęgu, bo pokazuje miejsce montażu.

## Kontrakt: co jest zachowane w każdym stylu

- **Wymiary i siatka:** komórka 0,55 m, klocek 0,52 m, ściany kontaktowe na ±0,26 m, połówki do −0,015 m. Testy z oryginału:
  geometria w zadeklarowanych komórkach, test łaty kontaktu dla każdego portu (≥ 80 % płasko dla pełnego, ≥ 65 % dla częściowego,
  zero wystających punktów), topologia (rozmaitość, brak krawędzi brzegowych i zerowych ścian), UV, eksport i ponowny import FBX/GLB.
- **Węzły i animacja:** te same nazwy węzłów, hierarchia, pivoty, ograniczenia obrotu, klipy (zakresy klatek) i empties
  (`Socket_Mount*`, `Port_*`, `Muzzle*`, `GroundProbe`, `Wheel_Axle`, `Thruster_Nozzle`, `FX_*`, `Deploy_Out`). QA broni i napędu
  z oryginału liczy dodatkowo: przemiatanie celowania (kolizje), własną komórkę, linię strzału, kolizje klipów animacji,
  kontakt z ziemią, ponowny import FBX klatka po klatce.
- **Mechanika, balans, prefaby:** bez zmian - to są tylko pliki artystyczne w folderze eksperymentalnym.

## Materiały

Jeden wspólny zestaw materiałów na styl, bez tekstur: `S<n>_<strefa>` (np. `S2_base`, `S2_team`, `S2_glow`). Strefa `team` to
jedyne miejsce na kolor drużyny (jak `TeamColor_Red` w R41). Styl 06 używa zablokowanych nazw R41 (`Armor_Dark`, `Armor_Gunmetal`,
`Armor_Plate_Light`, `Steel_Light`, `TeamColor_Red`, `Hazard_Yellow`, `Energy_Hot`), żeby był zgodny z oryginałami.
Moduły dostają po jednym materiale jarzenia na kolor funkcji (`S<n>_glow_amber`, `_green`, …): energia = bursztyn, naprawa = zieleń,
tarcze = cyjan, obrona = czerwień - ta sama funkcja świeci tym samym kolorem we wszystkich stylach.
Kontur 05 to materiał `S5_outline` z wyłączonymi tylnymi ścianami na osobnych obiektach `*_Outline` (dzieci swoich węzłów).
W Unity można go zastąpić shaderem konturu - wtedy obiekty `*_Outline` się pomija. Cel shading to shader w Unity (nie robione).

## Gotowość do integracji

- Wszystkie modele: **UNITY_NOT_RUN** - Unity nie było dostępne. FBX ma ustawienia ścieżki projektu (−Z forward, Y up,
  `FBX_SCALE_UNITS`, `bake_space_transform=False`), GLB służy do podglądu.
- Klocki, łączniki, bronie, napęd, koła: **gotowe do testu importu** - kontrakt identyczny ze źródłem, które ma swój raport wdrożeniowy
  (`R4Blocks/CODEX_INTEGRATION.md`). Aktywne prefaby nie są podmieniane.
- Moduły i pułapki: interfejs (porty, mocowanie, klipy) to **PROPOSAL** - tak jak w bibliotece źródłowej.
- Kontur 05, tiery, zestaw otoczenia: **PROPOSAL / koncepcja**.


## Pojazdy demonstracyjne (P6)

Ten sam układ (rodzaje części, komórki, obroty) w każdym stylu, złożony z wyeksportowanych GLB biblioteki metodą zatwierdzonego
`R4Blocks/scripts/compat_assembly.py`: każda para `Port_*`/`Socket_*` 30 mm i współosiowo, każda broń / moduł / napęd na sparowanym
porcie, brak nakładania się części, wszystkie części z kontaktem z ziemią na jednej płaszczyźnie. Układy: `scripts/layouts/V*.json`,
złożenie: `scripts/s7vehicle.py` (plik `.blend` pojazdu odtwarza się tym skryptem; nie trzymam go w repo, bo to tylko import GLB).

| pojazd | s1 | s2 | s3 | s4 | s5 | s6 |
|---|---|---|---|---|---|---|
| V1_Starter | PASS (18 cz., 28 par, 66k tri) | PASS (18 cz., 28 par, 80k tri) | PASS (18 cz., 28 par, 57k tri) | PASS (18 cz., 28 par, 72k tri) | PASS (18 cz., 28 par, 66k tri) | PASS (18 cz., 28 par, 68k tri) |
| V2_Scout | PASS (15 cz., 23 par, 56k tri) | PASS (15 cz., 23 par, 63k tri) | PASS (15 cz., 23 par, 49k tri) | PASS (15 cz., 23 par, 58k tri) | PASS (15 cz., 23 par, 56k tri) | PASS (15 cz., 23 par, 52k tri) |
| V3_FastCombat | PASS (23 cz., 37 par, 91k tri) | PASS (23 cz., 37 par, 107k tri) | PASS (23 cz., 37 par, 80k tri) | PASS (23 cz., 37 par, 97k tri) | PASS (23 cz., 37 par, 87k tri) | PASS (23 cz., 37 par, 80k tri) |
| V4_HeavyArmoured | PASS (36 cz., 72 par, 169k tri) | PASS (36 cz., 72 par, 207k tri) | PASS (36 cz., 72 par, 152k tri) | PASS (36 cz., 72 par, 192k tri) | PASS (36 cz., 72 par, 165k tri) | PASS (36 cz., 72 par, 157k tri) |
| V5_Artillery | PASS (22 cz., 35 par, 77k tri) | PASS (22 cz., 35 par, 93k tri) | PASS (22 cz., 35 par, 66k tri) | PASS (22 cz., 35 par, 85k tri) | PASS (22 cz., 35 par, 72k tri) | PASS (22 cz., 35 par, 67k tri) |
| V6_DroneUser | PASS (19 cz., 31 par, 71k tri) | PASS (19 cz., 31 par, 81k tri) | PASS (19 cz., 31 par, 57k tri) | PASS (19 cz., 31 par, 75k tri) | PASS (19 cz., 31 par, 72k tri) | PASS (19 cz., 31 par, 59k tri) |
| V7_TurretUser | PASS (20 cz., 32 par, 79k tri) | PASS (20 cz., 32 par, 92k tri) | PASS (20 cz., 32 par, 68k tri) | PASS (20 cz., 32 par, 86k tri) | PASS (20 cz., 32 par, 76k tri) | PASS (20 cz., 32 par, 70k tri) |
| V8_Boss | PASS (57 cz., 131 par, 254k tri) | PASS (57 cz., 131 par, 308k tri) | PASS (57 cz., 131 par, 219k tri) | PASS (57 cz., 131 par, 282k tri) | PASS (57 cz., 131 par, 244k tri) | PASS (57 cz., 131 par, 229k tri) |

Test montażu P0 (`assembly/`, `scripts/s7wall.py` + `scripts/layouts/lay_wall_t.json`): 51 bloków, 83 pary portów, 0 kolizji:

| styl | wynik | części | pary portów | kolizje | trójkąty |
|---|---|---|---|---|---|
| styl | wynik | części | pary portów | kolizje | trójkąty |
|---|---|---|---|---|---|
| s1 | PASS | 51 | 83 | 0 | 44906 |
| s2 | PASS | 51 | 83 | 0 | 106290 |
| s3 | PASS | 51 | 83 | 0 | 37932 |
| s4 | PASS | 51 | 83 | 0 | 85086 |
| s5 | PASS | 51 | 83 | 0 | 40380 |
| s6 | PASS | 51 | 83 | 0 | 30774 |


## Tiery (P5) i zestaw otoczenia (P7)

- **Tiery T1/T2/T3** (`tiers/`, `scripts/s7tiers.py`): tier nie zmienia geometrii, węzłów, pivotów ani wymiarów - to zestaw materiałów
  na tych samych siatkach (T2 „podświetlone szwy”, T3 = T2 + wykończenie premium i mocniejsze jarzenie). Koncepcja, **PROPOSAL**.
- **Zestaw otoczenia P7** (`<styl>/env/`, receptury `scripts/s7envkit.py`): 12 elementów bazy przemysłowej (podłoga, ściany, narożnik,
  rampa, platforma, kolumna, bariera, brama, skrzynia, zbiornik, rurociąg, maszt oświetleniowy), na siatce 0,55 m, bez portów i bez
  mechaniki. Eksperyment, poza katalogiem części gry.

## Plansze (P8)

`boards/`: każda kategoria × 6 stylów (`board_P*`), atlas każdego stylu (`atlas_style_*`), każdy pojazd w 6 stylach
(`vehicle_V*`), wszystkie pojazdy w widokach 3/4, rozgrywki i zbliżenia (`vehicles_all_*`), test montażu, tiery, otoczenie
oraz „przed/po” (pierwsza kolumna plansz klocków i modułów = źródło). W jednej planszy: ta sama kamera, światło, tło i skala.
Rendery „artystyczne” (EEVEE hero) leżą osobno w `renders/` każdej części.

## QA i poprawki tej rundy

- Reguła właściciela (25.11 i 04.12): **zwykłe klocki bez okrągłych sprzęgów na ścianach**, także bez kontrastowego kapsla na kopule
  i stożku (`boards/board_P0_blocks_no_couplings.jpg`). Porty zostają logiczne (`Port_*`, test kontaktu).
- Szwy ścian 04 (spaw) i 01 (ośmiokątny szew), ramki łączników: jeden zamknięty wycinak zamiast czterech / ośmiu pasków
  (stykające się końce pasków zostawiały zdegenerowane ściany i mikrodziury).
- Węzły dźwigarów 02/03: źródłowa faza 22 mm (po skalowaniu stylu faza prawie pokrywała się z ciemnymi listwami krawędzi).
- Sprzęgi łączników: liczby segmentów dobrane do budżetów trójkątów (pręty 14k, dźwigary 22k), pierścień wkładki 05 bez wspólnej
  ściany z linią tuszu.
- Warstwa boolowska: wynik oceniany po triangulacji (szczeliny T), w razie potrzeby solver MANIFOLD, bezpieczna triangulacja,
  domknięcie mikrodziur; napęd 01: dwusegmentowe zaokrąglenia tylko na dużych obudowach (budżet gąsienicy 32k).
- Moduły (`s7mkit.py`): panele i śruby tylko wewnątrz ścian (wcześniej wychodziły poza obrys 1×1×1), rowki omijają łatę kontaktu,
  cienkie płyty bez wgłębień, krzyż naprawy bez zdegenerowanych trójkątów, LOD1 03 bez podwójnej redukcji (łata kontaktu),
  prefiks `R4X_` także dla modułów grupy E (zgodnie z `gen_mesh_source.py`).
- Pliki `.blend`: ścieżki maszyny budującej usunięte (także w plikach skompresowanych zstd, `scripts/s7scrub.py`).

## Układ katalogu

```
<styl>/blocks|connectors|weapons|movement|wheels|modules|env/<ID>/   FBX (Unity), GLB (podgląd), LOD1, kolidery, .blend, *_QA.json, manifesty, renders/
boards/  vehicles/  assembly/  tiers/  inventory/ (parts_matrix.json/.csv, tables.md, summary_numbers.json)  scripts/ (+ layouts/)
```

Odtworzenie: `scripts/s7setup.py` (kopie skryptów źródłowych z warstwą stylu) → skrypty budujące każdej biblioteki →
`s7prep.py` / `s7collect.py` → `s7board.py`, `s7vehicle.py`, `s7wall.py`, `s7tiers.py` → `s7sheets.py`. Kolejka zadań Blendera: `s7queue.py`.

