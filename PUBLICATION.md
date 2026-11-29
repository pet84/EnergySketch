<!-- SPDX-License-Identifier: GPL-3.0-or-later; © 2026 ArchEnergy s.r.o. -->
# Ověření vydání 0.1 alfa 4

Základ IngeTrazo **v0.6.4.2**, Windows x64, Python 3.12 / Qt 6.11.2.
Sloučení zachovává český profil, ArchControl, vlastní rozložení a 114 zvolených ikon.
Nativní jádro pochází z nezměněného oficiálního Windows archivu 0.6.4.2;
SHA-256 ověřuje `scripts/archenergy_fetch_native.py`. Odpovídající Rust zdroje
jsou v `rust/ingetrazo_core` a veřejný zdrojový snímek je pod tagem vydání.

Český katalog obsahuje 4783 položek pro 4767 požadovaných klíčů. Kontrola klíčů,
placeholderů a odřádkování prošla. Sada zahrnuje syntetické testy ArchControlu,
rozložení, ikon, AI/MCP a vybrané nové testy dynamických komponent, polí kopií,
mračen bodů, proměnných, nativního výpočetního jádra a ukládání IGZ.
Skutečné Windows sestavení se ověřuje také otevřením modelu, porovnáním tří CSV
před/po IGZ, vykreslením OpenGL, načtením ikon a přibaleným MCP serverem.
Přesné výsledky a rozsah uvádí `VALIDATION.json` přiložený k vydání.
Úplná upstream sada nebyla v rámci této aktualizace spuštěna.

Při porovnávání 28 kontrolních importů se sledují jména materiálů a komponent
a kontrolní součty vstupů; metadata mají další nezávislé referenční kontroly.
Zákaznické modely, jejich exporty, snímky, lokální protokoly ani přístupové údaje
nejsou součástí veřejných zdrojů a balíčku. Kontroly používají oddělené profily.

Jde o **alfa verzi**. Výsledné výměry a vlastní model vždy zkontrolujte.
Živé napojení na produkční APP se při vydání nepřipojovalo.
