"""Acceptance checks for the ``brand`` asset family.

The ledger (``.assets/ASSETS.md``) is the specification for these files, and
``docs/Umbra/branding.md`` → Brand Mark & Logo System supplies the values: two
overlapping solid discs whose shared lens is a true hole, solid ``dusk-700``
(``#0B3A6E``) on a warm paper field (``#F5F3F1``), no gradients, text, or
effects. The app icon holds the mark at roughly 76% of its width; the favicon
is the same two-disc form at 84% of 64x64, with the lens widened so it stays
open at small sizes.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
ASSETS_ROOT = REPO_ROOT / ".assets"
LEDGER = ASSETS_ROOT / "ASSETS.md"
SVG_NS = "{http://www.w3.org/2000/svg}"

BRAND = "#0B3A6E"
DARK_BRAND = "#8CC8EE"
FIELD = "#F5F3F1"

OCCUPANCY_TOLERANCE = 2.5


def _brand_slots() -> dict[str, tuple[str, str]]:
    """Return the ledger's brand slot table as ``{slot: (file, status)}``."""
    text = LEDGER.read_text(encoding="utf-8")
    start = text.index("## brand — Brand Mark")
    end = text.find("\n## ", start + 1)
    section = text[start:] if end == -1 else text[start:end]

    slots: dict[str, tuple[str, str]] = {}
    for line in section.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 3 or cells[0] in {"Slot", "---"}:
            continue
        slots[cells[0]] = (cells[1], cells[2])
    return slots


def _svg(path: str) -> ET.Element:
    return ET.parse(ASSETS_ROOT / path).getroot()


def _matrix(multiply: tuple[float, ...], by: tuple[float, ...]) -> tuple[float, ...]:
    a1, b1, c1, d1, e1, f1 = multiply
    a2, b2, c2, d2, e2, f2 = by
    return (
        a1 * a2 + b1 * c2,
        a1 * b2 + b1 * d2,
        c1 * a2 + d1 * c2,
        c1 * b2 + d1 * d2,
        e1 * a2 + f1 * c2 + e2,
        e1 * b2 + f1 * d2 + f2,
    )


def _transform_matrix(value: str | None) -> tuple[float, ...]:
    """Compose an SVG transform list (applied right to left) into one affine."""
    matrix: tuple[float, ...] = (1, 0, 0, 1, 0, 0)
    for name, arguments in re.findall(r"(\w+)\s*\(([^)]*)\)", value or ""):
        numbers = [float(item) for item in re.findall(r"-?\d+(?:\.\d+)?", arguments)]
        if name == "translate":
            step = (1, 0, 0, 1, numbers[0], numbers[1] if len(numbers) > 1 else 0)
        elif name == "scale":
            step = (
                numbers[0],
                0,
                0,
                numbers[1] if len(numbers) > 1 else numbers[0],
                0,
                0,
            )
        else:  # pragma: no cover - the family declares only translate and scale
            raise AssertionError(f"unexpected transform {name}")
        matrix = _matrix(matrix, step)
    return matrix


def _path_bbox(svg: ET.Element) -> tuple[float, float, float, float]:
    """Return the path bbox for the two-arc-per-disc mark, after its group transform."""
    path = next(element for element in svg.iter() if element.tag == SVG_NS + "path")
    group = next(
        (element for element in svg.iter() if element.tag == SVG_NS + "g"),
        None,
    )
    matrix = _transform_matrix(group.get("transform") if group is not None else None)

    tokens = re.findall(r"[A-Za-z]|-?\d*\.?\d+", path.get("d", ""))
    xs: list[float] = []
    ys: list[float] = []
    index = 0
    command = ""
    while index < len(tokens):
        token = tokens[index]
        if token.isalpha():
            command = token.upper()
            index += 1
            continue
        if command == "M":
            x = float(tokens[index])
            y = float(tokens[index + 1])
            xs.append(x)
            ys.append(y)
            index += 2
            command = ""
            continue
        if command == "A":
            radius = float(tokens[index])
            end_x = float(tokens[index + 5])
            end_y = float(tokens[index + 6])
            current_x = xs[-1]
            current_y = ys[-1]
            center_x = (current_x + end_x) / 2
            center_y = (current_y + end_y) / 2
            xs.extend([center_x - radius, center_x + radius])
            ys.extend([center_y - radius, center_y + radius])
            xs.append(end_x)
            ys.append(end_y)
            index += 7
            continue
        index += 1

    points = [
        (matrix[0] * x + matrix[2] * y + matrix[4], matrix[1] * x + matrix[3] * y + matrix[5])
        for x, y in zip(xs, ys, strict=True)
    ]
    return (
        min(point[0] for point in points),
        min(point[1] for point in points),
        max(point[0] for point in points),
        max(point[1] for point in points),
    )


