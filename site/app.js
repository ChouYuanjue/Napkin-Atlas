const $ = (id) => document.getElementById(id),
  elt = (tag, cls, txt) => {
    let e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined) e.textContent = txt;
    return e;
  };
const catalog = await fetch("catalog.json?v=f7c4918").then((r) => r.json()),
  parts = new Map(catalog.parts.map((x) => [x.n, x])),
  chs = new Map(catalog.chapters.map((x) => [x.n, x]));
// Match the canonical interactive Reader route without mounting the SPA on the print desk.
const normReaderSlug = s => String(s).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
function fluidReaderURL(c) {
  const slug = c.n === 0 ? "ch-00-sales-pitches" :
    c.n >= 0 && c.n < 95 ? "ch-" + String(c.n).padStart(2, "0") + "-" + normReaderSlug(c.title) :
    /notation/i.test(c.title) ? "app-d-notation" : normReaderSlug(c.title);
  return "/read/" + slug;
}
const storage = "napkin-atlas-notebook-v1",
  blank = () => ({ v: 1, marks: [], progress: {}, notes: {} });
// Resume at the first printed content of the previous page, even if
// only its heading moved. Keep page notes at their original coordinates.
const movedStarts = new Set(["2:4","2:5","2:7","2:8","2:9","2:10","31:12","92:12"]);
function migratePrint(book) {
  if (book.pdfRevision || catalog.sourceHash !== 'dd4637674d8c89feff00cbe4929de26caf0167ea17764ac3615b4c908c20d3ee') return book;
  for (const [n, pos] of Object.entries(book.progress || {})) {
    if (Number.isInteger(pos?.p) && movedStarts.has(n + ":" + pos.p)) {
      pos.previousPage = pos.p;
      pos.p--;
    }
  }
  book.pdfRevision = "f7c4918";
  return book;
}
let st = migratePrint(blank()),
  saveBroken = false;
try {
  const rec = JSON.parse(localStorage.getItem(storage));
  if (rec?.v === 1) {
    st = migratePrint(rec);
    if (Object.values(st.progress).some(pos => pos?.previousPage) &&
        !localStorage.getItem(storage + "-before-f7c4918"))
      localStorage.setItem(storage + "-before-f7c4918", localStorage.getItem(storage));
  }
} catch {}
function toast(s) {
  $("toast").textContent = s;
  clearTimeout(window.tt);
  window.tt = setTimeout(() => ($("toast").textContent = ""), 2300);
}
function save() {
  try {
    localStorage.setItem(storage, JSON.stringify(st));
    saveBroken = false;
  } catch {
    saveBroken = true;
    toast("Storage unavailable. Export your notebook before leaving.");
  }
  $("savedN").textContent = st.marks.length || "";
}
$("savedN").textContent = st.marks.length || "";
let dark;
try {
  dark = localStorage.getItem("napkin-theme");
} catch {}
document.documentElement.dataset.dark =
  dark ||
  (matchMedia("(prefers-color-scheme:dark)").matches ? "true" : "false");
