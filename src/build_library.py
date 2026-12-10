"""Builds CryptidEffects_Faceplates.pretty: plate outlines, control cutouts, LED mask windows and jack-label silk for
faceplate PCBs. Run with KiCad's bundled python:

  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 build_library.py

It OVERWRITES every footprint it knows about; footprints added by hand under other names are left alone.
Every footprint's origin is its own center, so a control drops straight onto the main board's coordinates
(mirror X about the enclosure center line first when the main board's controls are on B.Cu)."""
import os, math, pcbnew
from pcbnew import VECTOR2I, FromMM as MM

LIB = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "CryptidEffects_Faceplates.pretty"))
EDGE_W = 0.05          # Edge.Cuts line width used on every existing plate
PILOT = 1.0            # NPTH at each cutout center so the fab gets a non-empty drill file; it falls in the milled slug

# name: (plate w, plate h, corner r, enclosure body w, body h, note)
PLATES = {
    "Plate_125B_60x115":             (60, 115, 2, 65.5, 121.2, "house size"),
    "Plate_1590BB_Portrait_83x109":  (83, 109, 2, 94.0, 119.5, "house size; also fits the 1590BB2"),
    "Plate_1590BB_Landscape_109x83": (109, 83, 2, 119.5, 94.0, "house size turned; also fits the 1590BB2"),
    "Plate_1590XX_138x114":          (138, 114, 2, 145.2, 121.2, "house size"),
    "Plate_1590DD_178x110":          (178, 110, 2, 188.0, 120.0, "size of The Host faceplate"),
    "Plate_1590B_54x106.5":          (54, 106.5, 2, 60.5, 112.4, "UNPROVEN size: Tayda face artboard less 1 mm a side; check on an enclosure before ordering"),
    "Plate_1590A_33x87":             (33, 87, 2, 38.5, 92.6, "UNPROVEN size: Tayda face artboard less 1 mm a side; check on an enclosure before ordering"),
}
# name: (cutout dia, hardware dia drawn on Dwgs.User, description)
HOLES = {
    "Hole_Pot_7.0mm":         (7.0, 12.0, "Pot cutout, 7.0 mm (16 mm and 9 mm pots with a 7 mm bushing)"),
    "Hole_Toggle_6.0mm":      (6.0, 9.5,  "Mini toggle cutout, 6.0 mm"),
    "Hole_Footswitch_12.0mm": (12.0, 17.0, "3PDT / soft-touch footswitch cutout, 12.0 mm"),
    "Hole_Rotary_9.6mm":      (9.6, 14.5, "Rotary switch cutout, 9.6 mm (3/8 in bushing)"),
}
LEDS = {"LED_Window_3mm": 3.0, "LED_Window_5mm": 5.0}
KEEPOUT_MARGIN = 0.2   # copper kept this far outside the window so no copper edge shows in the opening

def new_fp(name, descr, tags):
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("", name))
    fp.SetLibDescription(descr); fp.SetKeywords(tags)
    fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    fp.SetReference("FP**"); fp.SetValue(name)
    for f in (fp.Reference(), fp.Value()):
        f.SetLayer(pcbnew.F_Fab); f.SetVisible(False); f.SetPosition(VECTOR2I(0, 0))
    return fp

def shape(fp, kind, layer, width, fill=False):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(kind); s.SetLayer(layer); s.SetWidth(MM(width)); s.SetFilled(fill); fp.Add(s); return s
def line(fp, a, b, layer, width):
    s = shape(fp, pcbnew.SHAPE_T_SEGMENT, layer, width); s.SetStart(VECTOR2I(MM(a[0]), MM(a[1]))); s.SetEnd(VECTOR2I(MM(b[0]), MM(b[1])))
def circle(fp, c, r, layer, width, fill=False):
    s = shape(fp, pcbnew.SHAPE_T_CIRCLE, layer, width, fill); s.SetCenter(VECTOR2I(MM(c[0]), MM(c[1]))); s.SetEnd(VECTOR2I(MM(c[0] + r), MM(c[1])))
def arc(fp, a, m, b, layer, width):
    s = shape(fp, pcbnew.SHAPE_T_ARC, layer, width); s.SetArcGeometry(*(VECTOR2I(MM(p[0]), MM(p[1])) for p in (a, m, b)))
def poly(fp, pts, layer):
    s = shape(fp, pcbnew.SHAPE_T_POLY, layer, 0, True); s.SetPolyPoints([VECTOR2I(MM(x), MM(y)) for x, y in pts])
def pilot(fp):
    p = pcbnew.PAD(fp); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(VECTOR2I(MM(PILOT), MM(PILOT))); p.SetDrillSize(VECTOR2I(MM(PILOT), MM(PILOT)))
    p.SetLayerSet(pcbnew.LSET.AllCuMask()); p.SetNumber(""); p.SetPosition(VECTOR2I(0, 0)); fp.Add(p)
def cross(fp, r):
    line(fp, (-r, 0), (r, 0), pcbnew.Dwgs_User, 0.1); line(fp, (0, -r), (0, r), pcbnew.Dwgs_User, 0.1)
def rounded_rect(fp, w, h, r, layer, width):
    x, y = w / 2, h / 2; k = r * (1 - math.sqrt(0.5))
    line(fp, (-x + r, -y), (x - r, -y), layer, width); line(fp, (x, -y + r), (x, y - r), layer, width)
    line(fp, (x - r, y), (-x + r, y), layer, width);   line(fp, (-x, y - r), (-x, -y + r), layer, width)
    for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
        a, b = (sx * (x - r), sy * y), (sx * x, sy * (y - r))
        if sx * sy > 0: a, b = b, a
        arc(fp, a, (sx * (x - k), sy * (y - k)), b, layer, width)
