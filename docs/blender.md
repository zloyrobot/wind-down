# Blender scripts

The scripts are in `blender/` and need Blender 5.3. One unit is one millimeter. Run any of them from the repo root:

```bash
tools/blender.sh <script> [arguments]
```

This starts Blender without a window and prints only the useful lines. All input and output folders are set in `blender/paths.py`.

Scripts that build the thing on the mat take `--watch chrono`, `--watch compass` or `--watch console`; without it they build the diver.

## What each script does

**The things to clean and the workshop**

| File | What's in it |
|---|---|
| `watch.py` | the diver, the default |
| `chrono.py` | a vintage chronograph (`?watch=chrono`): the diver's case, pushers, a tachymeter bezel, its own dial (blue sunburst) and hands, a leather rally strap with a tang buckle. The strap is built flat and bent along the diver bracelet's path, so it fits the diver's baked shadow on the mat. The pushers (`crown_start`, `crown_reset`) and the stopwatch's hands (`chrono`, `sub_min`, `sub_hr`) are objects of their own: the page moves them |
| `compass.py` | an antique brass pocket compass (`?watch=compass`): a turned case with an engraved band and a catch, a knurled bezel, a domed glass, a paper card (rose, fleur-de-lis, chequered degree ring, foxing), a blued needle (its own object, `needle`), an open lid, and the bezel with the glass, shut, on one pin of five knuckles (the page opens the glass: `web/src/door.js`); the well under the bezel, engine-turned outside and engraved inside, and an oval bow |
| `console.py` | a retro handheld game console (`?watch=console`): a cream plastic body, a screen bezel, window and LCD, a d-pad, buttons, a contrast wheel, a speaker grille, screws, jacks, a cartridge with a name in marker; the battery bay in the right side open (`bay()`), two cells in it, its door and a cord strap on the mat beside it. It lies upright, so the workshop's screws and gears lie on the mat 40 mm either side of it. Its parts take the watch's names (`case`, `bezel`, `crown`, `crystal`), plus `lcd`; the moving parts are listed in `PARTS` |
| `shop.py` | puts the workbench together: the lamp, dust in its beam, everything on the table |
| `props.py` | the tools and things on the table |
| `layout.py` | the workshop's dimensions |
| `shop_materials.py` | materials of the whole workshop, the sky, haze and steam |
| `room.py` | the room: walls, window, the furniture of three generations |
| `clocks.py` | clocks of different eras; only the big wall clocks show the exact time (10:09) |
| `geo.py` | helpers: geometry, engraving, UV maps |

**Files for the page**

| Script | What it writes |
|---|---|
| `textures.py` | seamless textures → `tex/` |
| `dirt.py` | dirt layers → `tex/`; with `--watch` → `tex/<watch>/`, with the extra layer of that thing: rust (chrono), tarnish (compass), sticky residue and the battery bay's crust (console) |
| `export.py` | the model and its dirt layers → `web/assets/`; with `--watch` → `web/assets/<watch>/` |
| `bake.py` | room light, reflections and the workshop model → `web/assets/` (about 4 minutes). `bake.py near --watch compass` and `bake.py near --watch console`: the bench's light with that thing on it → `web/assets/<watch>/near_light.webp` (2 to 3 minutes). The chronograph uses the diver's |

**Pictures**

| Script | What it writes |
|---|---|
| `render.py` | renders of the scene → `out/` |

## Bake the light

```bash
tools/blender.sh bake.py near,far,env,glb --spp 512
```

Leave out the parts you don't need: `near` is the light on the workbench, `far` is the light in the room, `env` is the panorama for reflections, `glb` is the workshop model.

The compass gets its own `near` bake because its open lid throws a shadow on the mat. The console gets one because it lies where the diver and its bracelet don't; its battery door is left out of the bake, because the page moves the door and draws its shadow itself.

The camera stays within 63 cm of the watch, so the room is always a blurred background. For the browser it keeps a share `FAR_KEEP` (0.39) of its triangles: flat stretches are merged first, then the rest is thinned. Below about 0.28, details in the background (a clock face, drawer labels) start to change.

The room is exported in eight pieces, so the ones behind the camera aren't drawn. The bench is exported in four: what is within 25 cm of the watch (the mat and what lies on it) and three sectors around it, which are out of the frame while you clean. The pieces get their corner normals back after the cut (`chunks`), so the wood is shaded the same across them. The page sets up each shared material once (`models.js`).

## Render pictures

```bash
tools/blender.sh render.py hero,room
```

Views: `hero`, `top`, `dial`, `lid` and `card` (for the compass), `crown`, `back`, `strap`, `tools`, `corner`, `bench`, `beam`, `right`, `left`, `tea`, `room`, `door`, `wall`, `grandfather`, `father`, `grandson`.

| Option | What it does |
|---|---|
| `--size 1280x720` | picture size (this is the default) |
| `--spp 320` | samples per pixel, 128 by default: more is cleaner and slower |
| `--dirt half` | `full` covers the watch in dirt, `half` leaves the right half clean |
| `--clear` | no dust in the air and no lamp beam |
| `--crop .2,.3,.6,.8` | renders only a part of the picture: left, bottom, right, top as fractions |
| `--max` | best quality, minutes per frame |
| `--tag _4k` | adds a suffix to the file name |
| `--save watch.blend` | saves the scene to open in Blender by hand |
| `--watch chrono` | the chronograph instead of the diver; also `compass`, `console` |

720p at 320 samples is enough for checks. A 4K frame takes 10 to 40 minutes, longest for the watch close-up:

```bash
tools/blender.sh render.py hero --size 3840x2880 --spp 2048 --max --tag _4k
```

## Where to tune things

| What | Where |
|---|---|
| lamps, cabinet lights, sky | `SKY`, `BULB`, `GLOBE`, `STRIP`, `TUBE` (the green lamp) in `shop_materials.py` |
| window light, exposure | `WINDOW`, `SKYLIGHT`, `EXPOSURE` in `render.py` |
| dust in the air | `dust()` in `shop.py` |
| how visible the lamp beam is | `haze()` in `shop_materials.py` |
| steam over the cup | `steam()` in `shop_materials.py` |
| worn spots on the floor | `PATHS` in `shop_materials.py` |
| scratches on the workbench | `tools/blender.sh textures.py bench` |

The page draws its own dust, beam and steam: see [the page](page.md#where-to-tune-things).
