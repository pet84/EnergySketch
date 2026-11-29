# SPDX-License-Identifier: GPL-3.0-or-later
# © 2026 ArchEnergy s.r.o.
"""Compatibility with ArchControl 1.6.19: roles without a construction."""
from dataclasses import replace
import json

import pytest

from plugins.archcontrol.core import FaceRecord, collect_rows, parse_material_name
from plugins.archcontrol.exports import complex_csv, energy_csv, renovacni_pas_csv
from plugins.archcontrol.materials import TYPES, build_name, next_free_number
from plugins.archcontrol.materials_ui import MaterialDialog, MaterialPalette
from plugins.archcontrol.zones import zone_report
from plugins.archcontrol.adapter import face_handles
from tests.test_archcontrol_materials import setup_scene, draft


ROLES = [
    ("AB", "Adiabatická hranice", "#b464dc", .5),
    ("ZR", "Zrcadlo", "#38bdf8", .35),
    ("VN", "Vnitřní plocha", "#aab4bb", .18),
]


@pytest.mark.parametrize("typ,description,color,alpha", ROLES)
def test_role_form_save_edit_palette_undo_and_library(tmp_path, typ, description, color, alpha):
    scene, history, service, face = setup_scene()
    dialog = MaterialDialog(service)
    dialog.typ.setCurrentIndex(dialog.typ.findData("OD"))
    dialog.u.setText("0.9")
    dialog.g.setText("0.5")
    dialog.glazing.setCurrentText("S3")
    dialog.typ.setCurrentIndex(dialog.typ.findData(typ))
    assert not dialog.u.isEnabled() and not dialog.g.isEnabled()
    assert not dialog.glazing.isEnabled()
    assert all(not c.isEnabled() for c in dialog.rp.values())
    assert dialog.variant.isEnabled() == (typ != "AB")
    assert dialog.color == color and description in dialog.info.text()
    dialog.description.setText(description)
    dialog.apply.setChecked(True)
    name = service.save_material(draft(typ=typ, cislo="1", var="V1", popis=description,
                                       color=color, apply=True), pids=[pid for pid, _, _ in face_handles(scene)])
    expected = f"{typ}-1-" + ("" if typ == "AB" else "V1-") + description
    assert name == expected
    parsed = parse_material_name(name)
    assert parsed["typ"] == typ and all(parsed[k] == "" for k in ("u", "g", "sklo", "un"))
    assert face.attrs["mat"] == name and face.attrs["opacity"] == alpha
    assert scene.materials[name].opacity == alpha
    assert "ArchControl_RP" not in scene.plugin_data["archcontrol"]["material_dictionaries"][name]
    assert next_free_number(scene.materials, typ) == 2
    palette = MaterialPalette(service)
    palette.filter.setText(typ)
    assert palette.table.rowCount() == 1 and palette.table.item(0, 1).text() == typ
    edited = MaterialDialog(service, next(r for r in service.materials() if r["name"] == name))
    assert edited.color == color and all(not c.isEnabled() for c in edited.rp.values())
    edited.rp["lze_zateplit"].setCurrentIndex(edited.rp["lze_zateplit"].findData("Ne"))
    edited.typ.setCurrentIndex(edited.typ.findData("SO"))
    assert edited.u.isEnabled() and edited.rp["kategorie"].isEnabled()
    assert not edited.rp["etapa"].isEnabled() and not edited.rp["klient"].isEnabled()
    duplicate = service.duplicate_material(name)
    assert duplicate.startswith(f"{typ}-2-") and scene.materials[duplicate].opacity == alpha
    assert history.undo() and duplicate not in scene.materials
    path = tmp_path / "roles.json"
    # A custom opacity must survive the same JSON library as Ruby 1.6.19.
    scene.materials[name].opacity = .22
    service.export_library(path)
    assert next(i for i in json.loads(path.read_bytes()) if i["name"] == name)["alpha"] == .22
    scene.materials.pop(name)
    service.import_library(path)
    assert scene.materials[name].opacity == .22
    path.write_text(json.dumps([{"name": name, "color": [1, 2, 3]}]), encoding="utf-8")
    service.import_library(path)
    assert scene.materials[name].opacity == alpha and face.attrs["opacity"] == alpha
    assert history.undo() and scene.materials[name].opacity == .22
    for widget in (palette, dialog, edited):
        widget.close()


