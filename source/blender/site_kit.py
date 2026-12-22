"""Close-up quality buildings, gate, cranes and site kit. Run after hero_kit.py with the same arguments."""
import os
_H = os.path.dirname(os.path.abspath(__file__)); _t = open(os.path.join(_H, "hero_kit.py"), encoding="utf-8").read(); exec(compile(_t[:_t.index("# ------------------------------------------------------------ container, origin")], "helpers", "exec"))
for n, c in dict(Blind=(.42, .42, .39), Timber=(.33, .21, .10), Net=(.04, .16, .07)).items(): m = bpy.data.materials.new(n); MATS[n] = (*c, .7, 0)
random.seed(23); G_, W_, K_, R_, Y_, C_ = "SteelGrey", "White", "Rubber", "Rust", "MachineYellow", "Concrete"

def ibeam(b, p, q, d=.5, w=.28, mat=G_, up=None):
    p, q = Vector(p), Vector(q); e = q - p; M = e.to_track_quat("X", "Z" if abs(e.normalized().z) < .95 else "Y").to_matrix(); c = (p + q) / 2; L = e.length
    b.d.box(c, (L, .02, d), mat, M); [b.d.box(c + M @ Vector((0, 0, s * (d / 2 - .012))), (L, w, .024), mat, M) for s in (-1, 1)]
def tlat(b, p, q, w, h, step, r, mat, r2=None):
    """Tubular lattice with four chords."""
    p, q = Vector(p), Vector(q); e = q - p; L = e.length; M = e.to_track_quat("X", "Z" if abs(e.normalized().z) < .95 else "Y").to_matrix(); P = lambda x, y, z: p + M @ Vector((x, y, z)); r2 = r2 or r * .5; n = max(1, round(L / step))
    for y in (-w / 2, w / 2):
        for z in (-h / 2, h / 2): b.d.cyl(P(0, y, z), P(L, y, z), r, mat, 10)
    for i in range(n):
        a, c = L * i / n, L * (i + 1) / n; s = 1 if i % 2 else -1
        for y in (-w / 2, w / 2): b.d.cyl(P(a, y, s * h / 2), P(c, y, -s * h / 2), r2, mat, 6); b.d.cyl(P(c, y, -h / 2), P(c, y, h / 2), r2, mat, 6)
        for z in (-h / 2, h / 2): b.d.cyl(P(a, s * w / 2, z), P(c, -s * w / 2, z), r2, mat, 6); b.d.cyl(P(c, -w / 2, z), P(c, w / 2, z), r2, mat, 6)
