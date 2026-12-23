<!-- SPDX-License-Identifier: GPL-3.0-or-later; © 2026 ArchEnergy s.r.o. -->
# Veřejná vydání

## 0.1 alfa 6 — 23. 12. 2026

Základ IngeTrazo **0.6.6** (předtím 0.6.4.2). Závěsy a otevírání dveří a oken,
procházka modelem, šablony projektů, nové Předvolby, tabulka BIM, sady výkresů,
hybridní pohledy, živé booleovské operace, úpravy terénu a export do SKP 2017.
Doplněno 841 českých textů. Zachovány ArchControl, tři CSV exporty, vlastní
rozložení a 114 ikon. Obsahuje opravu oken a dveří v CSV pro Energii z alfy 5.

Windows ZIP `EnergySketch-0.1-alfa6.zip` patří k tagu `v0.1.0-alfa.6`.
Rozbalte celou složku a spusťte `EnergySketch.exe`; zachovejte `_internal`.
Jde o alfa verzi. Rozsah ověření: PUBLICATION.md a přiložený VALIDATION.json.

## 0.1 alfa 5 — 23. 12. 2026

Oprava exportu **CSV Energie po zónách**: okna a dveře se zapisují jako
Plocha = skutečná plocha v m², Šířka = 1 a Výška = 1. Alfa 4 zapisovala plochu
do sloupce Šířka, který se při obvyklém nastavení importu do programu Energie
čte jako počet kusů. CSV s okny nebo dveřmi z alfy 4 proto vyexportujte znovu.
Opravena je i nápověda k importu výplní: šířka 2., počet 3. a výška 4. sloupec.
Ostatní konstrukce a další dva CSV exporty se nemění. Základ zůstává IngeTrazo 0.6.4.2.

Alfa 5 byla jen interní sestavení, veřejně nevyšla.

## 0.1 alfa 4 — 29. 11. 2026

Základ IngeTrazo **0.6.4.2**. Rychlejší výpočetní jádro Rust, dynamické
komponenty, upravitelná pole kopií, mračna bodů LAS/PLY/XYZ, výběr lasem,
kreslicí mřížka, panoramata a 360° export, výkaz modelu a export USD.
Opravený import složek hladin a průhlednosti barev ze SKP. Aktuální české
rozhraní, zachovaný ArchControl, tři CSV exporty, vlastní rozložení a 114 ikon.
MCP rozlišuje otevřené dokumenty, podporuje pojmenované nástroje a režim bez okna.

Windows ZIP `EnergySketch-0.1-alfa4.zip` patří k tagu `v0.1.0-alfa.4`.
Rozbalte celou složku a spusťte `EnergySketch.exe`; zachovejte `_internal`.
Jde o alfa verzi. Rozsah ověření: PUBLICATION.md a přiložený VALIDATION.json.

## 0.1 alfa 3 — 1. 11. 2026

Základ IngeTrazo 0.6.0: více projektů v kartách, samostatné okno výkresů,
nové třídění a filtry Prohlížeče, opravy otvorů ve stěnách a importů SKP/DAE.
Zachovány český profil, 114 vybraných ikon, rozložení a ArchControl.
Kapátko sleduje aktuální kartu, ASTRA LIVE se při změně projektu ihned odpojí.
Doplněno 108 českých textů.

Windows ZIP `EnergySketch-0.1-alfa3.zip` je příloha tagu `v0.1.0-alfa.3`.
Rozbalte jej celý a spusťte EnergySketch.exe; zachovejte `_internal`.
Odpovídající zdrojový kód nese stejný tag. Jde nadále o alfa verzi.
Omezení: velmi velké modely mohou být pomalé; upstream eviduje zbytkovou
plochu při přesném protlačení mírně vychýlených dveří a nepřesnosti kopírování
velké složité sítě pomocí Ctrl. Výsledky ověření jsou v PUBLICATION.md a
přiloženém VALIDATION.json; kontrolní součet v SHA256SUMS.txt.

## 0.1 alfa 2 — 28. 10. 2026

Základ IngeTrazo 0.5.11, nová práce s hladinami, doplněná čeština,
114 vybraných ikon a schválené výchozí rozložení. Stávající profily si ponechají
vlastní uložené uspořádání. ArchControl, import SKP, IGZ a CSV exporty zachovány.

Windows ZIP je přiložen k tagu `v0.1.0-alfa.2`. Rozbalte jej celý a spusťte
EnergySketch.exe. Zachovejte složku `_internal`. Instalační průvodce není potřeba.
Odpovídající zdrojový kód je dostupný pod stejným tagem. BUILD-MANIFEST.json
v balíčku uvádí veřejný zdrojový commit a kontrolní součty spustitelných souborů.
Jde o alfa verzi; známá omezení a rozsah kontrol uvádí PUBLICATION.md.

## 0.1 alfa — 19. 10. 2026

První veřejné vydání, základ IngeTrazo 0.5.8, české rozhraní a ArchControl.
Tag `v0.1.0-alfa` zůstává dostupný pro návrat ke starší verzi.

## Sestavení

Postup je v README.md. Balíček musí obsahovat LICENSE, AUTHORS, NOTICE,
licence závislostí a odkaz na odpovídající veřejné zdroje. Původní automatizace
IngeTrazo je archivována v docs/upstream-workflows/. Aktivní workflow EnergySketch
source checks ověřuje český katalog a syntetické testy ArchControlu a rozložení.
