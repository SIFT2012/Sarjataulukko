"""Sileäreunaiset käsipalloilijasiluetit SIF CT12 -taustakuvaan.

Vartalo piirretään ensin bittikartaksi luurangosta (kapenevat raajat, lihasmuodot,
sormet, hulmuavat hiukset). Pehmennys sulauttaa nivelet orgaaniseksi muodoksi,
ja reuna muunnetaan sileiksi Bézier-käyriksi SVG:hen.
"""
import math
import numpy as np
import cv2

S = 4  # piirtotarkkuus suhteessa SVG-koordinaatteihin

def P(p):
    return (int(round(p[0] * S)), int(round(p[1] * S)))

def capsule(img, p1, r1, p2, r2):
    (x1, y1), (x2, y2) = p1, p2
    d = math.hypot(x2 - x1, y2 - y1) or 1e-6
    a = math.atan2(y2 - y1, x2 - x1)
    b = math.acos(max(-1, min(1, (r1 - r2) / d)))
    pts = []
    for t in np.linspace(a + b, a + 2 * math.pi - b, 24):
        pts.append((x1 + r1 * math.cos(t), y1 + r1 * math.sin(t)))
    for t in np.linspace(a - b, a + b, 24):
        pts.append((x2 + r2 * math.cos(t), y2 + r2 * math.sin(t)))
    cv2.fillPoly(img, [np.array([P(p) for p in pts], np.int32)], 255, cv2.LINE_AA)

def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def chain(img, pts):
    """[(x, y, r), ...] kapeneva ketju."""
    for (x1, y1, r1), (x2, y2, r2) in zip(pts, pts[1:]):
        capsule(img, (x1, y1), r1, (x2, y2), r2)

def leg(img, hip, knee, ankle, toe, thigh=15, kneer=9.5, calf=11, ank=5.2):
    chain(img, [(*hip, thigh), (*lerp(hip, knee, .45), thigh * .9), (*knee, kneer)])
    c = lerp(knee, ankle, .32)
    chain(img, [(*knee, kneer), (*c, calf), (*ankle, ank)])
    # kenkä: kantapää + kärki
    heel = lerp(ankle, toe, -.15)
    chain(img, [(*heel, 6.5), (*lerp(ankle, toe, .5), 6.2), (*toe, 4.8)])

def arm(img, sh, el, wr, up=8.5, elr=5.8, fore=6.6, wrr=4.0):
    chain(img, [(*sh, up + 1.5), (*lerp(sh, el, .45), up), (*el, elr)])
    chain(img, [(*el, elr), (*lerp(el, wr, .3), fore), (*wr, wrr)])

def hand(img, wr, direction, spread=1.0, length=15):
    """Avoin kämmen ja harotetut sormet suuntaan `direction` (asteina)."""
    a = math.radians(direction)
    palm = (wr[0] + 6 * math.cos(a), wr[1] + 6 * math.sin(a))
    capsule(img, wr, 4.2, palm, 5.2)
    for i, off in enumerate((-38, -16, 0, 14, 30)):
        aa = a + math.radians(off * spread)
        ln = length * (0.62 if i == 0 else (0.9 if i in (1, 3) else 1.0) if i < 4 else 0.75)
        base = (palm[0] + 3.5 * math.cos(aa), palm[1] + 3.5 * math.sin(aa))
        tip = (base[0] + ln * math.cos(aa), base[1] + ln * math.sin(aa))
        capsule(img, base, 1.9, tip, 1.3)

def torso(img, neck, sh_l, sh_r, waist, hip_c, hw=16):
    """Vartalo: hartiat -> rinta -> vyötärö -> lantio (+ paidan helma)."""
    ax = np.array(hip_c) - np.array(neck)
    n = np.array([-ax[1], ax[0]]) / (np.linalg.norm(ax) or 1)
    chest = lerp(neck, waist, .38)
    left = [sh_l, np.array(chest) + n * 15.5, np.array(waist) + n * 11.5, np.array(hip_c) + n * hw]
    right = [np.array(hip_c) - n * hw, np.array(waist) - n * 11.5, np.array(chest) - n * 15.5, sh_r]
    pts = [tuple(p) for p in left + right]
    cv2.fillPoly(img, [np.array([P(p) for p in pts], np.int32)], 255, cv2.LINE_AA)
    capsule(img, sh_l, 8.5, sh_r, 8.5)
    # shortsit: lantio levenee hieman
    capsule(img, tuple(np.array(hip_c) + n * 8), 14.5, tuple(np.array(hip_c) - n * 8), 14.5)