def corr(b, o, ax, L, up, H, mat, pitch=.32, dep=.045):
    """Profiled sheet: origin, direction, length, up vector (may slope), height."""
    o, ax, up = Vector(o), Vector(ax).normalized(), Vector(up).normalized(); nn = ax.cross(up); n = max(1, round(L / pitch)); p = L / n; vs = []
    for i in range(n):
        for a, d in ((0, 0), (.3, 0), (.42, 1), (.88, 1)): q = o + ax * (i + a) * p + nn * d * dep; vs += [q, q + up * H]
    vs += [o + ax * L, o + ax * L + up * H]; b.d.add(vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(vs) // 2 - 1)], mat)
def shutter(b, x, y, z, w, h, s, mat=W_):
    n = int(h / .1)
    for i in range(n): b.d.box((x, y + s * (.02 if i % 2 else .035), z + (i + .5) * h / n), (w, .03, h / n), mat)
    for q in (-1, 1): b.box((x + q * (w / 2 + .1), y + s * .06, z + h / 2), (.2, .16, h + .2), G_)
    b.box((x, y + s * .16, z + h + .25), (w + .5, .4, .5), G_)

# ------------------------------------------------------------ warehouse 90 x 42, eaves 12, ridge 16
def shed(b, stage, L=90, W=42, H=12, R=4):
    n = 10; b.box((0, 0, .2), (L + 2, W + 2, .4), C_); X = [-L / 2 + L * i / n for i in range(n + 1)]; sl = Vector((0, W / 2, R)).normalized()
    for x in X:
        for s in (-1, 1):
            ibeam(b, (x, s * W / 2, .4), (x, s * W / 2, H), .55, .3); ibeam(b, (x, s * W / 2, H - .2), (x, 0, H + R - .2), .6, .28); ibeam(b, (x, s * W / 2, H - 1.9), (x, s * (W / 2 - 3.2), H + .3), .35, .2)
            b.d.box((x, s * W / 2, .43), (.8, .6, .05), G_); [b.bolt((x + a, s * W / 2 + c, .45), (0, 0, 1), .035) for a in (-.3, .3) for c in (-.2, .2)]
    for s in (-1, 1):
        for k in range(10): t = k / 9; b.d.beam((-L / 2, s * W / 2 * (1 - t), H + R * t + .12), (L / 2, s * W / 2 * (1 - t), H + R * t + .12), .08, G_, .2)
        for z in (2.6, 5, 7.4, 9.8): b.d.beam((-L / 2, s * (W / 2 + .1), z), (L / 2, s * (W / 2 + .1), z), .08, G_, .2)
        for i in (0, 4, 9): [b.d.cyl((X[i + a], s * W / 2, .6), (X[i + 1 - a], s * W / 2, H - .4), .04, G_, 6) for a in (0, 1)]
    if stage == 1:
        [b.d.box((random.uniform(-40, 40), random.uniform(-15, 15), .44), (4, 2.2, .03), "Timber", Matrix.Rotation(random.random(), 3, "Z")) for _ in range(9)]; return
    a, e = (-L / 2, L / 2) if stage == 3 else (-L / 2, 9); full = stage == 3; o_ = .45
    for s in (-1, 1):
        corr(b, ((a if s < 0 else e), s * (W / 2 + .2), .7), (1 if s < 0 else -1, 0, 0), e - a, U, H - .5, "Cladding"); b.box(((a + e) / 2, s * (W / 2 + .24), .85), (e - a, .3, .9), C_)
        hyp = math.hypot(W / 2 + o_, R * (W / 2 + o_) / (W / 2)); y0 = s * (W / 2 + o_); z0 = H + .3 - R * o_ / (W / 2)
        for x0, x1, mt in ([(X[i], X[i + 1], "RoofBlue") for i in range(n) if X[i + 1] <= e + .1]): corr(b, ((x0 if s < 0 else x1), y0, z0), (1 if s < 0 else -1, 0, 0), x1 - x0, (0, -s * W / 2, R), hyp, mt, .36, .05)
        for i in range(n):
            if X[i + 1] <= e: c = Vector(((X[i] + X[i + 1]) / 2, s * W * .27, H + .39 + R * .46)); b.d.box(c, (1.0, 6.5, .03), "Blind", Matrix.Rotation(-s * math.atan2(R, W / 2), 3, "X"))
        b.d.box(((a + e) / 2, s * (W / 2 + .55), H + .12), (e - a + .6, .24, .2), W_); [b.cyl((x, s * (W / 2 + .5), .4), (x, s * (W / 2 + .5), H + .1), .09, W_, 12) for x in X if x <= e and (s > 0 or not full or min(abs(x + L / 2 - 8 - i * 10.5) for i in range(8)) > 3)]
    for sx, on in ((-1, True), (1, full)):
        if not on: continue
        x = sx * (L / 2 + .2); corr(b, (x, (W / 2 if sx < 0 else -W / 2), .7), (0, -1 if sx < 0 else 1, 0), W, U, H - .5, "Cladding")
        for k in range(42): y = -W / 2 + k + .5; h = R * (1 - abs(y) / (W / 2)); b.d.box((x, y, H + .2 + h / 2), (.05, 1.0, h), "Cladding")
        for s in (-1, 1): b.d.beam((x + sx * .06, s * (W / 2 + .3), H + .3), (x + sx * .06, 0, H + R + .45), .08, W_, .35)
        for y in (-9, 9): shutter2 = [b.d.box((x + sx * (.08 if i % 2 else .1), y, .5 + i * .12), (.03, 6, .12), W_) for i in range(48)]; [b.box((x + sx * .1, y + q * 3.12, 3.4), (.2, .22, 6), G_) for q in (-1, 1)]; [b.cyl((x + sx * 1, y + q * 3.6, .4), (x + sx * 1, y + q * 3.6, 1.5), .11, Y_) for q in (-1, 1)]
        b.d.box((x + sx * .1, 0, 1.55), (.06, 1.0, 2.2), CB); b.light((x + sx * .5, 0, 3.6)); b.text("MERIDIA LOGISTICS", (x + sx * .16, 0, 9.4), 2.0, (0, sx, 0), U, CB)
    if not full: return
    b.d.beam((-L / 2, 0, H + R + .42), (L / 2, 0, H + R + .42), .9, W_, .1)
    for i in range(1, n): b.cyl((X[i], 0, H + R + .3), (X[i], 0, H + R + 1.1), .42, G_, 24); b.d.loft([[(X[i] + r * math.cos(t), r * math.sin(t), H + R + z) for t in [k * pi / 12 for k in range(24)]] for z, r in ((1.1, .5), (1.3, .68), (1.6, .72), (1.85, .5), (1.95, .1))], G_)
    b.d.box((0, -W / 2 - .29, H - 1.5), (L - 5, .04, .9), "Blind"); [b.d.box((-L / 2 + 3 + k * 2, -W / 2 - .31, H - 1.5), (.07, .05, .95), G_) for k in range(43)]
    b.box((0, -W / 2 - 1.6, .62), (L - 2, 2.9, 1.16), C_)
    for i in range(8):                                    # loading docks facing the yard
        x = -L / 2 + 8 + i * 10.5; y = -W / 2 - .3; shutter(b, x, y, 1.25, 3.4, 3.9, -1); b.d.box((x, y - 1.5, 1.23), (2.3, 2.5, .05), G_); [b.box((x + q * 1.5, y - 2.85, .85), (.35, .22, .6), K_) for q in (-1, 1)]
        for q in (-1, 1): b.box((x + q * 2.0, y - .35, 3.1), (.55, .75, 3.9), K_)
        b.box((x, y - .35, 5.3), (4.5, .75, .5), K_); b.box((x, y - 1.8, 6.3), (4.6, 3.4, .1), "RoofBlue"); [b.d.cyl((x + q * 2.1, y - 3.3, 6.3), (x + q * 2.1, y, 8.1), .035, G_) for q in (-1, 1)]; b.text(str(i + 1), (x, y - 3.52, 6.3), .01, (1, 0, 0), U); b.text(str(i + 1).zfill(2), (x + 2.75, y - .05, 5.6), .9, (1, 0, 0), U, CB)
        b.light((x, y - .7, 6.9)); [b.cyl((x + q * 2.6, y - 3.6, .4), (x + q * 2.6, y - 3.6, 1.35), .1, Y_) for q in (-1, 1)]; b.d.box((x + 2.9, y - .1, 2.3), (.35, .12, .5), G_)
    b.stair((L / 2 - 1.2, -W / 2 - 6.4, .4), (L / 2 - 1.2, -W / 2 - 3.1, 1.2), 1.2); b.rail([(-L / 2 + 1, -W / 2 - 3.0, 1.2), (-L / 2 + 5, -W / 2 - 3.0, 1.2)]); b.ladder((L / 2 + .6, 17, .4), 13, (1, 0, 0))
    for x in (-38, 22): b.box((x, -W / 2 - .5, 8.6), (1.4, .6, 1.0), W_); b.cyl((x, -W / 2 - .8, 8.6), (x, -W / 2 - .86, 8.6), .38, K_, 24)
for s in (1, 2, 3): b = H(); shed(b, s); b.finish("Warehouse_Stage%d" % s, .015)

# ------------------------------------------------------------ operations building 36 x 20, 6 floors, control tower
def office(b, stage, L=36, W=20, fh=4):
    F = {1: 4, 2: 6, 3: 6}[stage]; g = {1: 0, 2: 3, 3: 6}[stage]; b.box((0, 0, .25), (L + 5, W + 5, .5), C_); hx, hy = L / 2, W / 2
    for f in range(F + 1):
        b.box((0, 0, .4 + f * fh), (L, W, .3), C_)
        if f == F: continue
        for i in range(7):
            for y in (-hy + .8, 0, hy - .8): b.box((-hx + .8 + i * (L - 1.6) / 6, y, .5 + f * fh + fh / 2), (.55, .55, fh), C_)
    b.box((-9, 0, F * fh / 2 + .5), (5, 6, F * fh + (3 if stage > 1 else 0)), C_)
    for f in range(g):
        z = .55 + f * fh
        for s in (-1, 1):
            for k in range(24):
                x = -hx + (k + .5) * L / 24; b.d.box((x, s * (hy + .12), z + 2.35), (L / 24 - .06, .03, 2.7), "Glass"); (random.random() < .3) and b.d.box((x, s * (hy + .139), z + 3.7 - .3 * (q := random.uniform(.5, 3.5))), (L / 24 - .1, .006, .6 * q), "Blind"); b.d.box((x - L / 48, s * (hy + .2), z + 2), (.06, .2, fh), G_)
            for k in range(13):
                y = -hy + (k + .5) * W / 13; b.d.box((s * (hx + .12), y, z + 2.35), (.03, W / 13 - .06, 2.7), "Glass"); (random.random() < .3) and b.d.box((s * (hx + .139), y, z + 3.2), (.006, W / 13 - .1, 1.0), "Blind"); b.d.box((s * (hx + .2), y - W / 26, z + 2), (.2, .06, fh), G_)
            b.box((0, s * (hy + .14), z + .5), (L + .3, .12, .95), W_); b.box((s * (hx + .14), 0, z + .5), (.12, W + .3, .95), W_); b.d.box((0, s * (hy + .62), z + 3.75), (L + 1.2, .75, .05), W_); b.d.box((s * (hx + .62), 0, z + 3.75), (.75, W + 1.2, .05), W_)
            [b.d.box((0, s * (hy + .34 + j * .16), z + 3.7), (L + 1.2, .03, .14), G_) for j in range(5)]
    top = .55 + F * fh
    if stage == 1:
        for i in range(7):
            for y in (-hy + .8, 0, hy - .8): [b.d.cyl((-hx + .8 + i * (L - 1.6) / 6 + a, y + c, top), (-hx + .8 + i * (L - 1.6) / 6 + a, y + c, top + 1.5), .018, R_, 6) for a in (-.2, 0, .2) for c in (-.2, .2)]
        for f in range(2, F):
            for i in range(12):
                for y in (-6, -2, 2, 6): b.d.cyl((-hx + 2 + i * 2.9, y, .55 + f * fh), (-hx + 2 + i * 2.9, y, .3 + (f + 1) * fh), .035, "Orange", 6)
        for f in range(F + 1): b.rail([(-hx, -hy, .55 + f * fh), (hx, -hy, .55 + f * fh), (hx, hy, .55 + f * fh), (-hx, hy, .55 + f * fh), (-hx, -hy, .55 + f * fh)], 1.1, "Orange", .02, 3)
        b.box((6, 0, top + .1), (14, 12, .12), "Timber"); [b.d.box((12 * random.random() - 14, random.uniform(-6, 6), top + .15), (3, .1, .1), "Timber") for _ in range(30)]
    if stage == 2:                                        # tube scaffold, planks and netting round the open floors
        for s in (-1, 1):
            for i in range(16):
                for y in (1.0, 2.1): b.d.cyl((-hx + i * 2.4, s * (hy + y), .5), (-hx + i * 2.4, s * (hy + y), top + 1), .027, G_, 6)
            for k in range(13):
                z = 2.4 + k * 2
                for y in (1.0, 2.1): b.d.cyl((-hx, s * (hy + y), z), (hx, s * (hy + y), z), .025, G_, 6)
                b.d.cyl((-hx, s * (hy + 2.1), z + 1), (hx, s * (hy + 2.1), z + 1), .022, "Orange", 6); [b.d.box((-hx + 1.2 + i * 2.4, s * (hy + 1.55), z + .05), (2.36, .9, .045), "Timber") for i in range(15) if random.random() < .93]
            for i in range(0, 15, 3): [b.d.cyl((-hx + i * 2.4, s * (hy + 2.12), 2.4 + k * 4), (-hx + (i + 2) * 2.4, s * (hy + 2.12), 6.4 + k * 4), .024, G_, 6) for k in range(6)]
            for i in range(15):
                if random.random() < .6: b.d.box((-hx + 1.2 + i * 2.4, s * (hy + 2.18), 14 + random.choice((0, 4, 8))), (2.3, .015, 3.8), "Net")
        b.box((hx + 2.2, 0, top / 2 + 2), (1.6, 1.6, top + 4), G_) if False else tlat(b, (hx + 2.4, 0, .5), (hx + 2.4, 0, top + 4), 1.2, 1.2, 1.5, .05, Y_); b.box((hx + 4, 0, 9), (1.8, 2.6, 2.4), Y_)
    if stage == 3:
        b.box((0, 0, top + .45), (L + .5, W + .5, 1.0), W_); b.box((0, 0, top + .5), (L - .3, W - .3, 1.02), "ConcreteDark"); b.rail([(-hx, -hy, top + .95), (hx, -hy, top + .95), (hx, hy, top + .95), (-hx, hy, top + .95), (-hx, -hy, top + .95)], .9, G_)
        for x, y in ((-14, -5), (-14, 1), (-4, 6), (1, 6), (15, -6)): b.box((x, y, top + 2.1), (3.2, 2.2, 1.9), G_); [b.cyl((x + q, y, top + 3.05), (x + q, y, top + 3.15), .62, K_, 24) for q in (-.8, .8)]; [b.d.box((x, y - 1.12, top + 1.4 + j * .16), (2.9, .04, .05), "ConcreteDark") for j in range(9)]
        for y in (-3, 5): b.d.cyl((-13, y, top + 1.3), (13, y, top + 1.3), .16, G_, 12)
        tx, ty, tz = 8, 0, top; b.box((tx, ty, tz + 5), (5.6, 5.6, 9), W_); [b.d.box((tx + s * 2.82, ty, tz + 5), (.04, .5, 8), "Glass") for s in (-1, 1)]; [b.d.box((tx, ty + s * 2.82, tz + 5), (.5, .04, 8), "Glass") for s in (-1, 1)]
        ring = lambda r, z: [(tx + r * math.cos(a), ty + r * math.sin(a), z) for a in [k * pi / 8 + pi / 16 for k in range(16)]]
        b.loft([ring(3.4, tz + 9), ring(5.6, tz + 10.4), ring(5.8, tz + 10.9)], W_, False); b.loft([ring(5.3, tz + 10.9), ring(6.1, tz + 13.6)], "Glass", False); b.loft([ring(6.9, tz + 13.6), ring(6.9, tz + 14.1), ring(5.9, tz + 14.6)], W_, False)
        for p, q in zip(ring(5.33, tz + 10.9), ring(6.13, tz + 13.6)): b.d.beam(p, q, .13, W_)
        rr = ring(6.6, tz + 10.6); b.rail(rr + rr[:1], 1.05, G_, .024, 1.4); b.d.loft([ring(5.5, tz + 10.55), ring(6.8, tz + 10.55), ring(6.8, tz + 10.62), ring(5.5, tz + 10.62)], G_, False, False)
        tlat(b, (tx, ty, tz + 14.5), (tx, ty, tz + 22), .7, .7, .8, .035, "CraneRed"); b.d.cyl((tx, ty, tz + 22), (tx, ty, tz + 25), .03, W_); b.box((tx - 2.5, ty + 2, tz + 15.2), (.3, 3.4, .35), W_); b.cyl((tx - 2.5, ty + 2, tz + 14.5), (tx - 2.5, ty + 2, tz + 15), .15, W_); [b.d.cyl((tx + 3 * math.cos(a), ty + 3 * math.sin(a), tz + 14.5), (tx + 3 * math.cos(a), ty + 3 * math.sin(a), tz + 18), .02, W_, 6) for a in (0, 1, 2, 4, 5)]
        b.box((0, -hy - 3.4, 4.3), (13, 6.4, .35), W_); [b.cyl((x, -hy - 6, .5), (x, -hy - 6, 4.2), .18, W_) for x in (-5.8, 5.8)]; [b.box((0, -hy - 7 - k * .35, .4 - k * .13), (13, .36, .15), C_) for k in range(3)]
        for x in (-1.1, 1.1): b.d.box((x, -hy - .24, 1.9), (2.1, .05, 2.7), "Glass"); b.d.box((x * .15, -hy - .29, 1.8), (.05, .05, 1.2), G_)
        b.text("MERIDIA PORT AUTHORITY", (0, -hy - 6.62, 4.32), .32, (1, 0, 0), U, CB); b.text("PORT OPERATIONS CENTRE", (0, -hy - .3, top + .45), 1.15, (1, 0, 0), U, "HullNavy")
        for x in (-15, -11, 11, 15): b.cyl((x, -hy - 1.6, .4), (x, -hy - 1.6, .95), .9, C_, 24); b.d.loft([[(x + r * math.cos(a) * random.uniform(.8, 1.15), -hy - 1.6 + r * math.sin(a), z) for a in [k * pi / 8 for k in range(16)]] for z, r in ((.9, .7), (1.3, .95), (1.7, .8), (2.0, .2))], "Net")
        for x in (-9, -7.5, 9): b.cyl((x, -hy - 8, .1), (x, -hy - 8, 8.5), .05, W_); b.d.box((x + .95, -hy - 8, 7.7), (1.8, .02, 1.2), random.choice(("CraneBlue", "Orange", W_)))
for s in (1, 2, 3): b = H(); office(b, s); b.finish("Operations_Stage%d" % s, .015)

# ------------------------------------------------------------ gate: lanes run along Y, canopy 56 x 17
def gate(b, done):
    for x in (-24, -8, 8, 24):
        for y in (-6, 6): b.box((x, y, .5), (1.3, 1.3, 1.0), C_); b.cyl((x, y, 1), (x, y, 7.6), .26, W_ if done else G_, 24); [b.d.cyl((x, y, 6.4), (x + a, y + c, 8.1), .09, W_ if done else G_, 10) for a in (-1.6, 1.6) for c in (-1.2, 1.2)]; b.d.box((x, y, 1.04), (.8, .8, .05), G_)
    for y in (-7.5, -2.5, 2.5, 7.5): tlat(b, (-27.6, y, 8.6), (27.6, y, 8.6), .5, 1.0, 1.4, .05, W_ if done else G_, .025)
    for i in range(15): b.d.beam((-27 + i * 3.86, -8.2, 9.15), (-27 + i * 3.86, 8.2, 9.15), .09, G_, .18)
    if not done: return
    corr(b, (-28, -8.6, 9.25), (1, 0, 0), 56, (0, 1, 0), 17.2, W_, .3, .04)
    for s in (-1, 1): b.box((0, s * 8.6, 9.0), (56.4, .2, 1.5), W_); b.d.box((0, s * 8.71, 8.45), (56.4, .02, .22), "CraneBlue"); b.box((s * 28.1, 0, 9.0), (.2, 17.4, 1.5), W_); b.text("MERIDIA PORT   GATE 1", (0, s * 8.71, 9.16), 1.45, (-s, 0, 0), U, "HullNavy")
    [b.light((x, y, 7.95)) for x in range(-24, 25, 8) for y in (-4, 4)]
    for k, x in enumerate((-16, 0, 16)):                   # islands
        b.box((x, 0, .14), (2.6, 15, .28), C_)
        for i in range(25): b.d.box((x, -7.5 + .3 + i * .6, .283), (2.62, .3, .006), Y_ if i % 2 else K_)
        b.box((x, 0, .28 + .5), (2.2, 3.6, 1.0), W_); b.box((x, 0, 3.0), (2.8, 4.4, .16), CB); b.d.box((x, 0, 1.33), (2.26, 3.66, .06), G_)
        for sx in (-1, 1): b.d.box((x + sx * 1.08, 0, 2.1), (.03, 3.4, 1.45), "Glass"); [b.box((x + sx * 1.06, y, 2.1), (.11, .11, 1.6), W_) for y in (-1.74, -.6, .6, 1.74)]
        for sy in (-1, 1): b.d.box((x, sy * 1.78, 2.1), (2.0, .03, 1.45), "Glass")
        b.d.box((x + 1.12, 1.2, 1.35), (.05, .85, 2.1), G_); b.box((x, .3, 1.35), (1.5, .6, .06), "Timber"); b.box((x, .4, 1.6), (.5, .06, .35), K_); b.box((x, 0, 3.35), (1.0, .8, .5), G_)
        for sy, d in ((-1, 1), (1, -1)):
            for sx in (-1, 1): b.cyl((x + sx * 1.0, sy * 7.0, .28), (x + sx * 1.0, sy * 7.0, 1.5), .14, Y_); [b.d.cyl((x + sx * 1.0, sy * 7.0, z), (x + sx * 1.0, sy * 7.0, z + .15), .143, K_, 14) for z in (.6, 1.0)]
            b.box((x + .4, sy * 3.8, .85), (.42, .42, 1.15), "Orange"); yb = sy * 3.8
            for j in range(12): b.d.box((x + 1.0 + j * .5, yb, 1.25 + (j * .5 + .5) * 0), (.5, .07, .12), W_ if j % 2 else "CraneRed")
            b.box((x - .7, sy * 5.6, 1.1), (.4, .35, 1.7), G_); b.d.box((x - .7, sy * 5.6 + sy * .18, 1.6), (.3, .02, .3), "Glass"); b.cyl((x, sy * 6.2, .28), (x, sy * 6.2, 4.4), .07, G_); b.box((x, sy * 6.2 + sy * .15, 4.1), (.34, .25, .95), K_); [b.d.cyl((x, sy * 6.28 + sy * .02, z), (x, sy * 6.28 + sy * .24, z), .11, c, 16) for z, c in ((4.4, "CraneRed"), (4.1, "LineYellow"), (3.8, "Net"))]
        for sy in (-1, 1): b.box((x + 8 if x < 16 else x - 24 - 8 + 0, sy * 8.85, 7.7), (2.4, .18, .9), K_); b.text("LANE %d" % (k + 1), (x + 8 if x < 16 else x - 32, sy * 8.95, 7.7), .5, (-sy, 0, 0), U, "Orange")
        b.d.box((x + 4.6, 0, .012), (3.2, 14, .024), G_); [b.d.box((x + 4.6, y, .03), (3.0, .03, .012), R_) for y in (-6, -3, 0, 3, 6)]
        for sy in (-1, 1): [b.box((x + 4.6 + q, sy * 9.6, .035), (.85, .4, .07), Y_ if int(q * 2) % 2 else K_) for q in (-2.5, -1.5, -.5, .5, 1.5, 2.5)]
    for x in (-21, 21): tlat(b, (x, 12.4, 0), (x, 12.4, 6.4), .5, .5, .8, .04, G_)
    tlat(b, (-21, 12.4, 6.2), (21, 12.4, 6.2), .6, .6, 1.0, .04, G_); [b.box((x, 12.1, 5.7), (.3, .5, .28), W_) for x in range(-18, 19, 4)]
b = H(); gate(b, False); b.finish("Gate_Frame"); b = H(); gate(b, True); b.finish("Gate_Finished", .012)

# ------------------------------------------------------------ cranes
def crawler(b, L, w, gap, h):
    for s in (-1, 1):
        y = s * gap / 2; r = h / 2; b.box((0, y, r), (L - h, w * .55, h * .55), Y_); [b.cyl((x, y - w * .3, r), (x, y + w * .3, r), r * .86, G_, 26) for x in (-(L - h) / 2, (L - h) / 2)]; [b.cyl((-(L - h) / 2 + (i + .5) * (L - h) / 8, y - w * .3, .22), (-(L - h) / 2 + (i + .5) * (L - h) / 8, y + w * .3, .22), .17, G_, 14) for i in range(8)]
        n = int((2 * (L - h) + pi * h) / .24); per = 2 * (L - h) + pi * h
        for i in range(n):
            t = i * per / n; S_ = L - h
            if t < S_: c, a = Vector((-S_ / 2 + t, y, h - .03)), 0
            elif t < S_ + pi * r: g = (t - S_) / r; c, a = Vector((S_ / 2 + r * math.sin(g), y, r + r * math.cos(g))), g
            elif t < 2 * S_ + pi * r: c, a = Vector((S_ / 2 - (t - S_ - pi * r), y, .03)), 0
            else: g = (t - 2 * S_ - pi * r) / r; c, a = Vector((-S_ / 2 - r * math.sin(g), y, r - r * math.cos(g))), g
            M = Matrix.Rotation(a, 3, "Y"); b.d.box(c, (.21, w, .05), R_, M); b.d.box(c + M @ Vector((0, 0, .035 if c.z > r else -.035)), (.05, w, .05), R_, M)
def opcab(b, x, y, z):
    b.box((x, y, z + .1), (1.9, 1.3, .2), Y_); b.box((x - .1, y, z + 2.2), (1.9, 1.35, .12), Y_); b.d.box((x + .05, y, z + 1.2), (1.6, 1.16, 1.9), "Glass"); [b.box((x + a, y + c, z + 1.15), (.1, .1, 2.1), Y_) for a in (-.82, -.05, .84) for c in (-.58, .58)]; b.d.box((x + .92, y, z + 1.0), (.03, 1.0, .03), K_); b.cyl((x - .5, y, z + 2.25), (x - .5, y, z + 2.42), .09, "Orange")
b = H(); crawler(b, 9, 1.4, 6, 1.6); [b.girder((x, -3, .95), (x, 3, .95), .9, .75, Y_, 1.5, 0) for x in (-1.4, 1.4)]; b.cyl((0, 0, 1.2), (0, 0, 1.62), 1.5, G_, 40); b.finish("CrawlerCrane_Base")
b = H(); b.box((-2.2, 0, .55), (9.4, 3.1, .5), Y_)
for s in (-1, 1):
    b.box((-2.6, s * 1.15, 1.75), (6.4, .8, 1.9), Y_); [b.d.box((-5.2 + k * .16, s * 1.56, 1.9), (.06, .02, 1.1), K_) for k in range(16)]; b.deck((-2.6, s * 1.95, .85), (1.2, s * 1.95, .85), .7) if s < 0 else None; b.text("CC 180", (-1.0, s * 1.56, 2.2), .5, (-s, 0, 0), U, K_)
for k in range(5): b.box((-6.9, 0, .75 + k * .48), (1.7, 4.6, .45), "ConcreteDark")
for x in (-1.4, .2): b.cyl((x, -.7, 1.7), (x, .7, 1.7), .5, R_, 28); [b.cyl((x, s * .7, 1.7), (x, s * .76, 1.7), .72, G_, 28) for s in (-1, 1)]
opcab(b, 2.2, 2.2, .5); b.cyl((-4.4, .9, 2.6), (-4.4, .9, 3.6), .09, K_)
A, T = Vector((2.4, 0, 1.2)), Vector((24, 0, 46)); a1, a2 = A.lerp(T, .1), A.lerp(T, .92); pv = (T - A).normalized().cross(Vector((0, 1, 0))) * .85; [b.d.cyl(A + Vector((0, s * .9, 0)), a1 + Vector((0, s * .85, 0)) + pv * q, .08, "CraneRed") for s in (-1, 1) for q in (-1, 1)]; tlat(b, a1, a2, 1.7, 1.7, 1.7, .07, "CraneRed", .035); [b.d.cyl(a2 + Vector((0, s * .85, 0)) + pv * q, T + Vector((0, s * .3, 0)), .06, "CraneRed") for s in (-1, 1) for q in (-1, 1)]; [b.sheave(T + Vector((q, 0, 0)), .45, "y") for q in (0, .7)]
for s in (-1, 1): b.d.cyl((-3.6, s * 1.1, 1.4), (-4.2, s * .7, 10.5), .11, Y_); b.d.cyl((-6.4, s * 1.1, 2.8), (-4.2, s * .7, 10.5), .035, K_); b.d.cyl((-4.2, s * .6, 10.5), T + Vector((-.3, s * .35, .2)), .03, K_)
b.d.cyl((-4.2, -.8, 10.5), (-4.2, .8, 10.5), .1, Y_); [b.d.cyl((-1.4, s * .3, 2.1), T + Vector((0, s * .2, .4)), .018, K_, 6) for s in (-1, 1)]
[b.d.cyl(T + Vector((q, 0, 0)), (24 + q, 0, 14.6), .02, K_, 6) for q in (-.3, -.1, .1, .3)]; b.box((24, 0, 14.1), (.7, .4, 1.1), Y_); b.sheave((24, 0, 14.4), .38, "y"); b.pipe([(24, 0, 13.6), (24, 0, 13.1), (24.2, 0, 12.8), (24.1, 0, 12.55), (23.85, 0, 12.6)], .07, G_)
for x in (20, 28): b.d.cyl((24, 0, 12.7), (x, 0, 9.9), .025, K_, 6)
ibeam(b, (19.4, 0, 9.6), (28.6, 0, 9.6), .6, .3, R_); b.finish("CrawlerCrane_Upper", .015)
b = H(); b.box((0, 0, .5), (6.4, 6.4, 1), C_); [b.box((x, y, 1.3), (1.4, 1.4, .8), "ConcreteDark") for x in (-2, 2) for y in (-2, 2)]; tlat(b, (0, 0, 1), (0, 0, 45), 1.9, 1.9, 1.5, .1, Y_, .05); b.ladder((-.5, 0, 1.2), 43, (1, 0, 0), G_, False); [b.d.box((s * .95, c * .95, 3 + k * 6), (.3, .3, .35), Y_) for k in range(8) for s in (-1, 1) for c in (-1, 1)]; b.finish("TowerCrane_Mast")
b = H(); b.cyl((0, 0, -.1), (0, 0, .5), 1.25, G_, 40); b.box((0, 0, .8), (2.3, 2.3, .7), Y_); tlat(b, (0, 0, 1.1), (0, 0, 9.5), 1.3, 1.3, 1.3, .08, Y_); tlat(b, (1, 0, 2), (46, 0, 2), 1.3, 1.3, 1.4, .065, Y_, .03); tlat(b, (-14, 0, 2), (-1, 0, 2), 1.3, .9, 1.4, .07, Y_, .035); b.rail([(-14, -.75, 2.5), (-1, -.75, 2.5)]); b.rail([(-14, .75, 2.5), (-1, .75, 2.5)])
for x in (30, 44): b.d.cyl((0, 0, 9.5), (x, 0, 2.7), .035, G_)
b.d.cyl((0, 0, 9.5), (-12, 0, 2.6), .04, G_); [b.box((-12.6 + k * .75, 0, .9), (.65, 1.9, 2.6), "ConcreteDark") for k in range(4)]; b.cyl((-7, -.5, 2.9), (-7, .5, 2.9), .45, R_, 24); b.box((-5.6, 0, 2.9), (1.2, 1, .8), G_); opcab(b, 1.6, 1.5, -.9); b.box((30, 0, 1.05), (1.5, 1.5, .25), G_); [b.d.cyl((30 + q, 0, 1), (30 + q, 0, -19.4), .018, K_, 6) for q in (-.4, .4)]; b.box((30, 0, -19.8), (.8, .3, .8), Y_); b.pipe([(30, 0, -20.2), (30, 0, -20.6), (30.15, 0, -20.8), (29.9, 0, -20.9)], .05, G_); [b.d.cyl((30, 0, -20.8), (x, y, -22.4), .02, K_, 6) for x in (28, 32) for y in (-.6, .6)]; [b.d.box((30, y * .22, -22.5), (6, .18, .12), "Timber") for y in range(-3, 4)]; b.text("MERIDIA", (22, -.72, 2), 1.0, (1, 0, 0), U, CB); b.finish("TowerCrane_Jib", .015)

# ------------------------------------------------------------ masts, fence, rail, barriers
b = H(); b.box((0, 0, .4), (1.8, 1.8, .8), C_); b.cyl((0, 0, .8), (0, 0, 31.5), .42, G_, 24, .2); [b.bolt((.55 * math.cos(a), .55 * math.sin(a), .84), (0, 0, 1), .05) for a in [k * pi / 6 for k in range(12)]]; b.cyl((0, 0, .8), (0, 0, .85), .66, G_, 28); ring = [(1.75 * math.cos(k * pi / 12), 1.75 * math.sin(k * pi / 12), 31) for k in range(25)]; b.pipe(ring, .05, G_); [b.d.cyl((0, 0, 31.2), (1.75 * math.cos(a), 1.75 * math.sin(a), 31), .035, G_, 6) for a in [k * pi / 5 for k in range(10)]]
for k in range(10): a = k * pi / 5; M = Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(.55, 3, "Y"); c = Vector((2.0 * math.cos(a), 2.0 * math.sin(a), 30.8)); b.d.box(c, (.5, .6, .16), G_, M); b.d.box(c + M @ Vector((0, 0, -.1)), (.42, .52, .03), W_, M)
b.d.box((.44, 0, 1.6), (.06, .3, .7), "ConcreteDark"); b.cyl((0, 0, 31.5), (0, 0, 33.5), .03, G_); b.finish("LightMast")
b = H(); b.box((-.2, 0, 1.0), (1.9, 1.2, 1.0), Y_); [b.d.box((-.9 + k * .13, s * .61, 1.05), (.05, .02, .65), K_) for k in range(9) for s in (-1, 1)]; [b.cyl((-.3, s * .62, .36), (-.3, s * .88, .36), .36, K_, 28) for s in (-1, 1)]; [b.cyl((-.3, s * .87, .36), (-.3, s * .9, .36), .2, W_, 20) for s in (-1, 1)]; b.box((-.2, 0, .5), (2.4, .9, .1), G_); b.d.beam((-1.4, 0, .5), (-2.6, 0, .45), .1, G_); [b.d.cyl((x, y, 0), (x, y, .6), .04, G_) for x in (-1.2, .9) for y in (-1.1, 1.1)]; [b.d.beam((x, -1.1, .55), (x, 1.1, .55), .07, G_) for x in (-1.2, .9)]
b.d.beam((.95, 0, .6), (.95, 0, 4.5), .13, G_); b.d.beam((.95, 0, 4), (.95, 0, 7.4), .09, G_); b.d.beam((.95, 0, 7), (.95, 0, 9.2), .06, G_); b.d.beam((.95, -1.1, 9.1), (.95, 1.1, 9.1), .06, G_); [b.d.box((1.05, y, 9.25 - j * .42), (.1, .46, .32), G_) or b.d.box((1.11, y, 9.25 - j * .42), (.02, .4, .27), W_) for y in (-.8, -.27, .27, .8) for j in (0, 1)]; b.finish("LightTower", .012)
b = H(); prof = [(-.3, 0), (-.3, .1), (-.15, .32), (-.09, .85), (.09, .85), (.15, .32), (.3, .1), (.3, 0)]
for i in range(-4, 5):
    x0, x1 = i * 3 - 1.46, i * 3 + 1.46; b.add([(x, y, z) for x in (x0, x1) for y, z in prof], [tuple(range(7, -1, -1)), tuple(range(8, 16))] + [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)], "Orange" if i % 2 else W_); b.d.box((i * 3, 0, .72), (.5, .24, .1), K_); b.d.cyl((x1 + .04, 0, .1), (x1 + .04, 0, .8), .04, G_)
