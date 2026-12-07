/* Площадка Войнича: запускает тот же Python, что и репозиторий. */
"use strict";

const CDN = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
let pyodide = null;
let lang = "ru";

const $ = (id) => document.getElementById(id);
window.addEventListener("error", (e) => {
  document.title = "ERR|" + e.message;
});
window.addEventListener("unhandledrejection", (e) => {
  document.title = "REJ|" + (e.reason && (e.reason.stack || e.reason.message) || e.reason);
});

function applyLang() {
  document.documentElement.lang = lang;
  for (const el of document.querySelectorAll("[data-ru]")) {
    el.textContent = el.dataset[lang];
  }
  const opts = {
    control: { "": ["нет", "none"], plain: ["plain (без буфера)", "plain (no buffer)"],
               shuffle: ["shuffle (перемешать)", "shuffle"], uniform: ["uniform (случайные)", "uniform"] },
    "enc-mode": { compact: ["компактный · 10 бит на слово", "compact · 10 bits per word"],
                  two: ["4–6 настоящих слов · только a–z и пробел", "4–6 real words · a–z and space only"],
                  bits: ["битовый · ~6,5 бит на слово (демо)", "bit mode · ~6.5 bits per word (demo)"] },
    "enc-th": { "0.4": ["короче · ~6,8 бита/слово", "shorter · ~6.8 bits/word"],
                "0.5": ["обычно · ~6,6 бита/слово", "usual · ~6.6 bits/word"],
                "0.9": ["длиннее · слов в 3 раза больше", "longer · 3× more words"] },
  };
  for (const [id, table] of Object.entries(opts)) {
    const sel = $(id);
    if (!sel) continue;
    for (const opt of sel.options) {
      if (!opt.dataset.k) opt.dataset.k = opt.value;
      const pair = table[opt.dataset.k];
      if (pair) opt.textContent = pair[lang === "ru" ? 0 : 1];
    }
  }
  for (const el of document.querySelectorAll("[data-tip-ru]")) {
    el.title = el.dataset["tip" + (lang === "ru" ? "Ru" : "En")] || "";
  }
  $("lang-ru").classList.toggle("on", lang === "ru");
  $("lang-en").classList.toggle("on", lang === "en");
  for (const b of document.querySelectorAll("#presets button")) {
    const p = b._preset;
    if (p) b.textContent = p["name_" + lang];
  }
  fillPresetNote();
}

function params() {
  const cfg = {
    model: $("model").value,
    order: Number($("order").value),
    length: [Number($("length-lo").value), Number($("length-hi").value)],
    buffer: Number($("buffer").value),
    kt: Number($("kt").value),
    seed: Number($("seed").value),
    count: Number($("count").value),
    weights: $("weights").value,
  };
  const control = $("control").value;
  if (control) cfg.control = control;
  return cfg;
}

function put(cfg) {
  for (const k of ["model", "order", "buffer", "kt", "seed", "count"]) {
    if (cfg[k] !== undefined) $(k).value = cfg[k];
  }
  if (Array.isArray(cfg.length)) {
    $("length-lo").value = cfg.length[0];
    $("length-hi").value = cfg.length[1];
  }
  $("control").value = cfg.control || "";
  $("weights").value = cfg.weights || "tokens";
}

function fillPresetNote() {
  const id = $("presets").dataset.active;
  const p = (window.__presets || []).find((x) => x.id === id);
  $("preset-note").textContent = p ? p["note_" + lang] : "";
}

async function load() {
  if (window.__loaded) return;
  window.__loaded = true;
  const q = new URLSearchParams(location.search);
  if (q.has("lang")) { lang = q.get("lang"); applyLang(); }
  $("status").textContent = lang === "ru" ? "загружаю Python (Pyodide)…" : "loading Python (Pyodide)…";
  pyodide = await loadPyodide({ indexURL: CDN });
  const buf = await (await fetch("bundle.zip")).arrayBuffer();
  pyodide.FS.mkdirTree("/bundle");
  pyodide.unpackArchive(buf, "zip", { extractDir: "/bundle" });
  pyodide.runPython('import sys; sys.path.insert(0, "/bundle")');
  $("status").textContent = lang === "ru" ? "готово" : "ready";
  $("run").disabled = false;

  let presets = JSON.parse(pyodide.runPython("import json, playground; json.dumps(playground.presets())"));
  if (typeof presets === "string") presets = JSON.parse(presets);
  window.__presets = presets;
  const box = $("presets");
  box.replaceChildren();
  for (const p of presets) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = p["name_" + lang];
    b._preset = p;
    b.className = p.id;
    b.addEventListener("click", () => {
      put(p.config);
      fillPresetNote();
      box.dataset.active = p.id;
      run();
    });
    box.append(b);
  }
  $("run").click();
  if (q.has("preset")) {
    const hit = (window.__presets || []).find((p) => p.id === q.get("preset"));
    if (hit) {
      put(hit.config);
      $("presets").dataset.active = hit.id;
      fillPresetNote();
      run();
    }
  }
  if (q.has("mode")) $("enc-mode").value = q.get("mode");
  if (q.has("text")) {
    $("plain").value = q.get("text");
    encode().then(() => { if (q.has("dec")) decode(); });
  }
}

