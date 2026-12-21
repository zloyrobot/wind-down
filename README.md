# Wind Down: clean a watch

![A wristwatch on a leather mat, its left half covered in dust and grease, its right half cleaned](docs/img/watch.jpg)

**A fidget toy for your browser, made for ADHD and stress.**

When your hands are busy with something simple, it can be easier to listen. Here that something is a dirty wristwatch on a watchmaker's bench, and you clean it bit by bit with a brush, a cloth and a toothpick.

I use it in meetings: when they're stressful, or when it's just hard to focus.

**[Open it: clean.zloyrobot.dev](https://clean.zloyrobot.dev/)**

- **Nothing to win or lose.** No score, no timer, no levels.
- **No sound.** Nobody on the call will hear it.
- **Start and stop any time.** Nothing to install, no account.

It's a small personal helper, not a medical treatment.

## How to use it

Drag across the watch to clean it. Drag anywhere else to look around, scroll or pinch to zoom.

| Tool | Key | Removes |
|---|---|---|
| Brush | `1` | dust |
| Cloth | `2` | grease and fingerprints, in a few passes |
| Toothpick | `3` | gunk between the links and around the crystal |
| Fiberglass pen | `4` | rust, on the chronograph only |
| Foam spray | `5` | nothing by itself: lay foam, then wipe it off with the cloth, and the rust comes off with it. On the chronograph only |
| Polish | `4` | tarnish on the brass, in a few passes. On the compass only |
| Alcohol swab | `4` | sticky residue (old sticker glue, dried soda), on the game console only |
| Vinegar swab | `5` | the crust where the cells leaked in the battery bay, on the game console only |
| Peroxide gel | `6` | the yellow of old plastic, once it's clean: spread it, wait till it stops fizzing, wipe it off with the cloth. On the game console only, and only if you want to |

## Four things to clean

The address picks what you clean:

- <https://clean.zloyrobot.dev/>: a diver with a sunburst dial and a window onto the balance.
- <https://clean.zloyrobot.dev/?watch=chrono>: a vintage chronograph with a busier dial (blue sunburst, three silver subdials, moon phase, date, tachymeter bezel) on a leather rally strap with a steel buckle, and it has rusted (the steel; the leather doesn't).
  Its rust takes two more tools: the foam spray for open metal, the fiberglass pen for the crevices and around the crown.
- <https://clean.zloyrobot.dev/?watch=compass>: an antique brass pocket compass with its lid open: a yellowed paper card with a rose and a fleur-de-lis, a blued needle stuck off north, engraving on the band and inside the lid. Its brass has tarnished (the polish takes it off), verdigris and grime sit in the engraving and the hinge (the toothpick), the glass is fogged (the cloth). Tap the catch at the front to open the glass: under it the card and the needle are dusty, verdigris rings the wall. Clean, its needle swings free and settles on north.
- <https://clean.zloyrobot.dev/?watch=console>: a retro handheld game console of yellowed cream plastic, worn where thumbs rest, with a d-pad, two buttons, a speaker grille, a contrast wheel,
  jacks, screws (one chewed by a screwdriver), a cartridge with a name in marker on it, a wrist strap, and its battery bay open, the door beside it on the mat.
  Grime in the gaps around the controls, fingerprints on the screen, dust, crumbs and lint, sticky residue for the alcohol swab, and the crust of leaked cells in the battery bay for the vinegar swab.
  Clean, its screen switches on instead of ticking, and then it can be played: a robot catching bolts (the arrow keys and Space, or press the console's own d-pad and buttons).
  The d-pad tilts and the buttons go down, the contrast wheel turns and dims the screen, the battery door goes back on its bay.

Once a thing is clean you can keep it in your hands (the watches' crown pulls out and sets the time, the diver's bezel turns, the chronograph's pushers start, stop and reset it, the compass's glass still opens, the console can be played), pick the tools up again, get it dirty again, or go on to the next one.

## How it's made

Everything here is built from code. Blender scripts model the watch, the workshop and the dirt, and bake the light. A three.js page shows it all in real time.

![The workshop: a desk with a lamp and tools, cabinets and clocks of different eras on the far wall](docs/img/workshop.jpg)

## Run it locally

```bash
npm install
npm run serve
```

Then open <http://127.0.0.1:8044/web/>. You don't need Blender for this: the finished models and textures are in the repo.

| Command | What it does |
|---|---|
| `npm run serve` | serves the repo on port 8044 |
| `npm run build` | builds the website version into `site/` |
| `npm run perf` | measures how long a frame takes (needs the server running) |
| `npm run shot` | the dark picture of the watch shown while it loads (needs the server running) |

## What's where

```text
blender/   Python scripts: the watch, the workshop, the dirt, light baking, renders
web/       the page: index.html, the code in src/, models and textures in assets/
tools/     run a Blender script, build the site, measure frame time, the loading picture
docs/      the details
```

`tex/`, `out/` and `site/` are generated and not in git.

## Change the models

You need Blender 5.3. Run the scripts through `tools/blender.sh`. In a fresh clone, make the textures first:

```bash
tools/blender.sh textures.py
tools/blender.sh dirt.py
```

After a change, rerun the scripts that depend on it, in this order:

| You changed | Run |
|---|---|
| the watch (`watch.py`) | `dirt.py`, `export.py`, `bake.py` |
| the chronograph (`chrono.py`) | `dirt.py --watch chrono`, `export.py --watch chrono` |
| the compass (`compass.py`) | `dirt.py --watch compass`, `export.py --watch compass`, `bake.py near --watch compass` |
| the game console (`console.py`) | `dirt.py --watch console`, `export.py --watch console`, `bake.py near --watch console` |
| the dirt (`dirt.py`) | `dirt.py`, `export.py` |
| the workshop (`shop.py`, `room.py`, `clocks.py` and their parts) | `bake.py` |

## More details

- [Blender scripts](docs/blender.md): what each script does, rendering pictures, tuning the light, dust and steam
- [The page](docs/page.md): code modules, camera, depth of field, quality settings, frame time
- [The dirt](docs/dirt.md): the layers and how the tools remove them
