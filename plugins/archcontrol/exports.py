# SPDX-License-Identifier: GPL-3.0-or-later
# © 2026 ArchEnergy s.r.o.
"""The three Ruby-compatible CSV serializers, with no GUI dependencies.

RP intentionally uses LOCAL geometry and includes hidden faces, as explicitly
chosen by Petr on 18 October 2026. The schema and historical rounding stay.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
import json
import math
from pathlib import Path
import re
import unicodedata

from .core import (
    EXPORT_INDICES, HEADERS, NON_ENVELOPE_TYPES, aggregate_rows, build_zone_numbers,
    orientation_from_normal, triangulated_area,face_area_m2, parse_material_name,
)
from .legacy_sort import ruby_sort_by

RP_CATALOG = json.loads(Path(__file__).with_name("rp_catalog.json").read_text(encoding="utf-8"))
RP_FIELDS = ("kategorie", "typ", "etapa", "klient", "lze_zateplit")
RP_HEADERS = "kategorie,nazev,typ,U,plocha,S,J,V,Z,SV,SZ,JV,JZ,etapa,klient,lze_zateplit"
RP_DIRECTIONS = ("S", "J", "V", "Z", "SV", "SZ", "JV", "JZ")
ENERGY_HEADERS = [
    "Název", "Plocha", "Šířka", "Výška", "Orientace", "Sklon", "U", "g",
    "Kor. činitel zasklení", "Požadavek U.N,20", "Kód konstrukce", "Typ Energie",
    "Číslo zóny", "Zóna", "Činitel tepl. redukce b", "Činitel stínění okolím",
    "Činitel stínění markýzami", "Činitel stínění stěnami", "Činitel clonění žaluziemi",
    "Činitel viditelnosti oblohy",
]
WINDOW_TYPES = {"OD", "OS", "ODN", "ODZ"}
OPENING_TYPES = WINDOW_TYPES | {"DO", "DN"}
FLOOR_TYPES = {"PDL", "PDLE", "SOZ"}
UNHEATED_TYPES = {"SN", "SNN", "SNG", "SNM", "STR", "STRT", "SNT", "STR5", "SNT5"}
# Text columns that the Energie program imports and strips of the forbidden
# characters , < > & { } ("Z textu byly odstraněny nepřípustné znaky").
ENERGIE_TEXT_COLUMNS = {"Název", "Orientace", "Kód konstrukce", "Typ Energie", "Zóna"}
# Characters outside cp1250 with a readable replacement (same table as the
# Ruby plugin): Energie stores the first import's name converted to cp1250
# (m²K -> m2K) and a later import could not find the original name.
ENERGIE_CP1250_NAHRADY = {
    "²": "2", "³": "3", "¹": "1",
    "½": "1/2", "¼": "1/4", "¾": "3/4",
    "→": "-", "←": "-",
    "≤": " do ", "≥": " od ", "≈": "~",
    "\u2009": " ", "\u202f": " ",
}
# Ruby's String#strip and regexp \s/\d are ASCII-only, Python's are not.
_RUBY_STRIP = " \t\n\v\f\r\0"


def _string(value):
    return "" if value is None else str(value)


def _decimal_comma(value):
    value = _string(value).replace(";", ",")
    return value.replace(".", ",") if re.fullmatch(r"\d+\.\d+", value) else value


def energie_cp1250(text):
    """Keep cp1250 characters (Czech, –, ·, ×, °, „“ ...); replace known
    others by the table, the rest by the ASCII part of NFKD (else drop)."""
    result = []
    for ch in _string(text):
        if ch in ENERGIE_CP1250_NAHRADY:
            result.append(ENERGIE_CP1250_NAHRADY[ch])
            continue
        try:
            ch.encode("cp1250")
            result.append(ch)
        except UnicodeEncodeError:
            result.append("".join(c for c in unicodedata.normalize("NFKD", ch) if ord(c) < 128))
    return "".join(result)


def energie_text(value):
    """Text for the Energie import without , < > & { } (and without ;).

    Port of the Ruby plugin's ``energie_text``:
      decimal comma between digits  1,2    -> 1.2
      other comma / semicolon       a, b   -> a – b
      <= / >=                       <= 0.3 -> do 0.3 / od 0.3
      < / >                         U < 1  -> U pod 1 / nad
      &                             A & B  -> A a B
      { }                                  -> ( )
    """
    text = energie_cp1250(value)
    a = re.ASCII
    text = re.sub(r"(\d),(?=\d)", r"\1.", text, flags=a)
    text = re.sub(r"\s*->\s*", " – ", text, flags=a)
    text = re.sub(r"\s*<=\s*", " do ", text, flags=a)
    text = re.sub(r"\s*>=\s*", " od ", text, flags=a)
    text = re.sub(r"\s*<\s*", " pod ", text, flags=a)
    text = re.sub(r"\s*>\s*", " nad ", text, flags=a)
    text = re.sub(r"\s*&\s*", " a ", text, flags=a)
    text = text.translate({ord("{"): "(", ord("}"): ")"})
    text = re.sub(r"\s*[,;]+\s*", " – ", text, flags=a)
    text = re.sub(r"(?:\s*–\s*){2,}", " – ", text, flags=a)
    text = re.sub(r"\s{2,}", " ", text, flags=a)
    text = text.strip(_RUBY_STRIP)
    text = re.sub(r"\A–\s*", "", text, count=1, flags=a)
    text = re.sub(r"\s*–\Z", "", text, count=1, flags=a)
    return text


def complex_csv(rows):
    lines = [";".join(HEADERS[:-1])]
    lines.extend(";".join(_decimal_comma(row[i]) for i in EXPORT_INDICES)
                 for row in aggregate_rows(rows))
    return ("\ufeff" + "\r\n".join(lines) + "\r\n").encode("utf-8")


def _ruby_float(value):
    # Ruby String#to_f consumes a numeric prefix and returns zero otherwise.
    match = re.match(r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)", _string(value))
    return float(match[1]) if match else 0.0


def sky_view_factor(slope):
    """(1 + cos(slope)) / 2 with 2 decimals (vertical 0.50, horizontal 1.00), as the Ruby plugin."""
    degrees = _ruby_float(_string(slope).replace(",", "."))
    return f"{(1 + math.cos(degrees * math.pi / 180)) / 2:.2f}"


def energy_rows(rows):
    numbers = build_zone_numbers(_string(row[14]) for row in rows)
    groups = {}
    for row in rows:
        typ = _string(row[2])
        if typ in NON_ENVELOPE_TYPES:
            continue
        orient = _string(row[11]).strip()
        if orient in ("N", "H"):
            orient = "H"
        slope = _string(row[12])
        zone = _string(row[14]).strip()
        name = _string(row[13]).strip()
        if not name:
            parts = [_string(row[i]).strip() for i in (2, 3, 4)]
            parts += ["U" + _string(row[5]).strip()] if _string(row[5]).strip() else []
            parts += ["G" + _string(row[6]).strip()] if _string(row[6]).strip() else []
            parts += [_string(row[7]).strip(), _string(row[9]).strip()]
            name = "-".join(part for part in parts if part)
        name = energie_text(name)
        if not name:
            continue
        key = tuple([zone, typ, *(_string(row[i]) for i in (3, 4, 5, 6, 7, 8)), orient, slope, name])
        area = _ruby_float(row[10])
        window = typ in WINDOW_TYPES
        # Openings (windows and doors, Petr 10 Nov 2026): in Energie width = the
        # whole row area, height 1 m, 1 piece. For openings Energie takes column 2
        # ("Plocha") as the width and column 3 ("Šířka") as the PIECE COUNT rounded
        # to whole pieces: Plocha 1 / Šířka 112,32 gave 1 x 1 m x 112 pcs (Kačerov).
        # Hence Plocha = m², Šířka = 1, Výška = 1 (without height doors count 0 m²).
        opening = typ in OPENING_TYPES
        if key in groups:
            current = groups[key]
            current["Plocha"] = f"{float(current['Plocha']) + area:.2f}"
        else:
            u = _string(row[5]).strip()
            if not u or _ruby_float(u.replace(",", ".")) <= 0:
                u = "999"
            code = "O" if typ in OPENING_TYPES else "P" if typ in FLOOR_TYPES else "N" if typ in UNHEATED_TYPES else "S"
            outdoor = code in ("S", "O")  # outdoor envelope and openings: b = 1 and shading factors
            groups[key] = {
                "Název": name, "Plocha": f"{area:.2f}",
                "Šířka": "1" if opening else "", "Výška": "1" if opening else "",
                "Orientace": orient, "Sklon": slope, "U": u,
                "g": _string(row[6]) if window else "",
                "Kor. činitel zasklení": "0.75" if window else "",
                "Požadavek U.N,20": _string(row[8]), "Kód konstrukce": typ,
                "Typ Energie": code, "Číslo zóny": _string(numbers[zone]), "Zóna": energie_text(zone),
                # b = 1 for envelope to outdoor air (S) and openings (O); Energie reads empty b as 0.
                "Činitel tepl. redukce b": "1" if outdoor else "",
                # Shading per decree 264/2020 annex C 5 a): total F_sh simplified at most 0.75;
                # Energie reads empty columns as 0 (no solar gains).
                "Činitel stínění okolím": "0.75" if outdoor else "",
                "Činitel stínění markýzami": "1" if outdoor else "",
                "Činitel stínění stěnami": "1" if outdoor else "",
                "Činitel clonění žaluziemi": "1" if outdoor else "",
                "Činitel viditelnosti oblohy": sky_view_factor(slope) if outdoor else "",
            }
    return ruby_sort_by(groups.values(), key=lambda r: tuple(r[k] for k in ("Číslo zóny", "Kód konstrukce", "Název", "Orientace")))


def _energie_cell(key, value):
    # Text columns go through energie_text, numeric ones keep the decimal comma.
    return energie_text(value) if key in ENERGIE_TEXT_COLUMNS else _decimal_comma(value)


def energy_csv(rows):
    lines = [";".join(ENERGY_HEADERS)]
    lines.extend(";".join(_energie_cell(key, row.get(key, "")) for key in ENERGY_HEADERS)
                 for row in energy_rows(rows))
    return ("\ufeff" + "\r\n".join(lines) + "\r\n").encode("utf-8")


def detect_rp(name):
    if not name:
        return None
    head = re.split("[-_]", name, maxsplit=1)[0].upper()
    if head in RP_CATALOG["types"]:
        return RP_CATALOG["types"][head]
    for prefix, category, typ in RP_CATALOG["prefixes"]:
        bare = prefix.removesuffix("_")
        if name.startswith(prefix) or name.startswith(bare + "-") or name == bare:
            return [category, typ]
    return None


def read_rp(name, attrs=None):
    attrs = attrs or {}
    result = {field: _string(attrs.get(field, "Ano" if field == "lze_zateplit" else "")) for field in RP_FIELDS}
    if not result["kategorie"] and not result["typ"]:
        detected = detect_rp(name)
        if detected:
            result["kategorie"], result["typ"] = detected
    result["lze_zateplit"] = result["lze_zateplit"] or "Ano"
    return result


def _rp_escape(value):
    value = _string(value)
    if any(c in value for c in (",", '"', "\n")):
        return '"' + value.replace('"', '""') + '"'
    return value


def _rp_number(value):
    # Float#round(2).to_s retains a single .0 for whole numbers.
    return str(float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))


def renovacni_pas_csv(faces, north_angle, material_attrs=None):
    """Exact legacy policy: local area/normal, hidden faces INCLUDED.

    No main-table EP/CV exclusion is applied here: Ruby's RP export considers
    only the FRONT material and its explicitly stored/detected RP attributes.
    """
    material_attrs = material_attrs or {}
    groups = {}
    for face in faces:
        name = face.material
        if not name or parse_material_name(name)["typ"] in NON_ENVELOPE_TYPES:
            continue
        attrs = read_rp(name, material_attrs.get(name, {}))
        if not attrs["kategorie"] or not attrs["typ"]:
            continue
        if name not in groups:
            match = re.search(r"-U([\d.]+)", name, re.I)
            groups[name] = {
                **attrs, "nazev": name, "u": _ruby_float(match[1]) if match else 0.0,
                "plocha": 0.0, **{direction: 0.0 for direction in RP_DIRECTIONS},
            }
        row = groups[name]
        area = face_area_m2(face,local=True)
        row["plocha"] += area
        if attrs["kategorie"] == "otvoroveVyplne":
            direction = orientation_from_normal(face.local_normal if face.local_normal is not None else face.normal, north_angle)
            if direction != "H":
                row[direction] += area
    lines = [RP_HEADERS]
    for row in groups.values():
        values = [_rp_escape(row[key]) for key in ("kategorie", "nazev", "typ")]
        values += [_rp_number(row["u"]), _rp_number(row["plocha"])]
        values += [_rp_number(row[d]) if abs(row[d]) >= .001 else "" for d in RP_DIRECTIONS]
        values += [_rp_escape(row[key]) for key in ("etapa", "klient", "lze_zateplit")]
        lines.append(",".join(values))
    return ("\n".join(lines) + "\n").encode("utf-8")
