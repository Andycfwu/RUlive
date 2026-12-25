// Original livery artwork. All drawing coordinates are metres from the top left
// of a panel as seen from outside. No source photographs enter the texture.
export const W = 102 * 0.0254,
  H = 2.96,
  skirt = 0.32;
// Axess dimensions follow the original 40-foot reference. Other body lengths,
// axle positions and equipment profiles are visual approximations in metres.
export function profile(variant = "axess") {
  if (variant.startsWith("shuttle"))
    return {
      family: "E-Z Rider II",
      L: 9.75,
      axles: [2.27, 7.05],
      rake: 0.22,
      corner: 0.135,
    };
  if (variant.startsWith("xd40"))
    return {
      family: "New Flyer XD40",
      L: 12.18,
      axles: [2.52, 9.64],
      rake: 0.235,
      corner: 0.205,
    };
  if (variant === "electric" || variant === "diesel")
    return {
      family: variant === "electric" ? "Gillig electric" : "Gillig diesel",
      L: 12.19,
      axles: [2.56, 9.68],
      rake: 0.056,
      corner: 0.071,
    };
  return {
    family: variant === "generic" ? "Transit bus" : "Axess40",
    L: 481.5 * 0.0254,
    axles: [94 * 0.0254, (94 + 275) * 0.0254],
    rake: 0.23,
    corner: 0.13,
  };
}
export const panels = {
  left: [6, 6, 2036, 460],
  right: [6, 478, 2036, 460],
  front: [6, 956, 510, 524],
  back: [530, 956, 510, 524],
  battery: [1054, 956, 984, 62],
  roof: [6, 1500, 2036, 440],
};
const red = "#c40b32",
  blue = "#06689d",
  white = "#f8fafc",
  black = "#11171f";
