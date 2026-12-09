"""The page webplay.py serves: draws the game's screen and sends keys and clicks back."""

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Deepbound</title>
<style>
  :root {
    --bg: #101218; --fg: #d6d6d6;
    --c0: #101218; --c1: #c8504a; --c2: #5fa05a; --c3: #c8a03c; --c4: #5078c8; --c5: #a860b0; --c6: #4aa8b0; --c7: #d6d6d6;
    --b0: #5a5e68; --b1: #f07068; --b2: #84d070; --b3: #f4d060; --b4: #78a0f8; --b5: #d888e0; --b6: #6ed8e0; --b7: #ffffff;
    --gray: #7c808a;
  }
  html, body { margin: 0; height: 100%; background: var(--bg); overflow: hidden; }
  #screen {
    position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%);
    font-family: "DejaVu Sans Mono", Menlo, Consolas, "Liberation Mono", monospace;
    line-height: 1.15; color: var(--fg); white-space: pre; cursor: default; user-select: none;
  }
  #screen div { height: 1.15em; }
  #probe { position: absolute; visibility: hidden; white-space: pre;
           font-family: "DejaVu Sans Mono", Menlo, Consolas, "Liberation Mono", monospace; line-height: 1.15; }
  #note { position: absolute; inset: 0; display: none; align-items: center; justify-content: center;
          color: var(--fg); font: 18px system-ui, sans-serif; text-align: center; background: rgba(16,18,24,.92); }
  #note p { max-width: 34em; line-height: 1.5; }
  #zoom { position: fixed; right: 6px; bottom: 6px; display: flex; gap: 4px; align-items: center; opacity: .5; transition: opacity .2s; }
  #zvol { width: 70px; accent-color: #c8a03c; }
  #zoom button.off { color: #7c808a; text-decoration: line-through; }
  #zoom:hover { opacity: 1; }
  #flash { position: fixed; inset: 0; background: #f4e8cc; opacity: 0; pointer-events: none; }
  #flash.on { animation: flash .22s ease-out; }
  @keyframes flash { from { opacity: .32; } to { opacity: 0; } }
  #zoom button { font: bold 13px system-ui, sans-serif; color: var(--fg); background: rgba(40,34,28,.9);
                 border: 1px solid #5a5148; border-radius: 4px; padding: 3px 7px; cursor: pointer; }
</style>
</head>
<body>
<div id="screen" aria-label="Deepbound game screen"></div>
<span id="probe">MMMMMMMMMM</span>
<div id="note"><p id="notetext"></p></div>
<div id="zoom" aria-label="Text size">
  <button id="zminus" title="Smaller text (shows more of the map)">A&minus;</button>
  <button id="zplus" title="Bigger text">A+</button>
  <button id="zsound" title="Sound on or off">Sound</button>
  <button id="zmusic" title="Music on or off">Music</button>
  <input id="zvol" type="range" min="0" max="100" step="5" title="Volume" aria-label="Volume">
</div>
<div id="flash"></div>
<script>
"use strict";
const token = new URLSearchParams(location.search).get("t") || "";
const scr = document.getElementById("screen");
const A_BOLD = 1 << 16, A_REVERSE = 1 << 17, A_DIM = 1 << 18, A_UNDERLINE = 1 << 19;
let version = 0, pairs = {}, palette = {}, cellW = 9, cellH = 18, size = [0, 0], font = 16;
let queue = [], sending = false;

function color(n, bright) {
  if (palette[n]) return palette[n];
  if (n === 8) return "var(--gray)";
  if (n < 0 || n > 7) return null;
  return "var(--" + (bright ? "b" : "c") + n + ")";
}

function style(attr) {
  const p = pairs[(attr >> 8) & 255] || [7, -1];
  const bold = (attr & A_BOLD) !== 0;
  let fg = color(p[0], bold) || "var(--fg)", bg = color(p[1], false) || "var(--bg)";
  if (attr & A_REVERSE) { const t = fg; fg = bg; bg = t; }
  let s = "color:" + fg + ";";
  if ((attr & A_REVERSE) || p[1] >= 0) s += "background:" + bg + ";";
  if (attr & A_DIM) s += "opacity:.6;";
  if (attr & A_UNDERLINE) s += "text-decoration:underline;";
  if (bold) s += "font-weight:bold;";
  return s;
}

