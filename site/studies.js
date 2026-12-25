const $ = (s) => document.getElementById(s),
  S = "http://www.w3.org/2000/svg",
  ink = "#285674",
  rust = "#9f5732";
try {
  document.documentElement.dataset.dark =
    localStorage.getItem("napkin-theme") ||
    (matchMedia("(prefers-color-scheme:dark)").matches ? "true" : "false");
} catch {}
const svg = (tag, att, txt) => {
  let n = document.createElementNS(S, tag);
  Object.entries(att).forEach(([k, v]) => n.setAttribute(k, v));
  if (txt) n.textContent = txt;
  $("plot").append(n);
  return n;
};
function line(x1, y1, x2, y2, color, w = 1) {
  return svg("line", { x1, y1, x2, y2, stroke: color, "stroke-width": w });
}
function label(x, y, text, c = "var(--fg)") {
  return svg(
    "text",
    {
      x,
      y,
      fill: c,
      "text-anchor": "middle",
      "font-family": "Georgia",
      "font-size": 15,
    },
    text,
  );
}
function grid() {
  for (let i = -160; i <= 160; i += 20) {
    line(i, -130, i, 130, "var(--ln)", 0.6);
    line(-160, i, 160, i, "var(--ln)", 0.6);
  }
  line(-166, 0, 166, 0, "var(--mut)");
  line(0, -135, 0, 135, "var(--mut)");
}
function button(title, f) {
  let b = document.createElement("button");
  b.textContent = title;
  b.onclick = f;
  $("act").append(b, document.createTextNode(" "));
}
function slider(name, min, max, step, value, draw) {
  let l = document.createElement("label"),
    i = document.createElement("input");
  i.type = "range";
  Object.assign(i, { min, max, step, value });
  l.append(name + " ", i);
  $("act").append(l);
  i.oninput = draw;
  return i;
}
function choose(key) {
  $("act").replaceChildren();
  $("plot").replaceChildren();
  let mode = key || "symmetry";
  if (mode === "distance") {
    setup(
      "Plate II · Metric spaces",
      "Three shapes of distance",
      "Which points lie within one radius of the origin? Keep the centre still and change your rule for measuring a step.",
      2,
    );
    let norm = "2",
      r;
    function draw() {
      let n = +r.value;
      $("plot").replaceChildren();
      grid();
      if (norm === "2")
        svg("circle", {
          cx: 0,
          cy: 0,
          r: n,
          stroke: ink,
          fill: ink,
          "fill-opacity": 0.18,
          "stroke-width": 3,
        });
      else if (norm === "1")
        svg("polygon", {
          points: "0," + n + " " + n + ",0 0," + -n + " " + -n + ",0",
          fill: ink,
          stroke: ink,
          "fill-opacity": 0.18,
          "stroke-width": 3,
        });
      else
        svg("rect", {
          x: -n,
          y: -n,
          width: 2 * n,
          height: 2 * n,
          fill: ink,
          stroke: ink,
          "fill-opacity": 0.18,
          "stroke-width": 3,
        });
      let dist = norm === "2" ? Math.hypot(60, 40) : norm === "1" ? 100 : 60;
      svg("circle", { cx: 60, cy: -40, r: 4, fill: rust });
      label(93, -48, "(3, 2)");
      $("out").textContent =
        "Distance from (0, 0) to (3, 2): " +
        (dist / 20).toFixed(2) +
        ". Radius " +
        (n / 20).toFixed(2) +
        ": the point is " +
        (dist <= n ? "inside or on the ball." : "outside the ball.");
    }
    for (let [n, t] of [
      ["1", "Manhattan"],
      ["2", "Euclidean"],
      ["∞", "Maximum"],
    ])
      button(t, () => {
        norm = n;
        draw();
      });
    r = slider("Radius", 20, 115, 1, 64, draw);
    draw();
  } else if (mode === "linear") {
    setup(
      "Plate III · Linear algebra",
      "Area is a determinant",
      "The columns of a matrix tell you where the two unit vectors land. Change the second column and compare the signed area.",
      12,
    );
    let b, d;
    function draw() {
      let y = +d.value,
        z = +b.value;
      $("plot").replaceChildren();
      grid();
      svg("polygon", {
        points:
          "0,0 48,-12 " +
          (48 + z * 40) +
          "," +
          (-12 - y * 40) +
          " " +
          z * 40 +
          "," +
          -y * 40,
        stroke: ink,
        "stroke-width": 3,
        fill: ink,
        "fill-opacity": 0.22,
      });
      line(0, 0, z * 40, -y * 40, rust, 3);
      let det = 1.2 * y - 0.3 * z;
      $("out").textContent =
        "A = [(1.2, 0.3), (" +
        z.toFixed(1) +
        ", " +
        y.toFixed(1) +
        ")] (columns). det A = " +
        det.toFixed(2) +
        ". " +
        (Math.abs(det) < 0.00001
          ? "The square collapses to a line."
          : det < 0
            ? "Orientation is reversed."
            : "Orientation is preserved.");
    }
    b = slider("Second column · x", -2, 2, 0.1, 0.4, draw);
    d = slider("Second column · y", -2, 2, 0.1, 1.5, draw);
    draw();
  } else {
    setup(
      "Plate I · Groups",
      "The triangle group",
      "Rotate or reflect a labelled equilateral triangle. Compare “rotate, then reflect” with the opposite order.",
      1,
    );
    let order = [0, 1, 2],
      moves = [];
    function draw() {
      let pts = [
        [0, -92],
        [80, 46],
        [-80, 46],
      ];
      $("plot").replaceChildren();
      svg("circle", {
        cx: 0,
        cy: 0,
        r: 92,
        fill: "none",
        stroke: "var(--ln)",
        "stroke-dasharray": "4 5",
      });
      svg("polygon", {
        points: pts.map((p) => p.join(",")).join(" "),
        fill: ink,
        "fill-opacity": 0.13,
        stroke: ink,
        "stroke-width": 2.5,
      });
      for (let i = 0; i < 3; i++) {
        svg("circle", {
          cx: pts[i][0],
          cy: pts[i][1],
          r: 14,
          fill: order[i] === 0 ? rust : ink,
        });
        label(pts[i][0], pts[i][1] + 5, "ABC"[order[i]], "white");
      }
      $("out").textContent =
        (moves.length ? "Moves: " + moves.join(" → ") + ". " : "Identity. ") +
        "Clockwise from the top: " +
        order.map((i) => "ABC"[i]).join(", ") +
        ".";
    }
    button("Rotate 120°", () => {
      order = [order[2], order[0], order[1]];
      moves.push("r");
      draw();
    });
    button("Reflect", () => {
      order = [order[0], order[2], order[1]];
      moves.push("s");
      draw();
    });
    button("Reset", () => {
      order = [0, 1, 2];
      moves = [];
      draw();
    });
    draw();
  }
}
function setup(id, title, desc, ch) {
  $("tag").textContent = id;
  $("title").textContent = title;
  $("desc").textContent = desc;
  $("continue").href = "/reader.html#c=" + ch + "&p=1";
}
addEventListener("hashchange", () => choose(location.hash.slice(1)));
choose(location.hash.slice(1));
