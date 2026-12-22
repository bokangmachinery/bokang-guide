"""Shared animated cross-section of the 5-stage coated food line (home page, EN + ZH).

All geometry lives here. The markup is a complete still frame, so it reads without JavaScript;
assets/js/line-diagram.js only moves the elements that carry data-* attributes.
"""

import json
import math

W, H = 1120, 250
CARD_Y, CARD_W, CARD_H = 12, 196, 226
CARD_X = [14, 238, 462, 686, 910]
BELT_Y = 148          # top of the conveying belt outside the baths
PITCH = 56            # distance between two products
CYCLE = 2.4           # seconds per mold-plate stroke = one product
SPEED = PITCH / CYCLE
DROP_X = CARD_X[0] + 132
END_X = 1114
STILL_PHASE = 0.3     # product phase used for the still frame

BATTER_X, CRUMB_X = CARD_X[2], CARD_X[3]
FRY_X = CARD_X[4]

# Belt surface the products follow; it dips into the batter bath and the oil.
BELT = [
    (DROP_X - 16, BELT_Y),
    (BATTER_X + 36, BELT_Y), (BATTER_X + 70, BELT_Y + 23), (BATTER_X + 106, BELT_Y + 23), (BATTER_X + 146, BELT_Y),
    (FRY_X + 18, BELT_Y), (FRY_X + 50, BELT_Y + 22), (FRY_X + 146, BELT_Y + 22), (FRY_X + 180, BELT_Y),
    (END_X + 20, BELT_Y),
]

# Each coat exists only between two x positions, so a product changes exactly where the process happens.
ZONES = [
    ("raw", DROP_X, CARD_X[1] + 74),
    ("flour", CARD_X[1] + 74, BATTER_X + 54),
    ("batter", BATTER_X + 54, CRUMB_X + 82),
    ("crumb", CRUMB_X + 82, END_X),
]
FRY_FROM, FRY_TO = FRY_X + 40, FRY_X + 150


def frac(v):
    return v - math.floor(v)