$("theme").onclick = () => {
  const x = String(document.documentElement.dataset.dark !== "true");
  document.documentElement.dataset.dark = x;
  try {
    localStorage.setItem("napkin-theme", x);
  } catch {}
};
const partShort = {
  0: "Front matter",
  7: "Quantum algorithms",
  23: "Appendix",
  1: "Starting out",
  2: "Abstract algebra",
  3: "Basic topology",
  4: "Linear algebra",
  5: "More on groups",
  6: "Representation theory",
  8: "Calculus",
  9: "Complex analysis",
  10: "Measure theory",
  11: "Probability",
  12: "Differential geometry",
  13: "Riemann surfaces",
  14: "Algebraic numbers I",
  15: "Algebraic numbers II",
  16: "Algebraic topology I",
  17: "Category theory",
  18: "Algebraic topology II",
  19: "Algebraic geometry I",
  20: "Algebraic geometry II",
  21: "Set theory I",
  22: "Set theory II",
};
const pos = {
  0: [0, 60],
  7: [960, 70],
  23: [1185, 550],
  1: [0, 200],
  2: [245, 36],
  3: [245, 262],
  4: [245, 150],
  5: [490, 0],
  6: [720, 40],
  8: [490, 430],
  9: [725, 432],
  10: [720, 570],
  11: [955, 570],
  12: [715, 300],
  13: [950, 350],
  14: [950, -38],
  15: [1185, -38],
  16: [490, 290],
  17: [490, 140],
  18: [952, 202],
  19: [720, 170],
  20: [1185, 130],
  21: [5, 445],
  22: [240, 535],
};
const edges = [
  [0,1],
  [4,7],
  [1, 2],
  [1, 3],
  [1, 4],
  [2, 5],
  [2, 6],
  [4, 6],
  [2, 17],
  [4, 17],
  [3, 17],
  [17, 6],
  [3, 8],
  [8, 9],
  [3, 9],
  [3, 10],
  [8, 10],
  [10, 11],
  [3, 12],
  [4, 12],
  [8, 12],
  [9, 13],
  [12, 13],
  [2, 14],
  [4, 14],
  [14, 15],
  [5, 15],
  [3, 16],
  [5, 16],
  [16, 18],
  [17, 18],
  [3, 19],
  [2, 19],
  [17, 19],
  [19, 20],
  [17, 20],
  [21, 22],
];
function chapterLabel(c){ return c.kind === "chapter" ? "Chapter "+c.n : c.kind==="opening" ? "Part opening" : c.kind==="appendix" ? "Appendix" : "Front matter"; }
function chapterNum(c){return c.kind==="chapter"?String(c.n).padStart(2,"0"):"–";}
const partLabel = p => p.n===0 ? "Preliminaries" : "Part "+p.roman;
const desc = {
  1: "Begin with two examples of mathematical structure: groups describe symmetries; metric spaces describe distance.",
  2: "Study what a map preserves, and what happens when we identify elements that behave alike.",
  3: "From open sets to compactness: describe nearness without relying on coordinates.",
  4: "Look at linear maps through bases, eigenvectors, determinants and dual spaces.",
  17: "Study mathematical constructions through the arrows between objects.",
};
const labs = {
  1: ["The triangle group", "symmetry"],
  3: ["Three shapes of distance", "distance"],
  4: ["A matrix in motion", "linear"],
};
const btn = (str, fn, cls = "") => {
  let e = elt("button", cls, str);
  e.onclick = fn;
  return e;
};
function item(n, title, action, tail = "↗") {
  let b = btn("", action, "item");
  b.append(elt("b", "", n), elt("span", "", title), elt("i", "", tail));
  return b;
}
let part = 1,
  current = null,
  pg = 1,
  scale = 1,
  x = 0,
  y = 0,
  positioned = false,
  lastView = "map",
  readZoom = 1,
  doc = null,
  docN = -1,
  renderRev = 0,
  renderTask = null,
  paintTimer = null;
