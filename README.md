# Kirby's Block Ball DX

A Game Boy Color colorization of *Kirby's Block Ball*, HAL Laboratory and Nintendo's 1995 block breaking game for the Game Boy. This patch colors the title, the menus and the map, all 11 stages and their boss fights, the bonus games, Game Over, and the ending. The patched game plays on a Game Boy Color only. This is an IPS and BPS patch for the original ROM.

<p align="center"><img src="kbb/images/title.png" width="320" height="288" alt="The title screen on butter yellow: KIRBY'S in pink, BLOCK in blue with Kirby in the O on a yellow and white burst, BALL in white on an orange ribbon, the DX mark under the ribbon, and orange stars around the logo. The copyright lines are below."></p>

## Screenshots

<p align="center">
  <img src="kbb/images/file_select.png" width="320" height="288" alt="SELECT FILE: three white file cards with New in pink, yellow, and blue, a CLEAR SCORE sign, and three brown and cream IN arches over green hedges on sand, with Kirby at the left and a black bomb at the right."><br>
  <em>SELECT FILE, with Kirby and three file cards.</em>
</p>

<p align="center">
  <img src="kbb/images/world_map.png" width="320" height="288" alt="The map: islands in their own colors, a green tree, a pink tent, an orange sun, a blue cloud, and a red and gold fortress in the middle, with a STAGE 1 box in the corner."><br>
  <em>The map, with each island in its own colors.</em>
</p>

<p align="center">
  <img src="kbb/images/stage1_play.png" width="320" height="288" alt="Stage 1 in play: the pink blocks, the Waddle Dee and the bird, and Kirby as the paddle at the bottom."><br>
  <em>Stage 1, with Kirby as the paddle.</em>
</p>

## Patching

1. Find your own copy of the ROM.
   - File: `Kirby's Block Ball (USA, Europe) (SGB Enhanced).gb`
   - CRC32: `7AD90B4B`
   - SHA-1: `a790d96526972d7ceb026ca27ae41ff475ccb2c5`
2. Download `kbb-dx.bps` or `kbb-dx.ips` from the [latest release](https://github.com/DX-Patches/kirbys-block-ball-dx/releases/latest). Use the BPS patch if your patcher supports it.
3. Apply it with a patcher, such as [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) in a browser or [Floating IPS](https://github.com/Alcaro/Flips). The BPS patch refuses a ROM that isn't the one above. The IPS patch doesn't check.
4. Check the result. The build names it `kbb-dx.gbc`. The current build has CRC32 `69C115AC` and SHA-1 `78f6583dedc0eb931dfb4a17554822c43cfb49ad`.

## Playing

The patched ROM is 512 KB, the same size as the original, and still uses the MBC1 mapper with its battery save. It needs a Game Boy Color, or an emulator or flash cart that runs Game Boy Color games. A Game Boy Advance plays Game Boy Color games too.

## Building

To build the patch yourself, see [BUILDING.md](kbb/BUILDING.md).

## Credits

- **Kirby's Block Ball** by HAL Laboratory and Nintendo
- **RGBDS** by gbdev, the assembler and linker
- **mGBA** by endrift, the emulator it was tested in
- **PyBoy** by Mads Ynddal, the emulator that runs the play, color, and pace checks

## License

Kirby's Block Ball DX is free software under the [GNU General Public License, version 3 or later](LICENSE).

Kirby's Block Ball DX isn't affiliated with Nintendo or HAL Laboratory.

---

*This project was made with AI assistance. For more information, see [my AI usage statement](https://github.com/cmyksoda/cmyksoda/blob/main/AI_USAGE.md).*