def belt_y(x):
    for (x0, y0), (x1, y1) in zip(BELT, BELT[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * max(0.0, (x - x0) / (x1 - x0))
    return BELT_Y


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def pose(x):
    a, b = belt_y(x - 8), belt_y(x + 8)
    return f"translate({n(x)} {n((a + b) / 2)}) rotate({n(math.degrees(math.atan2(b - a, 16)))})"


# ---------------------------------------------------------------- products
CRUMB_OUTLINE = (
    "M-11.6 -.4L-13 -2.6L-12.2 -4.4L-13.2 -6.4L-11.4 -8L-11 -10L-8.6 -10.4L-7 -12L-4.6 -11.2L-2.4 -12.4L0 -11.4"
    "L2.6 -12.4L4.6 -11.2L7.2 -12L8.8 -10.4L11 -10L11.6 -7.8L13.2 -6.2L12.2 -4.2L13 -2.4L11.6 -.4Z"
)
COATS = {
    "raw": '<rect class="bp-raw" x="-11" y="-8" width="22" height="8" rx="3.6"/>',
    "flour": '<rect class="bp-raw" x="-11" y="-8" width="22" height="8" rx="3.6"/>'
             '<rect class="bp-floured" x="-11.4" y="-8.4" width="22.8" height="8.6" rx="4"/>',
    "batter": '<rect class="bp-battered" x="-12" y="-10" width="24" height="10" rx="4.8"/>'
              '<path class="bp-gloss" d="M-7.4 -7.4H1"/>',
    "crumb": f'<path class="bp-crumbed" d="{CRUMB_OUTLINE}"/><path class="bp-fried" d="{CRUMB_OUTLINE}" opacity="0"/>'
             '<path class="bp-grain" d="M-7.4 -7.2l1.6 .9M-2.4 -8.6l1.7 -.5M3 -7l1.4 1.1M7.6 -7.6l1 -1M-9 -3.6l1.5 -.7M-3.6 -3.9l1.5 .8M1.6 -3.2l1.7 -.6M7 -3.8l1.4 .8"/>',
}


def products():
    out = []
    for coat, a, b in ZONES:
        count = math.ceil((b - a + 28) / PITCH) + 1
        first = math.ceil((a - 14 - DROP_X) / PITCH - STILL_PHASE)
        items = []
        for i in range(count):
            slot = max(first, 0) + i
            x = DROP_X + PITCH * (slot + STILL_PHASE)
            art = COATS[coat]
            if coat == "crumb":
                done = min(1, max(0, (x - FRY_FROM) / (FRY_TO - FRY_FROM)))
                art = art.replace('opacity="0"', f'opacity="{n(done)}"')
            gone = f' opacity="{n(1 - min(1, max(0, (x - END_X + 24) / 18)))}"' if x > END_X - 24 else ""
            items.append(f'<g transform="{pose(x)}"{gone}>{art}</g>')
        out.append(f'<g data-coat="{coat}" clip-path="url(#bpz-{coat})">{"".join(items)}</g>')
    return "".join(out)


# ---------------------------------------------------------------- moving parts
def particles(cls, count, x0, x1, y0, y1, dur, mode="fall", r=0.9):
    dots = []
    for i in range(count):
        p = frac(i * 0.618)
        u = frac(math.sin((i + 1) * 12.9898) * 43758.5453)
        e = 0.35 * p + 0.65 * p * p if mode == "fall" else p
        size = r * (0.75 + 0.5 * frac(i * 0.377))
        dots.append(f'<circle cx="{n(x0 + (x1 - x0) * u)}" cy="{n(y0 + (y1 - y0) * e)}" r="{n(size)}"/>')
    return f'<g class="{cls}" data-particles="{mode},{x0},{x1},{y0},{y1},{dur}">{"".join(dots)}</g>'


def roller(x, y, r, direction=1):
    deg = direction * SPEED / r * 180 / math.pi
    return (f'<g transform="translate({n(x)} {n(y)})"><circle class="bp-solid" r="{n(r)}"/>'
            f'<path class="bp-thin" d="M0 {n(-r)}V{n(r)}" data-spin="{n(deg)}"/></g>')


def dosing_roller(x, y, r=6):
    return (f'<g transform="translate({x} {y})"><circle class="bp-solid" r="{r}"/>'
            f'<path class="bp-thin" d="M0 -{r}V{r}M-{r} 0H{r}M-4.2 -4.2L4.2 4.2M-4.2 4.2L4.2 -4.2" data-spin="70"/></g>')


def fan(x, y, r=10):
    blades = "".join(f'<path d="M0 0C{n(r*.25)} {n(-r*.35)} {n(r*.2)} {n(-r*.7)} {n(-r*.2)} {n(-r*.74)}" transform="rotate({a})"/>' for a in (0, 90, 180, 270))
    return (f'<g transform="translate({x} {y})"><circle class="bp-solid" r="{r}"/>'
            f'<g class="bp-fan" data-spin="320">{blades}</g><circle class="bp-hub" r="1.3"/></g>')


def flow(cls, d, speed, dash, extra=""):
    """A dashed path whose dashes travel along it at `speed` units per second."""
    period = sum(dash)
    return (f'<path class="{cls}" d="{d}" stroke-dasharray="{" ".join(n(v) for v in dash)}" '
            f'data-flow="{n(speed)},{n(period)}"{extra}/>')


def poly(points):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points)


def belt(top, r=6, depth=0):
    """Mesh belt: a top run that carries product, a return run and two end rollers."""
    (x0, y0), (x1, y1) = top[0], top[-1]
    back = [(x1, y1 + 2 * r), (x0, y0 + 2 * r)] if not depth else []
    parts = []
    if back:
        parts.append(f'<path class="bp-return" d="{poly(back)}"/>')
    parts.append(f'<path class="bp-belt" d="{poly(top)}"/>')
    parts.append(flow("bp-mesh", poly(top), SPEED, (1.6, 4)))
    parts.append(roller(x0, y0 + r, r) + roller(x1, y1 + r, r))
    return "".join(parts)


def air(x, y, lean=-5):
    return "".join(
        flow("bp-air", f"M{n(x + dx)} {y}l{n(lean + dx * .5)} 13", 34, (4, 5)) for dx in (-3, 0, 3)
    )


def helix(x0, x1, y, amp, step, speed_s, cls):
    """Screw conveyor seen from the side; slides by one flight per `speed_s` seconds."""
    x, d = x0 - step, []
    while x < x1 + step:
        d.append(f"M{n(x)} {n(y + amp)}L{n(x + step * .55)} {n(y - amp)}")
        x += step
    return f'<path class="{cls}" d="{"".join(d)}" data-slide="{n(-step)},0,{speed_s}"/>'


# ---------------------------------------------------------------- machines (local x, card origin at 0)
PLATE_Y = 126         # top of the mold plate; its underside sits just above the product belt
FILL_U, KNOCK_U = 78, 132   # cavity centre when filling / when knocking out (local x)


def forming():
    """One machine body: hopper and feed chamber behind, knock-out head overhanging the belt in front."""
    flights = "".join(f"M64 {n(80 + i * 7)}L92 {n(84 + i * 7)}" for i in range(-1, 7))
    return f'''<path class="bp-shade" d="M16 88H144Q150 88 150 94V124H104V194Q104 200 98 200H16Q10 200 10 194V94Q10 88 16 88Z"/>
<path class="bp-fill-raw" d="M49 57.500H107L95 80V125H61V80Z"/>
<path class="bp-thin" d="M78 56V122"/>
<g clip-path="url(#bpc-auger)"><path class="bp-accent-line" d="{flights}" data-slide="0,7,1.1"/></g>
<path class="bp-solid-line" d="M46 52H110L95 80V125M61 125V80L46 52"/>
<path class="bp-solid-line" d="M61 88H16Q10 88 10 94V194Q10 200 16 200H98Q104 200 104 194V136M95 88H144Q150 88 150 94V124H144M120 124H95"/>
<path class="bp-thin" d="M12 135.200H114M60 144V194M68 182H94M68 187H94M68 192H94M20 200V205M94 200V205M124 162V205M174 162V205"/>
<circle class="bp-solid" cx="35" cy="162" r="10"/><path class="bp-thin" d="M28.500 166.500A8 8 0 1 1 41.500 166.500"/>
<path class="bp-accent-line" d="M35 162V155.500" data-gauge="35,162"/>'''


def forming_front():
    return f'''<g transform="translate({CARD_X[0]} 0)">
<g data-punch="{PLATE_Y + 8 - 118}"><path class="bp-solid-line" d="M{KNOCK_U} 96V113"/><rect class="bp-tool" x="{KNOCK_U - 10}" y="112" width="20" height="6" rx="1.5"/></g>
<rect class="bp-tool" x="{KNOCK_U - 9}" y="92.500" width="18" height="13" rx="2"/>
<g data-plate="{FILL_U},{KNOCK_U},{PLATE_Y}" transform="translate({FILL_U} {PLATE_Y})"><rect class="bp-tool" x="-66" y="0" width="55" height="8"/><rect class="bp-tool" x="11" y="0" width="7" height="8"/><path class="bp-solid-line" d="M-11 0H11M-11 8H11"/>
<g data-cavity=""><rect class="bp-raw" x="-11" y="0" width="22" height="8" rx="3.6"/></g></g>
<g data-falling="{PLATE_Y + 8}" opacity="0"><rect class="bp-raw" x="{KNOCK_U - 11}" y="-8" width="22" height="8" rx="3.6"/></g>
</g>'''


def predust():
    # Flour runs in a closed loop: curtain and bed -> trough -> return screw -> elevator -> hopper
    return f'''<path class="bp-fill-flour" d="M49 72H99L86 92H62Z"/>
<path class="bp-solid-line" d="M44 64H104L86 92H62Z"/>
<path class="bp-thin" d="M24.500 190V72L44 64M33.500 174V80L48 72M138 98V112M14 162V205M176 162V205"/>
{flow("bp-flour-lift", "M29 188V76L48 68", 26, (2.4, 5))}
{particles("bp-flour-dots", 34, 64, 84, 103, 147, 0.95)}
{dosing_roller(74, 98)}{fan(138, 88)}
<path class="bp-solid" d="M132 112H144L140 125H136Z"/>
<path class="bp-fill-flour" d="M26 179Q56 175 90 178T149 177L143 191H26Z"/>
<g clip-path="url(#bpc-flour-screw)">{helix(36, 146, 183, 5.5, 12, 1.2, "bp-flour-line")}</g><path class="bp-thin" d="M34 183H147"/>
<path class="bp-solid-line" d="M154 167L143 191H24.500"/>
{particles("bp-flour-dots", 16, 102, 142, 150, 178, 0.9, r=0.8)}'''


def batter():
    return f'''<path class="bp-thin" d="M58 152V112H118V152M20 171V118H54V127M27 180H30"/>
<path class="bp-solid-line" d="M80 98H96M88 98V152"/>
{flow("bp-pour", "M54 127V156", 40, (9, 2))}
<g transform="translate(20 180)"><circle class="bp-solid" r="8"/><g class="bp-fan" data-spin="-150"><path d="M0 -5.6V5.6M-5.6 0H5.6"/></g></g>
{fan(166, 90)}<path class="bp-thin" d="M166 100V112"/>
<path class="bp-solid" d="M160 112H172L168 125H164Z"/>
<path class="bp-solid-line" d="M182 164L152 157"/><path class="bp-thin" d="M182 164V205M34 192V205M148 192V205"/>
{particles("bp-batter-dots", 7, 140, 172, 152, 164, 0.8, r=1)}'''


def breading():
    return f'''<rect class="bp-shade" x="26" y="84" width="144" height="116" rx="6"/>
<path class="bp-solid-line" d="M26 128V90Q26 84 32 84H164Q170 84 170 90V128M26 166V194Q26 200 32 200H164Q170 200 170 194V166"/>
<path class="bp-thin" d="M29 128V136M33 128V134M163 128V134M167 128V136"/>
<path class="bp-fill-crumb" d="M62 67H104L92 84H72Z"/>
<path class="bp-solid-line" d="M56 58H108L92 84H72Z"/>
<path class="bp-thin" d="M36.500 182V66M45.500 182V74L60 66M36.500 66L56 58"/>
{flow("bp-lift", "M41 184V70L60 62", 26, (2.4, 5))}
{particles("bp-crumb-dots", 34, 70, 94, 98, 146, 0.95, r=1.15)}
{dosing_roller(82, 93)}
<path class="bp-solid" d="M147 100H159L155 116H151Z"/><path class="bp-thin" d="M153 84V100"/>
<path class="bp-solid-line" d="M48 188H156"/>
<g clip-path="url(#bpc-screw)">{helix(48, 156, 180, 6, 12, 1.2, "bp-crumb-line")}</g><path class="bp-thin" d="M46 180H158"/>
{particles("bp-crumb-dots", 14, 136, 158, 150, 175, 0.8, r=1.05)}'''


def frying():
    return f'''<path class="bp-body" d="M22 132H174L126 94H70Z"/>
<path class="bp-solid-line" d="M86 94V58M110 94V58M82 58H114"/>
{flow("bp-steam", "M92 90C88 82 97 76 93 68S97 56 94 47", 9, (15, 7))}{flow("bp-steam", "M104 88C100 80 108 74 104 66S108 54 105 45", 8, (13, 8))}
{flow("bp-steam", "M52 150C48 143 57 138 53 131S60 121 66 116", 9, (13, 7))}{flow("bp-steam", "M84 148C80 141 89 136 85 128S91 113 90 104", 10, (15, 7))}
{flow("bp-steam", "M116 148C112 141 121 136 117 128S110 113 108 104", 9, (13, 8))}{flow("bp-steam", "M146 150C142 143 151 138 146 131S138 121 131 116", 10, (15, 7))}
<path class="bp-thin" d="M34 203V207M162 203V207"/>'''


def fronts():
    b, c, f = BATTER_X, CRUMB_X, FRY_X
    tubes = "".join(f'<circle cx="{x}" cy="181" r="2.7"/>' for x in range(46, 156, 18))
    scrapers = "".join(f"M{x} 192V199" for x in range(20, 200, 24))
    flights = SPEED
    return f'''{forming_front()}
<g transform="translate({CARD_X[1]} 0)">{air(138, 127)}</g>
<g transform="translate({b} 0)">
<path class="bp-liquid" d="M31 156Q46 153.500 61 156T91 156T121 156T151 156V186Q151 191 146 191H36Q31 191 31 186Z"/>
<path class="bp-solid-line" d="M30 151V185Q30 192 37 192H145Q152 192 152 185V151"/>
<path class="bp-liquid-line" d="M31 156Q38.500 153.600 46 156T61 156T76 156T91 156T106 156T121 156T136 156T151 156"/>
<path class="bp-belt" d="M74 148.500H102A5.500 5.500 0 0 1 102 159.500H74A5.500 5.500 0 0 1 74 148.500Z"/>
{flow("bp-mesh", "M102 148.500H74A5.500 5.500 0 0 0 74 159.500H102A5.500 5.500 0 0 0 102 148.500", flights, (1.6, 4))}
{roller(74, 154, 3.4, -1)}{roller(102, 154, 3.4, -1)}{air(166, 127)}</g>
<g transform="translate({c} 0)">
<path class="bp-solid-line" d="M122 128L134 110V84"/>{roller(122, 127.4, 8, -1)}<circle class="bp-hub" cx="122" cy="127.4" r="1.5"/>{air(153, 118)}</g>
<g transform="translate({f} 0)">
<path class="bp-oil" d="M12.500 157H183.500V186L178 191H18L12.500 186Z"/><path class="bp-water" d="M18 191H178L166 201.500H30Z"/>
<g class="bp-tubes">{tubes}</g>
<g clip-path="url(#bpc-scrape)"><path class="bp-thin" d="{scrapers}" data-slide="-24,0,3.2"/></g><path class="bp-thin" d="M18 191H178" stroke-dasharray="3 3"/>
{particles("bp-slag", 7, 56, 140, 173, 196, 3.4, "sink", r=0.9)}
{particles("bp-bubbles", 30, 34, 162, 177, 158, 1.25, "rise", r=1.35)}
<path class="bp-oil-line" d="M12.500 157H183.500"/>
<path class="bp-solid-line" d="M12 152V186L30 202H166L184 186V152"/>
<path class="bp-belt" d="M58 147.500H138A4.500 4.500 0 0 1 138 156.500H58A4.500 4.500 0 0 1 58 147.500Z"/>
{flow("bp-flights", "M138 147.500H58A4.500 4.500 0 0 0 58 156.500H138A4.500 4.500 0 0 0 138 147.500", flights, (1.4, 9.6))}
{roller(58, 152, 2.8, -1)}{roller(138, 152, 2.8, -1)}</g>'''


def belts():
    x = CARD_X
    parts = [belt([(x[0] + 118, BELT_Y), (x[0] + 186, BELT_Y)])]
    parts.append(belt([(x[1] + 10, BELT_Y), (x[1] + 186, BELT_Y)]))
    parts.append(belt([(BATTER_X + 10, BELT_Y)] + BELT[1:5] + [(BATTER_X + 186, BELT_Y)], depth=1))
    parts.append(belt([(x[3] + 10, BELT_Y), (x[3] + 186, BELT_Y)]))
    parts.append(belt([(FRY_X + 6, BELT_Y)] + BELT[5:9] + [(FRY_X + 188, BELT_Y)], r=4, depth=1))
    for k in range(4):  # short transfer conveyors that link the machines across the card gaps
        parts.append(belt([(x[k] + 199, BELT_Y), (x[k + 1] - 3, BELT_Y)], r=4))
    # beds of loose flour and crumb lying on the mesh
    parts.append(flow("bp-flour-bed", f"M{x[1] + 33} {BELT_Y - 1.6}H{x[1] + 130}", SPEED, (1.5, 1.7)))
    parts.append(flow("bp-crumb-bed", f"M{x[3] + 38} {BELT_Y - 2.2}H{x[3] + 144}", SPEED, (2.3, 1.5)))
    return "".join(parts)


STAGES = [("forming", forming), ("predust", predust), ("batter", batter), ("breading", breading), ("frying", frying)]


def render(labels, aria_label):
    """labels: five (stage label, series, range) tuples in process order."""
    nodes = []
    for (key, art), x, (stage, series, size) in zip(STAGES, CARD_X, labels):
        active = " is-active" if key == "forming" else ""
        nodes.append(
            f'<g class="bp-node{active}" data-stage="{key}" transform="translate({x} 0)">'
            f'<rect class="bp-card" y="{CARD_Y}" width="{CARD_W}" height="{CARD_H}" rx="10"/>'
            f'<text class="bp-label" x="14" y="36">{stage}</text>{art()}'
            f'<text class="bp-series" x="14" y="226">{series}</text>'
            f'<text class="bp-size" x="182" y="226" text-anchor="end">{size}</text></g>'
        )
    clips = "".join(
        f'<clipPath id="bpz-{c}"><rect x="{a if c != "raw" else a - 20}" y="60" width="{b - a if c != "raw" else b - a + 20}" height="140"/></clipPath>'
        for c, a, b in ZONES
    )
    config = json.dumps({
        "belt": BELT, "pitch": PITCH, "cycle": CYCLE, "dropX": DROP_X, "beltY": BELT_Y, "endX": END_X,
        "zones": {c: [a, b] for c, a, b in ZONES}, "fry": [FRY_FROM, FRY_TO],
    }, separators=(",", ":"))
    return f'''<svg class="blueprint-svg" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="{aria_label}" data-line='{config}'>
<defs>{clips}<clipPath id="bpc-auger"><path d="M62 78H94V124H62Z"/></clipPath><clipPath id="bpc-flour-screw"><path d="M35 176H149L143 190H35Z"/></clipPath><clipPath id="bpc-screw"><path d="M48 172H156V188H48Z"/></clipPath><clipPath id="bpc-scrape"><path d="M22 191H174L165 201H31Z"/></clipPath></defs>
{"".join(nodes)}
<g class="bp-run">{belts()}{products()}{fronts()}</g>
</svg>'''
