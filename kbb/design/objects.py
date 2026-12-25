"""Objects drawn whole in one palette, written into their metasprites.

The sprite tables color by ranges of tiles, which cut some 16x16 objects in two at the middle. Those carry their
palette in the low bits of their metasprites' attributes, which the game never sets and the engine keeps (engine.asm
ColorSprites).

TAGS: (bank, metasprite) -> its entries' palette. 0 means "use the table" there, so what should be Kirby's takes it
from the table. The sparkles ($0A, $1A) drawn with an object keep the table's star colors.
"""
import dedede
import dedede_intro
import palettes

# Palette numbers as in the stage themes (palettes.GAMEPLAY_OBJ).
KIRBY, PADDLE, STAR, ORANGE, CORAL, GREEN, BOSS = range(7)
STONE = 3           # OBJ3 in the stages that give it palettes.OBJ_STONE (3, 4, 5, 8 to 11)
PINK_GOLD = 7       # OBJ7 in the stages (palettes.OBJ_WARP_SPLIT): Kirby's pink, the star's gold, ink
GLUNK = 7           # stage 2's OBJ7 (palettes.OBJ_GLUNK)
BONUS_KIRBY = 5     # themes 20/24 (UP/DOWN, star catcher) only
WHISPY_SMALL = 7    # stage 8's OBJ7 (palettes.OBJ_WHISPY_SMALL)
MARK = 0x08         # the bank-1 bit, never set in the game's own attributes
DMG_PAL = 0x10      # the bit ColorSprites reads as "two sprites"
MARKED = 5 | MARK   # engine.asm OwnMarked: OBJ2 (Crack-Tweet, stage 9) or OBJ4 (Bronto Burt, stage 10)
SPIKEY_FEET = STAR | MARK   # stage 7: Spikey's lower tiles without the feet (palettes.spikey_b1_tiles)
WHISPY_LEAVES = GREEN | MARK   # stage 8: the small Whispy's middle tiles without the trunk (palettes.whispy_b1_tiles)
GLUNK_EYES = GREEN | MARK      # stage 2: the top of Glunk's angry eyes (palettes.GLUNK_EYES_ID)
UFO = 6             # stage 11's OBJ6 in the rounds (palettes.OBJ_UFO)
KIRBY_BLINK = KIRBY | MARK     # Kirby in his darker pink alone (palettes.ball_blink_tiles)

SPARKLES = (0x0A, 0x1A)


def _group(bank, addrs, pal):
    return {(bank, a): pal for a in addrs}


