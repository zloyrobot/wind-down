# The page

Plain ES modules and three.js, no build step for development. `npm run build` bundles the code for the website.

## Modules

The entry point is `web/src/main.js`: the frame loop and `window.dbg`, a set of handles for the browser console and for `npm run perf`.

| Module | What's in it |
|---|---|
| `stage.js` | renderer, scene, camera, constants, and `state`: the values several modules change. `WATCH`: which thing the address asks for (`?watch=chrono`, `?watch=compass`, `?watch=console`, otherwise the diver); `THINGS`: all of them, in order; `ASSET`: its folder; `RUST`: the chronograph, `TARNISH`: the compass, `CONSOLE`: the game console; `CLIP`: the address asks for the clip |
| `views.js` | camera views, orbit, flights between views |
| `models.js` | loading: the watch, its dirt and the panorama first, then the workshop in the background (`workshop`); the lamp light, materials of the watch and the room |
| `lighting.js` | the workbench lit from the baked map; `rise`: how far the workshop has faded in |
| `dirt.js` | dirt masks, the tools, how a stroke wipes the dirt; the chronograph's foam masks; the console's plastic (dirt over a colored base, not steel), its sticky residue and battery crust, its wear |
| `foam3d.js` | the chronograph's foam as a volume: a grid of how much foam there is, the surface around it, the coat, piles, what falls |
| `shell.js` | how far each node of the foam's grid is from the watch, worked out once while the page loads |
| `cast.js` | the shadow the foam throws on the watch and the bench |
| `screen.js` | the console's finish: its screen boots (backlight, the logo dropping in, a title screen with a walking robot), the power LED lights; then a little game on it. A small pixel canvas on the LCD |
| `hands.js` | the thing in your hands after the finish: the console's buttons, d-pad, contrast wheel and battery door move under a press; on the watches the crown pulls out and sets the hands, the diver's bezel turns, the chronograph's pushers run its seconds hand; `works`: what the hands show. The compass's catch is `door.js` |
| `clean.js` | how much of the visible dirt is gone; starts the watch |
| `finish.js` | the finish: the watch ticks, then it's in your hands; dirty again, the next thing, the author's links; the card with the clip, with `?story=` or `?hook=` |
| `reel.js` | the clip (only with `?story=` or `?hook=`): tapes your strokes while you play, picks the pieces, plays them back, records it |
| `mp4.js` | packs the recorded video and sound into an MP4 |
| `sound.js` | the ticking and the console's jingle for the clip, synthesized |
| `air.js` | the lamp beam, dust in the air, steam |
| `passes.js` | helpers for full-screen passes |
| `lens.js` | depth of field, glow, the final picture |
| `input.js` | pointer, touch, keys |
| `door.js` | the compass's glass: a tap on the catch opens it on its hinge, what's under it can be cleaned only then |
| `zoom.js` | the zoom scale |
| `quality.js` | the fps counter and the quality panel |

**Import order matters.** `models.js` waits for its downloads, and every module that runs after it must import it, directly or through another module. Otherwise that module starts too early.

## Loading

The page loads in three steps, so that you see the watch at once and can start cleaning before the workshop is in.

0. **A picture of the watch**, 27–42 KB, very dark, with a spinner in the middle: it comes with the page, before the code. It's the page's own first frame (below), so it doesn't move when the 3D takes over.
1. **The watch**, 5.6 MB with the code: the model (1.7 MB, compressed with Draco), its dirt maps (1.9 MB) and the panorama for reflections (1.6 MB). The first frame is as dark as the picture, the picture fades out over it and the light comes up over 0.9 s (`wake` in `lens.js`). The watch can be cleaned now, it hangs in the dark.
2. **The workshop**, 7.3 MB: `shop.glb`, `near_light.webp`, `far.webp`. Its light comes up over 0.8 s (`rise`).

Texture sizes and WebP quality are the lowest that show no visible change in the game's views; the numbers are in `blender/export.py` and `blender/bake.py`. The Draco decoder starts downloading alongside the code (`preload` in `index.html`).

The workshop's shaders are compiled and its textures uploaded, one per frame, before it's added, so the first frame with it doesn't stall. `npm run perf` waits for the workshop.

<details>
<summary>The picture</summary>

