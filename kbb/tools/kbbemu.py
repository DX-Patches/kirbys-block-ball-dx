"""PyBoy helpers for Kirby's Block Ball DX checks: boot, buttons, and VRAM/map dumps.

PyBoy's screen after tick() shows the previous tick's OAM and map, so shots tick one extra frame.
"""

import json
import os
import pathlib
import re

os.environ.setdefault("PYSDL2_DLL_PATH", "")
from pyboy import PyBoy

ROOT = pathlib.Path(__file__).resolve().parents[2]
ORIG_ROM = ROOT / "project-data/roms/kbb/Kirby's Block Ball (USA, Europe) (SGB Enhanced).gb"
DX_ROM = pathlib.Path(os.environ.get("KBB_DX_ROM") or ROOT / "project-data/kbb/build/kbb-dx.gbc")
SNAPSHOTS = ROOT / "project-data/kbb/snapshots"

# The game's variables
W_SCREEN, W_STATE, W_LIVES, W_STAGE = 0xDACC, 0xC154, 0xC1C9, 0xC1BD
W_FRAME, W_ROUND, W_BLOCKS = 0xC15D, 0xC167, 0xC173
READY, PLAYING, CLEAR = 0, 1, 22        # W_STATE in a round
HUD_ROUND = 0x9C00 + 19                 # the score bar's round digit, tile $60 + n

SCREEN_MAP = 0x15
ROUND_SCREENS = range(0x1B, 0x26)       # stages 1 to 11

# DX engine state, in CGB WRAM bank 2 (kbb/src/common.inc).
DX_BANK = 2
DX_INIT, DX_SPR_HI, DX_LUT_HI = 0xD000, 0xD006, 0xD007


class _GameMemory:
    """pb.memory, with $D000-$DFFF always the game's WRAM bank 1: the DX maps its state bank there
    for a few hundred cycles at a time, and a frame can end inside one of those windows."""

    def __init__(self, mem, cgb):
        self.mem, self.cgb = mem, cgb

    def _key(self, k):
        if self.cgb and isinstance(k, int) and 0xD000 <= k < 0xE000:
            return (1, k)
        return k

    def __getitem__(self, k):
        return self.mem[self._key(k)]

    def __setitem__(self, k, v):
        self.mem[self._key(k)] = v


class Emu:
    def __init__(self, rom=DX_ROM, cgb=True):
        self.cgb = cgb
        self.pb = PyBoy(str(rom), window="null", sound_emulated=False, cgb=cgb, log_level="ERROR")
        self.pb.set_emulation_speed(0)
        self.m = _GameMemory(self.pb.memory, cgb)

    def tick(self, n=1):
        for _ in range(n):
            self.pb.tick(1, True)

    def press(self, btn, hold=6, wait=40):
        self.pb.button_press(btn)
        self.tick(hold)
        self.pb.button_release(btn)
        self.tick(wait)

    def screen(self):
        return self.pb.screen.image.convert("RGB").copy()

    def screen_id(self):
        return self.m[W_SCREEN]

    def dx(self, addr):
        """A byte of the DX engine's state (WRAM bank 2)."""
        return self.m[DX_BANK, addr]

    def vram(self, bank, addr, n):
        if self.cgb:
            return bytes(self.m[bank, a] for a in range(addr, addr + n))
        return bytes(self.m[a] for a in range(addr, addr + n))

    def stop(self):
        self.pb.stop(save=False)


def symbol(name):
    """(bank, address) of a label in the build beside DX_ROM."""
    sym = (DX_ROM.parent / "gen/kbb-dx.sym").read_text()
    bank, addr = re.search(rf"^([0-9a-fA-F]+):([0-9a-fA-F]+) {re.escape(name)}$", sym, re.M).groups()
    return int(bank, 16), int(addr, 16)


def dx_table(name):
    """The 256 bytes of one of the engine's page tables."""
    bank, addr = symbol(name)
    at = bank * 0x4000 + addr - 0x4000
    return DX_ROM.read_bytes()[at:at + 256]


def oam_dump(emu):
    """[(y, x, tile, attributes)] of the 40 sprites."""
    return [tuple(emu.m[0xFE00 + i * 4 + k] for k in range(4)) for i in range(40)]


def record(name, data):
    """Write a recording for the designs, which read it by this name (design/sources.py)."""
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    path = SNAPSHOTS / f"{name}.json"
    path.write_text(json.dumps(data))
    print("wrote", path, flush=True)