b.finish("Barriers", .02)
b = H(); b.box((0, 0, .12), (50, 3.6, .24), "Gravel")
for i in range(900): a = random.random() * 6.28; b.d.box((random.uniform(-25, 25), random.uniform(-1.8, 1.8), .25), (random.uniform(.06, .16), .1, .09), "Gravel" if random.random() < .8 else "Rock", Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(a * .3, 3, "X"))
for i in range(80): x = -24.7 + i * .625; b.box((x, 0, .3), (.26, 2.5, .2), C_); [b.d.box((x + s * .1, y + q * .1, .425), (.07, .09, .04), R_) for y in (-.75, .75) for q in (-1, 1) for s in (-1, 1)]
for y in (-.75, .75): b.d.box((0, y, .41), (50, .14, .025), R_); b.d.box((0, y, .47), (50, .025, .12), R_); b.d.box((0, y, .55), (50, .07, .05), G_)
b.finish("RailTrack", .015)

# ------------------------------------------------------------ site materials
def tubes(b, x0, x1, y, r, rows, mat, n=20):
    for l in range(rows):
        for i in range(rows * 2 - l): c = (y + (i + l / 2) * r * 2.04, r + l * r * 1.76); dx = random.uniform(-.15, .15); b.d.loft([[(xx, c[0] + rr * math.cos(a), c[1] + .12 + rr * math.sin(a)) for a in [2 * pi * k / n for k in range(n)]] for xx, rr in ((x0 + dx, r * .9), (x0 + dx, r), (x1 + dx, r), (x1 + dx, r * .9), (x0 + dx, r * .9))], mat, True, False)
    [b.box((x, y + rows * r * 1.9, .06), (.2, rows * r * 4.4, .12), "Timber") for x in (x0 + 1.5, (x0 + x1) / 2, x1 - 1.5)]
