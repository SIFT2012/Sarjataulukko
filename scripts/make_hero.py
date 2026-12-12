"""Piirtää SIF CT12 -taustakuvan: realistiset pelaajasiluetit SVG:nä.

Kehot rakennetaan luurangosta: jokainen raaja on kapeneva muoto kahden
nivelympyrän välillä, joten mittasuhteet ja lihasmuodot pysyvät luonnollisina.
"""
import math

def capsule(p1, r1, p2, r2):
    """Kapeneva raaja: kahden ympyrän ulkotangentit + kaaret."""
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy) or 1e-6
    a = math.atan2(dy, dx)
    b = math.acos(max(-1, min(1, (r1 - r2) / d)))
    t1a, t1b = a + b, a - b
    P = lambda x, y, r, t: (x + r * math.cos(t), y + r * math.sin(t))
    A, B = P(x1, y1, r1, t1a), P(x2, y2, r2, t1a)
    C, D = P(x2, y2, r2, t1b), P(x1, y1, r1, t1b)
    f = lambda p: f"{p[0]:.1f} {p[1]:.1f}"
    return (f"M{f(A)} L{f(B)} A{r2:.1f} {r2:.1f} 0 0 0 {f(C)} "
            f"L{f(D)} A{r1:.1f} {r1:.1f} 0 0 0 {f(A)} Z")

def limb(points):
    """Ketju nivelpisteitä [(x, y, säde), ...]."""
    return "".join(capsule(points[i][:2], points[i][2], points[i + 1][:2], points[i + 1][2])
                   for i in range(len(points) - 1))

def ell(cx, cy, rx, ry, rot=0):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({rot} {cx} {cy})"/>'

def player(j, number=None, numcolor="#ffd100", ponytail=None, flip=False):
    """j = nivelet. Palauttaa siluetin SVG-ryhmän sisällön."""
    out = []
    p = []  # polut
    # jalat
    p.append(limb([j["hipB"] + (14,), j["kneeB"] + (9.5,), j["ankleB"] + (5.5,)]))
    p.append(limb([j["hipF"] + (14,), j["kneeF"] + (9.5,), j["ankleF"] + (5.5,)]))
    # pohkeet hieman paksummiksi: lisäkapseli polvesta pohkeen keskelle
    for k, a in (("kneeB", "ankleB"), ("kneeF", "ankleF")):
        (x1, y1), (x2, y2) = j[k], j[a]
        mid = (x1 + (x2 - x1) * .35, y1 + (y2 - y1) * .35)
        p.append(capsule(j[k], 9.5, mid, 10.5) + capsule(mid, 10.5, j[a], 5.5))
    # kengät
    for a, t in (("ankleB", "toeB"), ("ankleF", "toeF")):
        p.append(capsule(j[a], 6.5, j[t], 5))
    # vartalo: hartiat -> vyötärö -> lantio
    sL, sR, w, h = j["shF"], j["shB"], j["waist"], j["hip"]
    nx, ny = j["neck"]
    sd = 1 if sL[0] >= sR[0] else -1  # kumpaan suuntaan pelaaja katsoo
    torso = (f"M{sR[0]} {sR[1]} Q{nx} {ny - 4} {sL[0]} {sL[1]} "
             f"Q{sL[0] + 4*sd} {(sL[1] + w[1]) / 2} {w[0] + 12*sd} {w[1]} "
             f"Q{h[0] + 17*sd} {h[1] - 8} {h[0] + 16*sd} {h[1] + 6} "
             f"L{h[0] - 16*sd} {h[1] + 6} Q{h[0] - 17*sd} {h[1] - 8} {w[0] - 12*sd} {w[1]} "
             f"Q{sR[0] - 4*sd} {(sR[1] + w[1]) / 2} {sR[0]} {sR[1]} Z")
    p.append(torso)
    # shortsit (hieman leveämmät reisien yläosassa)
    for hp, kn in (("hipB", "kneeB"), ("hipF", "kneeF")):
        (x1, y1), (x2, y2) = j[hp], j[kn]
        p.append(capsule(j[hp], 16, (x1 + (x2 - x1) * .38, y1 + (y2 - y1) * .38), 14.5))
    # kaula ja pää
    p.append(capsule(j["neck"], 6.5, j["head"], 6.5))
    # kädet
    p.append(limb([j["shB"] + (8,), j["elB"] + (6,), j["wrB"] + (4.2,)]))
    p.append(limb([j["shF"] + (8,), j["elF"] + (6,), j["wrF"] + (4.2,)]))
    # hauis/olkapää
    for s, e in (("shB", "elB"), ("shF", "elF")):
        (x1, y1), (x2, y2) = j[s], j[e]
        p.append(capsule(j[s], 9, (x1 + (x2 - x1) * .4, y1 + (y2 - y1) * .4), 7.2))
    out.extend(f'<path d="{d}"/>' for d in p)
    hx, hy = j["head"]
    out.append(ell(hx, hy, 12.5, 15, j.get("headrot", 0)))
    # kämmenet
    for wr, hd in (("wrB", "handB"), ("wrF", "handF")):
        if hd in j:
            out.append(f'<path d="{capsule(j[wr], 4.5, j[hd], 5.5)}"/>')
    # poninhäntä
    if ponytail:
        out.append(f'<path d="{ponytail}"/>')
    # paidan numero
    if number:
        cx = (sL[0] + sR[0] + w[0] * 2) / 4
        cy = (sL[1] + sR[1] + w[1] * 2) / 4 + 2
        mx, my = (sL[0] + sR[0]) / 2, (sL[1] + sR[1]) / 2
        rot = math.degrees(math.atan2(mx - w[0], w[1] - my))
        out.append(f'<text x="{cx:.1f}" y="{cy + 9:.1f}" font-family="Arial Black,Arial,sans-serif" '
                   f'font-weight="900" font-size="27" fill="{numcolor}" text-anchor="middle" '
                   f'transform="rotate({rot:.1f} {cx:.1f} {cy:.1f})">{number}</text>')
    return "\n".join(out)