TAGS = {
    # Sparky (stage 3), Coner out of the shell (stage 2) and Propeller (stages 10, 11), as the game's art has them.
    **_group(0x18, (0x5DD5, 0x5DEA, 0x4AEF,
                    0x4B00, 0x4B11, 0x4B22, 0x4B33, 0x4B44, 0x4C03, 0x4C14, 0x4C25, 0x4C7A, 0x4C8B,
                    0x4C9C, 0x512C, 0x5141, 0x5156, 0x516B, 0x5B17, 0x5B2C), GREEN),
    # Broom Hatter, Twizzy with the falling feathers, Twister and the whirlwind, Crack-Tweet's feathers and stage 11's
    # sparks: yellow, in the gold star's palette.
    **_group(0x18, (0x593D, 0x594E, 0x595F, 0x5970, 0x5981, 0x5992, 0x59A3, 0x59B4, 0x59C5, 0x59D6,
                    0x6933, 0x6944, 0x6955, 0x6966, 0x6977, 0x6988, 0x6999, 0x69AA), STAR),
    **_group(0x18, (0x4CF1, 0x4D06, 0x4D1B, 0x4D30, 0x4D8D, 0x4D9E, 0x4DAF, 0x4DC0, 0x6675, 0x6686,
                    0x6697, 0x66A8,
                    0x66B9, 0x66CA, 0x66DB, 0x66EC, 0x66FD, 0x670E, 0x52CF, 0x52E0, 0x52F1, 0x5302,
                    0x68E5, 0x68F6, 0x6907, 0x6918, 0x6929, 0x692E), STAR),
    # Crack-Tweet in 9-3 (yellow) and Bronto Burt in 10-3 (coral) are the same metasprites: engine.asm OwnMarked picks.
    **_group(0x18, (0x5269, 0x527A, 0x528B, 0x529C), MARKED),
    # Stage 4's Waddle Dees: the gold star's palette is the closest to their orange there, as OBJ3 is stone and OBJ4
    # colors the item boxes.
    **_group(0x18, (0x4AB3, 0x4AC4, 0x4AD5, 0x762F, 0x7640, 0x7655, 0x766A, 0x767F), STAR),
    # The ice Chilly makes, Chuckie, Kookler and Kracko Jr. white and light blue: the paddles' white is the field's, as
    # the enemies' white was on the Game Boy.
    **_group(0x18, (0x5E43, 0x5E54, 0x5E65, 0x5E76, 0x5E87), PADDLE),
    # Chuckie's head spinning, squashed and in pieces (stage 4).
    **_group(0x18, (0x678E, 0x679F, 0x67B0, 0x67C1, 0x67D2, 0x67D7, 0x67E8, 0x67F9, 0x6813,
                    0x681C), PADDLE),
    **_group(0x18, (0x52AD, 0x52BE, 0x5313, 0x5324, 0x5184, 0x5195, 0x51A6, 0x68A9, 0x68BA, 0x68CB,
                    0x68DC, 0x6D21, 0x6D32, 0x6D43, 0x6D54, 0x6D65, 0x6D76, 0x6D87, 0x6D98, 0x6DA9,
                    0x6DBA, 0x6DCB, 0x6DDC, 0x6DED, 0x6DFE, 0x6E0F, 0x6E20), PADDLE),
    # The UFO (round 11-3), and the alien popping up out of him when he's hit.
    **_group(0x18, (0x4A4D, 0x4A5E, 0x4A6F, 0x4A80, 0x4A91, 0x4AA2, 0x5895, 0x58AE, 0x58C7), UFO),
    # Captain Stitch (stages 6, 9 and 11), with the bluish tint of its later art.
    **_group(0x18, (0x50E0, 0x50F1, 0x55FC, 0x561D), PADDLE),
    # Booler and Flamer pink and white, like Bronto Burt, and Scarfy.
    **_group(0x18, (0x4FD8, 0x4FE9, 0x4FFA, 0x500B, 0x5AFD, 0x5B0A, 0x4BE1, 0x4BF2), CORAL),
    # Kirby's Spark ball and Burn fireball: a stage with stone in OBJ3 would draw them in it.
    **_group(0x17, (0x46FB, 0x473C, 0x4813, 0x4854, 0x4645, 0x4666), STAR),
    **_group(0x18, (0x501C, 0x502D, 0x503E, 0x504F), ORANGE),
    # Wheelie, Bounder, Blocky, Rocky, Bomber and Mumbies in stone.
    **_group(0x18, (0x509C, 0x50AD, 0x50BE, 0x50CF, 0x5CB5, 0x5CC6, 0x5CD7, 0x5CE0, 0x5CF1, 0x4A09,
                    0x4A1A, 0x4A2B, 0x4A3C, 0x55C9, 0x55DA, 0x55EB, 0x4F61, 0x4F72, 0x4F83, 0x4C58,
                    0x4C69, 0x4CCF, 0x4CE0, 0x4B59, 0x4B6A, 0x4B7B, 0x4B8C, 0x4D49, 0x4D5A, 0x4D6B,
                    0x4D7C), STONE),
    # Mini-bosses in their bosses' colors: Cappy (stage 1), Squishy (2), Kabu (3), Mr. Frosty (6),
    # Kaboola (9) and Brobo (10).
    **_group(0x18, (0x625D, 0x626E, 0x627F, 0x6290, 0x62A1, 0x62B2, 0x62C3, 0x62D4, 0x62E5, 0x62F6,
                    0x6307, 0x6318, 0x6329, 0x633A, 0x634B, 0x635C, 0x636D, 0x637E, 0x638F, 0x63B0,
                    0x63D1, 0x63F2, 0x6413, 0x6434, 0x6455, 0x6476, 0x649D, 0x64AE, 0x64BF, 0x64D0,
                    0x64E1, 0x64F2, 0x651D, 0x652E, 0x653F, 0x6550, 0x6561, 0x6572, 0x6583, 0x6C41,
                    0x6C52, 0x6C63, 0x6C74, 0x6C85, 0x6C96, 0x6CA7, 0x6CB8, 0x6CC9, 0x6CDA, 0x6CEB,
                    0x6FC2, 0x6FDB, 0x6FF4, 0x700D, 0x7026, 0x703F, 0x7058, 0x7071, 0x708A, 0x70A3,
                    0x70BC, 0x70D5, 0x70EE, 0x7107, 0x7120, 0x7139, 0x7152, 0x716B, 0x7184, 0x719D,
                    0x71B6, 0x71CF, 0x71E8, 0x7201, 0x721A, 0x7233, 0x724C, 0x7269, 0x7282, 0x729B,
                    0x72B4, 0x72CD, 0x72E6, 0x72FF, 0x7318, 0x7331, 0x734A, 0x7363, 0x737C, 0x7395,
                    0x73AE, 0x73C7, 0x73E0, 0x73F9, 0x7412, 0x742B, 0x7444, 0x745D, 0x7476, 0x749C,
                    0x74B5, 0x74CE, 0x74E7, 0x7500, 0x7519, 0x7532, 0x754B), BOSS),
    # Stage 5's mini-boss is Mr. Shine alone: his standing pose and the rolling crescent's turns are the moon gold too.
    **_group(0x18, (0x69C9, 0x69FB, 0x6A6C, 0x6A8E, 0x6A9F, 0x6ADA, 0x6AEB, 0x6B2F, 0x6B90, 0x6BB2,
                    0x6BC3), BOSS),
    # Item boxes and the white bell that drop in during rounds (stages 2, 4, 9, 10, 11): white
    # with coral shading, like their top halves in every stage.
    **_group(0x18, (0x5FAC, 0x5FBD, 0x5FCE, 0x5FDF, 0x5FF0, 0x6001, 0x6012, 0x6023, 0x6034, 0x6045,
                    0x6056, 0x6067, 0x6078, 0x6089, 0x609A, 0x61AC, 0x61BD, 0x61CE, 0x61DF, 0x61F0,
                    0x6201, 0x6212, 0x6223, 0x6234, 0x6245), CORAL),
    # Stage 2's mini-boss: the angry face inside its ring, both in the stage boss's violet.
    **_group(0x02, (0x4DCE, 0x4DEF), BOSS),
    # Stage 5's mini-boss (the jester and the crescent ball he becomes): the stage's moon gold.
    **_group(0x18, (0x69E2, 0x6A14, 0x6A2D, 0x6A42, 0x6A57, 0x6A7D, 0x6AB0, 0x6AC9, 0x6AFC, 0x6B0D,
                    0x6B1E, 0x6B40, 0x6B51, 0x6B66, 0x6B7B, 0x6BA1, 0x6BD4, 0x6BED, 0x6C02, 0x6C17,
                    0x6C2C), BOSS),
    # Mr. Frosty's pose before the ball is launched, whose tiles lie in two of the table's ranges.
    (0x18, 0x6CFC): BOSS,
    # Stage 7's arena has the rounds' table (engine.asm ArenaCheck), so tags hold there: Kracko Jr.'s eye and balls
    # as in 7-4, Kracko's ring, the lightning and the rain in the boss palette.
    **_group(0x1D, (0x5072, 0x5083, 0x5094, 0x50A5, 0x50B6, 0x50C7), PADDLE),
    **_group(0x1D, (0x5010, 0x5041, 0x50D8, 0x50F9, 0x5122, 0x5127, 0x512C), BOSS),
    # So has stage 11's: the bomb, the missiles and King Dedede's shadow; he himself goes by tile (TILE_TAGS).
    **_group(0x1D, dedede.OTHERS, BOSS),
    # The item boxes of stages 4, 6 and 10's intros, as in play.
    **_group(0x09, (0x4841, 0x4CC4, 0x5790), CORAL),
    # Bonus games (the rest is in bonus.py): the GO and BONUS GAME titles in white, and Kirby peeking from
    # the star catcher's ring ($1A) in his pink.
    (0x02, 0x71C7): CORAL,
    (0x02, 0x7450): CORAL,
    (0x02, 0x7533): CORAL,
    **_group(0x02, (0x71ED, 0x71F6, 0x71FF, 0x7208, 0x7211, 0x721A, 0x7223, 0x722C, 0x7247, 0x7250),
             BONUS_KIRBY),
}


