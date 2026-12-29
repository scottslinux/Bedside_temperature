#!/usr/bin/env python3
"""Generate a Fritzing .fzz for the Bedside Temperature circuit sculpture.

All geometry is in mils (1/1000 in). Fritzing scene units are 90 dpi px,
so px = mils * 0.09.
"""
import os, sys, zipfile
from xml.sax.saxutils import escape

OUT = sys.argv[1]
PX = 0.09
FONT = "Droid Sans"

def px(v):
    return f"{v * PX:.4f}"

# ---------------------------------------------------------------- parts
class Part:
    def __init__(self, mid, title, label, w, h, pins, art, desc, family,
                 sch_left, sch_right, props=None):
        self.mid, self.title, self.label = mid, title, label
        self.w, self.h = w, h
        self.pins = pins          # list of (name, x, y, shape)
        self.art = art            # svg body drawn under the pins
        self.desc, self.family = desc, family
        self.sch_left, self.sch_right = sch_left, sch_right  # pin names
        self.props = props or {}

    def cid(self, name):
        for i, p in enumerate(self.pins):
            if p[0] == name:
                return f"connector{i}"
        raise KeyError(name)

    def pin_xy(self, name):
        for p in self.pins:
            if p[0] == name:
                return p[1], p[2]
        raise KeyError(name)

    # --- breadboard svg
    def bb_svg(self):
        g = []
        for i, (name, x, y, shape) in enumerate(self.pins):
            if shape == "pad":      # castellated / solder pad
                g.append(f'<circle id="connector{i}pin" cx="{x}" cy="{y}" r="34" fill="#d9b24c" stroke="#8a6d1f" stroke-width="8"/>')
                g.append(f'<circle cx="{x}" cy="{y}" r="14" fill="#5a4a1a"/>')
            elif shape == "smd":    # rectangular pad
                g.append(f'<rect id="connector{i}pin" x="{x-55}" y="{y-35}" width="110" height="70" rx="10" fill="#d9b24c" stroke="#8a6d1f" stroke-width="8"/>')
            elif shape == "lead":   # wire lead end
                g.append(f'<circle id="connector{i}pin" cx="{x}" cy="{y}" r="22" fill="#c9c9c9" stroke="#666" stroke-width="6"/>')
            else:                   # male header pin
                g.append(f'<rect x="{x-50}" y="{y-50}" width="100" height="100" fill="#2b2b2b"/>')
                g.append(f'<rect id="connector{i}pin" x="{x-22}" y="{y-22}" width="44" height="44" fill="#d9b24c" stroke="#8a6d1f" stroke-width="4"/>')
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" version="1.2" '
                f'width="{self.w/1000}in" height="{self.h/1000}in" viewBox="0 0 {self.w} {self.h}">'
                f'<g id="breadboard">{self.art}{"".join(g)}</g></svg>')

    # --- schematic svg: box with pins on left and right, 0.1in grid
    def sch_geom(self):
        rows = max(len(self.sch_left), len(self.sch_right))
        maxlab = max([len(n) for n in self.sch_left + self.sch_right if n] + [4])
        boxw = max(600, (maxlab * 2 * 55 + 200 + 99) // 100 * 100)
        w = boxw + 600
        h = (rows + 1) * 100 + 300
        return w, h, boxw, rows

    def sch_pin_xy(self, name):
        w, h, boxw, rows = self.sch_geom()
        if name in self.sch_left:
            return 0, 300 + self.sch_left.index(name) * 100
        return w, 300 + self.sch_right.index(name) * 100

    def sch_svg(self):
        w, h, boxw, rows = self.sch_geom()
        s = [f'<rect x="300" y="150" width="{boxw}" height="{h-200}" fill="#ffffff" stroke="#000" stroke-width="10"/>',
             f'<text x="{w/2}" y="110" font-family="{FONT}" font-size="80" text-anchor="middle">{escape(self.label_text())}</text>']
        for side, names in (("L", self.sch_left), ("R", self.sch_right)):
            for name in names:
                if not name:
                    continue
                i = int(self.cid(name)[9:])
                x, y = self.sch_pin_xy(name)
                if side == "L":
                    s.append(f'<line id="connector{i}pin" x1="0" y1="{y}" x2="300" y2="{y}" stroke="#555" stroke-width="10"/>')
                    s.append(f'<rect id="connector{i}terminal" x="0" y="{y-5}" width="10" height="10" fill="none"/>')
                    s.append(f'<text x="330" y="{y+25}" font-family="{FONT}" font-size="70">{escape(name)}</text>')
                else:
                    s.append(f'<line id="connector{i}pin" x1="{w-300}" y1="{y}" x2="{w}" y2="{y}" stroke="#555" stroke-width="10"/>')
                    s.append(f'<rect id="connector{i}terminal" x="{w-10}" y="{y-5}" width="10" height="10" fill="none"/>')
                    s.append(f'<text x="{w-330}" y="{y+25}" font-family="{FONT}" font-size="70" text-anchor="end">{escape(name)}</text>')
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" version="1.2" '
                f'width="{w/1000}in" height="{h/1000}in" viewBox="0 0 {w} {h}">'
                f'<g id="schematic">{"".join(s)}</g></svg>')

    def label_text(self):
        return self.title

    # --- pcb svg: one row of THT pads (placeholder footprint)
    def pcb_svg(self):
        n = len(self.pins)
        w, h = n * 100 + 100, 200
        c0, c1 = [], []
        for i in range(n):
            x = 100 + i * 100
            c = f'<circle id="connector{i}pin" cx="{x}" cy="100" r="30" fill="none" stroke="#F7BD13" stroke-width="20"/>'
            c0.append(c); c1.append(c)
        silk = f'<rect x="10" y="10" width="{w-20}" height="{h-20}" fill="none" stroke="#000" stroke-width="8"/>'
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" version="1.2" '
                f'width="{w/1000}in" height="{h/1000}in" viewBox="0 0 {w} {h}">'
                f'<g id="silkscreen">{silk}</g><g id="copper0">{"".join(c0)}</g>'
                f'<g id="copper1">{"".join(c1)}</g></svg>')

    def fzp(self):
        conns = []
        for i, (name, *_r) in enumerate(self.pins):
            conns.append(f'''  <connector id="connector{i}" name="{escape(name)}" type="male">
   <description>{escape(name)}</description>
   <views>
    <breadboardView><p layer="breadboard" svgId="connector{i}pin"/></breadboardView>
    <schematicView><p layer="schematic" svgId="connector{i}pin" terminalId="connector{i}terminal"/></schematicView>
    <pcbView><p layer="copper0" svgId="connector{i}pin"/><p layer="copper1" svgId="connector{i}pin"/></pcbView>
   </views>
  </connector>''')
        props = "".join(f'  <property name="{escape(k)}">{escape(v)}</property>\n' for k, v in self.props.items())
        f = self.mid
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<module fritzingVersion="1.0.8" moduleId="{f}">
 <version>1</version>
 <author>Bedside Temperature sculpture</author>
 <title>{escape(self.title)}</title>
 <label>{escape(self.label)}</label>
 <tags><tag>sculpture</tag></tags>
 <properties>
  <property name="family">{escape(self.family)}</property>
{props} </properties>
 <description>{escape(self.desc)}</description>
 <views>
  <iconView><layers image="breadboard/{f}_breadboard.svg"><layer layerId="icon"/></layers></iconView>
  <breadboardView><layers image="breadboard/{f}_breadboard.svg"><layer layerId="breadboard"/></layers></breadboardView>
  <schematicView><layers image="schematic/{f}_schematic.svg"><layer layerId="schematic"/></layers></schematicView>
  <pcbView><layers image="pcb/{f}_pcb.svg"><layer layerId="copper0"/><layer layerId="silkscreen"/><layer layerId="copper1"/></layers></pcbView>
 </views>
 <connectors>
{chr(10).join(conns)}
 </connectors>