# --- 1. Hyppyheitto (nro 15), katse oikealle, heittokäsi takana ylhäällä ---
shooter = dict(
    head=(600, 148), headrot=12, neck=(597, 170),
    shB=(581, 186), shF=(616, 189),
    elB=(552, 162), wrB=(546, 118), handB=(547, 106),
    elF=(644, 214), wrF=(672, 206), handF=(683, 204),
    waist=(597, 250), hip=(595, 286), hipB=(584, 290), hipF=(606, 290),
    kneeF=(646, 312), ankleF=(637, 374), toeF=(657, 384),
    kneeB=(572, 350), ankleB=(538, 398), toeB=(526, 416),
)
shooter_tail = "M590 136 Q566 128 556 150 Q548 172 566 192 Q562 168 574 156 Q582 148 592 146 Z"

# --- 2. Puolustaja, katse vasemmalle, kädet ylhäällä torjumassa ---
defender = dict(
    head=(0, -150), headrot=-6, neck=(2, -128),
    shB=(18, -114), shF=(-16, -114),
    elB=(28, -150), wrB=(30, -188), handB=(30, -200),
    elF=(-22, -152), wrF=(-20, -190), handF=(-19, -202),
    waist=(2, -62), hip=(2, -30), hipB=(13, -26), hipF=(-9, -26),
    kneeF=(-20, 32), ankleF=(-14, 92), toeF=(-32, 98),
    kneeB=(22, 30), ankleB=(30, 90), toeB=(12, 96),
)
defender_tail = "M10 -162 Q30 -168 36 -150 Q40 -132 30 -118 Q30 -136 22 -146 Q16 -152 8 -152 Z"

