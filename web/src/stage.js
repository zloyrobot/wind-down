// Stage: the renderer, scene and camera, constants every module uses, and the state that several modules change.
import * as THREE from 'three';
import { acceleratedRaycast, computeBoundsTree } from 'three-mesh-bvh';
THREE.Mesh.prototype.raycast = acceleratedRaycast;
THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree;

// compressed brightness in the intermediate frame: otherwise antialiasing can't cope with highlights and leaves jaggies
THREE.ShaderChunk.tonemapping_fragment = THREE.ShaderChunk.tonemapping_fragment.trimEnd().replace(/#endif$/, '#else\n\tgl_FragColor.rgb=gl_FragColor.rgb/(1.+gl_FragColor.rgb*.5);\n#endif');
const ARGS = new URLSearchParams(location.search);
const THINGS = { diver: 'the diver', chrono: 'the chronograph', compass: 'the compass', console: 'the game console' };      // everything there is to clean, in the order "Next" goes through it (finish.js)
const WATCH = Object.hasOwn(THINGS, ARGS.get('watch') ?? '') ? ARGS.get('watch') : 'diver';   // which watch: ?watch=chrono — the vintage chronograph (blender/chrono.py), ?watch=compass — the antique pocket compass (blender/compass.py), ?watch=console — the retro game console (blender/console.py), otherwise (?watch=diver or nothing) the diver
const RUST = WATCH === 'chrono';                                    // the chronograph has rust as well: the dirt mask's alpha, the fiberglass pen (dirt.js)
const TARNISH = WATCH === 'compass';                                // the compass's brass is tarnished: the dirt mask's alpha, the polish (dirt.js); its own light on the bench (models.js), a needle instead of hands (main.js)
const CONSOLE = WATCH === 'console';                                // the console: plastic, sticky residue in the mask's alpha and the alcohol swab for it (dirt.js), its screen lights up when it's clean (screen.js)
const FOAM = RUST;                                                  // foam from a spray, wiped off with the cloth, takes the rust with it: a volume with a surface around it (foam3d.js), its masks in dirt.js
const ASSET = './assets/' + (WATCH === 'diver' ? '' : WATCH + '/');  // its model and dirt layers; the workshop and the panorama are shared — ./assets/
const CLIP = ARGS.has('story') || ARGS.has('hook');       // the clip of the cleaning at the finish (reel.js): only with ?story=… or ?hook=… in the address
const MM = 1000;                                        // models in meters, the scene in millimeters
const B = (x, y, z) => new THREE.Vector3(x, z, -y);     // Blender axes → three
const LIGHT = 4;                                        // how many times the brightness of the baked maps is compressed (bake.py, save)
const LAMP = B(-205, 120, 330);
const renderer = new THREE.WebGLRenderer({ powerPreference: 'high-performance', depth: false });
renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 2 ** .42;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.VSMShadowMap;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b0908);
const camera = new THREE.PerspectiveCamera(22, 1, 8, 9000);
const hint = document.getElementById('hint');

// what several modules change — everything else has one owner module and is only read elsewhere (imports are live): tool — the current tool;
// fly — the camera flying to a view, zoomTo — where the zoom scale is being dragged (distance, mm); on, last, next — the pointer is down on the watch, its previous and its next hit;
// hands — no tool, the thing is held (hands.js);
// wiped — counts changes to the dirt masks (clean.js measures again when it moves);
// fr, t0, tp, ts — frame counters: frames since t0 (fps), the previous frame, the last shadow update; frame — frame() itself: main.js puts it here, measure() in quality.js runs it
export const state = { tool: null, hands: false, fly: null, zoomTo: null, on: false, last: null, next: null, wiped: 0, fr: 0, t0: 0, tp: 0, ts: 0, frame: null };
export { FOAM, WATCH, THINGS, CLIP, RUST, TARNISH, CONSOLE, ASSET, MM, B, LIGHT, LAMP, renderer, scene, camera, hint };
