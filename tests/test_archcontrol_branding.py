# SPDX-License-Identifier: GPL-3.0-or-later
# © 2026 ArchEnergy s.r.o.
"""Product labels and stable source keys across a deliberate language switch."""
from core import i18n


def test_new_upstream_libraries_use_the_energy_profile(monkeypatch, tmp_path):
    from core.archenergy import user_data_dir
    from core.autosave import _app_data_base
    from core.ai_discovery import registry_directory
    from core.component_categories import default_path
    from core.user_library import default_folder
    from core.windows_recent import APP_ID
    from formats.igmat import user_materials_dir
    monkeypatch.setenv('APPDATA', str(tmp_path / 'roaming'))
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'local'))
    monkeypatch.delenv('INGETRAZO_AI_REGISTRY', raising=False)
    monkeypatch.delenv('INGETRAZO_CATEGORIES_DB', raising=False)
    assert _app_data_base() == user_data_dir()
    assert user_materials_dir() == user_data_dir() / 'materials'
    assert default_path() == user_data_dir() / 'component_categories.sqlite'
    assert registry_directory().parent.name.lower() == 'energysketch'
    assert default_folder().parts[-2:] == ('EnergySketch', 'Components')
    assert APP_ID == 'EnergySketch.EnergySketch'


def test_product_branding_and_reverse_keys_in_all_shipped_languages():
    original = i18n.current_language()
    try:
        for language in i18n.available_languages():
            i18n.set_language(language)
            for source in ('About IngeTrazo','IngeTrazo document (*.igz)','Restart IngeTrazo to apply the new language.'):
                text = i18n.tr(source)
                assert 'EnergySketch' in text and 'IngeTrazo' not in text
                assert i18n.source_of(text)==source
            assert i18n.tr('https://github.com/ingelibre/ingetrazo')=='https://github.com/ingelibre/ingetrazo'
    finally:
        i18n.set_language(original)


def test_frozen_mcp_command_uses_the_distribution_name():
    from plugins.ai_bridge import mcp_command
    assert mcp_command('win32',frozen=True,executable=r'C:\EnergySketch\EnergySketch.exe',env={})==[r'C:\EnergySketch\EnergySketch-mcp.exe']


def test_frozen_headless_mcp_launches_the_gui_sibling(monkeypatch):
    import importlib.util
    from pathlib import Path
    import sys
    path = Path(__file__).resolve().parents[1] / 'scripts/ingetrazo_mcp.py'
    spec = importlib.util.spec_from_file_location('_energy_mcp_branding_test', path)
    server = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server)
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, 'executable', r'C:\EnergySketch\EnergySketch-mcp.exe')
    assert server._app_command() == [r'C:\EnergySketch\EnergySketch.exe']


def test_assistant_keeps_czech_fallback_without_forcing_it_on_foreign_requests():
    from plugins.ai_assistant import system_prompt
    assert 'čeština' in system_prompt('cs')
    assert 'English' in system_prompt('en')
    assert 'srozumitelně česky' not in system_prompt('en')


def test_packaging_keeps_approved_mix_and_windows_certificate_verifier():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    spec = (root / 'EnergySketch.spec').read_text(encoding='utf-8')
    assert "('plugins/energy_basic_tools', 'plugins/energy_basic_tools')" in spec
    assert "'PySide6.QtSvg'" in spec
    assert "'truststore'" in spec