# --- 3. Juokseva pelaaja taustalla, pallo kädessä ---
runner = dict(
    head=(0, -152), headrot=18, neck=(-3, -130),
    shB=(-16, -116), shF=(14, -114),
    elB=(-40, -92), wrB=(-46, -64), handB=(-46, -54),
    elF=(32, -90), wrF=(54, -108), handF=(62, -114),
    waist=(-6, -64), hip=(-8, -32), hipB=(-18, -28), hipF=(2, -28),
    kneeF=(40, 4), ankleF=(30, 66), toeF=(50, 74),
    kneeB=(-36, 30), ankleB=(-76, 52), toeB=(-90, 42),
)
runner_tail = "M-10 -162 Q-34 -168 -42 -148 Q-46 -128 -34 -112 Q-34 -132 -24 -144 Q-16 -150 -6 -150 Z"

def ball(cx, cy, r, seam="#0a5a2c"):
    return (f'<g transform="translate({cx} {cy})"><circle r="{r}" fill="#ffd100"/>'
            f'<path d="M{-r} 0 Q0 {-r*.45} {r} 0 M0 {-r} Q{-r*.45} 0 0 {r} M{-r*.7} {-r*.7} Q0 {-r*.15} {r*.7} {r*.7}" '
            f'fill="none" stroke="{seam}" stroke-width="{r*.11:.1f}" opacity=".7"/></g>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 520" preserveAspectRatio="xMaxYMid slice">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0c6a33"/><stop offset=".55" stop-color="#0a5a2c"/><stop offset="1" stop-color="#05391b"/>
    </linearGradient>
    <radialGradient id="glow" cx=".74" cy=".42" r=".42">
      <stop offset="0" stop-color="#ffd100" stop-opacity=".3"/><stop offset="1" stop-color="#ffd100" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="streak" x1="0" x2="1">
      <stop offset="0" stop-color="#ffd100" stop-opacity="0"/><stop offset="1" stop-color="#ffd100" stop-opacity=".9"/>
    </linearGradient>
  </defs>
  <rect width="800" height="520" fill="url(#g)"/>
  <rect width="800" height="520" fill="url(#glow)"/>
  <g fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="4">
    <path d="M840 40 A280 280 0 0 0 840 600"/>
    <path d="M840 -80 A400 400 0 0 0 840 720" stroke-dasharray="22 18"/>
  </g>
  <g transform="rotate(-18 400 260)">
    <rect x="-40" y="130" width="560" height="10" rx="5" fill="url(#streak)" opacity=".32"/>
    <rect x="80" y="180" width="430" height="5" rx="2.5" fill="url(#streak)" opacity=".45"/>
    <rect x="-80" y="310" width="600" height="18" rx="9" fill="url(#streak)" opacity=".16"/>
    <rect x="150" y="360" width="360" height="6" rx="3" fill="url(#streak)" opacity=".4"/>
  </g>

  <g transform="translate(0 62)">
  <!-- taustalla juokseva pelaaja -->
  <g transform="translate(455 330) scale(.72)" fill="#073f20" opacity=".9">
    {player(runner, ponytail=runner_tail)}
  </g>
  {ball(455 + 66*.72, 330 - 118*.72, 11*.72*1.4)}

  <!-- puolustaja -->
  <g transform="translate(735 300) scale(.9)" fill="#05351b">
    {player(defender, ponytail=defender_tail)}
  </g>

  <!-- vauhtiviivat pallolle -->
  <g stroke="#ffd100" stroke-linecap="round" fill="none" opacity=".55">
    <path d="M520 92 l-70 14" stroke-width="5"/>
    <path d="M523 118 l-88 10" stroke-width="3"/>
    <path d="M530 142 l-55 16" stroke-width="2"/>
  </g>

  <!-- hyppyheitto nro 15 -->
  <g fill="#032b16">
    {player(shooter, number="15", ponytail=shooter_tail)}
  </g>
  {ball(548, 96, 15)}
  </g>
</svg>
'''
open(__import__("pathlib").Path(__file__).parent.parent / "public" / "hero.svg", "w").write(svg)
print("ok")