b = H(); tubes(b, -6, 24, -3.4, .55, 3, R_, 26); b.finish("PileStack")
b = H()
for i in range(3):
    for k in range(5): [b.d.cyl((-6, i * 2.2 + j * .1 - 1, .2 + k * .09), (6 + random.uniform(-.2, .2), i * 2.2 + j * .1 - 1, .2 + k * .09), .035, R_, 6) for j in range(12)]
    [b.d.box((x, i * 2.2 - .45, .1), (.15, 1.5, .1), "Timber") for x in (-4, 0, 4)]
for i in range(4): [b.d.box((10, i * 1.8, .22 + k * .13), (3.6, 1.2, .1), "Timber") for k in range(9)]; [b.d.box((10 + q, i * 1.8, .1), (.1, 1.2, .14), "Timber") for q in (-1.4, 0, 1.4)]
for i in range(4): [b.box((15 + (j % 2) * .02, i * 1.8, .24 + j * .22), (2.2, 1.2, .2), C_) for j in range(4)]
b.finish("MaterialStacks", .012)
b = H()
for i in range(2):
    for k in range(3 - i): y, z = k * 1.35 + i * .68, .66 + i * 1.15; b.d.loft([[(x, y + r * math.cos(a), z + r * math.sin(a)) for a in [k_ * pi / 18 for k_ in range(36)]] for x, r in ((-1.6, .5), (-1.6, .64), (1.6, .64), (1.6, .5), (-1.6, .5))], C_, True, False)