TITLE_CLOUD = 2         # theme 0's OBJ2
TAGS.update({
    # The six puffs the cloud under Kirby pops into, white with the sky's blue like the cloud.
    **_group(0x1E, (0x6B53, 0x6BB4, 0x6C15, 0x6C76, 0x6CD7, 0x6D38, 0x6D99, 0x6DFA), TITLE_CLOUD),
})


# Metasprites with two things in them: (bank, address) -> ((first tile, end tile, palette), ...).
# An entry takes the palette of the range its tile is in; entries in no range keep the table's.
TILE_TAGS = {
    # Stage 2's Glunk: the upper tiles, with the spikes and the top of the body, in stage 2's OBJ7 (orange
    # spikes, green body); the lower ones, with the eyes, in the green of the items.
    **{(0x18, a): ((top, top + 1, GLUNK), (top + 1, top + 2, GREEN))
       for a, top in ((0x5069, 0xA0), (0x507A, 0xA2), (0x508B, 0xA4))},
    # Stage 2's Coner: a green shell, white eyes, a yellow body and claws. Where the eyes and a claw share a tile ($A5),
    # the claw's yellow wins.
    **{(0x18, a): ((0xA0, 0xA1, PADDLE), (0xA1, 0xA2, GREEN), (0xA2, 0xA3, STAR), (0xA3, 0xA4, GREEN))
       for a in (0x4F94, 0x4FB6)},
    **{(0x18, a): ((0xA1, 0xA2, GREEN), (0xA3, 0xA5, GREEN), (0xA5, 0xA6, STAR))
       for a in (0x4FA5, 0x4FC7)},
    # Stage 4's Poppy Bros. Jr.: the head like Poppy Bros. Sr.'s, yellow shoes.
    **{(0x18, a): ((top, top + 2, BOSS), (top + 2, top + 4, STAR))
       for a, top in ((0x65AD, 0x98), (0x65CF, 0x98), (0x65E0, 0x94), (0x6602, 0x94), (0x65F1, 0x90),
                      (0x6613, 0x90))},
    **{(0x18, a): ((top, top + 1, BOSS), (top + 1, top + 2, STAR))
       for a, top in ((0x65BE, 0x9C), (0x6624, 0x9E), (0x6635, 0x9E), (0x6646, 0x9E))},
    # Spikey (7-1 and 7-2): the lower tiles come without the red feet, which sprites of their own draw (ShoePass).
    **{(0x18, a): ((0x90, 0x93, STAR), (0x93, 0x94, SPIKEY_FEET)) for a in (0x4C36, 0x4CAD)},
    **{(0x18, a): ((0x94, 0x96, STAR), (0x96, 0x98, SPIKEY_FEET)) for a in (0x4C47, 0x4CBE)},
    # Broom Hatter's hat, knocked off and lying in its dust (stages 1 and 5): yellow like the
    # sweeper itself, and so are the puffs.
    **{(0x18, a): ((0x62, 0x64, STAR), (0x80, 0xA0, STAR))
       for a in (0x54C6, 0x54DF, 0x54E8, 0x54F1, 0x54FA, 0x5503, 0x550C, 0x5515, 0x551E, 0x5527,
                 0x5530, 0x5539, 0x5542, 0x554F, 0x555C)},
    # The small Whispy Woods (stage 8): leaves, trunk, and the middle row's tiles, which hold both (engine: ShoePass).
    **{(0x18, a): ((0x90, 0x93, GREEN), (0x93, 0x94, WHISPY_SMALL), (0x94, 0x97, GREEN),
                   (0x97, 0x9B, WHISPY_LEAVES), (0x9B, 0x9E, GREEN), (0x9E, 0xA0, WHISPY_SMALL),
                   (0xA0, 0xA3, WHISPY_LEAVES), (0xA3, 0xA4, WHISPY_SMALL), (0xA4, 0xA7, WHISPY_LEAVES),
                   (0xA7, 0xAB, WHISPY_SMALL), (0xAB, 0xAE, WHISPY_LEAVES), (0xAE, 0xB0, WHISPY_SMALL))
       for a in (0x6E41, 0x6E62, 0x6E83, 0x6EA4, 0x6EC5, 0x6EE6, 0x6F07, 0x6F28, 0x6F49, 0x6F6E)},
    # Chilly (stage 7): stage 7's boss palette for the yellow hands; the collar and the lower edge share their color.
    **{(0x18, a): ((0x90, 0x92, PADDLE), (0x92, 0x94, BOSS), (0x94, 0x96, PADDLE),
                   (0x96, 0x98, BOSS))
       for a in (0x4ED9, 0x4EEA, 0x4EFB, 0x4F0C)},
    # Bouncy on the spring (stages 9, 10 and 11); the puffs under it stay the star's.
    **{(0x18, a): ((0x90, 0xA0, PINK_GOLD),)
       for a in (0x563E, 0x5657, 0x5674, 0x5691, 0x56AE, 0x56CB, 0x56E8, 0x5705, 0x572A, 0x574F,
                 0x5774, 0x579D, 0x57C6, 0x57EF, 0x5814, 0x5B41, 0x5B5A, 0x5B7F, 0x5BA4, 0x5BC9,
                 0x5BF2, 0x5C1B, 0x5C44, 0x5C69, 0x5D29, 0x5D42, 0x5D5F, 0x5D7C, 0x5D99, 0x5DB6)},
    # King Dedede in his arena and on stage 11's intro, each tile in its pair of colors.
    **{(0x1D, a): tuple((t, t + 1, p) for t, p in sorted(dedede.tile_tags().items())) for a in dedede.POSES},
    **{(0x09, a): tuple((t, t + 1, p) for t, p in sorted(dedede_intro.tile_tags().items()))
       for a in dedede_intro.POSES},
}