@pytest.mark.parametrize("slot", ["master", "app-icon", "favicon", "dark"])
def test_brand_slot_is_done_and_present(slot: str) -> None:
    slots = _brand_slots()

    assert slot in slots, f"ledger has no {slot} slot"
    relative, status = slots[slot]
    assert status == "Done", f"{slot} slot reads {status!r}"
    assert (ASSETS_ROOT / relative).is_file(), f"{relative} is missing"


@pytest.mark.parametrize(
    ("slot", "width", "height", "viewbox"),
    [
        ("brand/master.svg", 1024, 1024, "0 0 1024 1024"),
        ("brand/app-icon.svg", 1024, 1024, "0 0 1024 1024"),
        ("brand/favicon.svg", 64, 64, "0 0 64 64"),
        ("brand/dark.svg", 1024, 1024, "0 0 1024 1024"),
    ],
)
def test_brand_file_is_a_flat_two_disc_mark(
    slot: str,
    width: int,
    height: int,
    viewbox: str,
) -> None:
    svg = _svg(slot)

    assert svg.tag == SVG_NS + "svg"
    assert svg.get("width") == str(width)
    assert svg.get("height") == str(height)
    assert svg.get("viewBox") == viewbox

    fills = {element.get("fill", "").upper() for element in svg.iter() if element.get("fill")}
    if slot == "brand/dark.svg":
        assert fills == {DARK_BRAND}
    else:
        assert fills == {BRAND} if slot == "brand/master.svg" else {BRAND, FIELD}

    assert all(element.get("stroke") is None for element in svg.iter())

    forbidden = {"linearGradient", "radialGradient", "filter", "text", "image", "style"}
    assert not any(element.tag.rsplit("}", 1)[-1] in forbidden for element in svg.iter())

    paths = [element for element in svg.iter() if element.tag == SVG_NS + "path"]
    assert len(paths) == 1, "the mark must be one closed silhouette"
    assert paths[0].get("fill-rule") == "evenodd", "the lens must be a true hole"
    data = paths[0].get("d", "")
    assert data.startswith("M"), "the silhouette must start with a move command"
    assert data.rstrip().endswith(("Z", "z")), "the silhouette must be closed"
    assert data.count("A") == 4, "two discs are each drawn with two arcs"


def test_master_keeps_wide_margins_around_the_mark() -> None:
    svg = _svg("brand/master.svg")

    left, top, right, bottom = _path_bbox(svg)
    width = 100 * (right - left) / 1024
    height = 100 * (bottom - top) / 1024

    assert 62 <= width <= 66, f"master mark is {width:.1f}% wide"
    assert 37 <= height <= 41, f"master mark is {height:.1f}% tall"
    assert left >= 150 and top >= 280, "the master needs wide margins"


def test_app_icon_holds_the_mark_at_seventy_six_percent() -> None:
    svg = _svg("brand/app-icon.svg")

    left, _, right, _ = _path_bbox(svg)
    width = 100 * (right - left) / 1024
    assert math.isclose(width, 76, abs_tol=OCCUPANCY_TOLERANCE), (
        f"app-icon mark is {width:.1f}% of the canvas wide"
    )


def test_favicon_is_the_mark_at_eighty_four_percent_of_sixty_four() -> None:
    svg = _svg("brand/favicon.svg")

    left, _, right, _ = _path_bbox(svg)
    width = 100 * (right - left) / 64
    assert math.isclose(width, 84, abs_tol=OCCUPANCY_TOLERANCE), (
        f"favicon mark is {width:.1f}% of the canvas wide"
    )
    assert svg.get("width") == "64"
    assert svg.get("height") == "64"
