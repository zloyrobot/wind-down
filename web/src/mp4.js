// MP4 from WebCodecs chunks: H.264 video and (if there is one) AAC sound — what TikTok, Reels, Shorts, messengers and any player take.
// The encoders hand out chunks only, so the container is built here. A plain, not fragmented MP4: ftyp → moov (track descriptions and chunk tables) → mdat
// (the chunks, video and sound interleaved by time). moov comes first ("faststart"): the duration and frames are known without reading the whole file.
// No B-frames: WebCodecs in Chrome and Safari doesn't produce them for H.264; if frame times don't grow, that's an error, not a broken file.

const VIDEO_SCALE = 90000;                  // video time units: 90 kHz, as is customary
const MOVIE_SCALE = 1000;                   // the total duration — in milliseconds

const u16 = (n) => [n >>> 8 & 255, n & 255];
const u24 = (n) => [n >>> 16 & 255, n >>> 8 & 255, n & 255];
const u32 = (n) => [n >>> 24 & 255, n >>> 16 & 255, n >>> 8 & 255, n & 255];
const ascii = (s) => Array.from(s, (c) => c.charCodeAt(0));
const zeros = (n) => new Array(n).fill(0);
function cat(parts) {                       // parts (arrays of byte numbers or Uint8Array) → one Uint8Array
  const arrs = parts.map((p) => p instanceof Uint8Array ? p : Uint8Array.from(p));
  const out = new Uint8Array(arrs.reduce((s, a) => s + a.length, 0));
  let o = 0; for (const a of arrs) { out.set(a, o); o += a.length; }
  return out;
}
const box = (type, ...parts) => { const body = cat(parts); return cat([u32(8 + body.length), ascii(type), body]); };
const full = (type, version, flags, ...parts) => box(type, [version, ...u24(flags)], ...parts);
const MATRIX = [0x00010000, 0, 0, 0, 0x00010000, 0, 0, 0, 0x40000000].flatMap(u32);

// a track's chunk tables: durations (in runs of equal ones), key frames, sizes, where they sit in the file
function stts(durs) {
  const runs = []; for (const d of durs) { const r = runs.at(-1); if (r && r[1] === d) r[0]++; else runs.push([1, d]); }
  return full('stts', 0, 0, u32(runs.length), runs.flatMap(([n, d]) => [...u32(n), ...u32(d)]));
}
const stss = (keys) => full('stss', 0, 0, u32(keys.length), keys.flatMap(u32));
const stsc = () => full('stsc', 0, 0, u32(1), u32(1), u32(1), u32(1));        // every chunk is its own "chunk"
const stsz = (sizes) => full('stsz', 0, 0, u32(0), u32(sizes.length), sizes.flatMap(u32));
const stco = (offs) => full('stco', 0, 0, u32(offs.length), offs.flatMap(u32));

// stream descriptions: H.264 (avcC — the description from WebCodecs, decoderConfig.description) and AAC (esds with the AudioSpecificConfig)
function avc1(width, height, avcC) {
  return box('avc1', zeros(6), u16(1), u16(0), u16(0), zeros(12), u16(width), u16(height),
    u32(0x00480000), u32(0x00480000), u32(0), u16(1), zeros(32), u16(0x18), u16(0xffff), box('avcC', avcC), box('pasp', u32(1), u32(1)));
}
function mp4a(channels, sampleRate, asc, bitrate, maxSize) {
  const desc = (tag, ...parts) => { const body = cat(parts); return cat([[tag, body.length], body]); };   // length < 128
  const es = desc(0x03, u16(0), [0], desc(0x04, [0x40, 0x15], u24(maxSize), u32(bitrate), u32(bitrate), desc(0x05, asc)), desc(0x06, [0x02]));     // 0x40 — MPEG-4 audio
  return box('mp4a', zeros(6), u16(1), zeros(8), u16(channels), u16(16), u16(0), u16(0), u32(sampleRate * 65536), full('esds', 0, 0, es));
}

function trak({ id, video, scale, durs, sizes, offs, keys, entry, width = 0, height = 0 }) {
  const dur = durs.reduce((s, d) => s + d, 0), media = video ? full('vmhd', 0, 1, zeros(8)) : full('smhd', 0, 0, zeros(4));
  return box('trak',
    full('tkhd', 0, 3, u32(0), u32(0), u32(id), u32(0), u32(Math.ceil(dur * MOVIE_SCALE / scale)), zeros(8), u16(0), u16(0), u16(video ? 0 : 0x0100), u16(0), MATRIX, u32(width * 65536), u32(height * 65536)),
    box('mdia',
      full('mdhd', 0, 0, u32(0), u32(0), u32(scale), u32(dur), u16(0x55c4), u16(0)),     // language "und"
      full('hdlr', 0, 0, u32(0), ascii(video ? 'vide' : 'soun'), zeros(12), ascii(video ? 'Video' : 'Sound'), [0]),
      box('minf', media, box('dinf', full('dref', 0, 0, u32(1), full('url ', 0, 1))),
        box('stbl', full('stsd', 0, 0, u32(1), entry), stts(durs), ...(keys ? [stss(keys)] : []), stsc(), stsz(sizes), stco(offs)))));
}

