const $ = (x) => document.getElementById(x),
  plane = $("plane"),
  view = $("canvas"),
  status = $("where"),
  cat = await fetch("catalog.json?v=semantic-1").then((r) => r.json()),
  report = await fetch("semantic/report.json?v=semantic-1").then((r) =>
    r.json(),
  ),
  anchors = await fetch("semantic/anchor-index.json?v=semantic-1").then((r) =>
    r.json(),
  );
const chs = new Map(cat.chapters.map((c) => [c.n, c])),
  titles = new Map(
    [...report.chapters, ...(report.generatedModules || [])].map((c) => [
      c.n,
      c,
    ]),
  ),
  parts = cat.parts,
  boards = new Map(),
  clusters = new Map(),
  layout = new Map(),
  regions = [];
const cacheName = "napkin-semantic-v1";
const sw =
  "serviceWorker" in navigator && isSecureContext
    ? navigator.serviceWorker.register("sw.js?v=semantic-1").catch(() => null)
    : null;
let offlineBusy = false;
async function offline(n, btn) {
  if (offlineBusy) return;
  offlineBusy = true;
  try {
    if (!sw || !(await sw)) throw Error("Storage unavailable");
    await navigator.serviceWorker.ready;
    let cache = await caches.open(cacheName),
      path = "semantic/ch-" + n + ".fragment.html?v=semantic-1",
      r = await fetch(path);
    if (!r.ok) throw Error();
    let html = await r.clone().text(),
      tmp = document.createElement("template");
    tmp.innerHTML = html;
    let assets = Array.from(
      new Set(
        Array.from(tmp.content.querySelectorAll("img[src]"))
          .map((i) => i.getAttribute("src"))
          .filter((x) => x.startsWith("figures/"))
          .map((x) => "semantic/" + x),
      ),
    );
    await cache.put(path, r);
    for (let i = 0; i < assets.length; i += 4)
      await cache.addAll(assets.slice(i, i + 4));
    btn.textContent = "Chapter saved offline";
  } catch {
    btn.textContent = "Offline save unavailable";
  } finally {
    offlineBusy = false;
  }
}
try {
  document.documentElement.dataset.dark =
    localStorage.getItem("napkin-theme") ||
    (matchMedia("(prefers-color-scheme:dark)").matches ? "true" : "false");
} catch {}
$("themeBtn").onclick = () => {
  let d = String(document.documentElement.dataset.dark !== "true");
  document.documentElement.dataset.dark = d;
  try {
    localStorage.setItem("napkin-theme", d);
  } catch {}
};
function node(t, cls, text) {
  let e = document.createElement(t);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function button(label, action) {
  let e = node("button", "", label);
  e.onclick = action;
  return e;
}
let x = 0,
  y = 0,
  z = 1,
  active = null,
  bounds = { width: 2360, height: 2520 },
  gesture = null,
  travel = false;
let lazyFrame = 0,
  loadingCount = 0;
const pad = 40;
const cardWidth = () => Math.max(300, Math.min(740, view.clientWidth - 34));
const spacing = () => cardWidth() + 50;
function place(e, a, b) {
  e.style.left = a + "px";
  e.style.top = b + "px";
  plane.append(e);
}
function transform() {
  plane.style.transform = "translate(" + x + "px," + y + "px) scale(" + z + ")";
  plane.dataset.overview = String(z < 0.42);
  $("zoomLabel").textContent = Math.round(z * 100) + "%";
  view.style.backgroundPosition = x + "px " + y + "px";
  view.style.backgroundSize = 22 * z + "px " + 22 * z + "px";
  plane.style.setProperty("--world-scale", String(z));
  plane.dataset.level = z < 0.11 ? "book" : z < 0.38 ? "chapter" : "reading";
  if (!lazyFrame) lazyFrame = requestAnimationFrame(loadVisible);
}
function fly(a, b, w = 740, h = 900, wide = false) {
  const W = view.clientWidth,
    H = view.clientHeight;
  z = Math.max(
    0.012,
    Math.min(1.08, (W - pad) / w, wide ? (H - pad) / h : 1.08),
  );
  x = (W - w * z) / 2 - a * z;
  y = pad - b * z;
  transform();
}
function overview() {
  active = null;
  status.textContent = "Complete book · 95 numbered chapters";
  fly(0, 0, bounds.width, bounds.height, true);
}
function zoom(f, ax = view.clientWidth / 2, ay = view.clientHeight / 2) {
  let n = Math.max(0.012, Math.min(2.1, z * f));
  x = ax - ((ax - x) * n) / z;
  y = ay - ((ay - y) * n) / z;
  z = n;
  transform();
}
const slots = 4,
  regionW = 3 * spacing() + 120,
  chapterSpan = regionW + 120;
let rowY = 0,
  rowHeight = 0;
for (let i = 0; i < parts.length; i++) {
  const p = parts[i],
    members = p.chapters.filter((n) => chs.has(n));
  if (!members.length) continue;
  if (i && i % slots === 0) {
    rowY += rowHeight + 420;
    rowHeight = 0;
  }
  const px = (i % slots) * (chapterSpan * 2 + 260),
    py = rowY;
  const region = node("section", "part-outline");
  region.style.width = chapterSpan * 2 + 100 + "px";
  const mark = node("h2", "region-title", p.title);
  region.append(mark);
  mark.onclick = () =>
    fly(
      px,
      py,
      chapterSpan * 2 + 100,
      parseFloat(region.style.height) || 3000,
      true,
    );
  place(region, px, py);
  const board = node("section", "subject-board");
  board.append(
    node("div", "overline", p.roman ? "PART " + p.roman : "FRONT MATTER"),
    node("h2", "", p.title),
  );
  let colY = [py + 280, py + 280];
  for (const n of members) {
    const c = chs.get(n),
      col = colY[0] <= colY[1] ? 0 : 1,
      ax = px + 55 + col * chapterSpan,
      ay = colY[col];
    const heading = node("article", "chapter-board chapter-preview");
    heading.style.width = cardWidth() + "px";
    heading.append(
      node("small", "", n < 100 ? "CHAPTER " + n : "SUPPLEMENT"),
      node("h2", "", c.title),
      button("Read here →", () => open(n)),
    );
    place(heading, ax, ay);
    const titles = [
      "Opening",
      ...c.sections.filter((q) => q.level === 1).map((q) => q.title),
    ];
    const skeletons = [];
    for (let j = 0; j < titles.length; j++) {
      let a = ax + (j % 3) * spacing(),
        b = ay + 185 + Math.floor(j / 3) * 930;
      let t = node("article", "module-card skeleton");
      t.style.width = cardWidth() + "px";
      t.dataset.chapter = n;
      t.dataset.section = j;
      t.append(
        node("small", "", c.title),
        node("h2", "", titles[j]),
        button("Read module →", () => open(n, "module-" + j)),
      );
      place(t, a, b);
      skeletons.push(t);
    }
    const height = 260 + Math.max(1, Math.ceil(titles.length / 3)) * 930;
    colY[col] += height + 110;
    layout.set(n, {
      ax,
      ay,
      width: regionW,
      height,
      skeletons,
      heading,
      loading: false,
    });
    const b = button((n < 100 ? n + " · " : "") + c.title, () => open(n));
    board.append(b);
  }
  region.style.height = Math.max(...colY) - py + 130 + "px";
  rowHeight = Math.max(rowHeight, Math.max(...colY) - py + 130);
  place(board, px + 55, py + 15);
  boards.set(p.n, [px, py, region]);
  regions.push(region);
}
bounds = {
  width: slots * (chapterSpan * 2 + 260),
  height: rowY + rowHeight + 130,
};
async function loadVisible() {
  lazyFrame = 0;
  if (z < 0.42 || loadingCount >= 2) return;
  const right = (view.clientWidth - x) / z,
    bottom = (view.clientHeight - y) / z,
    left = -x / z,
    top = -y / z;
  for (const [n, q] of layout) {
    if (loadingCount >= 2) break;
    if (
      q.loading ||
      clusters.has(n) ||
      q.ax > right + 100 ||
      q.ay > bottom + 100 ||
      q.ax + q.width < left - 100 ||
      q.ay + q.height < top - 100
    )
      continue;
    loadingCount++;
    q.loading = true;
    materialize(n)
      .catch(() => {
        q.loading = false;
      })
      .finally(() => {
        loadingCount--;
        if (!lazyFrame) lazyFrame = requestAnimationFrame(loadVisible);
      });
  }
}
$("reportNote").textContent =
  report.chaptersParsed +
  "/" +
  report.chaptersRequested +
  " chapters · 1,056 original book pages";
const storeKey = "napkin-atlas-notebook-v1";
function state() {
  try {
    let s = JSON.parse(localStorage.getItem(storeKey));
    if (s?.v === 1) return s;
  } catch {}
  return { v: 1, marks: [], progress: {}, notes: {} };
}
function persist(s) {
  try {
    localStorage.setItem(storeKey, JSON.stringify(s));
    return true;
  } catch {
    return false;
  }
}
function notesBox(c, g) {
  const wrapper = node("details", "notebox"),
    summ = node(
      "summary",
      "",
      "Private page note · " + c.pageLabels[g.page - 1],
    );
  wrapper.append(summ);
  let t = node("textarea");
  t.placeholder = "A question or a proof idea…";
  let key = c.n + ":" + g.page;
  t.value = state().notes[key] || "";
  let status = node("small", "", "Saved locally in your existing notebook");
  t.oninput = () => {
    const s = state();
    if (t.value) s.notes[key] = t.value;
    else delete s.notes[key];
    status.textContent = persist(s)
      ? "Saved on this device"
      : "Storage unavailable; copy this note before leaving";
  };
  wrapper.append(t, status);
  return wrapper;
}
function relFragment(html, c) {
  const t = document.createElement("template");
  t.innerHTML = html;
  for (const img of t.content.querySelectorAll("img[src]"))
    if (img.getAttribute("src").startsWith("figures/"))
      img.setAttribute("src", "semantic/" + img.getAttribute("src"));
  for (const a of t.content.querySelectorAll("a[href]")) {
    let s = a.getAttribute("href");
    if (s.startsWith("../#c=")) a.href = "reader.html" + s.slice(3);
    else if (s.startsWith("../books/")) a.href = s.slice(3);
    else if (s.startsWith("?part="))
      a.addEventListener("click", (e) => {
        e.preventDefault();
        const n = +new URL(a.href).searchParams.get("part");
        const b = boards.get(n);
        if (b) {
          status.textContent = "Part " + parts.find((p) => p.n === n).roman;
          fly(b[0], b[1], b[2].offsetWidth, b[2].offsetHeight, true);
        }
      });
    else if (s.startsWith("?chapter="))
      a.addEventListener("click", (e) => {
        e.preventDefault();
        const u = new URL(a.href);
        open(
          +u.searchParams.get("chapter"),
          decodeURIComponent(u.hash.slice(1)),
        );
      });
  }
  for (const e of t.content.querySelectorAll("[id]")) {
    e.dataset.sourceId = e.id;
    e.id = "n" + c.n + "-" + e.id;
  }
  return t.content;
}
async function materialize(n) {
  const c = chs.get(n);
  if (!c) return null;
  if (!clusters.has(n)) {
    // A dedicated area of the same plane, retaining every other opened chapter.
    const loc = layout.get(n);
    if (!loc) return null;
    let { ax, ay } = loc;
    const head = node("article", "chapter-board");
    head.style.width = cardWidth() + "px";
    loc.heading.remove();
    for (const e of loc.skeletons) e.remove();
    head.append(
      node("div", "overline", parts.find((p) => p.n === c.part)?.title || ""),
      node("h2", "", (n < 100 ? n + ". " : "") + c.title),
      button("Back to the book", overview),
      document.createTextNode(" "),
    );
    const pub = node("a", "", "Authoritative PDF ↗");
    pub.href = "reader.html#c=" + n + "&p=1";
    head.append(pub, document.createTextNode(" "));
    let cacheBtn = button("Save chapter offline", () => offline(n, cacheBtn));
    head.append(cacheBtn);
    place(head, ax, ay);
    let t = titles.get(n),
      record = { head, ax, ay, tiles: [], shown: new Map() };
    let done;
    record.ready = new Promise((resolve) => (done = resolve));
    clusters.set(n, record);
    if (["parsed", "generated"].includes(t?.status)) {
      let raw = await fetch(
          "semantic/ch-" + n + ".fragment.html?v=semantic-1",
        ).then((r) => {
          if (!r.ok) throw Error("chapter");
          return r.text();
        }),
        frag = relFragment(raw, c),
        section = { title: "Opening", id: "", nodes: [], page: 1 };
      const groups = [];
      for (const el of [...frag.childNodes]) {
        if (el.nodeType === 1 && el.tagName === "H2") {
          if (section.nodes.some((e) => e.textContent.trim()))
            groups.push(section);
          section = {
            title: el.textContent,
            id: el.dataset.sourceId || "",
            nodes: [el],
            page:
              c.sections.find((s) => el.textContent.includes(s.title))?.page ||
              1,
          };
        } else if (el.nodeType !== 1 || el.tagName !== "H1")
          section.nodes.push(el);
      }
      groups.push(section);
      for (let i = 0; i < groups.length; i++) {
        const g = groups[i],
          tile = node("article", "module-card"),
          body = node("div", "body");
        tile.dataset.chapter = n;
        tile.dataset.section = i;
        let a = ax + (i % 3) * spacing(),
          b = ay + 185 + Math.floor(i / 3) * 930;
        tile.style.width = cardWidth() + "px";
        tile.append(
          node(
            "small",
            "",
            (n < 100 ? "CHAPTER " + n : "SUPPLEMENT") +
              " / MODULE " +
              String(i + 1).padStart(2, "0"),
          ),
          node("h2", "", g.title),
        );
        const controls = node("div", "section-tools"),
          focus = button("Focus", () => fly(a, b, cardWidth(), 900));
        controls.append(focus);
        const ref = node("a", "", "Original page ↗");
        ref.href = "reader.html#c=" + n + "&p=" + g.page;
        controls.append(ref);
        const link = button("Copy module link", () => {
          const l = g.id || "module-" + i;
          let u = new URL(location.href);
          u.searchParams.set("chapter", n);
          u.hash = l;
          navigator.clipboard?.writeText(u.href);
        });
        let off = button("Save chapter offline", () => offline(n, off));
        controls.append(link, off);
        tile.append(controls, notesBox(c, g));
        const content = g.nodes.filter(
          (el) => el.nodeType !== 1 || el.tagName !== "H2",
        );
        let h2 = g.nodes.find((el) => el.nodeType === 1 && el.tagName === "H2");
        if (h2?.dataset.sourceId) tile.dataset.sourceId = h2.dataset.sourceId;
        tile.id = "n" + n + "-module-" + i;
        body.append(...content);
        tile.append(body);
        place(tile, a, b);
        record.tiles.push({ a, b, tile });
        for (const q of [tile, ...tile.querySelectorAll("[data-source-id]")])
          if (q.dataset.sourceId)
            record.shown.set(q.dataset.sourceId, { a, b, tile, el: q });
        record.shown.set("module-" + i, { a, b, tile, el: tile });
      }
      head.append(
        node(
          "p",
          "meta",
          groups.length +
            " readable modules · " +
            t.mathML +
            " native MathML formulas.",
        ),
      );
    } else {
      head.append(
        node(
          "p",
          "",
          t?.error
            ? "Source conversion requires a correction: " +
                t.error.slice(0, 300)
            : "This chapter has no verified HTML conversion in the current build. Use the original PDF.",
        ),
      );
    }
    done(record);
  }
  return clusters.get(n)?.ready;
}
async function open(n, label = null) {
  const c = chs.get(n);
  if (!c) return;
  active = n;
  status.textContent = (n < 100 ? "Chapter " + n + " · " : "") + c.title;
  let r = await materialize(n);
  if (!r) return;
  let target = r.shown.get(label);
  const noteState = state();
  const section = target ? Number(target.tile.dataset.section) : 0;
  const bookPage = target ? c.sections[Math.max(0, section - 1)]?.page : 1;
  noteState.progress[n] = { p: bookPage || 1, at: Date.now() };
  persist(noteState);
  if (target) {
    fly(target.a, target.b, target.tile.offsetWidth, 900);
    for (let e of document.querySelectorAll(".at-anchor"))
      e.classList.remove("at-anchor");
    const emphasis = target.el.closest(".statement") || target.el;
    emphasis.classList.add("at-anchor");
    emphasis.dataset.targetLabel = label;
    const body = emphasis.closest(".body");
    if (body && emphasis !== body) {
      body.scrollTop = emphasis.offsetTop - body.offsetTop - 20;
    }
    for (let e = target.el; e && e !== target.tile; e = e.parentElement)
      if (e.tagName === "DETAILS") e.open = true;
  } else if (r.tiles.length)
    fly(r.tiles[0].a, r.tiles[0].b, r.tiles[0].tile.offsetWidth, 900);
  else fly(r.ax, r.ay, 800, 150);
  let u = new URL(location.href);
  u.searchParams.set("chapter", n);
  u.hash = label || "";
  history.replaceState(null, "", u);
}
$("all").onclick = () => {
  const u = new URL(location.href);
  u.search = "";
  u.hash = "";
  history.replaceState(null, "", u);
  overview();
};
$("chapter").onclick = () => (active === null ? overview() : open(active));
$("minus").onclick = () => zoom(1 / 1.2);
$("plus").onclick = () => zoom(1.2);
const points = new Map();
let pinchDist = 0;
view.addEventListener("pointerdown", (e) => {
  if (e.target.closest("button,a,input,textarea,summary,.body")) return;
  points.set(e.pointerId, [e.clientX, e.clientY]);
  travel = false;
  view.setPointerCapture(e.pointerId);
});
view.addEventListener("pointermove", (e) => {
  if (!points.has(e.pointerId)) return;
  const old = points.get(e.pointerId);
  points.set(e.pointerId, [e.clientX, e.clientY]);
  if (points.size === 2) {
    const [a, b] = Array.from(points.values()),
      dist = Math.hypot(a[0] - b[0], a[1] - b[1]),
      rect = view.getBoundingClientRect();
    if (pinchDist)
      zoom(
        dist / pinchDist,
        (a[0] + b[0]) / 2 - rect.left,
        (a[1] + b[1]) / 2 - rect.top,
      );
    pinchDist = dist;
  } else {
    x += e.clientX - old[0];
    y += e.clientY - old[1];
    transform();
  }
  travel = true;
  view.classList.add("drag");
});
for (let evt of ["pointerup", "pointercancel"])
  view.addEventListener(evt, (e) => {
    points.delete(e.pointerId);
    pinchDist = 0;
    view.classList.remove("drag");
  });
view.addEventListener(
  "wheel",
  (e) => {
    if (e.target.closest(".body") && !e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    const r = view.getBoundingClientRect();
    zoom(Math.exp(-e.deltaY * 0.0016), e.clientX - r.left, e.clientY - r.top);
  },
  { passive: false },
);
view.onkeydown = (e) => {
  const d = {
    ArrowLeft: [70, 0],
    ArrowRight: [-70, 0],
    ArrowUp: [0, 70],
    ArrowDown: [0, -70],
  }[e.key];
  if (d) {
    x += d[0];
    y += d[1];
    e.preventDefault();
    transform();
  } else if (e.key === "+") zoom(1.2);
  else if (e.key === "-") zoom(1 / 1.2);
};
const idx = [];
for (const c of chs.values()) {
  idx.push({ title: c.title, n: c.n, label: "" });
  for (const v of Object.values(anchors))
    if (v.chapter === c.n && v.title)
      idx.push({ title: v.title, n: c.n, label: v.label });
}
$("look").oninput = () => {
  const q = $("look").value.toLowerCase().trim(),
    out = $("searchMatches");
  out.replaceChildren();
  out.hidden = !q;
  if (!q) return;
  let hits = idx
    .filter((i) => (i.title + " " + i.label).toLowerCase().includes(q))
    .slice(0, 50);
  for (let h of hits)
    out.append(
      button(h.n + " / " + h.title, () => {
        out.hidden = true;
        $("look").value = "";
        open(h.n, h.label);
      }),
    );
  if (!hits.length)
    out.append(node("p", "", "No matching source chapter or anchor"));
};
$("look").onkeydown = (e) => {
  if (e.key === "Escape") $("searchMatches").hidden = true;
  if (e.key === "Enter") $("searchMatches").querySelector("button")?.click();
};
const n = new URLSearchParams(location.search).get("chapter");
if (n !== null) open(+n, decodeURIComponent(location.hash.slice(1)));
else overview();
