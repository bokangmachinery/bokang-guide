"""Worked examples on the line pages. They are calculated here, so that both languages always show the same figures.

These are sizing estimates from piece weight, size and belt speed, not machine ratings; the pages have to say so.
"""
import math

import content

PATTY_SIZES = ((100, 10), (110, 12), (120, 15), (135, 20), (150, 30))  # diameter and thickness in mm
DENSITY = 1.0  # g/cm³, an assumption the page names
FORMERS = ("CXJ100", "CXJ400", "CXJ600")
NUGGET_WEIGHTS, NUGGET_OUTPUTS = (18, 20, 25), (300, 600, 1000)  # g per piece, kg/h
DWELL_SECONDS, BELT_SPEEDS = (30, 60, 90), (3, 5, 8)  # s, m/min
SHRIMP_BELTS, SHRIMP_LANE, SHRIMP_PITCH, SHRIMP_SPEED, SHRIMP_WEIGHT = (300, 400, 600), 60, 100, 5, 20  # mm, mm, mm, m/min, g


def whole(number):
    return f"{number:,.0f}"


def limit(model, field):
    return float(content.lookup(f"{model}.{field}.上限", "en").replace(",", ""))


def patty_weight(diameter, thickness):
    return math.pi / 4 * (diameter / 10) ** 2 * (thickness / 10) * DENSITY


def patties():
    """(diameter, thickness, weight in g, models whose limits it stays within); sizes no model can form are left out."""
    rows = []
    for diameter, thickness in PATTY_SIZES:
        models = [m for m in FORMERS if diameter <= limit(m, "最大直径") and thickness <= limit(m, "厚度")]
        if models:
            rows.append((diameter, thickness, whole(patty_weight(diameter, thickness)), " · ".join(models)))
    return rows


def nuggets_per_hour(output, weight):
    return whole(output * 1000 / weight)


def shrimp(belt):
    """(lanes, pieces per hour, kg/h) on one belt width."""
    lanes = belt // SHRIMP_LANE
    pieces = lanes * SHRIMP_SPEED * 1000 / SHRIMP_PITCH * 60
    return lanes, whole(pieces), whole(pieces * SHRIMP_WEIGHT / 1000)


def table(head, rows):
    cells = "".join(
        "<tr>" + "".join(f'<td class="{"model-cell" if i == 0 else "mono"}">{cell}</td>' for i, cell in enumerate(row)) + "</tr>"
        for row in rows
    )
    return (
        f'<div class="table-wrap"><table class="spec-table"><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead>'
        f"<tbody>{cells}</tbody></table></div>"
    )


def markdown(head, rows):
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in (head, ["---"] * len(head), *rows))


def frying_length(speed, dwell):
    """Effective frying length in m for a belt speed in m/min and a time in s."""
    return f"{speed * dwell / 60:.1f}"


def patty_rows():
    return [(f"Ø{d} × {t} mm", f"{weight} g", models) for d, t, weight, models in patties()]


def nugget_head(first):
    return [first, *(f"{whole(output)} kg/h" for output in NUGGET_OUTPUTS)]


def nugget_rows():
    return [(f"{weight} g", *(nuggets_per_hour(output, weight) for output in NUGGET_OUTPUTS)) for weight in NUGGET_WEIGHTS]


def frying_head(first):
    return [first, *(f"{speed} m/min" for speed in BELT_SPEEDS)]


def frying_rows():
    return [(f"{dwell} s", *(f"{frying_length(speed, dwell)} m" for speed in BELT_SPEEDS)) for dwell in DWELL_SECONDS]


def shrimp_rows():
    return [(f"{belt} mm", *shrimp(belt)[:2], f"{shrimp(belt)[2]} kg/h") for belt in SHRIMP_BELTS]


def patty_table(*head):
    return table(head, patty_rows())


def nugget_table(first):
    return table(nugget_head(first), nugget_rows())


def frying_table(first):
    return table(frying_head(first), frying_rows())


def shrimp_table(*head):
    return table(head, shrimp_rows())
