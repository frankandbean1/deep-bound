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
  #zoom { position: fixed; right: 6px; bottom: 6px; display: flex; gap: 4px; opacity: .35; transition: opacity .2s; }
  #zoom:hover { opacity: 1; }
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
</div>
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
      }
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
addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(fit, 150); });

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
  const r = scr.getBoundingClientRect();
  return [Math.floor((e.clientX - r.left) / cellW), Math.floor((e.clientY - r.top) / cellH)];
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