def test_mixed_and_role_only_zones_and_all_csv():
    assert [t[0] for t in TYPES][23:26] == ["ZR", "VN", "EP"]
    triangle = (((0., 0., 0.), (2., 0., 0.), (0., 1., 0.)),)
    wall = FaceRecord("wall", triangle, (0, 0, 1), "SO-1-V1-U0.30-Stěna", zone="Zóna 1", parent_name="Zóna 1")
    faces = [wall]
    for i, name in enumerate(("ZR-1-V1-Zrcadlo", "VN-1-V1-Vnitřní plocha", "AB-2-Vnitřní plocha – mimo výpočet")):
        faces.append(replace(wall, pid=str(i), material=name))
    faces.append(replace(faces[1], pid="role-only", zone="Zóna 2", parent_name="Zóna 2"))
    collected = collect_rows(faces, 0)
    assert len(collected["rows"]) == 5
    assert collected["reports"]["envelope"] == {"Zóna 1": 1.}
    assert collected["reports"]["ab"] == {"Zóna 1": 3., "Zóna 2": 1.}
    assert collect_rows(faces, 0, include_rows=False)["reports"] == collected["reports"]
    reports = zone_report(collected["reports"], [])
    assert [(r["m2"], r["m2ab"], r["m2net"]) for r in reports] == [(4., 3., 1.), (1., 1., 0.)]
    assert energy_csv(collected["rows"]) == energy_csv(collect_rows([wall], 0)["rows"])
    assert all(code.encode() in complex_csv(collected["rows"]) for code in ("ZR", "VN", "AB"))
    stale = {f.material: {"kategorie": "steny", "typ": "Stěna vnější"} for f in faces}
    assert renovacni_pas_csv(faces, 0, stale) == renovacni_pas_csv([wall], 0, stale)
    assert parse_material_name(faces[3].material)["typ"] == "AB"
    assert not collect_rows([replace(f, visible=False) for f in faces], 0)["reports"]["ab"]


@pytest.mark.parametrize("alpha", [-.1, 1.1, "0.2", True, float("nan")])
def test_invalid_library_opacity_is_atomic(tmp_path, alpha):
    scene, history, service, _ = setup_scene()
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps([{"name": "ZR-1-V1-Zrcadlo", "color": [56, 189, 248], "alpha": alpha}]), encoding="utf-8")
    with pytest.raises(ValueError, match="průhlednost"):
        service.import_library(path)
    assert "ZR-1-V1-Zrcadlo" not in scene.materials and not history.undo_stack


@pytest.mark.parametrize("typ,description,color,alpha", ROLES)
def test_live_import_and_snapshot_preserve_role_name_and_opacity(typ, description, color, alpha):
    from tests.test_archcontrol_live_commands import setup_scene, payload, command, sync_payload
    from plugins.archcontrol.adapter import LiveIdentities, execute_live_command
    scene, history, service, _ = setup_scene()
    ids = LiveIdentities()
    p = payload()
    spec = p["materials"][0]
    spec.update(type=typ, name=description, u=None, g=None, color=list(bytes.fromhex(color[1:])))
    snapshot = execute_live_command(service, command("import_model", payload=p), ids)
    name = build_name(dict(typ=typ, cislo="1", var="V1", popis=description))
    entity = next(e for e in snapshot.values() if e.get("binding", {}).get("faceId") == "wall-a")
    assert entity["material"] == name and entity["alpha"] == alpha
    # sync_model creates its material through a different path.
    change = sync_payload(p, snapshot, ["wall-a"])
    change["materials"][0]["color"] = [10, 20, 30]
    snapshot = execute_live_command(service, command("sync_model", id="role-sync", payload=change), ids)
    entity = next(e for e in snapshot.values() if e.get("binding", {}).get("faceId") == "wall-a")
    assert entity["material"].startswith(typ + "-2-") and entity["alpha"] == alpha
    assert history.undo() and scene.materials[name].opacity == alpha
