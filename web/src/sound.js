// The watch's ticking, synthesized (no audio files): six beats a second, in step with the seconds hand (21,600 vibrations per hour). Only in the clip's
// soundtrack (reel.js): the page itself makes no sound.

const noise = new WeakMap();
// one beat at `when`: a short burst of filtered noise (the escapement's click) and a faint metallic ping; odd beats a little lower — tick, tock
function tick(ctx, dest, when, gain, odd) {
  let buf = noise.get(ctx); if (!buf) { buf = ctx.createBuffer(1, Math.round(ctx.sampleRate * .05), ctx.sampleRate); const d = buf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; noise.set(ctx, buf); }
  const src = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), g = ctx.createGain(); src.buffer = buf;
  bp.type = 'bandpass'; bp.frequency.value = odd ? 4300 : 5200; bp.Q.value = 2.2;
  g.gain.setValueAtTime(0, when); g.gain.linearRampToValueAtTime(gain, when + .0006); g.gain.exponentialRampToValueAtTime(gain * .001, when + .016);
  src.connect(bp).connect(g).connect(dest); src.start(when); src.stop(when + .03);
  const o = ctx.createOscillator(), og = ctx.createGain(); o.frequency.value = odd ? 2650 : 3100;
  og.gain.setValueAtTime(0, when); og.gain.linearRampToValueAtTime(gain * .18, when + .0008); og.gain.exponentialRampToValueAtTime(gain * .0002, when + .03);
  o.connect(og).connect(dest); o.start(when); o.stop(when + .04);
}

// the console's start-up jingle (?watch=console): two soft square-wave notes, a fifth apart, and a high blip — our own, not any console's sound
function chime(ctx, dest, when) {
  for (const [dt, f, len, gain] of [[0, 1046.5, .11, .16], [.12, 1568, .42, .16], [.12, 3136, .06, .05]]) {
    const o = ctx.createOscillator(), lp = ctx.createBiquadFilter(), g = ctx.createGain(); o.type = 'square'; o.frequency.value = f; lp.type = 'lowpass'; lp.frequency.value = 5000;
    const t = when + dt; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(gain, t + .004); g.gain.setValueAtTime(gain, t + len * .6); g.gain.exponentialRampToValueAtTime(gain * .001, t + len);
    o.connect(lp).connect(g).connect(dest); o.start(t); o.stop(t + len + .02);
  }
}

export { tick, chime };