</module>
'''

def txt(x, y, s, size=60, fill="#ffffff", anchor="middle", weight="normal", rot=None):
    t = f' transform="rotate({rot} {x} {y})"' if rot is not None else ""
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{t}>{escape(s)}</text>')

# ---- XIAO ESP32-C3 (top view, USB-C up) with underside BAT pads
xl = ["D0", "D1", "D2", "D3", "D4/SDA", "D5/SCL", "D6/TX"]
xr = ["5V", "GND", "3V3", "D10/MOSI", "D9/MISO", "D8/SCK", "D7/RX"]
xpins = [(n, 100, 250 + i * 100, "pad") for i, n in enumerate(xl)] + \
        [(n, 700, 250 + i * 100, "pad") for i, n in enumerate(xr)] + \
        [("BAT+", 290, 1075, "smd"), ("BAT-", 510, 1075, "smd")]
xart = (
    '<rect x="50" y="110" width="700" height="830" rx="60" fill="#1c1c1c"/>'
    '<rect x="280" y="40" width="240" height="170" rx="40" fill="#bfbfbf" stroke="#777" stroke-width="8"/>'
    '<rect x="320" y="90" width="160" height="60" rx="25" fill="#555"/>'
    '<rect x="290" y="300" width="220" height="330" rx="12" fill="#d8d8d8" stroke="#999" stroke-width="6"/>'
    + txt(400, 370, "seeed", 38, "#222", weight="bold")
    + txt(400, 450, "XIAO", 50, "#222", weight="bold")
    + txt(400, 520, "ESP32", 38, "#222")
    + txt(400, 570, "-C3", 38, "#222")
    + txt(400, 700, "top view", 34, "#aaa")
    + '<rect x="200" y="760" width="110" height="80" rx="10" fill="#444"/>'
    + txt(255, 875, "BOOT", 30, "#aaa")
    + '<rect x="490" y="760" width="110" height="80" rx="10" fill="#444"/>'
    + txt(545, 875, "RST", 30, "#aaa")
    + "".join(txt(160, 250 + i * 100 + 18, n, 40, "#ffffff", "start") for i, n in enumerate(xl))
    + "".join(txt(640, 250 + i * 100 + 18, n, 40, "#ffffff", "end") for i, n in enumerate(xr))
    + '<rect x="120" y="965" width="560" height="190" rx="25" fill="none" stroke="#1c1c1c" stroke-width="8" stroke-dasharray="25,15"/>'
    + txt(400, 1010, "UNDERSIDE PADS", 34, "#1c1c1c", weight="bold")
    + txt(215, 1088, "BAT+", 36, "#c00000", "end", weight="bold")
    + txt(585, 1088, "BAT-", 36, "#000", "start", weight="bold")
)
XIAO = Part("sculpt_xiao_esp32c3_bat_v1", "Seeed XIAO ESP32-C3", "U1", 800, 1180, xpins, xart,
            "Seeed Studio XIAO ESP32-C3, top view with the underside BAT+/BAT- battery pads shown below the board.",
            "microcontroller board", xl + ["BAT+"], xr + ["BAT-"])

# ---- 3.7V LiPo pouch with JST lead (two lead ends at the top)
lart = (
    '<path d="M 450 120 C 450 260 300 260 300 400" stroke="#d00000" stroke-width="40" fill="none"/>'
    '<path d="M 650 120 C 650 260 520 260 520 400" stroke="#111" stroke-width="40" fill="none"/>'
    '<rect x="370" y="20" width="360" height="140" rx="15" fill="#f4f1e6" stroke="#999" stroke-width="8"/>'
    + txt(550, 115, "JST", 50, "#666")
    + '<rect x="80" y="380" width="1100" height="2050" rx="60" fill="#e0b623" stroke="#b08b10" stroke-width="10"/>'
    '<rect x="110" y="560" width="1040" height="1840" rx="40" fill="#e9e9ef" stroke="#bbb" stroke-width="6"/>'
    + txt(630, 1300, "LiPo", 160, "#555", weight="bold")
    + txt(630, 1480, "3.7 V", 110, "#555")
)
LIPO = Part("sculpt_lipo_jst_v1", "LiPo battery 3.7 V", "BT1", 1260, 2460,
            [("+", 450, 70, "lead"), ("-", 650, 70, "lead")], lart,
            "Single-cell 3.7 V LiPo pouch with 2-pin JST lead.", "battery", [], ["+", "-"])

# ---- electrolytic capacitor (5V to GND)
cart = (
    '<line x1="100" y1="520" x2="100" y2="700" stroke="#999" stroke-width="22"/>'
    '<line x1="200" y1="520" x2="200" y2="700" stroke="#999" stroke-width="22"/>'
    '<rect x="20" y="40" width="260" height="490" rx="40" fill="#1f2a3a" stroke="#0d121a" stroke-width="8"/>'
    '<rect x="200" y="40" width="80" height="490" fill="#9aa4b1"/>'
    + txt(240, 300, "-", 80, "#1f2a3a", weight="bold")
    + txt(110, 300, "C1", 60, "#ffffff", rot=-90)
    + txt(100, 760, "+", 60, "#c00000", weight="bold")
)
CAP = Part("sculpt_ecap_v1", "Electrolytic capacitor", "C1", 300, 780,
           [("+", 100, 700, "lead"), ("-", 200, 700, "lead")], cart,
           "Electrolytic capacitor across 5V and GND to absorb the USB plug-in spike. Longer leg / unstriped side is +.",
           "capacitor", ["+"], ["-"])

# ---- TTP223 capacitive touch module (red)
tart = (
    '<rect x="20" y="20" width="560" height="640" rx="30" fill="#c8102e" stroke="#8a0a1f" stroke-width="8"/>'
    '<circle cx="300" cy="270" r="190" fill="#e8c35a" stroke="#a8862a" stroke-width="10"/>'
    + txt(300, 290, "TOUCH", 60, "#7a5a10", weight="bold")
    + txt(300, 520, "TTP223", 50)
    + "".join(txt(x, 620, n, 40) for x, n in ((180, "I/O"), (300, "VCC"), (420, "GND")))
)
TOUCH = Part("sculpt_ttp223_v1", "TTP223 touch sensor", "S1", 600, 760,
             [("I/O", 180, 710, "pin"), ("VCC", 300, 710, "pin"), ("GND", 420, 710, "pin")], tart,
             "TTP223 capacitive touch module. Check the pin order against the silkscreen on your board.",
             "touch sensor", [], ["VCC", "I/O", "GND"])

# ---- 1.5in 128x128 SH1107 I2C OLED (4-pin, pins on right edge)
oart = (
    '<rect x="20" y="20" width="1720" height="1560" rx="40" fill="#1d4fa8" stroke="#0f3277" stroke-width="10"/>'
    '<rect x="160" y="160" width="1300" height="1280" fill="#0a0a0a" stroke="#333" stroke-width="10"/>'
    '<rect x="230" y="230" width="1160" height="1140" rx="20" fill="none" stroke="#5ab8ff" stroke-width="12"/>'
    + txt(810, 560, "TMP: 72.4", 140, "#5ab8ff", weight="bold")
    + txt(810, 830, "HUM: 41.0", 140, "#5ab8ff", weight="bold")
    + txt(810, 1100, "BAR: 29.9", 140, "#5ab8ff", weight="bold")
    + txt(1560, 300, "1.5in OLED", 44, rot=90)
    + txt(1560, 1240, "SH1107 I2C", 44, rot=90)
    + "".join(txt(1600, 650 + i * 100 + 15, n, 40, anchor="end") for i, n in enumerate(["GND", "VCC", "SCL", "SDA"]))
)
OLED = Part("sculpt_oled_sh1107_4pin_v1", "1.5in 128x128 OLED (SH1107, I2C)", "DISP1", 1760, 1600,
            [(n, 1680, 650 + i * 100, "pin") for i, n in enumerate(["GND", "VCC", "SCL", "SDA"])], oart,
            "1.5 inch 128x128 monochrome OLED, SH1107 controller, 4-pin I2C (address 0x3C).",
            "display", ["VCC", "SDA", "SCL", "GND"], [])

# ---- GY-BME280 purple breakout (6 pins on the right edge)
bnames = ["VCC", "GND", "SCL", "SDA", "CSB", "SDO"]
bart = (
    '<rect x="20" y="20" width="620" height="700" rx="25" fill="#5b2a86" stroke="#3b1a5a" stroke-width="8"/>'
    '<circle cx="110" cy="110" r="45" fill="#ffffff" stroke="#bbb" stroke-width="6"/>'
    '<circle cx="110" cy="630" r="45" fill="#ffffff" stroke="#bbb" stroke-width="6"/>'
    '<rect x="200" y="300" width="130" height="130" fill="#c0c0c0" stroke="#777" stroke-width="6"/>'
    + txt(265, 230, "BME280", 46, weight="bold")
    + txt(265, 500, "GY-BME280", 36)
    + "".join(txt(500, 120 + i * 100 + 15, n, 38, anchor="end") for i, n in enumerate(bnames))
)
BME = Part("sculpt_gy_bme280_v1", "GY-BME280 sensor", "U2", 660, 740,
           [(n, 580, 120 + i * 100, "pin") for i, n in enumerate(bnames)], bart,
           "GY-BME280 temperature / humidity / pressure breakout, I2C (CSB and SDO left open, address 0x76).",
           "sensor", ["VCC", "SDA", "SCL", "GND", "CSB", "SDO"], [])

# ---- momentary pushbutton board (green) on the indicator + lead
pbart = (
    '<rect x="20" y="40" width="560" height="320" rx="25" fill="#1f7a3a" stroke="#0f4d22" stroke-width="8"/>'
    '<rect x="200" y="110" width="200" height="180" rx="15" fill="#2b2b2b"/>'
    '<circle cx="300" cy="200" r="55" fill="#555" stroke="#111" stroke-width="6"/>'
    + txt(300, 350, "PUSH", 34)
    + txt(110, 120, "IN", 36) + txt(490, 120, "OUT", 36)
)
BTN = Part("sculpt_momentary_button_board_v1", "Momentary pushbutton board", "SW1", 600, 400,
           [("IN", 80, 200, "pad"), ("OUT", 520, 200, "pad")], pbart,
           "Small green board with a momentary tactile switch, in series with the battery indicator + lead.",
           "switch", ["IN"], ["OUT"])

# ---- 4-LED battery level indicator (gray box)
iart = (
    '<rect x="20" y="20" width="860" height="330" rx="40" fill="#a7a9ac" stroke="#6d6f72" stroke-width="8"/>'
    + "".join(f'<rect x="{330 + i*130}" y="120" width="90" height="130" rx="15" fill="{c}" stroke="#333" stroke-width="5"/>'
              for i, c in enumerate(["#e53935", "#fdd835", "#7cb342", "#43a047"]))
    + txt(570, 320, "BATTERY LEVEL", 36, "#333")
    + txt(150, 140, "+", 50, "#c00000", weight="bold") + txt(150, 270, "-", 50, "#000", weight="bold")
)
IND = Part("sculpt_battery_indicator_4led_v1", "4-LED battery level indicator", "IND1", 900, 370,
           [("+", 80, 120, "lead"), ("-", 80, 250, "lead")], iart,
           "4-LED Li-ion battery level indicator; lights only while the pushbutton is held.",
           "indicator", [], ["+", "-"])

PARTS = [XIAO, LIPO, CAP, TOUCH, OLED, BME, BTN, IND]

# ---------------------------------------------------------------- layout (mils)
BB = {  # top-left corner in breadboard view
    XIAO: (3000, 1000),
    TOUCH: (2850, -150),
    CAP: (4350, 250),
    OLED: (250, 850),
    BME: (1300, 2650),
    LIPO: (5000, 1200),
    BTN: (3700, 2700),
    IND: (3650, 3350),
}
SCH = {  # top-left corner in schematic view
    XIAO: (3000, 1000),
    TOUCH: (700, 200),
    CAP: (5900, 100),
    OLED: (6300, 1000),
    BME: (6300, 2100),
    LIPO: (700, 1300),
    BTN: (3500, 2700),
    IND: (700, 2600),
}
PCB = {p: (500 + (i % 3) * 1500, 500 + (i // 3) * 600) for i, p in enumerate(PARTS)}

WIRE = {"red": "#cc1414", "black": "#404040", "yellow": "#ffe24d", "orange": "#ef6100",
        "blue": "#418dd9", "green": "#47cc79", "white": "#ffffff"}

# breadboard wires: (part, pin) -> (part, pin), colour, bezier handle offsets (mils) from each end
NETS = [
    # battery + charging pads
    ((LIPO, "+"), (XIAO, "BAT+"), "red", (0, -450), (-150, 650)),
    ((LIPO, "-"), (XIAO, "BAT-"), "black", (0, -300), (100, 500)),
    # battery gauge: BAT+ -> button -> indicator +, indicator - -> BAT-
    ((XIAO, "BAT+"), (BTN, "IN"), "red", (-100, 450), (-350, 0)),
    ((BTN, "OUT"), (IND, "+"), "red", (350, 100), (-350, 0)),
    ((IND, "-"), (XIAO, "BAT-"), "black", (-450, 0), (0, 500)),
    # USB spike capacitor
    ((CAP, "+"), (XIAO, "5V"), "red", (0, 250), (250, 0)),
    ((CAP, "-"), (XIAO, "GND"), "black", (0, 300), (300, 0)),
    # touch sensor (always powered from 3V3 so it can wake the chip)
    ((TOUCH, "I/O"), (XIAO, "D1"), "yellow", (0, 250), (-350, 0)),
    ((TOUCH, "VCC"), (XIAO, "3V3"), "red", (0, 250), (450, -150)),
    ((TOUCH, "GND"), (XIAO, "GND"), "black", (0, 200), (350, -150)),
    # OLED, powered from D2
    ((OLED, "VCC"), (XIAO, "D2"), "orange", (400, 0), (-400, 0)),
    ((OLED, "SCL"), (XIAO, "D5/SCL"), "green", (400, 0), (-400, 0)),
    ((OLED, "SDA"), (XIAO, "D4/SDA"), "blue", (400, 0), (-400, 0)),
    ((OLED, "GND"), (XIAO, "GND"), "black", (300, -1100), (150, -850)),
    # BME280, powered from D2
    ((BME, "VCC"), (XIAO, "D2"), "orange", (650, 0), (-250, 50)),
    ((BME, "SCL"), (XIAO, "D5/SCL"), "green", (550, 0), (-200, 50)),
    ((BME, "SDA"), (XIAO, "D4/SDA"), "blue", (600, 0), (-250, 50)),
    ((BME, "GND"), (OLED, "GND"), "black", (250, 0), (250, 0)),
]

# schematic: every used pin gets a stub and a net label (GND -> ground symbol)
SNETS = {
    "VBAT": [(LIPO, "+"), (XIAO, "BAT+"), (BTN, "IN")],
    "GAUGE+": [(BTN, "OUT"), (IND, "+")],
    "GND": [(LIPO, "-"), (XIAO, "BAT-"), (IND, "-"), (CAP, "-"), (XIAO, "GND"),
            (TOUCH, "GND"), (OLED, "GND"), (BME, "GND")],
    "5V": [(CAP, "+"), (XIAO, "5V")],
    "3V3": [(TOUCH, "VCC"), (XIAO, "3V3")],
    "TOUCH": [(TOUCH, "I/O"), (XIAO, "D1")],
    "VSW": [(XIAO, "D2"), (OLED, "VCC"), (BME, "VCC")],
    "SDA": [(XIAO, "D4/SDA"), (OLED, "SDA"), (BME, "SDA")],
    "SCL": [(XIAO, "D5/SCL"), (OLED, "SCL"), (BME, "SCL")],
}
LABEL_DX, LABEL_DY = 0, -50        # net label offset from stub end (tuned against export)
GND_DX, GND_DY = -100, 0           # ground symbol offset from stub end
STUB = 300

# ---------------------------------------------------------------- sketch
idx = {p: 1000 + i * 10 for i, p in enumerate(PARTS)}
bb_links, sch_links = {}, {}
inst = []
wi = 5000

def wire_xml(view, layer, flags, n, a, b, color, mils, conns, bez=None):
    (ax, ay), (bx, by) = a, b
    bz = ""
    if bez:
        bz = (f'<bezier><cp0 x="{px(bez[0][0])}" y="{px(bez[0][1])}"/>'
              f'<cp1 x="{px(bez[1][0])}" y="{px(bez[1][1])}"/></bezier>')
    cx = ""
    for cid, (tcid, tidx, tlayer) in conns:
        cx += (f'<connector connectorId="{cid}" layer="{layer}"><geometry x="0" y="0"/>'
               f'<connects><connect connectorId="{tcid}" modelIndex="{tidx}" layer="{tlayer}"/></connects></connector>')
    return (f'<instance moduleIdRef="WireModuleID" modelIndex="{wi}" path=":/resources/parts/core/wire.fzp">'
            f'<title>Wire{n}</title><views><{view} layer="{layer}">'
            f'<geometry z="{3.5 + n*0.0001:.5f}" x="{px(ax)}" y="{px(ay)}" x1="0" y1="0" x2="{px(bx-ax)}" y2="{px(by-ay)}" wireFlags="{flags}"/>'
            f'<wireExtras mils="{mils}" color="{color}" opacity="1" banded="0">{bz}</wireExtras>'
            f'<connectors>{cx}</connectors></{view}></views></instance>')

n = 0
for (pa, na), (pb, nb), col, d0, d1 in NETS:
    wi += 1; n += 1
    ax, ay = BB[pa][0] + pa.pin_xy(na)[0], BB[pa][1] + pa.pin_xy(na)[1]
    bx, by = BB[pb][0] + pb.pin_xy(nb)[0], BB[pb][1] + pb.pin_xy(nb)[1]
    ca, cb = pa.cid(na), pb.cid(nb)
    bb_links.setdefault((pa, ca), []).append((wi, "connector0"))
    bb_links.setdefault((pb, cb), []).append((wi, "connector1"))
    bez = (d0, (bx - ax + d1[0], by - ay + d1[1]))
    inst.append(wire_xml("breadboardView", "breadboardWire", 64, n, (ax, ay), (bx, by), WIRE[col], "22.2222",
                         [("connector0", (ca, idx[pa], "breadboard")), ("connector1", (cb, idx[pb], "breadboard"))], bez))

li = 7000
for net, members in SNETS.items():
    for p, name in members:
        wi += 1; li += 1; n += 1
        x, y = p.sch_pin_xy(name)
        left = name in p.sch_left
        sx, sy = SCH[p][0] + x, SCH[p][1] + y
        stub = 650 if (p is XIAO and name == "GND") else (200 if net == "GND" else STUB)
        ex = sx - stub if left else sx + stub
        cid = p.cid(name)
        sch_links.setdefault((p, cid), []).append((wi, "connector0"))
        if net == "GND":
            mod, path, lx, ly = "GroundModuleID", ":/resources/parts/core/ground.fzp", ex + GND_DX, sy + GND_DY
            props = ""
        else:
            mod = "LeftNetLabelModuleID" if left else "NetLabelModuleID"
            path = ":/resources/parts/core/netlabel.fzp"
            lx = ex + LABEL_DX - (len(net) * 60 - 10 if left else 0)
            ly = sy + LABEL_DY
            props = f'<property name="label" value="{escape(net)}"/>'
        inst.append(wire_xml("schematicView", "schematicTrace", 128, n, (sx, sy), (ex, sy), "#404040", "9.7222",
                             [("connector0", (cid, idx[p], "schematic")), ("connector1", ("connector0", li, "schematic"))]))
        inst.append(f'<instance moduleIdRef="{mod}" modelIndex="{li}" path="{path}">{props}<title>{escape(net)}</title>'
                    f'<views><schematicView layer="schematic"><geometry z="2.6" x="{px(lx)}" y="{px(ly)}"/>'
                    f'<connectors><connector connectorId="connector0" layer="schematic"><geometry x="0" y="0"/>'
                    f'<connects><connect connectorId="connector1" modelIndex="{wi}" layer="schematicTrace"/></connects>'
                    f'</connector></connectors></schematicView></views></instance>')

def conn_block(links, p, layer, wlayer):
    out = []
    for (pp, cid), lst in links.items():
        if pp is p:
            cs = "".join(f'<connect connectorId="{wc}" modelIndex="{w}" layer="{wlayer}"/>' for w, wc in lst)
            out.append(f'<connector connectorId="{cid}" layer="{layer}"><geometry x="0" y="0"/><connects>{cs}</connects></connector>')
    return "".join(out)

for p in PARTS:
    bx, by = BB[p]; sx, sy = SCH[p]; qx, qy = PCB[p]
    inst.insert(0, f'''<instance moduleIdRef="{p.mid}" modelIndex="{idx[p]}" path="{p.mid}.fzp"><title>{escape(p.label)}</title><views>