function draw(rows) {
  const out = [];
  for (const runs of rows) {
    const line = document.createElement("div");
    for (const [text, attr] of runs) {
      const span = document.createElement("span");
      span.textContent = text;
      if (attr) span.style.cssText = style(attr);
      line.appendChild(span);
    }
    out.push(line);
  }
  scr.replaceChildren(...out);
  keepInView();
}

// Some symbols (box lines, stars, arrows, bold text) can draw a little wider than the letters the size was
// measured with, and in fullscreen the grid is wide enough for that to push the edges off screen: shrink
// the whole screen just enough to fit, whatever the font does.
function keepInView() {
  const w = scr.offsetWidth, h = scr.offsetHeight;       // (layout size: unaffected by the scale)
  const s = Math.min(1, (innerWidth - 4) / Math.max(1, w), (innerHeight - 4) / Math.max(1, h));
  scr.style.transform = "translate(-50%, -50%)" + (s < 1 ? " scale(" + s.toFixed(4) + ")" : "");
}

function note(text) {
  document.getElementById("notetext").textContent = text;
  document.getElementById("note").style.display = text ? "flex" : "none";
}

async function poll() {
  for (;;) {
    try {
      const r = await fetch("/screen?t=" + encodeURIComponent(token) + "&v=" + version, {cache: "no-store"});
      if (!r.ok) { note("This page only works from the link Deepbound gave you."); return; }
      const d = await r.json();
      note("");
      if (d.v !== version) {
        version = d.v; pairs = d.pairs; palette = d.palette || {};
        if (d.rows) draw(d.rows);
        if (d.cues && d.cues.length) play(d.cues);
      }
      if (d.mood !== undefined) setMood(d.mood);
      if (d.done) {
        note(d.error ? "Deepbound stopped because of an error: " + d.error
                     : "Thanks for playing Deepbound! Your progress is saved. You can close this tab.");
        return;
      }
    } catch (e) {
      note("Deepbound isn't running any more. Start it again to keep playing; your progress is saved.");
      return;
    }
  }
}

function send(ev) {
  queue.push(ev);
  if (!sending) flush();
}

async function flush() {
  sending = true;
  while (queue.length) {
    const events = queue.splice(0, queue.length);
    try {
      await fetch("/input?t=" + encodeURIComponent(token), {method: "POST", body: JSON.stringify({events})});
    } catch (e) { break; }
  }
  sending = false;
}

// text size: A- / A+ scale the largest font the page may use (remembered in this browser)
let scale = parseFloat(localStorage.getItem("deepbound-scale")) || 1;

function zoom(step) {
  scale = Math.max(0.6, Math.min(2.6, Math.round((scale + step) * 10) / 10));
  localStorage.setItem("deepbound-scale", String(scale));
  fit();
}
for (const [id, step] of [["zminus", -0.1], ["zplus", 0.1]]) {
  const b = document.getElementById(id);
  b.addEventListener("click", () => { zoom(step); b.blur(); });
}

// ---- sound: small synthesised effects (no sound files); the mute choice is remembered
let muted = localStorage.getItem("deepbound-mute") === "1";
let volume = Number(localStorage.getItem("deepbound-volume") || 70) / 100;
let actx = null, master = null, sfxBus = null, musicBus = null;
const soundBtn = document.getElementById("zsound"), volSlider = document.getElementById("zvol");
function showMute() { soundBtn.classList.toggle("off", muted);
                      soundBtn.title = muted ? "Sound is off (click to turn it on)" : "Sound is on (click to turn it off)"; }
showMute();
volSlider.value = Math.round(volume * 100);
soundBtn.addEventListener("click", () => { muted = !muted; localStorage.setItem("deepbound-mute", muted ? "1" : "0");
                                           showMute(); soundBtn.blur(); if (!muted) { audio(); play(["bind"]); } });
volSlider.addEventListener("input", () => { volume = volSlider.value / 100; localStorage.setItem("deepbound-volume", String(volSlider.value));
                                            if (master) master.gain.setTargetAtTime(volume, actx.currentTime, 0.05); });
volSlider.addEventListener("change", () => { volSlider.blur(); if (!muted && audio()) play(["levelup"]); });