# Kirby's powers in flight, on the paddle and in the intros. Their tiles all load at $84-$8B, which the table gives
# his pink (Needle Kirby and his ball); the others carry their colors.
TAGS.update({
    # Spark and Burn, like the same forms while he changes, and the fire Burn leaves behind.
    **_group(0x02, (0x5C8E, 0x5CAB, 0x5CC8, 0x5CE5, 0x5D26, 0x5D43, 0x5D60, 0x5D7D,
                    0x5DBE, 0x5DDF, 0x5E00, 0x5E21), STAR),
    **_group(0x17, (0x4955, 0x4972, 0x498F, 0x49AC, 0x49ED, 0x4A0A, 0x4A27, 0x4A44,
                    0x5E2B, 0x5E34, 0x5E3D, 0x5E4E, 0x5E5F, 0x5E70, 0x5E81), STAR),
    # Stone Kirby, the chips that fly off him and the rocks he throws up as he lands.
    **_group(0x17, (0x478F, 0x47B0, 0x47D1, 0x47F2, 0x4B83, 0x4B94, 0x4BA5, 0x4BB6, 0x4C28,
                    0x5D49, 0x5D5A, 0x5D6B, 0x5D7C, 0x5D8D, 0x5D9E, 0x5DAF), STONE),
    **_group(0x02, (0x60FC, 0x610D, 0x611E, 0x612F, 0x61DD), STONE),
})
TILE_TAGS.update({(bank, a): ((0x84, 0x88, STONE),)
                  for bank, a in ((0x02, 0x61EE), (0x02, 0x6207), (0x02, 0x6220),
                                  (0x17, 0x4C39), (0x17, 0x4C52), (0x17, 0x4C6B))})