function run() {
  const out = JSON.parse(pyodide.runPython(
    `import json, playground; playground.run(${JSON.stringify(JSON.stringify(params()))})`));
  $("sample").textContent = out.sample;
  const body = $("metrics").querySelector("tbody");
  body.replaceChildren();
  const names = {
    ru: { hapax: "гапакс", length: "длина", h2: "h2", succ: "продолжения",
          top10: "топ-10", within: "внутри", boundary: "стык" },
    en: { hapax: "hapax", length: "length", h2: "h2", succ: "continuations",
          top10: "top-10", within: "within", boundary: "boundary" },
  }[lang];
  for (const [k, v] of Object.entries(out.metrics)) {
    const tr = document.createElement("tr");
    if (v.inside) tr.className = "inside";
    tr.innerHTML = `<td>${names[k] || k}</td><td>${v.value}</td>
      <td>${v.target}</td><td>${(100 * v.delta).toFixed(1)}%</td>
      <td>${v.low}–${v.high}</td>`;
    body.append(tr);
  }
  const n = Object.values(out.metrics).filter((v) => v.inside).length;
  $("status").textContent = `${out.count} ${lang === "ru" ? "слов" : "words"}, seed ${out.seed} · ${n}/${Object.keys(out.metrics).length}`;
}

async function encode() {
  try {
    await encodeInner();
  } catch (e) {
    $("status").textContent = "ошибка кодирования: " + e;
    $("roundtrip").textContent = "ошибка";
    $("roundtrip").className = "badge bad";
  }
}

async function encodeInner() {
  $("roundtrip").textContent = "…";
  const text = $("plain").value;
  const mode = $("enc-mode").value;
  const th = $("enc-th").value;
  const call = mode === "two"
    ? `playground.two_encode(${JSON.stringify(text)})`
    : mode === "compact"
    ? `playground.compact_encode(${JSON.stringify(text)})`
    : `playground.encode_text(${JSON.stringify(text)}, ${JSON.stringify(th)})`;
  const r = JSON.parse(pyodide.runPython(`import json, playground; ${call}`));
  $("density-wrap").style.display = mode === "bits" ? "" : "none";
  $("stream").textContent = r.stream;
  const tail = mode !== "bits" ? ""
    : (lang === "ru" ? ` (порог ${r.threshold})` : ` (threshold ${r.threshold})`);
  $("enc-info").textContent = (lang === "ru"
    ? `${r.chars} символов → ${r.words} слов · ${r.bits_per_word} бита на слово${tail}`
    : `${r.chars} characters → ${r.words} words · ${r.bits_per_word} bits per word${tail}`);
  $("stream").dataset.stream = r.raw;
  $("stream").dataset.th = r.threshold;
  $("stream").dataset.mode = ($("enc-mode") || {}).value || "bits";
  if (mode === "two" && r.normalized !== undefined && r.normalized !== text.toLowerCase()) {
    $("enc-info").textContent = (lang === "ru"
      ? `${r.chars} символов → ${r.words} слов · регистр и знаки не сохраняются`
      : `${r.chars} characters → ${r.words} words · case and punctuation dropped`);
  }
  $("roundtrip").textContent = r.roundtrip
    ? (lang === "ru" ? "обратимо ✓" : "reversible ✓")
    : (lang === "ru" ? "не сошлось" : "mismatch");
  $("roundtrip").className = "badge " + (r.roundtrip ? "ok" : "bad");
}

async function decode() {
  const stream = $("stream").dataset.stream || "";
  if (!stream) {
    $("roundtrip").textContent = lang === "ru" ? "сначала «Закодировать»" : "encode first";
    $("roundtrip").className = "badge bad";
    return;
  }
  const th = $("stream").dataset.th || "0.5";
  const mode = $("stream").dataset.mode || "compact";
  const call = mode === "two"
    ? `playground.two_decode(${JSON.stringify(stream)})`
    : mode === "compact"
    ? `playground.compact_decode(${JSON.stringify(stream)})`
    : `playground.decode_text(${JSON.stringify(stream)}, ${JSON.stringify(th)})`;
  const r = JSON.parse(pyodide.runPython(`import json, playground; ${call}`));
  $("plain").value = r.text || (r.error ? "error: " + r.error : "");
}

$("lang-ru").addEventListener("click", () => { lang = "ru"; applyLang(); });
$("lang-en").addEventListener("click", () => { lang = "en"; applyLang(); });

$("run").addEventListener("click", run);
$("encode").addEventListener("click", encode);
$("decode").addEventListener("click", decode);
applyLang();
load().catch((e) => { $("status").textContent = "не загрузилось: " + e; });