for i in range(4): x, y = 5 + (i % 2) * 1.5, (i // 2) * 1.5; [b.d.box((x, y, .55), (1.1, 1.1, .86), "Blind")]; [b.d.cyl((x + a * .57, y + c * .57, .1), (x + a * .57, y + c * .57, 1.05), .02, G_, 6) for a in (-1, 0, 1) for c in (-1, 0, 1) if a or c]; [b.d.box((x, y + s * .57, z), (1.16, .02, .03), G_) for s in (-1, 1) for z in (.3, .6, .95)]; b.box((x, y, .07), (1.2, 1.0, .12), "Timber")
b.cyl((9.5, .0, 1.0), (9.5, .12, 1.0), 1.0, "Timber", 36); b.cyl((9.5, 1.1, 1.0), (9.5, 1.22, 1.0), 1.0, "Timber", 36); b.cyl((9.5, .12, 1.0), (9.5, 1.1, 1.0), .72, K_, 36)
for i in range(6): c = (9 + (i % 3) * .7, 2.6 + (i // 3) * .7); b.d.loft([[(c[0] + r * math.cos(a), c[1] + r * math.sin(a), z) for a in [k * pi / 12 for k in range(24)]] for z, r in ((0, .28), (.3, .29), (.31, .305), (.33, .29), (.6, .29), (.61, .305), (.63, .29), (.9, .28), (.9, .05))], random.choice(("BoxBlue", "BoxRed", G_)))
b.finish("YardClutter", .012)
b = H(); b.cyl((0, 0, 0), (0, 0, .12), .16, C_, 20); b.cyl((0, 0, 0), (0, 0, 1.1), .02, "Timber"); b.d.box((.0, 0, .85), (.05, .12, .4), "Orange"); b.d.add([(0, .02, 1.08), (.32, .05, 1.0), (.3, .02, .84), (0, .02, .86)], [(0, 1, 2, 3), (3, 2, 1, 0)], "Orange"); b.finish("SurveyMarker", .004)
b = H()                                                    # tripod total station
[b.d.cyl((.55 * math.cos(a), .55 * math.sin(a), 0), (0, 0, 1.35), .025, "Timber") for a in (0, 2.1, 4.2)]; b.cyl((0, 0, 1.35), (0, 0, 1.42), .1, Y_); b.box((0, 0, 1.6), (.18, .14, .3), Y_); b.cyl((-.12, 0, 1.62), (.14, 0, 1.62), .05, K_); b.finish("Tripod", .005)
def cage(b, x, y, z, L, r=.42):
    [b.d.cyl((x, y + r * math.cos(a), z + r * math.sin(a)), (x + L, y + r * math.cos(a), z + r * math.sin(a)), .016, R_, 6) for a in [k * pi / 5 for k in range(10)]]; [b.pipe([(x + k * .4, y + r * math.cos(a), z + r * math.sin(a)) for a in [j * pi / 6 for j in range(13)]], .009, R_, 4) for k in range(int(L / .4) + 1)]
b = H()                                                    # rebar yard with a portal hoist
for i in range(5): cage(b, -11, -5 + i * 1.15, .6, 12); cage(b, -11, -4.4 + i * 1.15, 1.45, 12) if i < 4 else None
for i in range(4): [b.d.cyl((3, -5 + i * 1.6 + j * .07, .5 + k * .07), (14, -5 + i * 1.6 + j * .07 + random.uniform(-.05, .05), .5 + k * .07), .025, R_, 6) for j in range(12) for k in range(4)]; [b.box((x, -4.6 + i * 1.6, .22), (.2, 1.4, .44), C_) for x in (4.5, 8.5, 12.5)]
for i in range(3): b.d.box((-6 + i * 5, 4.5, .9), (4, 1.4, .06), G_); [b.d.cyl((-6 + i * 5 + a, 4.5 + c, 0), (-6 + i * 5 + a, 4.5 + c, .9), .035, G_) for a in (-1.8, 1.8) for c in (-.6, .6)]
for x in (-13, 15): [b.d.cyl((x, y * 7, 0), (x, y * 4.5, 7), .12, Y_, 12) for y in (-1, 1)]; ibeam(b, (x, -4.8, 7), (x, 4.8, 7), .35, .2, Y_)
ibeam(b, (-13.5, 0, 7.35), (15.5, 0, 7.35), .6, .3, Y_); b.box((2, 0, 6.8), (.8, .6, .5), "CraneRed"); b.d.cyl((2, 0, 6.6), (2, 0, 2.6), .015, K_, 6); b.finish("RebarYard", .012)
b = H()                                                    # concrete batching plant about 36 x 22
for i in range(3):
    x = -4 + i * 4.4; b.d.loft([[(x + r * math.cos(a), 5 + r * math.sin(a), z) for a in [k * pi / 20 for k in range(40)]] for z, r in ((4.6, .3), (7.6, 1.75), (7.7, 1.82), (17.6, 1.82), (17.7, 1.7), (18.3, .7), (18.3, .05))], W_); [b.d.cyl((x + 1.6 * a, 5 + 1.6 * c, 0), (x + 1.6 * a, 5 + 1.6 * c, 8.2), .13, G_, 12) for a in (-1, 1) for c in (-1, 1)]; [b.d.cyl((x - 1.6, 5 + c * 1.6, 1), (x + 1.6, 5 + c * 1.6, 7), .05, G_, 8) for c in (-1, 1)]
    [b.pipe([(x + 1.83 * math.cos(a), 5 + 1.83 * math.sin(a), z) for a in [k * pi / 16 for k in range(33)]], .03, W_, 5) for z in (10, 12.5, 15)]; rr = [(x + 1.6 * math.cos(a), 5 + 1.6 * math.sin(a), 17.75) for a in [k * pi / 6 for k in range(13)]]; b.rail(rr, 1.0, Y_, .02, 1); b.box((x, 5, 18.7), (.8, .8, .9), G_); b.ladder((x, 5 + 1.86, 1), 17, (0, 1, 0)); b.text("CEM %d" % (i + 1), (x, 5 - 1.86, 13.5), .8, (1, 0, 0), U, CB)
    b.d.cyl((x, 5, 4.7), (6 + 0, -1.5, 9.4), .17, G_, 12)
[b.box((6 + a * 2.6, -1.5 + c * 2.2, 4.2), (.35, .35, 8.4), Y_) for a in (-1, 1) for c in (-1, 1)]; b.box((6, -1.5, 5.9), (5.6, 4.8, .25), G_); b.box((6, -1.5, 8.2), (5.0, 4.2, 3.6), "Cladding"); corr(b, (3.4, -3.7, 6.4), (1, 0, 0), 5.2, U, 3.6, "Cladding"); b.box((6, -1.5, 10.2), (5.6, 4.8, .2), "RoofBlue"); b.d.loft([[(6 + r * math.cos(a), -1.5 + r * math.sin(a), z) for a in [k * pi / 12 for k in range(24)]] for z, r in ((3.7, .4), (5.8, 1.4))], G_); b.rail([(3.2, -3.9, 6), (8.8, -3.9, 6), (8.8, .9, 6)]); b.stair((9.4, -8.5, 0), (9.4, -3.6, 6), .9)
tlat(b, (4, -1.5, 9.6), (-15, -1.5, 1.4), .9, .7, 1.2, .045, Y_); b.d.beam((4, -1.5, 9.95), (-15, -1.5, 1.75), .7, K_, .04); [b.d.cyl((x, y, 0), (x, y * .6 - .6, h), .07, G_) for x, h in ((-4, 6), (-10, 3.4)) for y in (-3, .5)]
for i in range(4):                                         # aggregate bays
    x = -17 + i * 0; y = -9 + i * 4.6; b.box((-19, y, 1.3), (7, .35, 2.6), C_); hp = [[(-19.3 + r * math.cos(a) * random.uniform(.93, 1.05), y + 2.2 + min(1, r / 3.4) * 2.0 * math.sin(a), z) for a in [k * pi / 14 for k in range(28)]] for z, r in ((0, 3.4), (.7, 2.7), (1.4, 1.8), (2.0, .9), (2.3, .1))]; i < 3 and b.d.loft(hp, ("Sand", "Gravel", "Rock")[i])
b.box((-22.4, -2, 1.3), (.35, 14.2, 2.6), C_); b.box((12.5, 4, 1.45), (2.5, 6, 2.6), W_); [b.d.box((12.5 - 1.27, 2.2 + k * 1.8, 1.8), (.03, 1.2, 1.0), "Glass") for k in range(3)]; b.box((12.5, 4, 2.85), (2.8, 6.4, .14), "RoofBlue"); b.box((6, -1.5, .05), (9, 14, .1), "ConcreteDark"); b.finish("BatchPlant", .014)
# quay under construction, same bays as the finished quay
def piles(b, caps):
    for y in (3, 12, 21, 30, 38):
        for i in range(8):
            x = -22 + i * 6.28; m_ = R_ if y < 30 else C_; b.cyl((x, y, -14), (x, y, 2.4), .55, m_, 24)
            if caps: b.d.loft([[(x + r * math.cos(a), y + r * math.sin(a), z) for a in [k * pi / 12 for k in range(24)]] for z, r in ((2.4, .55), (2.4, .5), (1.6, .5))], m_, True, False); [b.d.cyl((x + .38 * math.cos(a), y + .38 * math.sin(a), 1.6), (x + .38 * math.cos(a), y + .38 * math.sin(a), 3.5), .016, R_, 5) for a in [k * pi / 4 for k in range(8)]]
b = H(); piles(b, True); b.finish("Quay_Piles")
b = H(); piles(b, False)
for i in range(8):
    x = -22 + i * 6.28; b.box((x, 20, 2.75), (1.4, 39, 1.0), C_); [b.d.cyl((x + s * .55, .6 + k * .5, 3.2), (x + s * .55, .6 + k * .5, 3.75), .014, R_, 5) for k in range(78) for s in (-1, 1)]; [b.d.cyl((x + q, .4, 3.7), (x + q, 39.6, 3.7), .014, R_, 5) for q in (-.55, .55)]
    if i > 4: [b.d.box((x + s * .75, 20, 2.75), (.04, 39, 1.1), "Timber") for s in (-1, 1)]
b.rail([(-24.8, 39.6, 3.2), (24.8, 39.6, 3.2)], 1.1, "Orange", .02, 3); b.finish("Quay_Beams", .02)
b = H(); piles(b, False); b.box((0, 20.2, 3.2), (50, 39.6, 1.6), C_); b.box((0, .4, 2.2), (50, .8, 2.6), "ConcreteDark")
for k in range(100): b.d.cyl((-24.9 + k * .5, .9, 4.0), (-24.9 + k * .5, .9, 4.45), .013, R_, 5)
for k in range(24): b.d.cyl((-25, 24 + k * .5, 4.06), (-5, 24 + k * .5, 4.06), .012, R_, 5)
for k in range(40): b.d.cyl((-24.9 + k * .5, 24, 4.08), (-24.9 + k * .5, 36, 4.08), .012, R_, 5)
b.rail([(-25, .15, 4), (25, .15, 4)], 1.1, "Orange", .02, 2.5); [b.d.box((random.uniform(0, 24), random.uniform(6, 36), 4.04), (2.4, 1.2, .03), "Timber", Matrix.Rotation(random.random() * 3, 3, "Z")) for _ in range(14)]; b.finish("Quay_Deck", .02)
b = H(); b.box((0, 0, .05), (50, 50, .1), "Gravel")         # utilities tile: ducts, trench edge, manholes
for x in (-17, 0, 17): b.d.box((x, 0, .105), (1.9, 50, .012), "WetSand"); [b.d.cyl((x + q, -25, .24), (x + q, 25, .24), .13, "Orange" if q else K_, 14) for q in (-.45, 0, .45)]; [b.d.loft([[(x + s * 1.35 + r * math.cos(a), y, .1 + max(0, r * math.sin(a))) for a in [k * pi / 8 for k in range(9)] ] for y, r in [(-25 + j * 2.0, random.uniform(.35, .6)) for j in range(26)]], "Sand", True, False) for s in (-1, 1)]
for x, y in ((-8, -12), (8, 10), (-8, 16)): b.d.loft([[(x + r * math.cos(a), y + r * math.sin(a), z) for a in [k * pi / 16 for k in range(32)]] for z, r in ((.1, .75), (.9, .75), (.9, .6), (.1, .6))], C_, True, False)
b2 = b; [b.d.loft([[(-22 + i * 1.35 + r * math.cos(a), y, .72 + r * math.sin(a)) for a in [k * pi / 16 for k in range(32)]] for y, r in ((-20, .5), (-20, .6), (-17.6, .6), (-17.6, .5), (-20, .5))], C_, True, False) for i in range(5)]; b.finish("Tile_Utilities", .01)
b = H(); gd = B(); f = lambda x, y: 9.5 * max(0, 1 - math.hypot(x, y) / 17.5) ** 1.05 + .55 * noise.noise(Vector((x * .22, y * .22, 3))) * min(1, max(0, 1 - math.hypot(x, y) / 18) * 5) + .12 * noise.noise(Vector((x * 1.3, y * 1.3, 9))) - .25; gd.grid(-19, 19, -19, 19, 90, 90, f, lambda *a: "Sand"); b.d = gd; b.finish("SandPile")

sc = bpy.context.scene; BP = os.path.join(OUT, "bounds_hero.json"); bounds = json.load(open(BP))
for n, me in KIT.items():
    ob = bpy.data.objects.new("SM_" + n, me); sc.collection.objects.link(ob); [o.select_set(False) for o in sc.objects]; ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "models_hero", "SM_%s.fbx" % n), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, colors_type="SRGB")
    sc.collection.objects.unlink(ob); co = [v.co for v in me.vertices]; bounds[n] = [[min(c[i] for c in co) for i in range(3)], [max(c[i] for c in co) for i in range(3)]]
json.dump(bounds, open(BP, "w")); 
for m in bpy.data.materials:
    if m.name in MATS: m.use_nodes = True; bs = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); bs.inputs["Base Color"].default_value = (*MATS[m.name][:3], 1); bs.inputs["Roughness"].default_value = MATS[m.name][3]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "site_kit.blend"), compress=True); print("SITE_OK", flush=True)