def head(img, c, rot, neck):
    capsule(img, neck, 6.2, lerp(neck, c, .7), 6.6)
    cv2.ellipse(img, P(c), (int(12.5 * S), int(15.5 * S)), rot, 0, 360, 255, -1, cv2.LINE_AA)

def hair(img, root, d, length=55, strands=4, wave=7, width=6.0, phase=0.0, bend=0.35):
    """Hulmuava poninhäntä: paksu kapeneva tupsu, joka hajoaa kärjestä suortuviksi."""
    a = math.radians(d)
    def curve(L, w0, off, ph, t0=0.0, start=None):
        pts = []
        for i in range(25):
            t = t0 + (1 - t0) * i / 24
            ang = a + bend * t * t + off * (t - t0)
            w = wave * math.sin(t * math.pi * 1.3 + ph) * t
            x = root[0] + L * t * math.cos(ang) - w * math.sin(ang)
            y = root[1] + L * t * math.sin(ang) + w * math.cos(ang)
            k = (i / 24)
            pts.append((x, y, max(0.45, w0 * (1 - k) ** 1.1)))
        return pts
    # päätupsu
    chain(img, curve(length * .78, width * 1.35, 0, phase))
    # kärjen suortuvat
    for k in range(strands):
        off = (k - (strands - 1) / 2) * 0.16
        chain(img, curve(length * (0.92 + 0.08 * (k % 2)), width * .55, off, phase + k * .5, t0=.42))
    # hiuslenkki
    cv2.circle(img, P(root), int(width * 1.15 * S), 255, -1, cv2.LINE_AA)

def ball(img, c, r=14.5):
    cv2.circle(img, P(c), int(r * S), 255, -1, cv2.LINE_AA)

def smooth(mask, body_blur=3.2):
    """Pehmentää nivelet orgaanisiksi ja palauttaa terävän maskin."""
    k = int(body_blur * S) | 1
    b = cv2.GaussianBlur(mask, (k * 3 | 1, k * 3 | 1), body_blur * S)
    return np.where(b > 118, 255, 0).astype(np.uint8)

