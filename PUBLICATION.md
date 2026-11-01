<!-- SPDX-License-Identifier: GPL-3.0-or-later; © 2026 ArchEnergy s.r.o. -->
# Ověření vydání 0.1 alfa 3

Základ IngeTrazo v0.6.0, Windows, Python 3.12. Původní zdroje byly sloučeny
se zachováním úprav EnergySketch. Pět konfliktů zasáhlo spuštění, hlavní okno,
rozhraní rozšíření a AI; kombinují nové projektové karty s českým profilem,
brandingem, modelovacími instrukcemi a kapátkem pro všechny karty.

Český katalog má 3326 požadovaných a 3328 přeložených položek, bez strukturálních
chyb. Přesné výsledky regresí změněných částí upstreamu, ArchControlu, projektových
karet a skutečného Windows sestavení uvádí **VALIDATION.json přiložený k vydání**.
Samotná kontrola překladu nenahrazuje jazykovou revizi a úspěch vybraných regresí
neznamená úspěch celé upstream sady.

Nativní jádro pochází z nezměněného oficiálního archivu IngeTrazo v0.6.0,
jehož SHA-256 kontroluje scripts/archenergy_fetch_native.py. Zdroje jádra jsou
v rust/ingetrazo_core. BUILD-MANIFEST.json v balíčku uvádí odpovídající veřejný
zdrojový commit a součty distribuovaných souborů.

Zákaznické modely, exporty, interní historie, tajné údaje ani lokální diagnostické
protokoly se nepublikují. Kontroly běží v samostatných dočasných profilech.
Vstupní modely a otevřené uživatelské dokumenty zůstávají beze změny.

Jde o **alfa verzi**. Známá omezení modelování a praktický návod uvádí
ARCHENERGY.md a RELEASES.md. Kontrolujte vlastní model a získané výměry.