`npm run shot` (the server must be running) opens the page in headless Chrome with the workshop held back, draws three seconds of frames with the light kept at its starting value and saves the last frame: `web/assets/shot_wide.webp` (1200×1500) and `shot_tall.webp` (744×1200). `node tools/shot.mjs chrono` (or `compass`, `console`) does the same for another thing, into its folder in `web/assets/`. Rerun it after anything that changes how the watch looks at the start: the model, the dirt, the light, the camera's first view, `wake`.

There are two shapes because the camera keeps the watch's width on screen, not its height (`placeCamera` in `views.js`). From 4:5 to 16:9 the 4:5 picture spans the window's width and is cropped top and bottom; wider than 16:9 the height stays as at 16:9. Narrower than 4:5 (phones held upright) the 0.62 picture covers the window. See `#shot` in `index.html`. The browser downloads only the one it shows.

</details>

<details>
<summary>The link preview and the tab icon</summary>

The game is called **Wind Down** ("Wind Down: clean a watch" in the tab and the previews). `index.html` has a description, `og:*` tags with the picture `web/assets/og.jpg` (1200×630) and `link rel=canonical` to `https://clean.zloyrobot.dev/`. `node tools/og.mjs [back=1.3]` (the server must be running) draws the picture: the page's own frame from the start, the camera 1.3 times farther (a wide frame shows less of the watch), once as dirty as it starts and once washed (`dbg.wash()`); the left half dirty, the right clean, Before and After as in the clip.