def to_path(mask, step=2.2, ox=0, oy=0):
    """Reunat -> sileät kuutiolliset Bézier-käyrät (Catmull-Rom)."""
    cnts, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cnts:
        if cv2.contourArea(c) < (2.5 * S) ** 2:
            continue
        pts = c[:, 0, :].astype(float) / S
        # tasavälinen otanta
        seg = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([pts, pts[:1]]), axis=0).T))]
        n = max(8, int(seg[-1] / step))
        ts = np.linspace(0, seg[-1], n, endpoint=False)
        loop = np.vstack([pts, pts[:1]])
        q = np.c_[np.interp(ts, seg, loop[:, 0]), np.interp(ts, seg, loop[:, 1])]
        # kevyt tasoitus
        q = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4
        q += (ox, oy)
        m = len(q)
        d = [f"M{q[0][0]:.1f} {q[0][1]:.1f}"]
        for i in range(m):
            p0, p1, p2, p3 = q[i - 1], q[i], q[(i + 1) % m], q[(i + 2) % m]
            c1 = p1 + (p2 - p0) / 6
            c2 = p2 - (p3 - p1) / 6
            d.append(f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
        out.append("".join(d) + "Z")
    return " ".join(out)

def figure(draw_body, draw_fine, w=800, h=520):
    m = np.zeros((h * S, w * S), np.uint8)
    draw_body(m)
    m = smooth(m)
    f = np.zeros_like(m)
    draw_fine(f)  # sormet ja hiukset: vain kevyt pehmennys, jotta kärjet säilyvät
    f = smooth(f, 0.6)
    return to_path(cv2.max(m, f))

# ---------------- Asennot ----------------

def shooter_body(m):
    # hyppyheitto, katse oikealle; pallokäsi takana ylhäällä, polvi ylhäällä
    nk, hc = (588, 172), (584, 276)
    head(m, (593, 151), 14, nk)
    torso(m, nk, (606, 186), (568, 184), (587, 242), hc)
    arm(m, (570, 188), (542, 196), (530, 175))           # heittokäsi, pallo olkapään yläpuolella
    arm(m, (606, 188), (640, 180), (674, 164))           # tasapainokäsi eteen
    leg(m, (594, 282), (638, 298), (624, 352), (645, 362))            # polvi ylös
    leg(m, (575, 284), (566, 344), (520, 330), (503, 316), thigh=14)  # takajalka koukussa

def shooter_fine(m):
    hand(m, (674, 164), -22, spread=1.1)
    hand(m, (530, 175), -110, spread=0.7, length=9)
    hair(m, (579, 141), 193, length=66, strands=4, wave=5, width=6.0, bend=-0.12)

def defender_body(m):
    # puolustaja, katse vasemmalle, kädet ylhäällä torjumassa, pieni hyppy polvet koukussa
    nk, hc = (726, 196), (729, 290)
    head(m, (723, 175), -8, nk)
    torso(m, nk, (709, 210), (745, 210), (728, 256), hc, hw=15.5)
    arm(m, (711, 212), (698, 176), (692, 136))
    arm(m, (743, 212), (758, 176), (764, 138))
    leg(m, (720, 296), (700, 340), (716, 390), (698, 398))
    leg(m, (738, 296), (752, 344), (762, 394), (744, 404), thigh=14)

def defender_fine(m):
    hand(m, (692, 136), -102, spread=1.15)
    hand(m, (764, 138), -78, spread=1.15)
    hair(m, (735, 160), 35, length=40, strands=3, wave=5, width=5.4, phase=1.2, bend=0.6)

def runner_body(m):
    # juoksija taustalla, pallo kädessä
    nk, hc = (452, 238), (446, 318)
    head(m, (456, 218), 16, nk)
    torso(m, nk, (466, 250), (436, 250), (448, 288), hc, hw=15)
    arm(m, (438, 252), (420, 276), (424, 302), up=7.5)
    arm(m, (464, 252), (486, 268), (506, 254), up=7.5)
    leg(m, (454, 322), (486, 346), (480, 398), (498, 406), thigh=13.5, calf=10)
    leg(m, (438, 322), (420, 368), (380, 384), (366, 374), thigh=13, calf=10)

def runner_fine(m):
    hair(m, (444, 210), 188, length=46, strands=3, wave=5, width=5.0, phase=.5, bend=0.15)
    hand(m, (424, 302), 95, spread=.8, length=11)

BALLS = [((524, 161), 15), ((514, 246), 11)]

def build():
    shooter = figure(shooter_body, shooter_fine)
    defender = figure(defender_body, defender_fine)
    runner = figure(runner_body, runner_fine)
    def ball_svg(c, r):
        x, y = c
        return (f'<g transform="translate({x} {y})"><circle r="{r}" fill="#ffd100"/>'
                f'<path d="M{-r} 0 Q0 {-r*.45:.1f} {r} 0 M0 {-r} Q{-r*.45:.1f} 0 0 {r} '
                f'M{-r*.7:.1f} {-r*.7:.1f} Q0 {-r*.15:.1f} {r*.7:.1f} {r*.7:.1f}" fill="none" '
                f'stroke="#0a5a2c" stroke-width="{r*.11:.1f}" opacity=".7"/></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 520" preserveAspectRatio="xMaxYMid slice">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0c6a33"/><stop offset=".55" stop-color="#0a5a2c"/><stop offset="1" stop-color="#05391b"/>
    </linearGradient>
    <radialGradient id="glow" cx=".74" cy=".5" r=".42">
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
  <g transform="translate(0 40)">
    <path d="{runner}" fill="#0a4a25"/>
    {ball_svg(*BALLS[1])}
    <path d="{defender}" fill="#063a1d"/>
    <g stroke="#ffd100" stroke-linecap="round" fill="none" opacity=".55">
      <path d="M497 157 l-70 10" stroke-width="5"/><path d="M501 177 l-80 4" stroke-width="3"/><path d="M505 195 l-55 10" stroke-width="2"/>
    </g>
    <path d="{shooter}" fill="#032b16"/>
    <text x="588" y="226" font-family="Arial Black,Arial,sans-serif" font-weight="900" font-size="26" fill="#ffd100" text-anchor="middle" transform="rotate(-3 588 216)">15</text>
    {ball_svg(*BALLS[0])}
  </g>
</svg>
'''

if __name__ == "__main__":
    import sys, pathlib
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "hero.svg")
    out.write_text(build())
    print("kirjoitettu", out, out.stat().st_size, "tavua")