function transform() {
  let w = $("world");
  w.style.transform = "translate(" + x + "px," + y + "px) scale(" + scale + ")";
  $("scale").textContent = Math.round(scale * 100) + "%";
  $("view").style.backgroundPosition = x + "px " + y + "px";
  $("view").style.backgroundSize = 18 * scale + "px " + 18 * scale + "px";
}
function frame(n, initial = false) {
  if (!$("view").clientWidth) return;
  const v = $("view"),
    [a, b] = pos[n];
  scale = initial
    ? v.clientWidth < 450
      ? 0.84
      : Math.min(1.03, v.clientWidth / 790)
    : scale < 0.55
      ? 0.86
      : scale;
  x = initial ? 32 - a * scale : v.clientWidth / 2 - (a + 86) * scale;
  y = v.clientHeight / 2 - (b + 37) * scale;
  transform();
  positioned = true;
}
function fit() {
  let v = $("view");
  scale = Math.min(
    1.12,
    (v.clientWidth - 42) / 1366,
    (v.clientHeight - 60) / 700,
  );
  x = (v.clientWidth - 1358 * scale) / 2;
  y = (v.clientHeight - 662 * scale) / 2 + 38 * scale;
  transform();
}
function zoom(
  f,
  a = $("view").clientWidth / 2,
  b = $("view").clientHeight / 2,
) {
  let k = Math.max(0.15, Math.min(2.4, scale * f));
  x = a - ((a - x) * k) / scale;
  y = b - ((b - y) * k) / scale;
  scale = k;
  transform();
}
function graph() {
  const world = $("nodes"),
    lines = $("edges");
  for (let [a, b] of edges) {
    let [ax, ay] = pos[a],
      [bx, by] = pos[b];
    ax += 172;
    ay += 38;
    by += 38;
    let mid = (ax + bx) / 2,
      p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute(
      "d",
      "M" +
        ax +
        " " +
        ay +
        " C" +
        mid +
        " " +
        ay +
        " " +
        mid +
        " " +
        by +
        " " +
        bx +
        " " +
        by,
    );
    p.dataset.pair = a + "," + b;
    lines.append(p);
  }
  for (let p of parts.values()) {
    let [a, b] = pos[p.n],
      e = btn("", () => selectPart(p.n), "node");
    e.style.left = a + "px";
    e.style.top = b + "px";
    e.dataset.part = p.n;
    e.append(
      elt("small", "", partLabel(p)),
      elt("span", "", partShort[p.n]),
    );
    world.append(e);
  }
}
let detail = false;
function leaveDetail() {
  if (!detail) return;
  detail = false;
  $("nodes")
    .querySelectorAll(".chapterNode,.backNode")
    .forEach((e) => e.remove());
  $("edges")
    .querySelectorAll(".chapterWire")
    .forEach((e) => e.remove());
  for (let e of document.querySelectorAll(".node,#edges path"))
    e.style.display = "";
}
function chaptersOnMap(n) {
  leaveDetail();
  detail = true;
  let group = parts.get(n),
    N = group.chapters.length;
  for (let e of document.querySelectorAll(".node,#edges path"))
    e.style.display = "none";
  let back = btn(
    "",
    () => {
      leaveDetail();
      selectPart(n, true);
    },
    "node backNode sel",
  );
  back.append(
    elt("small", "", "Back to subject map ←"),
    elt("span", "", partShort[n]),
  );
  back.style.cssText = "left:0;top:90px";
  $("nodes").append(back);
  group.chapters.forEach((k, i) => {
    let c = chs.get(k),
      xx = 222 + Math.floor(i / 4) * 215,
      yy = (i % 4) * 100;
    let e = btn("", () => openChapter(k), "node chapterNode");
    e.dataset.chapter = k;
    e.style.left = xx + "px";
    e.style.top = yy + "px";
    e.append(
      elt("small", "", chapterLabel(c) + " · " + c.pages + " pp."),
      elt("span", "", c.title),
    );
    $("nodes").append(e);
    let path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("class", "active chapterWire");
    path.setAttribute(
      "d",
      "M172 128 C195 128 195 " + (yy + 38) + " " + xx + " " + (yy + 38),
    );
    $("edges").append(path);
  });
  let v = $("view"),
    width = 222 + Math.ceil(N / 4) * 215,
    height = Math.max(220, Math.min(4, N) * 100);
  scale = Math.min(
    1.14,
    (v.clientWidth - 34) / width,
    (v.clientHeight - 100) / height,
  );
  x = (v.clientWidth - width * scale) / 2;
  y = (v.clientHeight - height * scale) / 2 + 8;
  transform();
}
function selectPart(n, recenter = false) {
  leaveDetail();
  if (!parts.has(n)) n = 1;
  part = n;
  const p = parts.get(n),
    panel = $("partPanel");
  panel.replaceChildren(
    elt("div", "overline", partLabel(p)),
    elt("h2", "", partShort[n]),
    elt(
      "span",
      "meta",
      p.chapters.length +
        " sections of the book · " +
        p.chapters.reduce((s, k) => s + chs.get(k).pages, 0) +
        " pages",
    ),
  );
  if (desc[n]) panel.append(elt("p", "rec", desc[n]));
  if (labs[n]) {
    let l = elt("a", "labLink", "Try: " + labs[n][0] + " ↗");
    l.href = "studies.html#" + labs[n][1];
    panel.append(l);
  }
  if (n === 3) {
    let a = elt("a", "labLink", "Read §8.1 in reflowable HTML ↗");
    a.href = "compactness.html";
    panel.append(a);
  }
  panel.append(
    btn("Explore chapter map →", () => chaptersOnMap(n), "detailBtn"),
  );
  panel.append(elt("hr"), elt("div", "sectionLabel", "Read a chapter"));
  for (let k of p.chapters) {
    let c = chs.get(k);
    panel.append(
      item(chapterNum(c), c.title, () => openChapter(k)),
    );
  }
  let near = edges
    .filter((a) => a.includes(n))
    .map((a) => (a[0] === n ? a[1] : a[0]));
  if (near.length) {
    panel.append(elt("div", "sectionLabel", "Connected subjects"));
    for (let j of near)
      panel.append(btn(partShort[j], () => selectPart(j, true), "related"));
  }
  document.querySelectorAll(".node").forEach((e) => {
    let sel = +e.dataset.part === n;
    e.classList.toggle("sel", sel);
    e.setAttribute("aria-pressed", sel);
  });
  document
    .querySelectorAll("#edges path")
    .forEach((e) =>
      e.classList.toggle(
        "active",
        e.dataset.pair.split(",").includes(String(n)),
      ),
    );
  if (recenter) frame(n);
  if (!$("home").hidden) history.replaceState(null, "", "#map=" + n);
}
graph();
$("fit").onclick = () => (detail ? chaptersOnMap(part) : fit());
$("homePos").onclick = () => {
  leaveDetail();
  frame(part);
};
$("less").onclick = () => zoom(1 / 1.2);
$("more").onclick = () => zoom(1.2);
$("overview").onclick = () => (location.href = "about.html");
const v = $("view"),
  touches = new Map();
