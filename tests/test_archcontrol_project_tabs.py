# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 ArchEnergy s.r.o.
"""EnergySketch extensions follow the active 0.6.0 document without cross-talk."""
import pytest
from PySide6.QtWidgets import QApplication
from views.extension_api import ExtensionApp
from plugins.archcontrol.adapter import PanelService, live_controller


@pytest.fixture
def window():
    from views.main_window import MainWindow
    win = MainWindow(defer_extensions=True)
    yield win
    for doc in win.documents():
        doc.saved_content = doc.viewport.scene.content_version
    win.close()


def test_eyedropper_follows_existing_and_future_tabs_and_ignores_background(window):
    first = window.active_document()
    second = window._new_document()
    app = ExtensionApp(window, "archcontrol")
    sampled = []
    app.on_material_sampled(lambda name: sampled.append((app.scene, name)))
    first.viewport.materialSampled.emit("background")
    second.viewport.materialSampled.emit("second")
    third = window._new_document()
    second.viewport.materialSampled.emit("background")
    third.viewport.materialSampled.emit("third")
    window.activate_document(first)
    first.viewport.materialSampled.emit("first")
    assert sampled == [(second.viewport.scene, "second"),
                       (third.viewport.scene, "third"),
                       (first.viewport.scene, "first")]


def paired_controller(window):
    app = ExtensionApp(window, "archcontrol")
    controller = live_controller(PanelService(app))
    app.on_document_changed(controller.on_change)
    app.on_document_closed(controller.on_close)
    controller.session.connect("http://localhost:1234", "TEST-CODE", "First")
    request = controller.session.next_request(lambda: {})
    controller._scene = app.scene
    controller._document_data = app.scene.plugin_data
    controller._source = controller.source(app.scene)
    controller._version = app.scene.content_version
    return controller, request


def test_switch_invalidates_live_pairing_before_the_next_timer_and_late_reply(window):
    controller, request = paired_controller(window)
    window._new_document()
    assert controller._scene is None
    assert not controller.session.connecting
    assert "Dokument se změnil" in controller.session.status
    assert not controller.session.complete(request, 200, {
        "token": "1" * 64, "projectId": "test", "connectionId": "old"})
    assert controller.session._token is None
    controller.shutdown()


def test_closing_the_connected_project_drops_live_scene_reference(window):
    controller, request = paired_controller(window)
    first = window.active_document()
    assert window.close_document(first)
    assert controller._scene is None
    assert controller._document_data is None
    assert controller.session.pending is None
    assert not controller.session.connecting
    controller.shutdown()


def test_new_energy_profile_defaults_to_czech_but_explicit_system_is_resolved(
        tmp_path, monkeypatch):
    import main
    from core import i18n
    from PySide6.QtCore import QSettings
    settings = QSettings(str(tmp_path / "language.ini"), QSettings.IniFormat)
    monkeypatch.setattr(main, "QSettings", lambda: settings)
    monkeypatch.setattr(main, "_install_qt_translator", lambda lang: None)
    resolve = i18n.resolve_language
    monkeypatch.setattr(i18n, "resolve_language",
                        lambda choice: "de" if choice == i18n.SYSTEM else resolve(choice))
    app = QApplication.instance()
    previous = app.property("energysketch_profile")
    language = i18n.current_language()
    try:
        app.setProperty("energysketch_profile", True)
        main._init_language()
        assert i18n.current_language() == "cs"
        settings.setValue("language", i18n.SYSTEM)
        main._init_language()
        assert i18n.current_language() == "de"
    finally:
        app.setProperty("energysketch_profile", previous)
        i18n.set_language(language)