<breadboardView layer="breadboard"><geometry z="2.5" x="{px(bx)}" y="{px(by)}"/><connectors>{conn_block(bb_links, p, "breadboard", "breadboardWire")}</connectors></breadboardView>
<schematicView layer="schematic"><geometry z="2.5" x="{px(sx)}" y="{px(sy)}"/><connectors>{conn_block(sch_links, p, "schematic", "schematicTrace")}</connectors></schematicView>
<pcbView layer="copper0"><geometry z="2.5" x="{px(qx)}" y="{px(qy)}"/></pcbView></views></instance>''')

fz = f'''<?xml version="1.0" encoding="UTF-8"?>
<module fritzingVersion="1.0.8" icon=".png">
    <views>
        <view name="breadboardView" backgroundColor="#ffffff" gridSize="0.05in" showGrid="1" alignToGrid="1" viewFromBelow="0"/>
        <view name="schematicView" backgroundColor="#ffffff" gridSize="0.1in" showGrid="1" alignToGrid="1" viewFromBelow="0"/>
        <view name="pcbView" backgroundColor="#333333" gridSize="0.05in" showGrid="1" alignToGrid="1" viewFromBelow="0"/>
    </views>
    <instances>
{chr(10).join(inst)}
    </instances>
</module>
'''

name = os.path.splitext(os.path.basename(OUT))[0]
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr(f"{name}.fz", fz)
    for p in PARTS:
        z.writestr(f"part.{p.mid}.fzp", p.fzp())
        z.writestr(f"svg.breadboard.{p.mid}_breadboard.svg", p.bb_svg())
        z.writestr(f"svg.schematic.{p.mid}_schematic.svg", p.sch_svg())
        z.writestr(f"svg.pcb.{p.mid}_pcb.svg", p.pcb_svg())
print("wrote", OUT)
