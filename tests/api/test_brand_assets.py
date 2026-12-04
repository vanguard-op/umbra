"""Acceptance checks for the ``brand`` asset family.

The ledger (``.assets/ASSETS.md``) is the specification for these files, and
``docs/Umbra/branding.md`` → Brand Mark & Logo System supplies the values: one
closed two-mass silhouette, solid ``dusk-700`` (#4B3FBF) on pure white, no
gradients, text, or effects. The app icon holds the mark at 76% occupancy of a
1024x1024 field; the favicon is the same mark scaled to 64x64.

The geometric bounding box is derived from the path coordinates and the declared
transform, so the occupancy check needs no rasteriser and runs on a clean runner.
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

BRAND_VIOLET = "#4B3FBF"
WHITE = "#FFFFFF"

# master → mark inside a 1024 artboard with wide margins; app-icon/favicon →
# the same mark enlarged to 76% occupancy. A few pixels of tolerance cover the
# cubic control points that can sit slightly outside the rendered outline.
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


def _svg(root: Path, slot: str) -> ET.Element:
    return ET.parse(root / slot).getroot()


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


def _mark_occupancy(svg: ET.Element, canvas: int) -> tuple[float, float]:
    """Return the mark's width/height occupancy of the canvas, as percentages."""
    path = next(element for element in svg.iter() if element.tag == SVG_NS + "path")
    group = next(element for element in svg.iter() if element.tag == SVG_NS + "g")
    matrix = _transform_matrix(group.get("transform"))

    numbers = [float(item) for item in re.findall(r"-?\d+(?:\.\d+)?", path.get("d", ""))]
    points = [
        (matrix[0] * x + matrix[2] * y + matrix[4], matrix[1] * x + matrix[3] * y + matrix[5])
        for x, y in zip(numbers[0::2], numbers[1::2], strict=True)
    ]
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    return 100 * width / canvas, 100 * height / canvas


@pytest.mark.parametrize("slot", ["master", "app-icon", "favicon"])
def test_brand_slot_is_done_and_present(slot: str) -> None:
    slots = _brand_slots()

    assert slot in slots, f"ledger has no {slot} slot"
    relative, status = slots[slot]
    assert status == "Done", f"{slot} slot reads {status!r}"
    assert (ASSETS_ROOT / relative).is_file(), f"{relative} is missing"


@pytest.mark.parametrize(
    ("slot", "width", "height"),
    [
        ("brand/master.svg", 1024, 1024),
        ("brand/app-icon.svg", 1024, 1024),
        ("brand/favicon.svg", 64, 64),
    ],
)
def test_brand_file_is_a_flat_two_colour_closed_mark(
    slot: str,
    width: int,
    height: int,
) -> None:
    svg = _svg(ASSETS_ROOT, slot)

    assert svg.tag == SVG_NS + "svg"
    assert svg.get("width") == str(width)
    assert svg.get("height") == str(height)
    assert svg.get("viewBox") == "0 0 1024 1024"

    fills = {element.get("fill", "").upper() for element in svg.iter() if element.get("fill")}
    assert fills == {BRAND_VIOLET, WHITE}
    assert all(element.get("stroke") is None for element in svg.iter())

    forbidden = {"linearGradient", "radialGradient", "filter", "text", "image", "style"}
    assert not any(element.tag.rsplit("}", 1)[-1] in forbidden for element in svg.iter())

    paths = [element for element in svg.iter() if element.tag == SVG_NS + "path"]
    assert len(paths) == 1, "the mark must be one closed silhouette"
    data = paths[0].get("d", "")
    assert data.startswith("M"), "the silhouette must start with a move command"
    assert data.rstrip().endswith(("Z", "z")), "the silhouette must be closed"


def test_master_keeps_wide_margins_around_the_mark() -> None:
    svg = _svg(ASSETS_ROOT, "brand/master.svg")

    width, height = _mark_occupancy(svg, 1024)

    assert 30 <= width <= 55, f"master mark is {width:.1f}% wide"
    assert 30 <= height <= 55, f"master mark is {height:.1f}% tall"


def test_app_icon_holds_the_mark_at_seventy_six_percent() -> None:
    svg = _svg(ASSETS_ROOT, "brand/app-icon.svg")

    _, height = _mark_occupancy(svg, 1024)

    assert math.isclose(height, 76, abs_tol=OCCUPANCY_TOLERANCE), (
        f"app-icon mark is {height:.1f}% of the canvas tall"
    )


def test_favicon_is_the_mark_scaled_to_sixty_four() -> None:
    master = _svg(ASSETS_ROOT, "brand/master.svg")
    favicon = _svg(ASSETS_ROOT, "brand/favicon.svg")

    master_width, master_height = _mark_occupancy(master, 1024)
    favicon_width, favicon_height = _mark_occupancy(favicon, 1024)

    # A uniform scale keeps the silhouette's proportions.
    assert math.isclose(
        favicon_width / favicon_height,
        master_width / master_height,
        rel_tol=0.01,
    )
    assert favicon.get("width") == "64"
    assert favicon.get("height") == "64"