function audio() {
  if (!actx) {
    try { actx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { return null; }
    // effects and music each have a bus; both go through the volume, then a limiter so nothing distorts
    const lim = actx.createDynamicsCompressor();
    lim.threshold.value = -10; lim.knee.value = 6; lim.ratio.value = 12; lim.attack.value = 0.003; lim.release.value = 0.2;
    lim.connect(actx.destination);
    master = actx.createGain(); master.gain.value = volume; master.connect(lim);
    sfxBus = actx.createGain(); sfxBus.gain.value = 4.5; sfxBus.connect(master);
    musicBus = actx.createGain(); musicBus.gain.value = 4; musicBus.connect(master);
  }
  if (actx.state !== "running") {
    actx.resume();
    try {                                                          // (a silent blip unlocks audio in Safari)
      const b = actx.createBufferSource(); b.buffer = actx.createBuffer(1, 1, 22050); b.connect(actx.destination); b.start(0);
    } catch (e) {}
  }
  return actx;
}
// browsers only allow sound after a click or key press: try on every one until it's running
for (const ev of ["keydown", "mousedown", "pointerdown", "touchend", "click"])
  addEventListener(ev, () => { if (!actx || actx.state !== "running") audio(); }, true);

function tone(t, freq, dur, type, vol, to) {
  const o = actx.createOscillator(), g = actx.createGain();
  o.type = type || "sine"; o.frequency.setValueAtTime(freq, t);
  if (to) o.frequency.exponentialRampToValueAtTime(to, t + dur);
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol || 0.12, t + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(sfxBus); o.start(t); o.stop(t + dur + 0.03);
}
function noise(t, dur, vol, freq, kind) {
  const n = Math.floor(actx.sampleRate * dur), buf = actx.createBuffer(1, n, actx.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  const src = actx.createBufferSource(), f = actx.createBiquadFilter(), g = actx.createGain();
  src.buffer = buf; f.type = kind || "bandpass"; f.frequency.value = freq || 1500;
  g.gain.setValueAtTime(vol || 0.1, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  src.connect(f).connect(g).connect(sfxBus); src.start(t);
}
const SOUNDS = {
  dice: (t) => { for (const k of [0, 0.055, 0.1]) noise(t + k, 0.025, 0.18, 2600); },
  hit: (t) => { tone(t, 150, 0.14, "triangle", 0.25, 55); tone(t, 330, 0.12, "triangle", 0.14, 140);
                noise(t, 0.07, 0.16, 1400); },
  crit: (t) => { SOUNDS.hit(t); tone(t + 0.02, 990, 0.16, "square", 0.06, 420); },
  miss: (t) => noise(t, 0.2, 0.2, 1600),
  faint: (t) => tone(t, 440, 0.55, "sine", 0.12, 98),
  break: (t) => tone(t, 320, 0.18, "square", 0.07, 150),
  bind: (t) => [1047, 1319, 1568, 2093].forEach((f, i) => tone(t + i * 0.09, f, 0.32, "sine", 0.08)),
  levelup: (t) => [523, 659, 784, 1047].forEach((f, i) => tone(t + i * 0.08, f, 0.2, "triangle", 0.1)),
  victory: (t) => { [523, 659, 784].forEach((f, i) => tone(t + i * 0.12, f, 0.16, "triangle", 0.11));
                    tone(t + 0.36, 1047, 0.5, "triangle", 0.12); },
  defeat: (t) => [330, 262, 196].forEach((f, i) => tone(t + i * 0.22, f, 0.3, "sine", 0.12)),
  encounter: (t) => { tone(t, 110, 0.35, "sawtooth", 0.05, 82); tone(t + 0.05, 165, 0.3, "sine", 0.07); },
  milestone: (t) => { tone(t, 1319, 0.7, "sine", 0.08); tone(t + 0.06, 1760, 0.7, "sine", 0.06); },
  end: (t) => tone(t, 392, 0.18, "sine", 0.07),
};
function play(cues) {
  if (cues.includes("crit")) {                                  // (the flash shows even with sound off)
    const f = document.getElementById("flash");
    f.classList.remove("on"); void f.offsetWidth; f.classList.add("on");
  }
  if (muted || !audio()) return;
  let t = actx.currentTime + 0.01;
  for (const c of cues.slice(-8)) { if (SOUNDS[c]) { SOUNDS[c](t); t += 0.07; } }
}

// ---- music: made up as it plays (no music files), one mood for each place; its own on/off button
let musicOn = localStorage.getItem("deepbound-music") !== "0";
let mood = "", playing = "", mgain = null, nextBeat = 0, beat = 0, bar = 0;
const musicBtn = document.getElementById("zmusic");
function showMusic() { musicBtn.classList.toggle("off", !musicOn);
                       musicBtn.title = musicOn ? "Music is on (click to turn it off)" : "Music is off (click to turn it on)"; }
showMusic();
musicBtn.addEventListener("click", () => { musicOn = !musicOn; localStorage.setItem("deepbound-music", musicOn ? "1" : "0");
                                           showMusic(); musicBtn.blur(); playing = ""; });
const hz = (n) => 440 * Math.pow(2, (n - 69) / 12);         // (MIDI note number to pitch)
// tempo, the scale (from its root), the chords (scale steps, one a bar), and how busy each part is
const MOODS = {
  title:   {bpm: 72,  root: 62, scale: [0, 2, 4, 7, 9],          chords: [0, 4, 3, 2], vol: 0.5, arp: 0.5, drums: 0},
  town:    {bpm: 84,  root: 62, scale: [0, 2, 4, 7, 9],          chords: [0, 3, 1, 4], vol: 0.5, arp: 0.8, drums: 0},
  dungeon: {bpm: 56,  root: 57, scale: [0, 2, 3, 5, 7, 8, 10],   chords: [0, 0, 5, 4], vol: 0.9, arp: 0.18, drums: 0},
  battle:  {bpm: 132, root: 52, scale: [0, 2, 3, 5, 7, 8, 10],   chords: [0, 5, 3, 4], vol: 0.55, arp: 0.55, drums: 1},
  boss:    {bpm: 148, root: 50, scale: [0, 1, 4, 5, 7, 8, 10],   chords: [0, 1, 0, 6], vol: 0.6, arp: 0.7, drums: 2},
};
function note1(t, n, dur, type, vol, cut) {
  const o = actx.createOscillator(), g = actx.createGain(), f = actx.createBiquadFilter();
  o.type = type; o.frequency.value = hz(n); f.type = "lowpass"; f.frequency.value = cut || 2400;
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + Math.min(0.04, dur / 4));
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(f).connect(g).connect(mgain); o.start(t); o.stop(t + dur + 0.05);
}
function thump(t, vol, low) {
  const o = actx.createOscillator(), g = actx.createGain();
  o.frequency.setValueAtTime(low ? 120 : 220, t); o.frequency.exponentialRampToValueAtTime(50, t + 0.15);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.18);
  o.connect(g).connect(mgain); o.start(t); o.stop(t + 0.2);
}
function hiss(t, vol, dur) {
  const n = Math.floor(actx.sampleRate * dur), buf = actx.createBuffer(1, n, actx.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  const src = actx.createBufferSource(), f = actx.createBiquadFilter(), g = actx.createGain();
  src.buffer = buf; f.type = "highpass"; f.frequency.value = 3000;
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  src.connect(f).connect(g).connect(mgain); src.start(t);
}
function step(m, t, len) {
  // one eighth note of the current mood: bass on the beat, a chord pad each bar, an arpeggio, drums
  const sc = m.scale, deg = (k) => m.root + sc[((k % sc.length) + sc.length) % sc.length] + 12 * Math.floor(k / sc.length);
  const c = m.chords[bar % m.chords.length], b8 = beat % 8;
  if (b8 === 0) for (const k of [0, 2, 4]) note1(t, deg(c + k), len * 8, "sine", 0.035, 1200);
  if (b8 % (m.drums ? 2 : 4) === 0) note1(t, deg(c) - 12, len * (m.drums ? 1.6 : 3.8), m.drums ? "sawtooth" : "triangle", 0.07, m.drums ? 900 : 1200);
  if (Math.random() < m.arp) note1(t, deg(c + [0, 2, 4, 7, 4, 2][Math.floor(Math.random() * 6)]) + 12, len * 1.6,
                                   m.drums ? "square" : "triangle", m.drums ? 0.025 : 0.035, m.drums ? 1800 : 3000);
  if (m.drums && b8 % 4 === 0) thump(t, 0.16, true);
  if (m.drums === 2 && b8 % 4 === 2) thump(t, 0.12, false);
  if (m.drums && b8 % 2 === 1) hiss(t, m.drums === 2 ? 0.035 : 0.025, 0.05);
  if (!m.drums && mood === "dungeon" && Math.random() < 0.04) hiss(t, 0.02, 0.4);
}
function setMood(m) { mood = m || ""; }
setInterval(() => {
  const want = musicOn && !muted ? mood : "";
  if (!actx || actx.state !== "running") return;
  if (want !== playing) {                              // fade out what's playing, start the new mood
    if (mgain) { const old = mgain; old.gain.setTargetAtTime(0.0001, actx.currentTime, 0.4); setTimeout(() => old.disconnect(), 2500); }
    mgain = null; playing = want; beat = 0; bar = 0;
    if (!want || !MOODS[want]) return;
    mgain = actx.createGain(); mgain.gain.setValueAtTime(0.0001, actx.currentTime);
    mgain.gain.setTargetAtTime(MOODS[want].vol, actx.currentTime + 0.3, 0.8); mgain.connect(musicBus);
    nextBeat = actx.currentTime + 0.4;
  }
  const m = MOODS[playing];
  if (!m || !mgain) return;
  const len = 30 / m.bpm;                              // (an eighth note, in seconds)
  while (nextBeat < actx.currentTime + 0.3) {          // (schedule a little ahead, so it never stutters)
    step(m, nextBeat, len);
    nextBeat += len; beat++;
    if (beat % 8 === 0) bar++;
  }
}, 100);

function fit() {
  // the biggest font (up to the chosen size) that still shows at least 80 x 24, then as many cells as fit
  const probe = document.getElementById("probe");
  font = Math.max(8, Math.round(18 * scale));
  for (; font > 8; font--) {
    probe.style.fontSize = font + "px";
    const r = probe.getBoundingClientRect();
    if (r.width / 10 * 80 <= innerWidth - 8 && r.height * 24 <= innerHeight - 8) break;
  }
  const r = probe.getBoundingClientRect();
  cellW = r.width / 10; cellH = r.height;
  scr.style.fontSize = font + "px";
  const rows = Math.max(24, Math.min(60, Math.floor((innerHeight - 8) / cellH)));
  const cols = Math.max(80, Math.min(160, Math.floor((innerWidth - 8) / cellW)));
  if (rows !== size[0] || cols !== size[1]) {
    size = [rows, cols];
    send({size: size});
  }
}

let resizeTimer = null;
addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { fit(); keepInView(); }, 150); });
document.addEventListener("fullscreenchange", () => setTimeout(() => { fit(); keepInView(); }, 200));

addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;       // (leave browser shortcuts alone)
  const k = e.key;
  if (k.length === 1 || ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Home", "End", "PageUp",
                         "PageDown", "Enter", "Escape", "Backspace", "Tab"].includes(k)) {
    e.preventDefault();
    send({key: k});
  }
});

function cell(e) {
  // (from the screen's real drawn size, so clicks land right even when it has been shrunk to fit)
  const r = scr.getBoundingClientRect();
  const cw = size[1] ? r.width / size[1] : cellW, ch = size[0] ? r.height / size[0] : cellH;
  return [Math.floor((e.clientX - r.left) / cw), Math.floor((e.clientY - r.top) / ch)];
}

scr.addEventListener("mousedown", (e) => {
  const [x, y] = cell(e);
  if (e.button === 0) send({mouse: [x, y, "left"]});
  else if (e.button === 2) send({mouse: [x, y, "right"]});
  e.preventDefault();
});
addEventListener("contextmenu", (e) => e.preventDefault());
let wheelAt = 0;
addEventListener("wheel", (e) => {
  const now = Date.now();
  if (now - wheelAt < 60) return;
  wheelAt = now;
  const [x, y] = cell(e);
  send({mouse: [x, y, e.deltaY < 0 ? "wheelup" : "wheeldown"]});
}, {passive: true});

fit();
poll();
</script>
</body>
</html>
"""