let lastDist = 0,
  dragged = false,
  from = null;
v.onpointerdown = (e) => {
  touches.set(e.pointerId, [e.clientX, e.clientY]);
  if (touches.size === 1) {
    dragged = false;
    from = [e.clientX, e.clientY];
  }
  if (e.target === v || !e.target.closest("button"))
    v.setPointerCapture(e.pointerId);
};
v.onpointermove = (e) => {
  if (!touches.has(e.pointerId)) return;
  let [lx, ly] = touches.get(e.pointerId);
  touches.set(e.pointerId, [e.clientX, e.clientY]);
  if (touches.size === 2) {
    dragged = true;
    let [a, b] = Array.from(touches.values()),
      dist = Math.hypot(a[0] - b[0], a[1] - b[1]),
      r = v.getBoundingClientRect();
    if (lastDist)
      zoom(
        dist / lastDist,
        (a[0] + b[0]) / 2 - r.left,
        (a[1] + b[1]) / 2 - r.top,
      );
    lastDist = dist;
  } else if (
    dragged ||
    Math.hypot(e.clientX - from[0], e.clientY - from[1]) > 4
  ) {
    dragged = true;
    x += e.clientX - lx;
    y += e.clientY - ly;
    transform();
    v.classList.add("drag");
    if (!v.hasPointerCapture(e.pointerId)) v.setPointerCapture(e.pointerId);
  }
};
v.onpointerup = v.onpointercancel = (e) => {
  touches.delete(e.pointerId);
  lastDist = 0;
  v.classList.remove("drag");
};
v.addEventListener(
  "click",
  (e) => {
    if (dragged) {
      e.preventDefault();
      e.stopPropagation();
      dragged = false;
    }
  },
  true,
);
v.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    let r = v.getBoundingClientRect();
    zoom(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top);
  },
  { passive: false },
);
v.onkeydown = (e) => {
  let move = {
    ArrowLeft: [64, 0],
    ArrowRight: [-64, 0],
    ArrowUp: [0, 64],
    ArrowDown: [0, -64],
  }[e.key];
  if (move) {
    e.preventDefault();
    x += move[0];
    y += move[1];
    transform();
  } else if (e.key === "+") zoom(1.2);
  else if (e.key === "-") zoom(1 / 1.2);
  else if (e.key === "Home") {
    e.preventDefault();
    frame(part);
  }
};
function activate(s) {
  for (let id of ["home", "indexView", "desk", "reader"])
    $(id).hidden = id !== s;
  for (let [id, key] of [
    ["mapTab", "home"],
    ["listTab", "indexView"],
    ["deskTab", "desk"],
  ])
    $(id).classList.toggle("active", key === s);
  if (s !== "reader")
    lastView = s === "home" ? "map=" + part : s === "desk" ? "desk" : "index";
}
function renderIndex() {
  let q = $("filter").value.trim().toLowerCase(),
    box = $("indexItems");
  box.replaceChildren();
  for (let p of parts.values()) {
    let g = elt("div", "group"),
      any = false;
    g.append(elt("div", "overline", partLabel(p)), elt("h3", "", p.title));
    for (let k of p.chapters) {
      let c = chs.get(k),
        sec = c.sections.find((s) => s.title.toLowerCase().includes(q)),
        match = !q || [p.title, c.title].join(" ").toLowerCase().includes(q);
      if (match || sec) {
        any = true;
        g.append(
          item(chapterNum(c), match ? c.title : c.title + " › " + sec.title, () =>
            openChapter(k, match ? undefined : sec.page),
          ),
        );
      }
    }
    if (any) box.append(g);
  }
  if (!box.children.length)
    box.append(elt("div", "empty", "No matches. Try a different title."));
}
$("filter").oninput = renderIndex;
let searchRows = [];
for (let c of chs.values()) {
  searchRows.push([c.n, c.title, 1, parts.get(c.part).title]);
  for (let s of c.sections) searchRows.push([c.n, s.title, s.page, c.title]);
}
function search() {
  let words = $("q").value.trim().toLowerCase().split(/\s+/).filter(Boolean),
    out = $("results");
  out.replaceChildren();
  if (!words.length) {
    out.append(elt("div", "empty", "Try “compactness”, “dual”, or “Riemann”."));
    return;
  }
  let rows = searchRows
    .map((r) => [
      r,
      words.reduce(
        (s, w) =>
          s +
          (r[1].toLowerCase().includes(w)
            ? 3
            : r[3].toLowerCase().includes(w)
              ? 1
              : -100),
        0,
      ),
    ])
    .filter((a) => a[1] > 0)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 50);
  for (let [r] of rows)
    out.append(
      item(chapterNum(chs.get(r[0])), r[1] + " · " + r[3], () => {
        $("finder").close();
        openChapter(r[0], r[2]);
      }),
    );
  if (!rows.length)
    out.append(elt("div", "empty", "No chapter or section matches."));
}
$("search").onclick = () => {
  $("finder").showModal();
  $("q").value = "";
  search();
  $("q").focus();
};
$("q").oninput = search;
$("q").onkeydown = (e) => {
  if (e.key === "Enter") $("results").querySelector("button")?.click();
};
function noteList() {
  let box = $("deskItems");
  box.replaceChildren();
  const ids = [
    ...new Set([
      ...Object.keys(st.progress).map(Number),
      ...st.marks,
      ...Object.keys(st.notes).map((k) => +k.split(":")[0]),
    ]),
  ]
    .filter((n) => chs.has(n))
    .sort((a, b) => (st.progress[b]?.at || 0) - (st.progress[a]?.at || 0));
  if (!ids.length) {
    box.append(
      elt(
        "p",
        "empty",
        "Open a chapter to start your notebook. Reading positions are saved as you turn the page.",
      ),
    );
    return;
  }
  for (let n of ids) {
    let c = chs.get(n),
      g = elt("div", "group");
    g.append(
      elt(
        "div",
        "overline",
        (st.marks.includes(n) ? "Bookmarked · " : "") + chapterLabel(c),
      ),
      item("", c.title, () => openChapter(n), "↗"),
      elt(
        "small",
        "",
        "Last read: page " + (st.progress[n]?.p || 1) + " of " + c.pages,
      ),
    );
    const previous = st.progress[n]?.previousPage;
    if (Number.isInteger(previous) && movedStarts.has(n + ":" + previous))
      g.append(item("", "Original page " + previous + " · before reflow", () => openChapter(n, previous), "↗"));
    for (let [key, val] of Object.entries(st.notes)) {
      let [cn, p] = key.split(":").map(Number);
      if (cn === n) {
        g.append(
          item(
            "p." + p,
            val.slice(0, 180),
            () => {
              openChapter(n, p);
              $("margin").hidden = false;
              $("toggleNotes").setAttribute("aria-expanded", "true");
            },
            "↗",
          ),
        );
      }
    }
    box.append(g);
  }
}
$("export").onclick = () => {
  let url = URL.createObjectURL(
      new Blob([JSON.stringify(st, null, 2)], { type: "application/json" }),
    ),
    a = elt("a");
  a.href = url;
  a.download = "napkin-notebook.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
};
$("import").onchange = async (e) => {
  try {
    let f = e.target.files[0];
    if (!f) return;
    if (f.size > 4000000) throw Error();
    let d = JSON.parse(await f.text());
    if (
      d.v !== 1 ||
      !Array.isArray(d.marks) ||
      typeof d.notes !== "object" ||
      !d.notes ||
      typeof d.progress !== "object" ||
      !d.progress
    )
      throw Error();
    migratePrint(d);
    let chk = (n, p) =>
      chs.has(n) && Number.isInteger(p) && p >= 1 && p <= chs.get(n).pages;
    const next = JSON.parse(JSON.stringify(st));
    for (let n of d.marks)
      if (chs.has(n) && !next.marks.includes(n)) next.marks.push(n);
    for (let [k, val] of Object.entries(d.notes)) {
      let [n, p] = k.split(":").map(Number);
      if (chk(n, p) && typeof val === "string" && val.length <= 100000) {
        let old = next.notes[k];
        next.notes[k] = old && old !== val ? old + "\n\n" + val : val;
      }
    }
    for (let [k, val] of Object.entries(d.progress))
      if (
        val &&
        chk(+k, val.p) &&
        Number.isFinite(val.at) &&
        (!next.progress[k] || val.at > next.progress[k].at)
      )
        next.progress[k] = { p: val.p, at: val.at, previousPage: val.previousPage };
    st = next;
    save();
    noteList();
    toast("Notebook imported");
  } catch {
    toast("Not a valid Napkin notebook. Existing notes were kept.");
  }
  e.target.value = "";
};
function openChapter(n, page) {
  const c = chs.get(n);
  if (!c) return;
  let p = Math.max(
    1,
    Math.min(c.pages, Math.floor(Number(page ?? st.progress[n]?.p ?? 1) || 1)),
  );
  location.hash = "c=" + n + "&p=" + p;
}
function syncNote() {
  if (!current) return;
  let key = current.n + ":" + pg;
  $("note").value = st.notes[key] || "";
  $("noteNum").textContent = current.pageLabels[pg-1];
  $("writeState").textContent = "";
  const oldPage = pg + 1;
  if (movedStarts.has(current.n + ":" + oldPage) && st.notes[current.n + ":" + oldPage])
    $("writeState").append(item("", "Note on original page " + oldPage, () => openChapter(current.n, oldPage), "↗"));
}
$("note").oninput = () => {
  if (!current) return;
  let k = current.n + ":" + pg,
    t = $("note").value;
  if (t) st.notes[k] = t;
  else delete st.notes[k];
  save();
  $("writeState").textContent = saveBroken
    ? "Not saved · export a backup"
    : "Saved on this device";
};
$("toggleNotes").onclick = () => {
  let el = $("margin");
  el.hidden = !el.hidden;
  $("toggleNotes").setAttribute("aria-expanded", String(!el.hidden));
  schedulePaint();
  if (!el.hidden && innerWidth <= 780) el.scrollIntoView({ block: "start" });
};
$("mark").onclick = () => {
  let i = st.marks.indexOf(current.n);
  if (i < 0) st.marks.push(current.n);
  else st.marks.splice(i, 1);
  save();
  bookmark();
};
function bookmark() {
  let b = st.marks.includes(current.n);
  $("mark").textContent = b ? "★ Saved" : "☆ Save";
  $("mark").setAttribute("aria-pressed", String(b));
}
const pdfUrl = c => c.file + "?v=" + c.sha256.slice(0,16);
const sw =
  "serviceWorker" in navigator && isSecureContext
    ? navigator.serviceWorker.register("sw.js?v=semantic-1").catch(() => null)
    : null;