The tab icon is a wristwatch at 10:09 (brass case, cream dial, brown strap): `web/favicon.svg`, drawn by hand. `node tools/icons.mjs` (no server needed) makes `web/favicon.ico` (16, 32, 48 px) and `web/apple-touch-icon.png` (180 px on the page's dark background) from it; the build puts all three at the site root, where browsers ask for `/favicon.ico` on their own.

</details>

## The watch starts when it's clean

Until then the balance and the hands stand still. There is no progress bar: the only signal is the watch starting. Once 90% of the dirt is gone (`DONE` in `clean.js`), the balance swings up over 1.5 s and the hands move on from where they stood (10:09:22), clockwise and at real speed: the minute hand 6° a minute, the hour hand 0.5°, a step with every beat. Each hand is its own object in `watch.glb`, set to the time by its rotation (`hands()` in `blender/watch.py`).

Only the head and the first link on each side count (35 mm either side of the center, `ZONE`). The rest of the bracelet can be cleaned too, it just doesn't matter for the finish. The brush and the cloth get you to about 80%. The rest is the gunk in the crevices: the toothpick has to dig out roughly half of it.

- **The chronograph:** the foam spray and the cloth get you about as far, and the watch doesn't start while there is foam on it, on the far end of the strap too ([the foam](dirt.md#foam)).
- **The game console** counts whole: the brush and the cloth get it to about 85%, the toothpick finishes it. Instead of starting, its screen switches on (`screen.js`).
- **The compass** has no hands: its needle is stuck off north (`STUCK` in `blender/compass.py`). Its glass opens: a tap on the catch at the front swings the bezel with the glass all the way back on the lid's hinge pin, onto the open lid (`door.js`). Under it are the well's wall, the card and the needle, dirty too. While the glass is shut they can't be reached: a stroke wipes by distance in mm, so it would wipe them through the glass, and their pieces are switched off. They count from the start: `clean.js` measures the compass with its glass half open, upright. All of the compass counts, the lid and the bow too (`ZONE` is 80 mm there). Clean, the glass open or shut, the needle swings free 0.25 s later, through north and back, settles on it in about 3 s, then stays a little alive (`part.needle` in `main.js`). Its bench has its own baked light, for the lid's shadow (`near_light.webp` in `web/assets/compass/`).

In the browser console: `dbg.clean` is the share that is gone (`foam`: the foam left, mm² in all the views), `dbg.views` are the views it's measured from, `dbg.wash()` cleans everything.

<details>
<summary>How the share is measured</summary>

The watch is drawn from five fixed views: straight down and four around it at 55°. One pixel is always 0.5 mm, so every square millimeter weighs the same. Each pixel samples the masks at one point, with the same thresholds as `dirty()`.

Only what the camera can ever see counts. The case back and the inside of the bracelet don't.

It's redrawn and read back (asynchronously) at most twice a second, and only after the dirt has changed (`state.wiped`): one view a frame, read back after the fifth. That takes about 0.5 ms of the main thread on an M5 Max.

</details>

## The finish

When the watch starts, nothing covers it and nothing waits for a click. 0.9 s later (`ALIVE_MS` in `finish.js`; not while a tool is down):

- A line, "It's ticking again." (on the compass "It points north again.", on the console "It's on again."; `LINE`), for a few seconds. The camera sways a little around the watch until you touch something (`SWAY`; not with reduced motion set in the system).
- **You hold it.** There's no tool in hand: a drag turns it, on the watch too, and what moves on it moves under a press (`hands.js`; below). **Tools** at the top brings the tools back for the dirt that's left (so does a tool's number key), **Hands** puts them away.
- **Get it dirty again**: the dirt comes back over about a second (`SOIL_MS`) and it all starts over, without reloading: the rust and the tarnish too, the foam goes, the compass's needle creeps back to where it stuck (its glass stays as you left it), the console's screen goes dark.
- **Next: …**: the next thing to clean, in the order of `THINGS` in `stage.js`.
- **Made by @zloyrobot**: LinkedIn and YouTube (`AUTHOR` in `finish.js`).

The page stays silent and shows no time.

**On the watches** (`wrist()` in `hands.js`). A tap on the crown pulls it out, and the watch stops: the balance comes to rest, the hands stand. Turned then (a drag across it), it sets the hour and minute hands, not the seconds; another tap pushes it back and the watch runs on. Pushed in, it only winds. The diver's bezel turns under a drag, one way only, counterclockwise, in 120 clicks. The chronograph's pushers go down under a press: the one at 2 starts and stops the red seconds hand, with its 30-minute and 12-hour counters, the one at 4 sends them back to zero the short way (still running, it goes on from zero). Where a press counts is a little larger than the part: a pusher is 2.6 mm across. Back to the tools, the crown goes in; the bezel stays where you left it, and a stroke still cleans what it touches (the pieces the tools draw follow the part). Dirty again, the hands stay where they were and go on from there when the watch is clean (`works.time()`, asked by `main.js` once a frame). The clip shows the watch as it started.

The crown, the bezel and the pushers are meshes of their own in the models, and so are the chronograph's seconds hand and its counters' hands (`blender/chrono.py`). The dirt is drawn by a part's place in the model, so it turns with the bezel.

**On the console.** The d-pad tilts towards the arm you press, the buttons go down, and the keys press them too (the arrows, Space, Enter for PLAY, Escape for MENU: back to the title). The contrast wheel on the left side turns with a drag, on the wheel or on the word CONTRAST, and the screen gets brighter or darker. A tap on the battery door or on the open bay puts the door on, another takes it off. Back to the tools, and the door goes back to the mat, so the bay can be cleaned. Several presses at once work: a thumb on the d-pad, another on a button.

The parts are meshes of their own in the model (`PARTS` in `blender/console.py`). Their dirt is drawn by the place they have in the model, not by where they are now, so it moves with them. The bench's light is baked without the door, and the page draws the door's shadow.

**On the compass.** The catch works in your hands as with the tools: a tap opens or shuts the glass (`door.js`).

## The clip

A clip of your cleaning, for making videos of the game. It's made only with `?story=…` or `?hook=…` in the address. Then at the finish, 2.6 s after the watch starts, a card opens:

- **The clip of your cleaning**, 9:16, 1080×1920, about 20 s, H.264 with AAC sound, ~15 MB. The watch as dirty as it was at the start (0.7 s), then about 15 s of your own cleaning: short pieces at their real speed, joined by cuts, each seen through the camera you were using, with a circle where the tool was. Then the watch starts and ticks while the camera circles it (3.8 s). On top: for the first 2.6 s an opening line, "It stopped ticking." (on the compass "It lost its north.", on the console "It wouldn't switch on."; `?hook=…` puts another, `?hook=` none), then Before, the name of the tool in hand, After. At the bottom: `clean.zloyrobot.dev`, "Free · plays in your browser" under it, and in the last 2.4 s the game's name, Wind Down, with "Clean one yourself" under it. The file is `wind-down.mp4`. Silent until the ticking; the console has a short start-up jingle instead (`sound.js`). The compass's clip opens the glass where you did, leaves it for the ending as you left it, and stays silent. The card plays the clip while it's being recorded, then shows the video.
- **A clip that tells a story**: `?story=I can't focus on work calls|So I made a watch to clean|What do you do on calls?` in the address (with `&watch=chrono` too). Only those lines are on the picture: no tool names, no address, no game name at the end. The clip opens half a second into the first stroke, without the still of the dirty watch, so start with the stroke that should be seen first. One line stays for the whole clip. Of several, the last comes on when the watch starts, the others share the cleaning by their length and change on a cut if one is near; a line written twice in a row stays twice as long.
- **Share the clip** (where the browser can share a file: phones) and **Download the clip**.
- **Keep cleaning** (or Esc) closes the card, and it's the finish above.

The handle, the links and the game's address are in `AUTHOR` and `GAME` in `finish.js`. The shared text has `?utm_source=share&utm_medium=clip` on the link.

<details>
<summary>How the clip is made</summary>

**The tape.** While you play with `?story=` or `?hook=` in the address, every stroke is written down (`tape()` in `reel.js`, called from `input.js` next to `scrub()`): the time, the tool, the stroke, how hard (the frame's length), the camera and what it looked at. Nothing is rendered or encoded while you play. A 5-minute session is about 18,000 strokes at 60 fps.

**The pieces** (`plan()`). Each stroke scores by how much of its path is new for its tool, in 2 mm cells: a second pass of the cloth is worth 0.6 of the first, of the brush 0.25, of the toothpick 0.35 (`FRESH`). A piece starts 0.2 s before a stroke and runs to a pause longer than 0.35 s, at most 2.4 s. The first piece is always your first stroke (the dirtiest watch). The rest are the best scored that don't overlap, a tool not shown yet counting 1.6×, until 15 s. They play in time order. On the chronograph the cloth's path over foam is worth 1.5 more, and foam goes in pairs: a piece where it's laid brings the piece where that same foam is wiped off, and the other way round.

**The replay.** At the finish the masks are filled with the starting dirt again (`soil(1)`), and the tape goes through the same `scrub()`. In a piece, strokes are applied when the clip's clock reaches them. Between pieces the skipped strokes are applied off screen, about 10 ms of the main thread a frame, so after each cut the watch is exactly as clean as it was at that moment. When the clip ends, the whole tape has been applied: the watch is as you left it. Foam goes through the same replay, and its age goes by the tape's clock, so after a cut it's as rusty as it was then. On an M5 Max a stroke costs 0.07 ms, so the 18,000 strokes of a long session take about 1.3 s in all.

**The camera** in a piece is the one you were looking through. Its framing becomes 9:16 with the same area of the scene where it looked, so a wide window doesn't make the watch smaller. Where the 9:16 frame sits in the view you had is chosen once for pieces in a row seen through the same camera (`same()` in `plan()`), over the middle of their strokes (`framing()`), never past the edges of what you saw; then it stays still, across their cuts too, and moves only if you moved the camera yourself. After a cut three frames aren't recorded, so focus and antialiasing settle (`taaCut` in `lens.js`); eight at the very start, for the shadows too. The ending is a slow 37° circle around the watch.

**Timing.** `dbg.reel.opt` holds `speed`, `piece`, `total`, `hold`, `end`, `hookFor` and `into` (how far into the first stroke a story opens). Change them in the browser console before the finish to compare: `dbg.reel.opt.speed = 1.5`.

Each frame goes onto a 2D canvas with the touch circle and the captions, then into `VideoEncoder` (H.264, 6 Mbit/s, a key frame at every cut and every 2 s). The sound is rendered in an `OfflineAudioContext` (silence, then the ticks, six a second, synthesized in `sound.js`) and encoded by `AudioEncoder` (AAC). `mp4.js` packs both, `moov` first. No H.264 encoder: the clip still plays, but there's nothing to download. No AAC encoder: the clip is silent.

Making it takes as long as the clip, plus the off-screen strokes between pieces.

</details>

## Camera

- The zoom scale is on the right. The long ticks are the watch and the table: click one and the camera flies there.
- The camera goes no farther than 63 cm from the watch, the distance of the lamp view. The rest of the workshop is a blurred background.
- Phones have no scale, two fingers do the same.
- There is one more view, the lamp. It's only in the browser console: `dbg.go('lamp')`.

## Full screen on a phone

On a phone the page goes full screen at the first touch (`input.js`): browsers allow it only from a tap. If you leave full screen yourself, the page doesn't ask again. This works in Chrome and Firefox on Android. Safari on iPhone can't put a page full screen, so there nothing changes.

## Depth of field

The blurred part of the picture is drawn at half resolution, the sharp part at full. The screen is split into 16×16 tiles, and a tile where everything is sharp takes almost no samples. See `blur`, `dof` and `tileA`, `tileB`, `tileC` in `lens.js`.

When the half-res blur is stretched back to full size, a pixel takes its neighbors of the same depth, so a sharp edge doesn't get a blurred outline. That happens only where this pixel or the neighbor is sharp: between two blurred pixels, picking by depth would make a blurred edge sharp again, in steps of the half-res pixels.

## Temporal antialiasing

Every frame the camera shifts by a fraction of a pixel, and the frame is blended with the previous result, taken where each pixel was a frame ago (`taa`, `taaStart`, `taaEnd` in `lens.js`). With the camera still, a few frames add up to a picture as if rendered at several times the resolution. That also calms the highlights on edges thinner than a pixel, in the crown's knurling and between bracelet links, where MSAA can't help because it only smooths outlines. Moving things (hands, the balance, the brush revealing metal) don't leave trails: the history has to fit the colors around the pixel in this frame, or it is pulled in. In fast motion the picture is a little softer.

TAA costs one pass over the screen. With TAA on, the scene is rendered without MSAA. Depth of field and the glow read the TAA result, the dust motes are drawn after it.

## Quality settings

Click the fps counter at the top right to open the panel.

| Setting | Options | Default | In the URL |
|---|---|---|---|
| Resolution | 1×, 1.25×, 1.5×, 2×, or the screen's own | the screen's, up to 1.25× | `r=2` |
| Antialiasing | off, TAA, 2×, 4× (MSAA) | TAA | `aa=4` |
| Shadows | 512, 1024, 2048 | 512 | `sh=2048` |
| Shadow updates up close | 30 or 60 a second | 30 | `hz=60` |

The choice is kept in the URL, so you can share a link: `clean.zloyrobot.dev/?r=2&sh=2048&hz=60` is the sharpest.

The panel also measures how long a frame really takes. The fps counter can't show that, because the screen's refresh rate caps it. "Measure all options" tries every resolution with every antialiasing setting in about 10 seconds, with the shadows as they are set (at 512 they cost little). Anything slower than 16.7 ms, which is 60 fps, is orange.

<details>
<summary>How the measurement works</summary>

After a warm-up the page draws frames back to back for about 0.12 s and waits for the GPU only at the start and at the end, by reading one pixel. Waiting on every frame would give wrong numbers: on a fast GPU the wait takes longer than the frame, and a GPU with little to do lowers its clock.

The picture freezes for about 0.7 s while this runs. It happens when you open the panel and when you change the resolution or the shadows.

</details>

## Frame time

```bash
npm run serve     # in one terminal
npm run perf      # in another
```

Run it on a plugged-in laptop with nothing heavy in the background. In low-power mode everything is about 2.4× slower.

Apple M5 Max, 3456×2234:

| View | Frame | With the brush |
|---|---|---|
| Watch | 2.4 ms | 2.6 ms |
| Watch, close up | 3.4 ms | 3.6 ms |
| Table | 2.2 ms | |
| Workshop | 1.9 ms | |
| Lamp | 2.1 ms | |
| Cup | 2.1 ms | |

On a phone-sized screen (393×852, same laptop in low-power mode) the watch takes 2.5 ms at 2× and 2.0 ms at 1.5×. One shadow update takes 0.6 to 0.9 ms at 2048 and about 0.1 ms at 1024.

## Where to tune things

| What | Where |
|---|---|
| dust in the air | `dust` in `air.js` |
| how visible the lamp beam is | `air` in `lens.js` |
| steam over the cup | `steam` in `air.js` |
| size and strength of the tools | `TOOLS` in `dirt.js` |
| the foam: color, bubbles, gloss, thickness, how fast it turns rusty | [the dirt](dirt.md#where-to-tune-it) |
| colors of the dirt | `dirty()` in `dirt.js` |
| how dark the watch is while it loads | `wake` in `lens.js`, then `npm run shot` |
| when the watch counts as clean | `DONE`, `ZONE` in `clean.js` |
| the clip: length, pieces, camera, captions | `opt`, `plan()`, `place()`, `caption()`, for a story `tell()` in `reel.js` |
| the tick | `tick()` in `sound.js` |

## The website version

`npm run build` writes `site/`: the code and three.js in one `app.js`, the Draco decoder in `draco/`, `web/assets/` as `assets/`, and the tab icons at the root.
