// Original livery artwork. All drawing coordinates are metres from the top left
// of a panel as seen from outside. No source photographs enter the texture.
export const L = 481.5 * 0.0254,
  W = 102 * 0.0254,
  H = 2.96,
  skirt = 0.32;
export const axles = [94 * 0.0254, (94 + 275) * 0.0254];
export const panels = {
  left: [6, 6, 2036, 460],
  right: [6, 478, 2036, 460],
  front: [6, 955, 510, 524],
  back: [530, 955, 510, 524],
  roof: [6, 1500, 2036, 440],
};
const red = "#c40b32",
  metal = "#a2afbc",
  white = "#f8fafc",
  black = "#11171f";
export function paint(number, route) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 2048;
  const c = canvas.getContext("2d");
  function panel(name, w, h, draw) {
    const [x, y, dx, dy] = panels[name];
    c.save();
    c.translate(x, y);
    c.scale(dx / w, dy / h);
    c.beginPath();
    c.rect(0, 0, w, h);
    c.clip();
    box(0, 0, w, h, white);
    draw();
    c.restore();
    // Extend edges into the gutter for mipmaps.
    for (const [a, b] of [
      [x, x - 5],
      [x + dx - 1, x + dx],
    ])
      c.drawImage(canvas, a, y, 1, dy, b, y, 5, dy);
    for (const [a, b] of [
      [y, y - 5],
      [y + dy - 1, y + dy],
    ])
      c.drawImage(canvas, x - 5, a, dx + 10, 1, x - 5, b, dx + 10, 5);
  }
  function box(x, y, w, h, color, r = 0) {
    c.fillStyle = color;
    c.beginPath();
    c.roundRect(x, y, w, h, r);
    c.fill();
  }
  function poly(color, ...points) {
    c.beginPath();
    for (const [x, y] of points) c.lineTo(x, y);
    c.closePath();
    c.fillStyle = color;
    c.fill();
  }
  function text(s, x, y, w, h, color, font = "Arial") {
    if (!s) return;
    c.save();
    c.font = "bold 100px " + font;
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.translate(x, y);
    c.scale(w / c.measureText(s).width, h / 73);
    c.fillStyle = color;
    c.fillText(s, 0, 3);
    c.restore();
  }
  function logo(x, y, h) {
    c.save();
    c.translate(x, y);
    c.scale(h, h);
    const p = new Path2D(
      "M-.39 -.5 H.10 Q.39 -.5 .39 -.22 Q.39 -.02 .19 .04 L.34 .30 H.43 V.5 H.13 L-.08 .10 H-.1 V.30 H-.02 V.50 H-.39 V.30 H-.31 V-.30 H-.39 Z M-.1 -.30 V-.09 H.06 Q.17 -.09 .17 -.20 Q.17 -.30 .06 -.30 Z",
    );
    c.lineWidth = 0.033;
    c.strokeStyle = "#221e26";
    c.stroke(p);
    c.fillStyle = red;
    c.fill(p, "evenodd");
    c.restore();
  }
  function glass(x, y, w, h) {
    box(x, y, w, h, "#43505a", 0.055);
    c.save();
    c.beginPath();
    c.roundRect(x + 0.012, y + 0.012, w - 0.024, h - 0.024, 0.05);
    c.clip();
    // Horizontal bands give the tinted glass a horizon without noisy dithering.
    for (let i = 0; i < 90; i++) {
      const t = i / 90,
        v = Math.round(
          16 + 47 * Math.exp(-((t - 0.28) ** 2) / 0.044) + 17 * t ** 6,
        );
      box(x, y + h * t, w, h / 90 + 0.009, `rgb(${v - 3},${v + 13},${v + 26})`);
    }
    poly(
      "#bce5ff13",
      [x, y + h * 0.47],
      [x + w, y + h * 0.22],
      [x + w, y + h * 0.32],
      [x, y + h * 0.53],
    );
    c.restore();
  }
  function sign(x, y, w, h) {
    box(x, y, w, h, black, 0.06);
    const lx = route === "LX";
    text(
      route.toUpperCase(),
      x + w * (lx ? 0.19 : 0.5),
      y + h * 0.5,
      w * (lx ? 0.24 : Math.min(0.8, route.length * 0.15)),
      h * 0.65,
      "#ffb54b",
      "monospace",
    );
    if (lx)
      ["COLLEGE AVE", "LIVINGSTON"].forEach((s, i) =>
        text(
          s,
          x + w * 0.64,
          y + h * (0.31 + 0.38 * i),
          w * 0.56,
          h * 0.27,
          "#ffb54b",
          "monospace",
        ),
      );
  }
  function vents(x, y, w, n) {
    for (let i = 0; i < n; i++)
      box(x, y + i * 0.044, w, 0.023, "#34404a", 0.006);
  }
  for (const right of [false, true])
    panel(right ? "right" : "left", L, H - skirt, () => {
      c.save();
      if (right) {
        c.translate(L, 0);
        c.scale(-1, 1);
      }
      poly(red, [7.58, 0], [L, 0], [L, 0.46], [7.95, 0.46]);
      for (let i = 0; i < 14; i++) {
        const x = 3.22 + i * 0.312,
          w = 0.028 + i * 0.019;
        poly(red, [x, 0], [x + w, 0], [x + w + 0.37, 0.46], [x + 0.37, 0.46]);
      }
      poly(red, [7.7, 1.65], [L, 1.65], [L, 2.7], [8.46, 2.7]);
      box(0, 0.43, L, 1.28, black);
      box(0.1, 2.58, L, 0.06, "#252d36");
      for (const x of [1.64, 3.4, 4.53, 5.68, 6.82, 7.98, 9.1, 10.2, 11.28])
        box(x, 1.72, 0.007, 0.85, "#23243a45");
      const cuts = [
        0.18, 1.72, 2.46, 3.53, 4.63, 5.73, 6.83, 7.93, 9.03, 10.13, 11.27,
      ];
      for (let i = 1; i < cuts.length; i++) {
        const x = cuts[i - 1] + 0.025,
          w = cuts[i] - x - 0.025;
        const h = i >= 9 ? 0.96 : 1.19;
        glass(x, 0.475, w, h);
        if (i > 2) box(x, 0.77, w, 0.032, black);
      }
      vents(11.36, 0.47, 0.75, 28);
      vents(11.42, 0.1, 0.52, 6);
      for (const x of [0.38, 5.75, 11.84])
        box(x, 1.85, 0.115, 0.044, x > 10 ? red : "#f68f21", 0.02);
      if (right) {
        for (const x of [0.45, 5.76]) {
          box(x, 0.43, 1.21, 2.21, black, 0.04);
          for (const a of [x + 0.025, x + 0.615]) {
            box(a, 0.46, 0.56, 2.11, white, 0.02);
            glass(a + 0.038, 0.51, 0.484, 1.84);
            box(a + 0.13, 1.04, 0.02, 1.08, "#d5aa4b");
          }
        }
      }
      c.restore();
      const u = (x) => (right ? L - x : x);
      logo(u(3.49), 2.14, 0.789);
      logo(u(1.14), 0.22, 0.368);
      text(number, u(0.64), 0.3, 0.4, 0.134, black);
      text(
        "RUTGERS UNIVERSITY",
        u(9.74),
        0.23,
        3.54,
        0.222,
        white,
        "Arial Narrow",
      );
      if (right) sign(u(4.95), 0.5, 1.23, 0.28);
    });
  panel("front", W, H - skirt, () => {
    sign(0.13, 0.081, W - 0.26, 0.4);
    box(0.095, 0.515, W - 0.19, 1.237, black, 0.065);
    c.save();
    c.beginPath();
    c.ellipse(W / 2, 1.55, 1.187, 0.7, 0, 0, 2 * Math.PI);
    c.clip();
    box(0, 1.45, W, 1, black);
    c.restore();
    glass(0.135, 0.55, W - 0.27, 1.165);
    box(W / 2 - 0.014, 0.54, 0.028, 1.22, black);
    logo(W / 2, 1.983, 0.37);
    text(number, 0.53, 2.16, 0.31, 0.102, black);
  });
  panel("back", W, H - skirt, () => {
    box(0, 1.52, W, 1.25, red);
    box(0.1, 0.38, W - 0.2, 1.23, black, 0.07);
    glass(0.16, 0.43, W - 0.32, 1.02);
    sign(0.84, 0.48, 0.91, 0.33);
    text(number, 0.4, 0.22, 0.48, 0.16, black);
    logo(W / 2, 1.15, 0.45);
    vents(0.45, 1.74, W - 0.9, 10);
    text("RUTGERS UNIVERSITY", W / 2, 2.33, 1.58, 0.12, white);
  });
  panel("roof", L, W, () => {
    for (let i = 1; i < 12; i++) box(i, 0, 0.009, W, "#c8cfd6");
    for (const y of [0.11, W - 0.15]) box(0, y, L, 0.036, "#c2cbd4");
  });
  return canvas;
}
