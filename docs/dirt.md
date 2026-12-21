# The dirt

## Layers

From bottom to top:

1. **Crevice shading.** Part of the watch, can't be removed.
2. **Grease and fingerprints.** The cloth takes them off in a few passes.
3. **Gunk in the crevices.** Black in the middle, with a light soapy rim. The toothpick gets it out.
4. **Dust.** An even haze with separate specks. The brush sweeps it away.

On the page the layers are channels of one mask: red is gunk, green is grease, blue is dust. Each tool subtracts mostly from its own channel. Blender bakes them as separate images (`blender/dirt.py`), the page packs them together.

The alpha channel holds the extra layer of each thing: rust on the chronograph, tarnish on the compass, sticky residue on the game console. The diver has none.

### Rust (the chronograph)

It sits under the grease and dust, so the brush and the cloth uncover it rather than take it off. It creeps out of the crevices with a ragged edge, makes blotches on open surfaces and round pits. The fiberglass pen removes it in a few passes; the toothpick scratches at it a little; [the foam](#foam) and the cloth take it off open metal in one. Where the rust was, the steel stays a touch duller, a barely visible etched mark (`RUSTY` in `web/src/dirt.js`).

The leather strap doesn't rust: `dirt.py` marks its faces (leather, thread) with the face attribute `bare`, and `rust()` is zero there. The dust is thinner on it too (`mask_metal()`), so the strap keeps its color.

### Tarnish (the compass)

All the brass has gone brown and dull in mottled clouds, darker in the hollows and the engraving, near black and a little purple where it's thick, worn thin on the edges. The polish (key 4) takes it off in a few passes; the toothpick and the cloth barely touch it, the brush not at all (`TARNISHED` in `web/src/dirt.js`).

The compass's other layers are heavier than the watches': more grime, a greasy film over most of the brass, thicker dust (`mask_metal()` and `mask_glass()` in `blender/dirt.py`, under `TARNISH`). Its crevice gunk is verdigris (pale green round the crevices) and green-black grime packed in them. The glass is fogged all over (a milky film in the grease layer, so the cloth wipes it), with dried water spots as pale rings and a wide grimy rim (the gunk layer: the toothpick).

Under the glass (open it with the catch) the card, the needle and the well's wall are dirty as well: verdigris round the wall, the lever and the pivot, dust and stains on the card. The paper and the steel don't tarnish (`bare()`).

### Sticky residue and battery crust (the game console)

The glue of a torn-off price sticker with shreds of its paper (lower left), and dried soda in drops and a run by the buttons, some of it in the gap around a button: a glossy amber film the plastic shows through, a little raised. The alcohol swab (key 4) dissolves it in a few passes; the toothpick scrapes at it a little, the cloth hardly at all.

In the open battery bay the same channel is the crust where the cells leaked: white-green, crumbly and matte, thick on the contacts at the bay's ends and on the cells' ends, crawling along the floor (`corrosion()`). The vinegar swab (key 5) dissolves it; the alcohol swab doesn't, and the vinegar doesn't touch the sticky residue. The page tells the two apart by where a point is: a box around the bay, the same in `dirt.py` (`in_bay()`) and `dirt.js` (`BAY`).

The console's other layers are the watch's, placed for a console: grime packed in the gaps around the d-pad, the buttons, the screws, the screen's window and the wheel's knurls (the toothpick); thumb prints on the controls, a thin film of hand grease, fingerprints and smudges on the screen (the cloth); grey-brown dust, thicker in the speaker grille and the jacks, crumbs by the controls and a few lint fibers (the brush).

**Wear** stays when the dirt is gone. The page draws it from the material's name and the point's place (`WEAR` in `dirt.js`): the plastic yellowed by the light in broad soft patches (still cream where the sticker was and inside the battery bay), polished where thumbs rest, whitened where a screwdriver slipped by the screws; chips on the buttons' rims, their tops rubbed pale; the d-pad's arms worn shiny; the print rubbed thin.

Only the yellowing can be taken off, with the **peroxide gel** (key 6). Spread over clean plastic it lies clear and wet, fizzes and bleaches what's under it in about 4.5 s (`BLEACH`), then the cloth (or any other tool) takes it off. Over dirt it does nothing, and the finish doesn't wait for it. The gel and the bleaching are a mask of their own over the metal's map, 2048² (`gel` in `dirt.js`): alpha is how thick the gel is, the color how far the plastic is bleached. `cure()` adds to it ten times a second once there has been gel. How the gel looks is `GELLY`. "Get it dirty again" brings the yellow back too.

## Foam

The chronograph's fifth tool, the foam spray, lays foam where you drag. The foam cleans nothing by itself. **The cloth wipes it off, and the grease, dust and rust under it come off in the same stroke.** Without foam the cloth takes no rust and needs a few passes for grease.

- **What stays for the other tools:** rust in the crevices and around the crown is the fiberglass pen's, gunk is the toothpick's.
- **Any other tool** (the brush, the toothpick, the pen) just pushes the foam aside and cleans as it always does.
- **The crystal and the leather strap** take foam too. There's no rust there, so it stays white, and wiping it off takes the grease and dust.
- **The first coat is thin and even.** On the watch and the strap the spray lays a thin layer over the surface at once: no holes, round at the edges, over the crystal's rim and into the gap at the bezel. It swells for about a second.
- **It piles up.** Hold the spray on one place for about a second, or spray where foam already lies, and foam heaps up on top of the coat. A pile grows wide: on a slope steeper than it can stand the new foam creeps down its sides, and over the watch's edge it hangs along the side like a curtain, up to 26 mm tall.
- **What hangs in the air falls.** Cut a pile in two or undermine it, and what nothing holds any more breaks off, sags and lands on what's below, melting into it. Crumbs vanish before they land, cut-offs on the mat melt away.
- **It turns rusty.** Fresh foam is white. Within 2–3 seconds the rust under it comes through in spots. Spraying again whitens it.
- **A stroke takes off what it covers,** as you see it, and the coat under it along the watch's surface, also where you can't see it (under the lugs), so no film is left to hold the finish.
- **While there is foam on the watch, the strap too, the watch doesn't start** (`FOAM_LEFT` in `web/src/clean.js` forgives specks).

<details>
<summary>How it works</summary>

**The masks.** The four channels of the dirt mask are taken, so foam has masks of its own (`foam` in `web/src/dirt.js`): 2048² for the metal, 1024² for the crystal, half floats. They're made at the first spray. Alpha is how thick the foam is, red is the time it was sprayed multiplied by alpha, so red / alpha is the mean time of what lies there. The shader takes the foam's age from that, so nothing is redrawn while it waits. The time is the caller's: the page's clock while you play, the tape's in the clip.

A stroke of the spray draws only the foam masks, not the dirt, and only on surfaces that face the camera. A stroke of the cloth over foam reads the foam mask while it wipes the dirt (`rag`), then wipes the foam. Crevices are told by the baked occlusion (`ao_metal.webp`), the crown by its position (`CROWN`).

**The volume.** The masks say what's dirty under the foam and what the cloth takes with it. What you see is a volume (`web/src/foam3d.js`): a grid of 1 mm cells, 96 × 80 × 240 nodes over the watch and the mat, holds a number per node, E, and K·ln E (K = 0.65 mm) is how deep inside the foam the node is. A surface is built around it in blocks of 16³ cells ("surface nets": a point in every cell the surface crosses, a quad for every edge it crosses), only for the blocks whose foam changed, at most 5 ms a frame (`MS`). So there is one skin everywhere: over gaps, round at the edges, on top of itself.

- **The coat** (`coat()`, `swell()`): every node near the watch knows how far it is from the surface (`web/src/shell.js`: points every 0.8 mm on the watch's triangles, the distance passed from node to node, inside and outside told by a flood from the grid's edge; worked out once while the page loads). The spray marks how much is laid at each node, and the coat's thickness T, up to 1.7 mm (`THICK`), becomes E = exp((T − d)/K): the surface stands T off the metal, even and whole. It goes 1 mm into the metal, so a layer thinner than a cell has no holes. The gap between the crystal's side and the bezel's inner wall, where a node's nearest wall faces away, is filled from the coat around it (`q.ins`). Under the crystal the foam is cut pixel by pixel by a 3D map of that distance (`sdT`), so what's under the glass doesn't show through it.
- **The pile** (`spray()`, `grow()`, `creep()`): after `MORE` (1.1 s) on a place, or at once on foam that was there before the jet came (the jet was off it for more than `AWAY`, 0.4 s), the spray throws puffs. A puff adds exp((r − distance)/K) to the nodes around it, so puffs melt together in any order. Past `CLING` (4 mm) of foam a puff comes up at the top over the jet's way through the pile and creeps down its skin to where there's room; no higher than `TALL` (26 mm).
- **Taking off** (`wipe()`): along the watch's surface for the coat, and as the player sees it for the rest: every node is moved along its line of sight to the depth of the stroke there and measured. Then whatever can't be reached from the metal or the mat within `ARM` breaks off, sags and lands (`breakOff()`, `tumble()`, `land()`). Once the watch is free of foam, what fell on the mat sinks away by itself.
- **Light**: the shadow on the watch and the bench is a map seen from above (`web/src/cast.js`, `under()` on their materials); inside the foam, how open a point is and how much of the lamp gets there through the foam (`THRU`).
- **The look**: the colors, bubbles and glints are `TINT` and `FROTH` in `dirt.js`, on the volume's own normals. The bubbles are worked out in the shader: spheres of different sizes that meet in thin walls, two layers of small ones and a few large ones up to a millimeter across. A wall is white, the inside a little darker. Light wanders inside foam, so the bubbles hardly change its shading; what shows them is a small hard glint of the lamp on each (`wet`). A bubble layer finer than a pixel isn't worked out.

**Cost.** Before the first spray, foam costs nothing: its shader is compiled and its code run once in the background while the page loads (`warm` in `foam3d.js`), so the first press doesn't stall. In a 393×852 window at 2× with the processor slowed 6×, on an M5 Max, a frame takes 3–4 ms with no foam, about 14 ms while spraying (6–8 ms of it rebuilding blocks), about 12 ms while wiping a pile off.

**Keeping strokes cheap.** A tool draws a part into its mask by the part's UV map, and every mask pixel the part covers runs the brush shader. So the parts are cut into pieces of 8 mm (`proxy()` in `models.js`), and a stroke draws only the pieces near it; the same goes for the foam masks. The masks' mip levels are remade at most every 150 ms while you drag (`mips()` in `dirt.js`), and right away when you let go: remaking them reads the whole 4096² mask.

</details>

## Where to tune it

| What | Where |
|---|---|
| how much dust and what kind | `dust()` and `specks()` in `blender/dirt.py` |
| size and strength of the tools | `TOOLS` in `web/src/dirt.js` |
| colors on the page | `dirty()` in `web/src/dirt.js` |
| colors in renders | `coat()` in `blender/dirt.py` |
| where the rust is and how thick | `rust()` in `blender/dirt.py`, then `tools/blender.sh dirt.py --watch chrono` and `export.py --watch chrono` |
| rust colors, the etched mark | `RUSTY` in `web/src/dirt.js` |
| where the compass's tarnish is, its colors | `tarnish()` in `blender/dirt.py`; `TARNISHED` in `web/src/dirt.js` |
| the polish | `polish` in `TOOLS`, `web/src/dirt.js` |
| the console's residue and crust | `sticky()`, `corrosion()`, `in_bay()` in `blender/dirt.py`; `swab`, `vinegar` in `TOOLS` and `BAY` in `web/src/dirt.js` |
| the console's wear, the peroxide gel | `WEAR`, `gel` in `TOOLS`, `BLEACH`, `GELLY` in `web/src/dirt.js` |
| the fiberglass pen | `pen` in `TOOLS`, `web/src/dirt.js` |
| how fast the foam is laid, how wide | `spray` in `TOOLS`, `web/src/dirt.js` |
| what rust the cloth leaves in the crevices and around the crown | `open` in `rag`, `CROWN`, `CROWN_R` in `web/src/dirt.js` |
| the foam's color, the size of the bubbles, how fast it turns rusty and how spotty | `TINT` in `web/src/dirt.js` (`soak` is the rust) |
| the shape of the bubbles, the wet gloss | `bub`, `big` and `wet` in `FROTH`, `web/src/dirt.js` |
| the first coat: how thick, how fast it's laid, when the pile starts | `THICK`, `COAT`, `FULL`, `MORE`, `AWAY` in `web/src/foam3d.js` |
| the pile: how fast it grows, how high, how it spreads | `RATE`, `GROW`, `CLING`, `TALL`, `SLOW` in `web/src/foam3d.js` |
| what breaks off and falls | `ARM`, `CRUMB`, `SCRAP`, `SAG`, `MELT` in `web/src/foam3d.js` |

Blender renders don't show the rust. The page and the renders have separate colors. If you change one, change the other too, then compare:

```bash
tools/blender.sh render.py hero --dirt half
```