def save(fp):
    IO.FootprintSave(LIB, fp); print("  ", fp.GetFPID().GetLibItemName().wx_str())

IO = pcbnew.PCB_IO_KICAD_SEXPR()

def plates():
    for name, (w, h, r, bw, bh, note) in PLATES.items():
        enc = name.split("_")[1]
        fp = new_fp(name, f"{enc} faceplate outline, {w:g} x {h:g} mm, corner radius {r:g} mm ({note}). "
                          f"Origin = enclosure center. Dwgs.User shows the {bw:g} x {bh:g} mm enclosure body.", f"faceplate plate outline {enc}")
        rounded_rect(fp, w, h, r, pcbnew.Edge_Cuts, EDGE_W)
        s = shape(fp, pcbnew.SHAPE_T_RECT, pcbnew.Dwgs_User, 0.1); s.SetStart(VECTOR2I(MM(-bw / 2), MM(-bh / 2))); s.SetEnd(VECTOR2I(MM(bw / 2), MM(bh / 2)))
        cross(fp, 3); save(fp)

def holes():
    for name, (d, hw, descr) in HOLES.items():
        fp = new_fp(name, f"{descr}: milled Edge.Cuts circle with a {PILOT:g} mm pilot drill at its center. "
                          f"Dwgs.User circle = roughly the {hw:g} mm nut and washer.", "faceplate hole cutout")
        circle(fp, (0, 0), d / 2, pcbnew.Edge_Cuts, EDGE_W); circle(fp, (0, 0), hw / 2, pcbnew.Dwgs_User, 0.1); pilot(fp); save(fp)
    fp = new_fp("Pilot_Hole_1.0mm", "1.0 mm pilot drill for the center of a hand-drawn Edge.Cuts cutout, so the drill file is never empty.", "faceplate pilot hole")
    pilot(fp); save(fp)

def led_windows():
    for name, d in LEDS.items():
        fp = new_fp(name, f"{d:g} mm LED light window: solder mask open on the front and back, no copper "
                          f"(copper keep-out {d + 2 * KEEPOUT_MARGIN:g} mm). The bare FR4 passes the light; nothing is drilled.", "faceplate LED window mask")
        for layer in (pcbnew.F_Mask, pcbnew.B_Mask): circle(fp, (0, 0), d / 2, layer, 0, True)
        z = pcbnew.ZONE(fp); z.SetIsRuleArea(True); z.SetLayerSet(pcbnew.LSET.AllCuMask())
        z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetZoneName("LED window")
        rk = d / 2 + KEEPOUT_MARGIN; n = 48; o = z.Outline(); o.NewOutline()
        for i in range(n): o.Append(MM(rk * math.cos(2 * math.pi * i / n)), MM(rk * math.sin(2 * math.pi * i / n)))
        fp.Add(z); cross(fp, 0.6); save(fp)

def silk():
    S = pcbnew.F_SilkS
    for size, k in (("Small", 1.0), ("Large", 1.5)):
        up = [(0, -1.5), (1.0, -0.2), (0.4, -0.2), (0.4, 1.5), (-0.4, 1.5), (-0.4, -0.2), (-1.0, -0.2)]
        dims = f"{2 * k:g} x {3 * k:g} mm"
        fp = new_fp(f"Arrow_Output_{size}", f"Output arrow, front silk, {dims}. Points up: out of the pedal toward a top-mounted jack. Rotate for a side jack.", "faceplate silk arrow output")
        poly(fp, [(x * k, y * k) for x, y in up], S); save(fp)
        fp = new_fp(f"Arrow_Input_{size}", f"Input arrow, front silk, {dims}. Points down: into the pedal from a top-mounted jack. Rotate for a side jack.", "faceplate silk arrow input")
        poly(fp, [(-x * k, -y * k) for x, y in up], S); save(fp)
        fp = new_fp(f"Arrow_Triangle_{size}", f"Plain pointer triangle, front silk, {1.8 * k:g} x {1.2 * k:g} mm, pointing up at a top-mounted jack (the mark used on the Tron plates).", "faceplate silk arrow pointer")
        poly(fp, [(0, -0.6 * k), (0.9 * k, 0.6 * k), (-0.9 * k, 0.6 * k)], S); save(fp)
        # center-negative polarity mark: plus -> outer ring (the C), minus -> center dot
        w = 0.2 * k; R = 1.1 * k; X = 4.0 * k; a = 1.25 * k; h = 0.55 * k
        fp = new_fp(f"DC_CenterNegative_{size}", f"Boss-style center-negative DC polarity mark, front silk, {2 * (X + R) + w:.1f} x {2 * max(R, a) + w:.1f} mm: "
                                                 f"plus joins the outer ring, minus joins the center dot.", "faceplate silk DC polarity center negative 9V")
        circle(fp, (-X, 0), R, S, w); circle(fp, (X, 0), R, S, w)
        line(fp, (-X - h, 0), (-X + h, 0), S, w); line(fp, (-X, -h), (-X, h), S, w); line(fp, (X - h, 0), (X + h, 0), S, w)
        c, s_ = a * math.cos(math.radians(60)), a * math.sin(math.radians(60))
        arc(fp, (c, s_), (-a, 0), (c, -s_), S, w)
        circle(fp, (0, 0), 0.4 * k, S, 0, True)
        line(fp, (-X + R, 0), (-a, 0), S, w); line(fp, (0, 0), (X - R, 0), S, w); save(fp)

if __name__ == "__main__":
    os.makedirs(LIB, exist_ok=True)
    plates(); holes(); led_windows(); silk()