/**
 * Build an MP4.
 * @param {{width:number, height:number, avcC:Uint8Array, samples:{data:Uint8Array, t:number, key:boolean}[], end:number}} video
 *   H.264 chunks in avc format (length + NAL), t — frame time in µs from the start (growing), end — the end of the clip, µs
 * @param {{sampleRate:number, channels:number, asc:Uint8Array, samples:{data:Uint8Array}[], frame?:number, bitrate:number}|null} audio
 *   AAC chunks without ADTS headers, frame (1024) samples each; asc — the AudioSpecificConfig
 * @returns {Blob} video/mp4
 */
export function mp4(video, audio = null) {
  const vs = video.samples;
  if (!vs.length || !vs[0].key) throw new Error('mp4: the clip must start with a key frame');
  const vt = vs.map((s) => Math.round(s.t * VIDEO_SCALE / 1e6)), vEnd = Math.max(vt.at(-1) + 1, Math.round(video.end * VIDEO_SCALE / 1e6));
  const vDurs = vt.map((t, i) => (i + 1 < vt.length ? vt[i + 1] : vEnd) - t);
  if (vt[0] !== 0 || vDurs.some((d) => d <= 0)) throw new Error('mp4: frame times must start at 0 and grow');
  const frame = audio?.frame ?? 1024, as = audio?.samples ?? [];
  const movieDur = Math.ceil(Math.max(vEnd / VIDEO_SCALE, audio ? as.length * frame / audio.sampleRate : 0) * MOVIE_SCALE);
  const items = [                                                                   // in mdat the chunks lie in time order, video and sound interleaved
    ...vs.map((s, i) => ({ track: 0, i, time: vt[i] / VIDEO_SCALE, data: s.data })),
    ...as.map((s, i) => ({ track: 1, i, time: i * frame / audio.sampleRate, data: s.data })),
  ].sort((a, b) => a.time - b.time || a.track - b.track);
  const ftyp = box('ftyp', ascii('isom'), u32(0x200), ascii('isomiso2avc1mp41'));
  const moov = (offs) => box('moov',
    full('mvhd', 0, 0, u32(0), u32(0), u32(MOVIE_SCALE), u32(movieDur), u32(0x00010000), u16(0x0100), zeros(10), MATRIX, zeros(24), u32(audio ? 3 : 2)),
    trak({ id: 1, video: true, scale: VIDEO_SCALE, durs: vDurs, sizes: vs.map((s) => s.data.length), offs: offs[0], keys: vs.flatMap((s, i) => s.key ? [i + 1] : []),
      entry: avc1(video.width, video.height, video.avcC), width: video.width, height: video.height }),
    ...(audio ? [trak({ id: 2, video: false, scale: audio.sampleRate, durs: as.map(() => frame), sizes: as.map((s) => s.data.length), offs: offs[1],
      entry: mp4a(audio.channels, audio.sampleRate, audio.asc, audio.bitrate, Math.max(...as.map((s) => s.data.length))) })] : []));
  const size = moov([vs.map(() => 0), as.map(() => 0)]).length;                     // moov's size first (zeros instead of offsets — same length), then the offsets
  let pos = ftyp.length + size + 8; const offs = [[], []];
  for (const it of items) { offs[it.track][it.i] = pos; pos += it.data.length; }
  if (pos > 0xffffffff) throw new Error('mp4: file over 4 GB');
  const head = moov(offs);
  return new Blob([ftyp, head, cat([u32(pos - ftyp.length - head.length), ascii('mdat')]), ...items.map((it) => it.data)], { type: 'video/mp4' });
}

// AudioSpecificConfig for AAC-LC: type 2, sample rate index, channel count (built here: Safari's encoder puts something else into description)
const RATES = [96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350];
export function aacConfig(sampleRate, channels) {
  const i = RATES.indexOf(sampleRate); if (i < 0) throw new Error(`AAC: sample rate ${sampleRate} is not in the list`);
  return Uint8Array.of(2 << 3 | i >> 1, (i & 1) << 7 | channels << 3);
}
// an AAC chunk without the ADTS header (if the encoder added one)
export function stripAdts(data) {
  if (data.length > 7 && data[0] === 0xff && (data[1] & 0xf6) === 0xf0) return data.subarray(data[1] & 1 ? 7 : 9);
  return data;
}
