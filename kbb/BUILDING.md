# Building Kirby's Block Ball DX

The build reads the original ROM, assembles the color engine with RGBDS, and writes the patched ROM (`kbb-dx.gbc`) and both patches to `project-data/kbb/build/`, in the original ROM's size. It applies each patch to the original ROM and compares the result with the ROM it built. Run the commands from the repository's root folder.

1. Install [RGBDS](https://rgbds.gbdev.io/) (`rgbasm` and `rgblink`), Python 3, [Pillow](https://python-pillow.org/), and [PyBoy](https://github.com/Baekalfen/PyBoy). The patch was built with RGBDS 1.0.4 and PyBoy 2.9.0.
2. Put the ROM in `project-data/roms/kbb/` as `Kirby's Block Ball (USA, Europe) (SGB Enhanced).gb`.
3. Record the original's screens, which the colors are designed on. Each tool plays the original in PyBoy up to its screen and saves what it shows to `project-data/kbb/snapshots/`. All nine together take about 5 minutes:

   ```sh
   python3 kbb/tools/snap_title.py       # the title
   python3 kbb/tools/snap_title_obj.py   # Kirby on the title
   python3 kbb/tools/snap_filesel.py     # SELECT FILE
   python3 kbb/tools/snap_map.py         # the map
   python3 kbb/tools/snap_gameplay.py    # the rounds of all 11 stages
   python3 kbb/tools/snap_arena.py       # the 11 boss fights
   python3 kbb/tools/snap_intro.py       # stage 11's intro
   python3 kbb/tools/snap_gameover.py    # Game Over
   python3 kbb/tools/snap_ending.py      # the ending's map and the hi-score award
   ```

   The recordings are made from the ROM, so they aren't in the repository. The build stops if one is missing and names the tool that makes it.

4. Build:

   ```sh
   python3 kbb/build.py
   ```