# Bursts, yellow and orange from the first ring to the last twinkle, and the star box that flips in, which
# wears the colors of the star it turns into.
TAGS.update({
    **_group(0x17, (0x5DC0, 0x5DD1, 0x5E04, 0x5E1A, 0x5EDF, 0x5EF0, 0x5F01, 0x5F12, 0x5F36, 0x5F47, 0x5F58, 0x5F69,
                    0x5E92, 0x5EA3, 0x5EB4, 0x5EBD, 0x5ECE), STAR),
    **_group(0x02, (0x6831, 0x6842, 0x6853), STAR),         # a breaking block's
    # An item box's, Wheelie's, Bomber's and the puffs over Chuckie's head.
    **_group(0x18, (0x5F46, 0x5D02, 0x5D13, 0x5D24, 0x6825, 0x6847, 0x685D, 0x686E, 0x687F, 0x6890, 0x680A), STAR),
})
TILE_TAGS[(0x18, 0x54AD)] = ((0x62, 0x64, STAR), (0xBA, 0xBC, STAR))   # Broom Hatter hit, in its puffs

# The little stars out of broken star blocks and off the arenas' edges, and the ones turning in the arenas' side
# blocks, white like the finished blocks'.
TAGS.update({
    **_group(0x02, (0x4FA2, 0x4FA7, 0x4FAC, 0x4FB1), STAR),
    **_group(0x1D, (0x5C15, 0x5C1A, 0x5C1F, 0x5C24, 0x5C95, 0x5C9A, 0x5C9F, 0x5CA4, 0x5CA9, 0x5CAE, 0x5CB3, 0x5CB8,
                    0x5CBD, 0x5CC2, 0x5CC7, 0x5CCC), STAR),
    **_group(0x1D, (0x7015, 0x701A, 0x701F, 0x7024, 0x7029), PADDLE),
})