export function paint(number, route, variant = "axess", resolution = 2048) {
  const { L, axles } = profile(variant);
  const original = variant === "axess" || variant === "axess-23";
  const ev = variant === "electric",
    diesel = variant === "diesel";
  const shuttle = variant.startsWith("shuttle"),
    blueShuttle = variant === "shuttle-blue";
  const xd = variant.startsWith("xd40");
  const panelRed = variant === "xd40-panel",
    silver = variant === "xd40-silver";
  const livery = blueShuttle ? blue : red;
  const pixel = resolution / 2048;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = resolution;
  const c = canvas.getContext("2d");
  c.scale(pixel, pixel);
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
      [x + dx - 1 / pixel, x + dx],
    ])
      c.drawImage(canvas, a * pixel, y * pixel, 1, dy * pixel, b, y, 5, dy);
    for (const [a, b] of [
      [y, y - 5],
      [y + dy - 1 / pixel, y + dy],
    ])
      c.drawImage(
        canvas,
        (x - 5) * pixel,
        a * pixel,
        (dx + 10) * pixel,
        1,
        x - 5,
        b,
        dx + 10,
        5,
      );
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
  function logo(x, y, h, color = red) {
    c.save();
    c.translate(x, y);
    c.scale(h, h);
    const p = new Path2D(
      "M-.39 -.5 H.10 Q.39 -.5 .39 -.22 Q.39 -.02 .19 .04 L.34 .30 H.43 V.5 H.13 L-.08 .10 H-.1 V.30 H-.02 V.50 H-.39 V.30 H-.31 V-.30 H-.39 Z M-.1 -.30 V-.09 H.06 Q.17 -.09 .17 -.20 Q.17 -.30 .06 -.30 Z",
    );
    c.lineWidth = 0.033;
    c.strokeStyle = "#221e26";
    if (color === red) c.stroke(p);
    c.fillStyle = color;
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
  function sidePaint() {
    if (silver) {
      const g = c.createLinearGradient(0, 0, 0, H);
      ["#b2b8bb", "#eef0ef", "#bac3c9", "#d8dcdc", "#bdc2c3"].forEach(
        (col, i) => g.addColorStop(i / 4, col),
      );
      box(0, 0, L, H, g);
    }
    if (variant === "xd40-stripes") {
      for (const [x, dx, w] of [
        [1.76, -0.72, 0.62],
        [8.93, 0.45, 0.28],
      ]) {
        for (const i of [0, 1]) {
          const a = x + w * i;
          poly(
            i ? red : black,
            [a, 0],
            [a + w - 0.05, 0],
            [a + w + dx - 0.05, 0.5],
            [a + dx, 0.5],
          );
        }
      }
    }
    if (ev) box(0, 1.59, L, 1.1, red);
    if (shuttle) {
      poly(
        livery,
        [0, 1.52],
        [L - 2, 1.52],
        [L - 2.47, 1.88],
        [L, 1.88],
        [L, 2.68],
        [0, 2.68],
      );
      poly(livery, [3.8, 0.08], [L - 0.51, 0.14], [L - 0.5, 0.23]);
    }
    if (diesel || panelRed) {
      c.fillStyle = red;
      c.fill(new Path2D("M0 2.7 Q0.5 1.9 1.58 1.5 H9.94 L10.38 2.7 Z"));
      if (diesel) {
        c.fillStyle = black;
        c.fill(new Path2D("M0 0.4 Q1.17 -0.15 4.6 0 Q2.6 0.07 0 0.46Z"));
        c.fillStyle = red;
        c.fill(
          new Path2D(
            "M0.38 0.41 Q3.8 -0.08 6.1 0 H12.18 L12 0.45 H7.95 Q5 -0.19 0.38 0.41Z",
          ),
        );
        poly(red, [9.98, 1.65], [10.89, 1.65], [11.94, 2.7], [11.05, 2.7]);
        poly(black, [11.13, 1.67], [11.28, 1.67], [12.12, 2.52], [12.12, 2.64]);
      }
    }
    if (!original) return;
    const older = variant === "axess-23";
    poly(red, [7.58, 0], [L, 0], [L, 0.46], [7.95, 0.46]);
    const count = older ? 10 : 14;
    for (let i = 0; i < count; i++) {
      const x = 3.22 + i * (4.4 / count),
        w = (older ? 0.08 : 0.028) + i * (0.27 / count);
      poly(red, [x, 0], [x + w, 0], [x + w + 0.37, 0.46], [x + 0.37, 0.46]);
    }
    poly(
      red,
      [older ? 7.13 : 7.7, 1.65],
      [L, 1.65],
      [L, 2.7],
      [older ? 7.72 : 8.46, 2.7],
    );
  }
  function wordmark(x, y, light) {
    const color = light ? white : "#232a30";
    logo(x - 0.66, y, 0.61, light ? white : red);
    box(x - 0.28, y - 0.29, 0.012, 0.58, color);
    text("RUTGERS", x + 0.3, y - 0.14, 0.98, 0.22, color);
    text("UNIVERSITY", x + 0.42, y + 0.14, 1.22, 0.22, color);
  }
  for (const right of [false, true])
    panel(right ? "right" : "left", L, H - skirt, () => {
      c.save();
      if (right) {
        c.translate(L, 0);
        c.scale(-1, 1);
      }
      sidePaint();
      box(0, 0.43, L, 1.28, black);
      box(0.1, 2.58, L, 0.06, "#252d36");
      const cuts = shuttle
        ? [0.18, 1.74, 2.56, 3.99, 5.43, 6.9, 8.81]
        : xd
          ? [0.23, 1.85, 2.58, 4.14, 5.68, 7.07, 8.61, 9.96, 11.37]
          : ev || diesel
            ? [0.15, 1.78, 2.6, 3.91, 5.21, 6.49, 7.8, 9.1, 10.41, 11.69]
            : [
                0.18, 1.72, 2.46, 3.53, 4.63, 5.73, 6.83, 7.93, 9.03, 10.13,
                11.27,
              ];
      for (let i = 1; i < cuts.length; i++) {
        const x = cuts[i - 1] + 0.025,
          w = cuts[i] - x - 0.025;
        box(x, 1.72, 0.008, 0.85, "#23243a45");
        if (i === 2 && (ev || diesel)) continue;
        const h = x >= axles[1] - 0.47 ? 0.96 : 1.19;
        glass(x, 0.475, w, h);
        if (i > 2 && !panelRed) box(x, 0.77, w, 0.032, black);
      }
      if (!ev && !diesel) {
        vents(L - 0.83, 0.49, 0.7, 26);
        if (xd) vents(L - 1.06, 1.76, 0.91, 17);
        if (original) vents(L - 0.81, 0.1, 0.52, 6);
      }
      if (diesel) vents(L - 1.19, 1.75, 0.99, 17);
      for (const x of [0.38, L / 2, L - 0.4])
        box(x, 1.85, 0.115, 0.044, x > L - 1 ? red : "#f68f21", 0.02);
      if (right) {
        const doors = shuttle
          ? [0.42]
          : [xd ? 0.49 : 0.45, ev || diesel ? 6.5 : 5.76];
        for (const x of doors) {
          box(x, 0.43, 1.21, 2.21, black, 0.04);
          for (const a of [x + 0.025, x + 0.615]) {
            box(a, 0.46, 0.56, 2.11, original ? white : "#25323b", 0.02);
            glass(a + 0.038, 0.51, 0.484, 1.84);
            box(a + 0.13, 1.04, 0.02, 1.08, "#d5aa4b");
          }
          box(x + 0.07, 2.54, 1.07, 0.03, "#ffc459");
        }
      }
      c.restore();
      const u = (x) => (right ? L - x : x);
      if (original) {
        logo(u(3.49), 2.14, 0.789);
        logo(u(1.14), 0.22, 0.368);
        text(
          "RUTGERS UNIVERSITY",
          u(9.74),
          0.23,
          3.54,
          0.222,
          white,
          "Arial Narrow",
        );
      } else if (shuttle) {
        if (blueShuttle)
          text("KNIGHTSBRIDGE", u(4.47), 2.15, 1.95, 0.16, white);
        else wordmark(u(4.38), 2.14, true);
      } else if (variant !== "generic")
        wordmark(u(4.36), 2.13, ev || diesel || panelRed);
      text(number, u(0.64), 0.3, 0.4, 0.134, black);
      if (right) sign(u(4.95), 0.5, 1.23, 0.28);
    });
  if (ev)
    panel("battery", 10.9, 0.44, () => {
      for (const x of [1.2, 3.2, 5.4, 7.6, 9.7])
        box(x, 0, 0.012, 0.44, "#b1bfca");
      text(
        "RUTGERS UNIVERSITY   •   ELECTRIC",
        5.45,
        0.22,
        6.98,
        0.193,
        red,
        "Arial Narrow",
      );
    });
  panel("front", W, H - skirt, () => {
    const gillig = ev || diesel;
    if (ev || blueShuttle) box(0, 1.62, W, 1.1, livery);
    if (xd) box(0.02, 0.077, W - 0.04, 1.82, black, 0.14);
    sign(0.13, 0.081, W - 0.26, 0.4);
    box(0.05, 0.475, W - 0.1, 1.3, black, 0.077);
    if (!gillig && !xd) {
      c.save();
      c.beginPath();
      c.ellipse(W / 2, 1.55, 1.187, 0.7, 0, 0, 2 * Math.PI);
      c.clip();
      box(0, 1.45, W, 1, black);
      c.restore();
    }
    glass(0.09, 0.512, W - 0.18, 1.2);
    box(W / 2 - 0.018, 0.51, 0.036, 1.216, black);
    for (const mirror of [false, true]) {
      c.save();
      if (mirror) {
        c.translate(W, 0);
        c.scale(-1, 1);
      }
      if (ev) {
        c.fillStyle = white;
        c.fill(new Path2D("M.054 2.45 V2.025 Q.34 2 .69 2.45Z"));
      }
      if (xd) {
        c.fillStyle = "#242931";
        c.fill(new Path2D("M.06 1.956 Q.54 2 .69 2.28 Q.09 2.34 .06 2.18Z"));
        c.fillStyle = "#b9cbd2";
        c.fill(
          new Path2D("M.09 1.998 Q.43 2.02 .64 2.255 Q.11 2.28 .09 2.155Z"),
        );
        box(0.15, 2.337, 0.13, 0.038, "#ac4119");
      }
      c.restore();
    }
    if (!ev && !shuttle && variant !== "generic")
      logo(W / 2, xd ? 2.115 : 1.983, 0.37);
    text(
      number,
      xd ? 0.81 : 0.53,
      gillig ? 1.895 : xd ? 2.014 : 2.16,
      number.length > 4 ? 0.432 : 0.36,
      0.12,
      ev || blueShuttle ? white : black,
    );
  });
  panel("back", W, H - skirt, () => {
    box(0, 1.52, W, 1.25, xd && !panelRed ? white : livery);
    box(0.1, 0.38, W - 0.2, 1.23, black, 0.07);
    glass(0.16, 0.43, W - 0.32, 1.02);
    sign(0.84, 0.48, 0.91, 0.33);
    text(number, 0.4, 0.22, 0.48, 0.16, black);
    if (variant !== "generic") logo(W / 2, 1.15, 0.45);
    if (ev) text("ELECTRIC", W / 2, 1.89, 1.22, 0.2, white);
    else vents(0.45, 1.74, W - 0.9, 10);
    if (variant !== "generic")
      text(
        "RUTGERS UNIVERSITY",
        W / 2,
        2.33,
        1.58,
        0.12,
        xd && !panelRed ? red : white,
      );
  });
  panel("roof", L, W, () => {
    for (let i = 1; i < 12; i++) box(i, 0, 0.009, W, "#c8cfd6");
    for (const y of [0.11, W - 0.15]) box(0, y, L, 0.036, "#c2cbd4");
  });
  return canvas;
}
