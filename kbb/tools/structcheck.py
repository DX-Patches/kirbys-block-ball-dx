"""Structure check: does a DX frame keep the original drawing?

The reference is the original run in lockstep on a Color Game Boy (its header set to $80) with palettes that show the
raw color index: BG 0..3 as four grays, sprite 1..3 as red, green, blue. A pixel's class is then its layer and index.

compare() looks at every pair of neighboring pixels:
  lost  - the reference classes differ but the DX shows one color (an edge or detail is gone)
  added - the reference class is the same but the DX shows two (such as a block of the wrong color at a cell border)
"""

from PIL import Image

from kbbemu import Emu, ORIG_ROM, ROOT

REF_ROM = ROOT / "project-data/kbb/work/orig-cgbref.gbc"
BG_GRAYS = (0x7FFF, 0x5294, 0x294A, 0x0000)
OBJ_COLORS = (0x7FFF, 0x001F, 0x03E0, 0x7C00)


def ref_rom_bytes():
    """The original with only its header's CGB byte set (the DX runs the same SGB check)."""
    rom = bytearray(open(ORIG_ROM, 'rb').read())
    rom[0x143] = 0x80
    c = 0
    for i in range(0x134, 0x14D):
        c = (c - rom[i] - 1) & 0xFF
    rom[0x14D] = c
    return bytes(rom)


def make_ref_rom():
    rom = ref_rom_bytes()
    if not REF_ROM.exists() or REF_ROM.read_bytes() != rom:
        REF_ROM.parent.mkdir(parents=True, exist_ok=True)
        REF_ROM.write_bytes(rom)


class RefEmu(Emu):
    """The original game on CGB hardware with index-showing palettes."""

    def __init__(self):
        make_ref_rom()
        super().__init__(REF_ROM, cgb=True)
        super().tick(1)
        self.set_index_palettes()

    def set_index_palettes(self):
        for reg, data, colors in ((0xFF68, 0xFF69, BG_GRAYS), (0xFF6A, 0xFF6B, OBJ_COLORS)):
            self.m[reg] = 0x80
            for _ in range(8):
                for c in colors:
                    self.m[data] = c & 0xFF
                    self.m[data] = c >> 8

    def tick(self, n=1):
        for _ in range(n):
            self.pb.tick(1, True)
            for i in range(40):      # the DMG attribute bits would pick CGB palettes and banks
                self.m[0xFE03 + i * 4] &= 0xF0


def compare(ref, dx):
    """Sets of (x, y) pixels on lost and added edges."""
    r, d = ref.load(), dx.load()
    lost, added = set(), set()
    for y in range(144):
        for x in range(160):
            for x2, y2 in ((x + 1, y), (x, y + 1)):
                if x2 >= 160 or y2 >= 144:
                    continue
                same_ref = r[x, y] == r[x2, y2]
                same_dx = d[x, y] == d[x2, y2]
                if not same_ref and same_dx:
                    lost.update(((x, y), (x2, y2)))
                elif same_ref and not same_dx:
                    added.update(((x, y), (x2, y2)))
    return lost, added


def report_image(ref, dx, lost, added, scale=3):
    """Original (index view) | DX | marks (red: lost, cyan: added), side by side."""
    mark = dx.copy()
    for p in lost:
        mark.putpixel(p, (255, 0, 0))
    for p in added:
        mark.putpixel(p, (0, 255, 255))
    w, h = 160 * scale, 144 * scale
    out = Image.new('RGB', (w * 3 + 16, h), (40, 40, 40))
    for i, im in enumerate((ref, dx, mark)):
        out.paste(im.resize((w, h), Image.NEAREST), (i * (w + 8), 0))
    return out