# The Maxim Tomato, the buttons box and the two-balls box, whole like the other items.
TAGS.update(_group(0x18, (0x5F57, 0x5F68, 0x5F79, 0x5F8A, 0x5F9B, 0x6102, 0x6113, 0x6124, 0x6135, 0x6146,
                          0x6157, 0x6168, 0x6179, 0x618A, 0x619B), CORAL))

# Enemies the ball has hit keep the colors they stand in.
# Glunk sinking under its puffs.
TILE_TAGS.update({(0x18, a): ((0x62, 0x64, STAR), (0xA1, 0xA2, GREEN), (0xA3, 0xA4, GREEN), (0xA5, 0xA6, GREEN),
                              (0xA0, 0xAB, GLUNK))
                  for a in (0x5395, 0x53AA, 0x53BF, 0x53D8, 0x53F1, 0x540E, 0x542B, 0x5444, 0x545D, 0x546E, 0x547B,
                            0x5488, 0x5495)})
# Blocky in his stone (his puff stays a star), Chilly with yellow hands.
TILE_TAGS.update({(0x18, a): ((0xA2, 0xA6, STONE), (0x4A, 0x4B, STAR))
                  for a in (0x5A78, 0x5A89, 0x5A9A, 0x5AAB, 0x5AC0, 0x5AD5)})
TILE_TAGS.update({(0x18, a): ((0x92, 0x94, BOSS), (0x9A, 0x9C, BOSS), (0x9C, 0x9E, PADDLE))
                  for a in (0x5DFF, 0x5E10, 0x5E21, 0x5E32)})


# While a power is ready, the ball blinks: a flat gray on the Game Boy, here Kirby's darker pink.
TAGS[(0x02, 0x4DA3)] = KIRBY_BLINK

