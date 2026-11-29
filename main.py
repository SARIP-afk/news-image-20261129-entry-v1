#!/usr/bin/env python3
"""news-image-20261129 - front page of the world's news, Sunday 29 November 2026.

Pure standard library. Draws a 1024x1024 PNG newspaper front page:
masthead, three hero stories with drawn icons, 54 story tiles in a 6x9
grid, and a footer. Writes entry.png to MAKEFUN_OUTPUT_DIR.

Every story is an event of 29 November 2026 (or first reported that day).
Heroes: Taiwan votes nuclear power back in; two tankers hit mines and burn
off Khasab in the Strait of Hormuz; Spain votes in a snap election.
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (247, 244, 238)
INK = (18, 18, 18)
WHITE = (245, 245, 245)
RED = (178, 34, 34)
GREY = (92, 90, 86)
LINE = (205, 203, 197)
BORDER = (122, 120, 114)
BLUE = (30, 80, 160)
GREEN = (30, 120, 70)

# ---------------------------------------------------------------- font
# 5x7 bitmap font. Each glyph is 14 hex chars = 7 rows of 5 bits.
# Bit (4 - col) of row byte r is the pixel at column col.
FONT = {
    'A': '0E1111111F111111', 'B': '1E11111E11111E',
    'C': '0E11101010110E', 'D': '1E11111111111E',
    'E': '1F10101E10101F', 'F': '1F10101E101010',
    'G': '0E11101711110F', 'H': '1111111F111111',
    'I': '0E04040404040E', 'J': '0702020202120C',
    'K': '11121418141211', 'L': '1010101010101F',
    'M': '111B1515111111', 'N': '11191513111111',
    'O': '0E11111111110E', 'P': '1E11111E101010',
    'Q': '0E11111115120D', 'R': '1E11111E141211',
    'S': '0F10100E01011E', 'T': '1F040404040404',
    'U': '1111111111110E', 'V': '11111111110A04',
    'W': '1111111515150A', 'X': '11110A040A1111',
    'Y': '11110A04040404', 'Z': '1F01020408101F',
    '0': '0E11131519110E', '1': '040C040404040E',
    '2': '0E11010608101F', '3': '1E01010E01011E',
    '4': '02060A121F0202', '5': '1F101E0101110E',
    '6': '0E10101E11110E', '7': '1F010204080808',
    '8': '0E11110E11110E', '9': '0E11110F01010E',
    ' ': '00000000000000', '.': '00000000000C0C',
    ',': '00000000000C04', ':': '000C0000000C00',
    ';': '000C0000000C04', "'": '04040000000000',
    '-': '0000000E000000', '/': '01020204080810',
    '(': '02040808080402', ')': '08040202020408',
    '%': '191A0204080B13', '$': '040F140E051E04',
    '&': '0C12140815120D', '!': '04040404040004',
    '?': '0E110102040004', '+': '0004041F040400',
    '=': '00001F001F0000', '|': '04040404040404',
    '*': '0004150E150400', '#': '0A0A1F0A1F0A0A',
    '@': '0E11171516100E', '_': '0000000000001F',
    '"': '0A0A0000000000',
}


def glyph_rows(ch):
    return bytes.fromhex(FONT[ch])


def text_width(s, scale):
    """Pixel width of s at the given scale (no trailing gap)."""
    if not s:
        return 0
    return len(s) * 6 * scale - scale


def draw_text(px, x, y, s, scale, color):
    for ch in s:
        rows = glyph_rows(ch)
        for r in range(7):
            byte = rows[r]
            for c in range(5):
                if (byte >> (4 - c)) & 1:
                    fill_rect(px, x + c * scale, y + r * scale,
                              scale, scale, color)
        x += 6 * scale


def wrap(text, width):
    """Greedy word wrap; every word must fit the width."""
    lines = []
    for word in text.split(' '):
        assert len(word) <= width, 'word too long: %r' % word
        if lines and len(lines[-1]) + 1 + len(word) <= width:
            lines[-1] += ' ' + word
        else:
            lines.append(word)
    return lines


# ---------------------------------------------------------------- canvas
def new_canvas():
    return bytearray([PAPER[0], PAPER[1], PAPER[2]]) * (W * H)


def set_px(px, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = color


def fill_rect(px, x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            px[i], px[i + 1], px[i + 2] = color


def draw_rect(px, x, y, w, h, color):
    fill_rect(px, x, y, w, 1, color)
    fill_rect(px, x, y + h - 1, w, 1, color)
    fill_rect(px, x, y, 1, h, color)
    fill_rect(px, x + w - 1, y, 1, h, color)


def draw_line(px, x0, y0, x1, y1, color, thick=1):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    half = thick // 2
    while True:
        fill_rect(px, x0 - half, y0 - half, thick, thick, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def fill_circle(px, cx, cy, r, color):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        fill_rect(px, cx - dx, cy + dy, 2 * dx + 1, 1, color)


def ellipse_outline(px, cx, cy, rx, ry, rot_deg, color):
    rot = math.radians(rot_deg)
    co, si = math.cos(rot), math.sin(rot)
    for deg in range(0, 360, 2):
        t = math.radians(deg)
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        x = int(round(cx + ex * co - ey * si))
        y = int(round(cy + ex * si + ey * co))
        fill_rect(px, x - 1, y - 1, 3, 3, color)


def fill_poly(px, points, color):
    """Scanline fill for a convex polygon."""
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if y0 == y1:
                continue
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        if len(xs) >= 2:
            fill_rect(px, int(min(xs)), y, int(max(xs)) - int(min(xs)) + 1,
                      1, color)


# ---------------------------------------------------------------- icons
def icon_atom(px, cx, cy, r, color):
    fill_circle(px, cx, cy, r // 6, color)
    for rot in (0, 60, 120):
        ellipse_outline(px, cx, cy, r, r // 3, rot, color)
    for ang, rot in ((20, 0), (150, 60), (280, 120)):
        t = math.radians(ang)
        ex, ey = r * math.cos(t), (r // 3) * math.sin(t)
        rr = math.radians(rot)
        x = int(round(cx + ex * math.cos(rr) - ey * math.sin(rr)))
        y = int(round(cy + ex * math.sin(rr) + ey * math.cos(rr)))
        fill_circle(px, x, y, 4, color)


def icon_tanker(px, cx, cy, w, color):
    # Hull with a slanted bow, bridge tower, funnel, and sea lines.
    hull = [(cx - w // 2, cy), (cx + w // 2 - 16, cy),
            (cx + w // 2, cy + 12), (cx + w // 2 - 16, cy + 24),
            (cx - w // 2, cy + 24)]
    fill_poly(px, hull, color)
    fill_rect(px, cx - w // 2 + 6, cy - 18, 14, 18, color)   # bridge
    fill_rect(px, cx + w // 2 - 34, cy - 12, 8, 12, color)   # funnel
    fill_rect(px, cx - w // 2 + 2, cy + 2, w - 20, 3, PAPER)  # deck line
    for i, yy in enumerate((cy + 34, cy + 42)):
        fill_rect(px, cx - w // 2 + 6 + i * 8, yy, w - 12 - i * 16, 2, color)


def icon_ballot(px, cx, cy, w, color):
    # Ballot box, slot, paper sticking out, and a check mark.
    fill_rect(px, cx - w // 2, cy, w, 52, WHITE)
    draw_rect(px, cx - w // 2, cy, w, 52, color)
    fill_rect(px, cx - w // 2 + 14, cy - 2, w - 28, 5, color)  # slot
    paper = [(cx - 6, cy - 4), (cx + 18, cy - 4), (cx + 30, cy - 34),
             (cx + 6, cy - 34)]
    fill_poly(px, paper, WHITE)
    draw_line(px, cx - 6, cy - 4, cx + 18, cy - 4, color, 2)
    draw_line(px, cx + 18, cy - 4, cx + 30, cy - 34, color, 2)
    draw_line(px, cx + 30, cy - 34, cx + 6, cy - 34, color, 2)
    draw_line(px, cx + 6, cy - 34, cx - 6, cy - 4, color, 2)
    draw_line(px, cx - 22, cy + 30, cx - 8, cy + 42, color, 4)  # check
    draw_line(px, cx - 8, cy + 42, cx + 24, cy + 12, color, 4)


# ---------------------------------------------------------------- data
MASTHEAD = 'THE WORLD IN ONE DAY'
DATELINE = 'SUNDAY 29 NOVEMBER 2026 - 60 STORIES'

HEROES = [
    ('ASIA-PACIFIC | ELECTION', 'TAIWAN VOTES NUCLEAR BACK IN',
     'KMT WINS 11, DPP TAKES 10', 'atom', BLUE),
    ('MIDDLE EAST | HORMUZ', 'TWO TANKERS HIT MINES, BURN',
     'IRGC: BLASTS OFF KHASAB', 'tanker', RED),
    ('EUROPE | ELECTION', 'SPAIN VOTES IN SNAP ELECTION',
     '350 SEATS, 176 TO WIN', 'ballot', GREEN),
]

# (region, headline, tag) - 54 tiles, 6 columns x 9 rows.
TILES = [
    ('MIDDLE EAST', 'MSF: 2 STAFF KILLED IN GAZA', 'GAZA'),
    ('MIDDLE EAST', 'NETANYAHU: EISENKOT MAY LEAD', 'ISRAEL'),
    ('MIDDLE EAST', 'US STOPS IRAN-LINKED DRONES', 'UK'),
    ('MIDDLE EAST', 'SAUDI STOPS HOUTHI MISSILE', 'SAUDI'),
    ('MIDDLE EAST', 'IRAN: DRONE DOWNED OVER SEA', 'IRAN'),
    ('MIDDLE EAST', 'LEBANON FEARS ISRAEL SEA ZONE', 'LEBANON'),
    ('MIDDLE EAST', 'TRUMP BACKS IRAQ PM AUTHORITY', 'IRAQ'),
    ('MIDDLE EAST', 'IRAN: US MESSAGES VIA QATAR', 'IRAN'),
    ('ASIA-PACIFIC', 'SCHOOL BLAST KILLS 10 IN KUNAR', 'KUNAR'),
    ('ASIA-PACIFIC', 'KARACHI BUILDING TOLL HITS 11', 'PAKISTAN'),
    ('ASIA-PACIFIC', 'M6.7 QUAKE ROCKS KAMCHATKA', 'RUSSIA'),
    ('ASIA-PACIFIC', 'CHINA STOCKS JUMP ON TEAM VOW', 'CHINA'),
    ('ASIA-PACIFIC', 'TALIBAN RENAMES WOMEN BIBI', 'AFGHAN'),
    ('ASIA-PACIFIC', 'TAIWAN: CHINA SENDS 33 JETS', 'TAIWAN'),
    ('ASIA-PACIFIC', 'TAITUNG: WU WINS MAGISTRATE', 'TAIWAN'),
    ('ASIA-PACIFIC', 'SOUTH SUDAN ADOPTS VOTE PLAN', 'S. SUDAN'),
    ('ASIA-PACIFIC', 'SOMALIA: STRIKES KILL 2 CHIEFS', 'SOMALIA'),
    ('ASIA-PACIFIC', 'BELIZE UTILITY OWES MEXICO', 'BELIZE'),
    ('EUROPE', 'ALBANIA CLASHES: 8 HURT, 3 HELD', 'ALBANIA'),
    ('EUROPE', 'RUSSIA HITS KYIV, 1 KILLED', 'UKRAINE'),
    ('EUROPE', 'DRONE HITS KREMENCHUK, 4 HURT', 'UKRAINE'),
    ('EUROPE', 'ZELENSKYY: BENGHAZI STRIKE SOLO', 'UKRAINE'),
    ('EUROPE', 'UKRAINE TO RAZE KERCH BRIDGE', 'UKRAINE'),
    ('EUROPE', 'POLAND EXTENDS BORDER BUFFER', 'POLAND'),
    ('EUROPE', 'GREEK LEADER VISITS ISTANBUL', 'GREECE'),
    ('EUROPE', 'KATE FILM: CLIMBS, FIGHTS CANCER', 'ROYALS'),
    ('AMERICAS', 'TRUMP URGED PUTIN: HALT IN EUROPE', 'USA'),
    ('AMERICAS', "MACY'S 100TH PARADE STEPS OFF", 'NYC'),
    ('AMERICAS', 'BLACK FRIDAY ONLINE SALES $13.1B', 'RETAIL'),
    ('AMERICAS', 'S&P UP 1.6%, BEST WEEK IN YEAR', 'MARKETS'),
    ('AMERICAS', 'BITCOIN SLIPS BELOW $60,000', 'CRYPTO'),
    ('AMERICAS', 'US Q3 GROWTH REVISED TO 4.3%', 'USA'),
    ('AMERICAS', 'TRUMP TOKEN WLFI FALLS 50%', 'CRYPTO'),
    ('AMERICAS', 'CLOUD ONE BREACH HITS AIR FORCE', 'CYBER'),
    ('AMERICAS', 'EPA: NO LEAD IN IOWA WATER', 'IOWA'),
    ('AMERICAS', 'MEXICO ARMY KILLS 7 GUNMEN', 'MEXICO'),
    ('AMERICAS', 'ARGENTINA OIL BID REJECTED', 'ARGENTINA'),
    ('AMERICAS', 'BRAZIL BUDGET PANEL CUTS $370M', 'BRAZIL'),
    ('AFRICA', 'CAIRO TANKER FIRE KILLS 31', 'EGYPT'),
    ('AFRICA', 'RAMAPHOSA REBUKES MBEKI IN EULOGY', 'S. AFRICA'),
    ('AFRICA', 'KENYA EXPORTS SOLAR PANELS TO US', 'KENYA'),
    ('AFRICA', '7 HIPPOS DEAD AT LAKE NAIVASHA', 'KENYA'),
    ('AFRICA', 'UGANDA TO QUIT CONGO IN 2 WEEKS', 'UGANDA'),
    ('AFRICA', 'SOMALIA TO ISSUE EAC PASSPORTS', 'SOMALIA'),
    ('SCIENCE', 'FCC CLEARS 1M SPACEX SATELLITES', 'SPACE'),
    ('SCIENCE', 'MUSK PLEDGES SHARES TO US KIDS', 'SPACE'),
    ('SCIENCE', 'UGANDA IN MRNA EBOLA TRIAL', 'HEALTH'),
    ('SCIENCE', 'KENYA: LAST EBOLA PATIENT OUT', 'HEALTH'),
    ('SCIENCE', 'IAEA CHIEF DEFLECTS ON RUSSIAN', 'IAEA'),
    ('SCIENCE', 'GPS JAMMING HITS FLIGHTS', 'TECH'),
    ('SPORT', 'DAVIS CUP: SPAIN BEATS BRITAIN 2-0', 'DAVIS CUP'),
    ('SPORT', 'MAN UTD THRASHED 4-0 BY BRENTFORD', 'FOOTBALL'),
    ('SPORT', 'ARSENAL HOST MAN CITY TODAY', 'FOOTBALL'),
    ('SPORT', 'BRONSON REED DIES AGED 38', 'WWE'),
]

FOOTER = ('OPEC+ MEETS SUNDAY ON OUTPUT',
          'FERNANDES SIGNS WITH UTD TO 2028',
          'UN: HUNGER TO WORSEN IN 16 SPOTS')
SOURCES = 'SOURCES: REUTERS, AP AND OTHERS - ALL EVENTS 29 NOV 2026'


def check_data():
    assert len(TILES) == 54, 'need 54 tiles, have %d' % len(TILES)
    assert len(HEROES) == 3
    for kicker, title, detail, _icon, _accent in HEROES:
        assert text_width(kicker, 2) <= 322, kicker
        lines = wrap(title, 16)
        assert len(lines) <= 3, title
        assert len(detail) <= 25, detail
    for region, headline, tag in TILES:
        assert len(tag) <= 10, tag
        lines = wrap(headline, 13)
        assert len(lines) <= 3, headline
    line1 = 'ALSO TODAY: ' + FOOTER[0] + ' | ' + FOOTER[1]
    assert len(line1) <= 82, line1


# ---------------------------------------------------------------- layout
def draw_hero(px, x, y, w, h, hero):
    kicker, title, detail, icon, accent = hero
    fill_rect(px, x, y, w, 5, accent)
    draw_rect(px, x, y + 5, w, h - 5, BORDER)
    cx = x + w // 2
    if icon == 'atom':
        icon_atom(px, cx, y + 62, 42, accent)
    elif icon == 'tanker':
        icon_tanker(px, cx, y + 62, 150, accent)
    else:
        icon_ballot(px, cx, y + 62, 84, accent)
    draw_text(px, x + 10, y + 120, kicker, 2, RED)
    lines = wrap(title, 16)
    for i, line in enumerate(lines):
        draw_text(px, x + 10, y + 140 + i * 27, line, 3, INK)
    draw_text(px, x + 10, y + 216, detail, 2, GREY)


def draw_tile(px, x, y, w, h, tile):
    region, headline, tag = tile
    draw_rect(px, x, y, w, h, LINE)
    draw_text(px, x + 4, y + 2, region, 1, RED)
    tw = text_width(tag, 1)
    draw_text(px, x + w - 4 - tw, y + 2, tag, 1, GREY)
    lines = wrap(headline, 13)
    for i, line in enumerate(lines):
        draw_text(px, x + 4, y + 13 + i * 15, line, 2, INK)


def draw_page():
    check_data()
    px = new_canvas()
    # Masthead.
    fill_rect(px, 24, 20, 976, 64, INK)
    tw = text_width(MASTHEAD, 4)
    draw_text(px, (W - tw) // 2, 38, MASTHEAD, 4, WHITE)
    tw = text_width(DATELINE, 2)
    draw_text(px, (W - tw) // 2, 96, DATELINE, 2, INK)
    fill_rect(px, 24, 116, 976, 2, INK)
    # Heroes.
    for i, hero in enumerate(HEROES):
        draw_hero(px, 24 + i * 332, 126, 312, 248, hero)
    # Tiles, 6 columns x 9 rows.
    col_w, row_h, gap = 158, 60, 4
    grid_w = 6 * col_w + 5 * 6
    x0 = 24 + (976 - grid_w) // 2
    for idx, tile in enumerate(TILES):
        col, row = idx % 6, idx // 6
        draw_tile(px, x0 + col * (col_w + 6), 386 + row * (row_h + gap),
                  col_w, row_h, tile)
    # Footer.
    fill_rect(px, 24, 966, 976, 2, INK)
    line1 = 'ALSO TODAY: ' + FOOTER[0] + ' | ' + FOOTER[1]
    tw = text_width(line1, 1)
    draw_text(px, (W - tw) // 2, 974, line1, 1, INK)
    tw = text_width(FOOTER[2], 1)
    draw_text(px, (W - tw) // 2, 986, FOOTER[2], 1, INK)
    tw = text_width(SOURCES, 1)
    draw_text(px, (W - tw) // 2, 998, SOURCES, 1, GREY)
    return px


# ---------------------------------------------------------------- png
def _chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data +
            struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, px):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    png = (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr) +
           _chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
           _chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', 'out')
    os.makedirs(out_dir, exist_ok=True)
    px = draw_page()
    path = os.path.join(out_dir, 'entry.png')
    size = write_png(path, px)
    assert size <= 1048576, 'entry.png too big: %d bytes' % size
    print('wrote %s %d bytes' % (path, size))


if __name__ == '__main__':
    main()
