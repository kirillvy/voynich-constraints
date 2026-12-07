// UI площадки: логики нет, только Pyodide-мост к playground.py.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js";
const $ = (id) => document.getElementById(id);
let pyodide = null, run = null, last = null;

async function load() {
  $("status").textContent = "загрузка Pyodide…";
  const s = document.createElement("script");
  s.src = PYODIDE;
  document.head.appendChild(s);
  await new Promise((res, rej) => { s.onload = res; s.onerror = rej; });
  pyodide = await loadPyodide({ indexURL: PYODIDE.replace(/pyodide\.js$/, "") });
  $("status").textContent = "загрузка бандла…";
  const buf = await (await fetch("bundle.zip")).arrayBuffer();
  pyodide.unpackArchive(buf, "zip", { extractDir: "/" });
  pyodide.runPython('import sys; sys.path.insert(0, "/bundle")');
  run = pyodide.runPython("import playground; playground.run");
  $("status").textContent = "готово";
  $("run").disabled = false;
}

function config() {
  return {
    model: $("model").value, order: Number($("order").value),
    length: [Number($("lmin").value), Number($("lmax").value)],
    buffer: Number($("buffer").value), kt: Number($("kt").value),
    control: $("control").value, weights: $("weights").value,
    count: Number($("count").value), seed: Number($("seed").value),
  };
}

function render(r) {
  last = r;
  $("sample").textContent = r.sample;
  const body = $("metrics").querySelector("tbody");
  body.innerHTML = "";
  for (const [k, m] of Object.entries(r.metrics)) {
    const tr = document.createElement("tr");
    const cls = m.inside ? "ok" : "bad";
    tr.innerHTML = `<td>${k}</td><td>${m.value}</td><td>${m.target}</td>` +
      `<td class="${cls}">${(m.delta * 100).toFixed(1)}%</td>` +
      `<td>${m.low}–${m.high}</td>`;
    body.appendChild(tr);
  }
  $("export").disabled = false;
  $("status").textContent = `${r.count} слов, seed ${r.seed}`;
}

$("run").addEventListener("click", () => {
  try { render(JSON.parse(run(JSON.stringify(config())))); }
  catch (e) { $("status").textContent = "ошибка: " + e; }
});
$("export").addEventListener("click", () => {
  if (!last) return;
  const blob = new Blob([JSON.stringify({ config: config(), result: last }, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `voynich-${last.seed}.json`;
  a.click();
});
load().catch((e) => { $("status").textContent = "не загрузилось: " + e; });