# Glunk's angry eyes reach one row into the tiles with his spikes, whose colors have no mint: a sprite in front draws
# that row. Pose table entry -> (pose, its new address).
EYES_BANK = 0x18
EYES_POSES = {0x4105: (0x508B, 0x7BF8), 0x4249: (0x5395, 0x7C10), 0x424B: (0x53AA, 0x7C30)}
EYES_AT = (-1, -4)


def eyes_poses(rom):
    """-> ([(address, metasprite bytes)], {pose table entry's address: the pose's new address})."""
    tagged = patches(rom)
    base = EYES_BANK * 0x4000 - 0x4000
    out, table = [], {}
    for entry, (addr, new) in EYES_POSES.items():
        assert rom[base + entry:base + entry + 2] == addr.to_bytes(2, 'little')
        end = max(entries(rom, EYES_BANK, addr)) + 2
        pose = bytes(tagged.get(o, rom[o]) for o in range(base + addr, end))
        blob = bytes((EYES_AT[0] & 0xFF, EYES_AT[1] & 0xFF, palettes.GLUNK_EYES_ID, GLUNK_EYES)) + pose
        assert set(rom[base + new:base + new + len(blob)]) == {0xFF}
        out.append((new, blob))
        table[entry] = new
    return out, table


def _offset(bank, addr):
    return addr if addr < 0x4000 else bank * 0x4000 + addr - 0x4000


def entries(rom, bank, addr):
    """File offsets of each entry's attr byte, until the $80 that ends the metasprite."""
    o = _offset(bank, addr)
    out = []
    while rom[o] != 0x80:
        out.append(o + 3)
        o += 4
    return out


def pose_tags(rom, bank, poses):
    """{file offset: new attr byte} for metasprite -> ((tiles, palette), ...); a tile takes the first that has it."""
    out = {}
    for addr, tags in poses.items():
        for o in entries(rom, bank, addr):
            assert rom[o] & 0x0F == 0
            pal = next((p for tiles, p in tags if rom[o - 1] in tiles), 0)
            if pal:
                out[o] = rom[o] & ~DMG_PAL | pal
    return out


def metasprite(rom, bank, addr, tags):
    """[(y, x, tile, attributes)] of a metasprite with its tags."""
    return [(*rom[o - 3:o], tags.get(o, rom[o])) for o in entries(rom, bank, addr)]


def place(rom, bank, moved, rooms, tables):
    """Put longer metasprites in rooms ([first, end] each): -> [(address, bytes)], {pose table entry: new address}."""
    rooms = [list(r) for r in rooms]
    pointers = {int.from_bytes(rom[o:o + 2], 'little'): t for t in tables for o in (_offset(bank, t),)}
    blobs, table = [], {}
    for addr, sprites in sorted(moved.items(), key=lambda kv: -len(kv[1])):
        blob = b''.join(bytes(e) for e in sprites) + b'\x80'
        room = next(r for r in rooms if r[1] - r[0] >= len(blob))
        blobs.append((room[0], blob))
        table[pointers[addr]] = room[0]
        room[0] += len(blob)
    return blobs, table


def patches(rom):
    """{file offset: new attr byte} for every tagged entry."""
    out = {}
    assert not set(TAGS) & set(TILE_TAGS)
    tagged = [(key, lambda t, p=pal: p) for key, pal in TAGS.items()]
    tagged += [(key, lambda t, r=ranges: next((p for lo, hi, p in r if lo <= t < hi), None))
               for key, ranges in TILE_TAGS.items()]

    for (bank, addr), pal_of in tagged:
        for o in entries(rom, bank, addr):
            pal = pal_of(rom[o - 1])
            if rom[o - 1] in SPARKLES or pal is None:
                continue
            assert pal and pal & ~(7 | MARK) == 0
            assert rom[o] & 0x0F == 0, 'attr low bits in use at %06X' % o
            new = rom[o] & ~DMG_PAL | pal
            assert out.get(o, new) == new, 'two tags on one entry at %06X' % o
            out[o] = new

    return out