$("cache").onclick = async () => {
  if (!current) return;
  let c = current;
  try {
    if (!sw || !(await sw)) throw Error();
    await navigator.serviceWorker.ready;
    let ca = await caches.open("napkin-saved-complete-v2");
    if (await ca.match(pdfUrl(c))) {
      await ca.delete(pdfUrl(c));
      toast("Offline copy removed");
    } else {
      await ca.add(pdfUrl(c));
      toast("Chapter available offline");
    }
    if (c === current) await cacheLabel();
  } catch {
    toast("Offline storage is unavailable in this browser.");
  }
};
async function cacheLabel() {
  let el = $("cache");
  el.textContent = "Save offline";
  let c = current;
  if (!("caches" in window) || !sw) {
    el.disabled = true;
    return;
  }
  el.disabled = false;
  try {
    let hit = await (await caches.open("napkin-saved-complete-v2")).match(pdfUrl(c));
    if (c === current && hit) el.textContent = "Remove offline";
  } catch {
    el.disabled = true;
  }
}
let pdfjs = null;
async function paint() {
  if ($("reader").hidden || !current) return;
  let c = current,
    n = pg,
    rev = ++renderRev;
  renderTask?.cancel();
  $("status").textContent = "Loading page…";
  try {
    if (!pdfjs) {
      pdfjs = await import("./vendor/pdf.min.mjs");
      pdfjs.GlobalWorkerOptions.workerSrc = new URL(
        "vendor/pdf.worker.min.mjs",
        location.href,
      ).href;
    }
    if (docN !== c.n) {
      let candidate = await pdfjs.getDocument({
        url: pdfUrl(c),
        isEvalSupported: false,
        useSystemFonts: true,
      }).promise;
      if (rev !== renderRev) {
        await candidate.destroy();
        return;
      }
      let old = doc;
      doc = candidate;
      docN = c.n;
      if (old) await old.destroy();
    }
    let page = await doc.getPage(n);
    if (rev !== renderRev) return;
    let raw = page.getViewport({ scale: 1 }),
      width =
        Math.min(1040, Math.max(240, $("paperScroll").clientWidth - 24)) *
        readZoom,
      vp = page.getViewport({ scale: width / raw.width });
    let dpr = Math.min(devicePixelRatio || 1, 2),
      cn = elt("canvas");
    cn.id = "pageCanvas";
    cn.setAttribute("aria-label", "Typeset page " + n);
    cn.width = Math.floor(vp.width * dpr);
    cn.height = Math.floor(vp.height * dpr);
    cn.style.width = vp.width + "px";
    cn.style.height = vp.height + "px";
    $("pageCanvas").replaceWith(cn);
    $("paper").style.width = vp.width + "px";
    $("paper").style.height = vp.height + "px";
    let layer = $("textLayer");
    layer.replaceChildren();
    layer.style.setProperty("--scale-factor", String(vp.scale));
    renderTask = page.render({
      canvasContext: cn.getContext("2d"),
      viewport: vp,
      transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : null,
    });
    await renderTask.promise;
    if (rev !== renderRev) return;
    let content = await page.getTextContent();
    if (rev !== renderRev) return;
    await new pdfjs.TextLayer({
      textContentSource: content,
      container: layer,
      viewport: vp,
    }).render();
    if (rev === renderRev) $("status").textContent = "";
  } catch (e) {
    if (e.name === "RenderingCancelledException" || rev !== renderRev) return;
    $("status").textContent =
      "This page could not be rendered here. Open the PDF above or retry online.";
    console.warn("Page rendering:", e.message);
  }
}
function schedulePaint() {
  clearTimeout(paintTimer);
  paintTimer = setTimeout(paint, 90);
}
async function read(c, p) {
  let changed = current?.n !== c.n;
  current = c;
  part = c.part;
  pg = p;
  activate("reader");
  $("rTitle").textContent = c.title;
  $("fluidReader").href = fluidReaderURL(c);
  $("rPart").textContent =
    partLabel(parts.get(c.part)) + " / " + chapterLabel(c);
  $("pageInput").value = p;
  $("pageInput").max = c.pages;
  $("pageCount").textContent = "/ " + c.pages + " · Book p. " + c.pageLabels[p-1];
  $("prev").disabled = p === 1;
  $("next").disabled = p >= c.pages;
  $("pdf").href = pdfUrl(c) + "#page=" + p;
  $("paperScroll").scrollTop = 0;
  if (changed) readZoom = 1;
  bookmark();
  syncNote();
  cacheLabel();
  const s = $("sections");
  s.replaceChildren();
  const work =
    c.n === 1
      ? ["Triangle symmetries", "studies.html#symmetry"]
      : c.n === 2
        ? ["Three shapes of distance", "studies.html#distance"]
        : c.n === 12
          ? ["Area is a determinant", "studies.html#linear"]
          : null;
  if (work) {
    let a = elt("a", "labLink", work[0] + " ↗");
    a.href = work[1];
    s.append(a);
  }
  if (c.n === 8) {
    let a = elt("a", "labLink", "Read §8.1 in reflowable HTML ↗");
    a.href = "compactness.html";
    s.append(a);
  }
  for (let z of c.sections)
    s.append(item(z.page, z.title, () => openChapter(c.n, z.page), "↗"));
  const previousPage = st.progress[c.n]?.previousPage;
  st.progress[c.n] = { p, at: Date.now(), previousPage };
  save();
  schedulePaint();
}
$("prev").onclick = () => openChapter(current.n, pg - 1);
$("next").onclick = () => openChapter(current.n, pg + 1);
$("pageInput").onchange = (e) => openChapter(current.n, e.target.value);
$("small").onclick = () => {
  readZoom = Math.max(0.65, readZoom - 0.15);
  schedulePaint();
};
$("big").onclick = () => {
  readZoom = Math.min(2, readZoom + 0.15);
  schedulePaint();
};
$("back").onclick = () => (location.hash = lastView);
$("mapTab").onclick = () => (location.hash = "map=" + part);
$("listTab").onclick = () => (location.hash = "index");
$("deskTab").onclick = () => (location.hash = "desk");
function route() {
  const h = location.hash.slice(1),
    q = new URLSearchParams(h);
  if (q.has("c") && chs.has(+q.get("c"))) {
    let c = chs.get(+q.get("c")),
      p = parseInt(q.get("p"), 10) || 1;
    read(c, Math.min(c.pages, Math.max(1, p)));
    return;
  }
  if (h === "desk") {
    activate("desk");
    noteList();
  } else if (h === "index") {
    activate("indexView");
    renderIndex();
  } else {
    activate("home");
    let wanted = q.has("map") ? +q.get("map") : part;
    selectPart(parts.has(wanted) ? wanted : 1);
    if (!positioned) frame(part, true);
  }
}
addEventListener("hashchange", route);
addEventListener("resize", () => {
  if (!$("reader").hidden) schedulePaint();
});
addEventListener("keydown", (e) => {
  if (
    ["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName) ||
    e.ctrlKey ||
    e.metaKey ||
    e.altKey
  )
    return;
  if (e.key === "/") {
    e.preventDefault();
    $("search").click();
  }
  if (!$("reader").hidden && !$("finder").open) {
    if (e.key === "ArrowRight") $("next").click();
    if (e.key === "ArrowLeft") $("prev").click();
  }
});
route();
