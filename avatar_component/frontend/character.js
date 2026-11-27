/* Animated avatar character (original design, modeled on the researcher's features).
 * Built as SVG so every part can move: body breathing, head tilt and nods,
 * eye glances, blinks, eyebrow raises, mouth shapes while speaking, hand gestures.
 * Exposes window.Character = { mount(el, colors), update(state) }.
 */
(function () {
  var NS = "http://www.w3.org/2000/svg";
  var C = {};          // colors
  var el = {};         // svg parts we animate

  function wavyBlob(cx, cy, rxTop, ryTop, rxBot, ryBot, waves, amp, seed) {
    var pts = [];
    for (var i = 0; i <= 160; i++) {
      var a = (i / 160) * Math.PI * 2, s = Math.sin(a), c = Math.cos(a);
      var rx = s > 0 ? rxTop + (rxBot - rxTop) * s : rxTop;
      var ry = s > 0 ? ryBot : ryTop;
      var r = 1 + amp * Math.sin(a * waves + seed) + amp * 0.5 * Math.sin(a * (waves + 7) + seed * 2);
      pts.push((cx + rx * c * r).toFixed(1) + "," + (cy + ry * s * r).toFixed(1));
    }
    return "M" + pts.join(" L") + "Z";
  }

  function lock(x0, y0, len, dir, width, phase, wave, taper) {
    if (wave === undefined) wave = 7;
    if (taper === undefined) taper = 0.55;
    // a wavy lock of hair hanging down from (x0, y0); dir = -1 left side, +1 right side
    var left = [], right = [];
    for (var i = 0; i <= 12; i++) {
      var f = i / 12, y = y0 + f * len;
      var x = x0 + dir * (f * 14) + Math.sin(f * 9 + phase) * wave;
      var w = width * (1 - taper * f);
      left.push((x - w / 2).toFixed(1) + "," + y.toFixed(1));
      right.unshift((x + w / 2).toFixed(1) + "," + y.toFixed(1));
    }
    return "M" + left.concat(right).join(" L") + "Z";
  }

  function tips(xFrom, xTo, y, n, amp, seed) {
    // zig-zag of soft points so the ends look like real strands, not a cut-out shape
    var out = [];
    for (var i = 1; i <= n; i++) {
      var f = i / n, x = xFrom + (xTo - xFrom) * f;
      var dy = (i % 2 ? amp : -amp * 0.4) * (0.6 + 0.4 * Math.sin(i * 2.3 + seed));
      out.push(" L" + x.toFixed(1) + "," + (y + dy).toFixed(1));
    }
    return out.join("");
  }

  function svg(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }

  function mount(container, colors) {
    C = colors;
    container.innerHTML = "";
    var root = svg("svg", { viewBox: "0 0 400 400", width: "100%", height: "100%" }, container);
    var defs = svg("defs", {}, root);

    var g = svg("radialGradient", { id: "skinG", cx: "45%", cy: "38%", r: "70%" }, defs);
    svg("stop", { offset: "0%", "stop-color": C.skinLight }, g);
    svg("stop", { offset: "70%", "stop-color": C.skin }, g);
    svg("stop", { offset: "100%", "stop-color": C.skinShadow }, g);
    var hg = svg("linearGradient", { id: "hairG", gradientUnits: "userSpaceOnUse", x1: 0, y1: 95, x2: 0, y2: 390 }, defs);
    svg("stop", { offset: "0%", "stop-color": C.hairLight }, hg);
    svg("stop", { offset: C.hairEnd ? "38%" : "100%", "stop-color": C.hair }, hg);
    if (C.hairEnd) svg("stop", { offset: "100%", "stop-color": C.hairEnd }, hg);   // ombre ends
    var tg = svg("linearGradient", { id: "topG", x1: "0", y1: "0", x2: "0", y2: "1" }, defs);
    svg("stop", { offset: "0%", "stop-color": C.topLight }, tg);
    svg("stop", { offset: "100%", "stop-color": C.top }, tg);
    var soft = svg("filter", { id: "soft", x: "-50%", y: "-50%", width: "200%", height: "200%" }, defs);
    svg("feGaussianBlur", { stdDeviation: 4 }, soft);
    var hs = svg("filter", { id: "hairSoft", x: "-10%", y: "-10%", width: "120%", height: "120%" }, defs);
    svg("feGaussianBlur", { stdDeviation: 0.7 }, hs);
    var soft2 = svg("filter", { id: "soft2", x: "-50%", y: "-50%", width: "200%", height: "200%" }, defs);
    svg("feGaussianBlur", { stdDeviation: 1.6 }, soft2);
    var lg = svg("linearGradient", { id: "lipG", x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    svg("stop", { offset: "0%", "stop-color": C.lip }, lg);
    svg("stop", { offset: "100%", "stop-color": C.lipDark }, lg);
    var ig = svg("radialGradient", { id: "irisG", cx: "40%", cy: "35%", r: "65%" }, defs);
    svg("stop", { offset: "0%", "stop-color": "#6b4530" }, ig);
    svg("stop", { offset: "100%", "stop-color": "#24150d" }, ig);

    // ----- body -----
    el.body = svg("g", {}, root);
    var straight = C.hairStyle === "straight" || C.hairStyle === "long";
    var longHair = C.hairStyle === "long";
    var layered = C.hairStyle === "layered";
    var natural = C.hairStyle === "natural";
    if (natural) {
      svg("path", { d: "M200,84 C144,84 114,128 112,200 L114,362" + tips(114, 286, 366, 26, 5, 1) +
                       " L286,200 C286,128 256,84 200,84 Z", fill: "url(#hairG)", filter: "url(#hairSoft)" }, el.body);
    } else if (layered) {
      svg("path", { d: "M200,84 C138,84 108,128 106,198 C104,262 100,320 112,372 C136,386 168,380 184,356 " +
                       "L216,356 C232,380 264,386 288,372 C300,320 296,262 294,198 C292,128 262,84 200,84 Z",
                    fill: "url(#hairG)" }, el.body);
    } else
    svg("path", { d: longHair ? wavyBlob(200, 212, 108, 118, 132, 190, 4, 0.01, 1)
                 : straight ? wavyBlob(200, 205, 106, 116, 124, 160, 5, 0.012, 1)
                              : wavyBlob(200, 205, 112, 120, 140, 175, 13, 0.035, 1),
                  fill: "url(#hairG)" }, el.body); // hair behind
    svg("rect", { x: 178, y: 240, width: 44, height: 75, rx: 16, fill: C.skinShadow }, el.body);           // neck
    if (C.outfit === "tank") {
      // bare shoulders, then a black tank top with a scoop neckline and wide straps
      svg("path", { d: "M40,400 C45,350 80,322 135,310 C160,304 178,300 200,312 C222,300 240,304 265,310 C320,322 355,350 360,400 Z",
                    fill: "url(#skinG)" }, el.body);
      svg("path", { d: "M92,400 L118,318 L150,312 C160,352 182,366 200,366 C218,366 240,352 250,312 L282,318 L308,400 Z",
                    fill: "url(#topG)" }, el.body);
    } else {
      svg("path", { d: "M40,400 C45,350 80,322 135,310 C160,304 178,300 200,312 C222,300 240,304 265,310 C320,322 355,350 360,400 Z",
                    fill: "url(#topG)" }, el.body);                                                        // top
    }
    svg("path", { d: "M172,304 Q200,330 228,304", stroke: C.skinShadow, "stroke-width": 3, fill: "none", opacity: 0.6 }, el.body);

    // ----- arms (drawn raised; rotated down out of view when resting) -----
    function arm(side) {
      var s = side === "L" ? 1 : -1, px = side === "L" ? 95 : 305;
      var grp = svg("g", {}, root);
      svg("path", { d: "M" + (px - 28 * s) + ",440 L" + (px + 4 * s) + ",440 L" + (px + 46 * s) + ",352 L" + (px + 18 * s) + ",342 Z",
                    fill: C.outfit === "tank" ? C.skin : "url(#topG)" }, grp);                                // forearm / sleeve
      var hand = svg("g", {}, grp);
      var hx = px + 34 * s, hy = 330;
      svg("ellipse", { cx: hx, cy: hy, rx: 17, ry: 20, fill: "url(#skinG)" }, hand);                          // palm
      for (var f = 0; f < 4; f++) {
        svg("rect", { x: hx - 14 + f * 7.5, y: hy - 38 + Math.abs(1.5 - f) * 3, width: 6.5, height: 22, rx: 3.2,
                      fill: C.skin, transform: "rotate(" + ((f - 1.5) * 6 * s) + " " + hx + " " + hy + ")" }, hand);
      }
      svg("rect", { x: hx + (s > 0 ? -24 : 13), y: hy - 10, width: 11, height: 20, rx: 5, fill: C.skin,
                    transform: "rotate(" + (-35 * s) + " " + hx + " " + hy + ")" }, hand);                    // thumb
      return { g: grp, px: px, s: s, angle: 125, target: 125 };
    }
    el.armL = arm("L"); el.armR = arm("R");

    // ----- head -----
    el.head = svg("g", {}, root);
    var faceD = C.faceShape === "slim"
      ? "M142,186 C142,124 170,104 200,104 C230,104 258,124 258,186 C258,230 240,264 200,274 C160,264 142,230 142,186 Z"
      : C.faceShape === "round"
      ? "M128,188 C128,122 162,100 200,100 C238,100 272,122 272,188 C272,238 246,276 200,286 C154,276 128,238 128,188 Z"
      : "M132,190 C130,120 165,100 200,100 C235,100 270,120 268,190 C268,250 238,282 200,284 C162,282 132,250 132,190 Z";
    svg("path", { d: faceD, fill: "url(#skinG)" }, el.head);                                                // face
    svg("ellipse", { cx: 164, cy: 226, rx: 17, ry: 10, fill: C.blush, opacity: 0.45, filter: "url(#soft)" }, el.head);
    svg("ellipse", { cx: 236, cy: 226, rx: 17, ry: 10, fill: C.blush, opacity: 0.45, filter: "url(#soft)" }, el.head);
    // soft jaw and nose shading for a little depth
    svg("ellipse", { cx: 200, cy: 270, rx: 38, ry: 7, fill: C.skinShadow, opacity: 0.35, filter: "url(#soft)" }, el.head);
    // under-eye softness


    // eyes
    el.eyes = [];
    var eo = C.eyeOpen || 1;
    [[172, 190], [228, 190]].forEach(function (p, i) {
      var cid = "eyeClip" + i;
      var cp = svg("clipPath", { id: cid }, defs);
      var tilt = C.eyeTilt || 0, inX = i === 0 ? p[0] + 15 : p[0] - 15, outX = i === 0 ? p[0] - 15 : p[0] + 15;
      var outY = p[1] - tilt, inY = p[1] + tilt * 0.3;
      var almond = "M" + outX + "," + outY + " Q" + p[0] + "," + (p[1] - 11 * eo) + " " + inX + "," + inY +
                   " Q" + p[0] + "," + (p[1] + 9 * eo) + " " + outX + "," + outY + " Z";
      svg("path", { d: almond }, cp);
      if (C.eyeshadow) svg("ellipse", { cx: p[0], cy: p[1] - 6, rx: 17, ry: 7, fill: C.eyeshadow, opacity: 0.35, filter: "url(#soft2)" }, el.head);
      var eg = svg("g", {}, el.head);
      svg("path", { d: almond, fill: "#f4ece6" }, eg);
      var inner = svg("g", { "clip-path": "url(#" + cid + ")" }, eg);
      var iris = svg("g", {}, inner);
      svg("circle", { cx: p[0], cy: p[1] + 0.5, r: 8, fill: "url(#irisG)" }, iris);
      svg("circle", { cx: p[0], cy: p[1] + 0.5, r: 3.6, fill: "#0d0705" }, iris);
      svg("circle", { cx: p[0] - 2.6, cy: p[1] - 2.4, r: 2.2, fill: "#fff" }, iris);
      svg("circle", { cx: p[0] + 2.8, cy: p[1] + 2.8, r: 1, fill: "#fff", opacity: 0.8 }, iris);
      var lid = svg("rect", { x: p[0] - 16, y: p[1] - 12, width: 32, height: 0, fill: C.skin }, inner);
      svg("path", { d: "M" + (outX + (i === 0 ? -1 : 1)) + "," + (outY - 0.5) + " Q" + p[0] + "," + (p[1] - 12.5 * eo) + " " + inX + "," + inY,
                    stroke: "#140b08", "stroke-width": 3.2, fill: "none", "stroke-linecap": "round" }, eg);   // lash line
      var fl = i === 0 ? -1 : 1;
      svg("path", { d: "M" + outX + "," + (outY - 1) + " q" + (5 * fl) + ",-2 " + (8 * fl) + ",-6", stroke: "#140b08",
                    "stroke-width": 1.8, fill: "none", "stroke-linecap": "round" }, eg);
      svg("path", { d: "M" + (outX - 4 * fl) + "," + (outY - 3) + " q" + (4 * fl) + ",-3 " + (6 * fl) + ",-8", stroke: "#140b08",
                    "stroke-width": 1.5, fill: "none", "stroke-linecap": "round" }, eg);
      if (C.lowerLid) svg("path", { d: "M" + (outX + (i === 0 ? 3 : -3)) + "," + (outY + 3) + " Q" + p[0] + "," + (p[1] + 11 * eo) + " " + inX + "," + (inY + 2),
                    stroke: C.skinShadow, "stroke-width": 1.6, fill: "none", opacity: 0.7 }, eg);            // soft lower lid
      el.eyes.push({ iris: iris, lid: lid, y: p[1] });
    });

    // eyebrows (thick, fairly straight)
    el.brows = svg("g", {}, el.head);
    var bw = C.browWidth || 6.5, ba = C.browArch === undefined ? 1 : C.browArch;
    var bt = C.browTilt || 0;    // > 0 lifts the outer ends a little
    svg("path", { d: "M152," + (173 - bt) + " Q170," + (169 - 6 * ba) + " 190,169", stroke: C.brow, "stroke-width": bw, fill: "none", "stroke-linecap": "round" }, el.brows);
    svg("path", { d: "M210,169 Q230," + (169 - 6 * ba) + " 248," + (173 - bt), stroke: C.brow, "stroke-width": bw, fill: "none", "stroke-linecap": "round" }, el.brows);

    // nose
    if (C.nose === "small") {
      svg("path", { d: "M188,221 Q192,227 199,226 M201,226 Q208,227 212,221", stroke: C.skinShadow, "stroke-width": 2.2,
                    fill: "none", "stroke-linecap": "round" }, el.head);
      svg("path", { d: "M196,204 Q194,214 194,218", stroke: C.skinShadow, "stroke-width": 1.2, fill: "none", opacity: 0.35 }, el.head);
      svg("ellipse", { cx: 200, cy: 217, rx: 4, ry: 2.6, fill: "#fff", opacity: 0.35, filter: "url(#soft2)" }, el.head);
    } else {
      svg("path", { d: "M197,198 Q195,214 189,222 Q200,230 211,222", stroke: C.skinShadow, "stroke-width": 2.4,
                    fill: "none", "stroke-linecap": "round" }, el.head);
    }
    svg("ellipse", { cx: 200, cy: 219, rx: 6, ry: 4, fill: C.skinLight, opacity: 0.6 }, el.head);

    (C.moles || []).forEach(function (m) {
      svg("circle", { cx: m[0], cy: m[1], r: m[2] || 1.6, fill: "#5a3a2e", opacity: 0.85 }, el.head);
    });

    // mouth (paths rebuilt every frame)
    var mcp = svg("clipPath", { id: "mouthClip" }, defs);
    el.mouthClipPath = svg("path", {}, mcp);
    el.mouthInner = svg("path", { fill: "#4a1f22" }, el.head);
    var mg = svg("g", { "clip-path": "url(#mouthClip)" }, el.head);
    el.teeth = svg("rect", { x: 180, y: 236, width: 40, height: 6, rx: 2, fill: "#f2ede6" }, mg);
    el.tongue = svg("ellipse", { cx: 200, cy: 262, rx: 12, ry: 6, fill: "#b4545a" }, mg);
    el.upperLip = svg("path", { stroke: C.lipDark, "stroke-width": 3.8, fill: "none", "stroke-linecap": "round" }, el.head);
    el.lowerLip = svg("path", { stroke: "url(#lipG)", "stroke-width": 6.5, fill: "none", "stroke-linecap": "round" }, el.head);
    el.lipShine = svg("ellipse", { rx: 4.5, ry: 1.4, fill: "#fff", opacity: 0.45 }, el.head);

    if (natural) {
      // crown with a soft side part
      svg("path", { d: "M120,206 C114,124 152,84 198,82 C252,80 288,120 282,206 C276,172 262,150 238,142 " +
                       "C214,136 188,142 166,154 C154,160 146,168 140,180 C134,190 126,198 120,206 Z",
                    fill: "url(#hairG)", filter: "url(#hairSoft)" }, el.head);
      svg("path", { d: "M196,92 C224,104 246,122 262,150", stroke: C.hairShine || "#c07a52", "stroke-width": 1.2, fill: "none", opacity: 0.35 }, el.head);
      svg("path", { d: "M190,96 C178,118 166,136 150,160", stroke: C.hairLight, "stroke-width": 1.1, fill: "none", opacity: 0.45 }, el.head);
      // two straight sections falling freely past the shoulders, with uneven natural ends
      svg("path", { d: "M170,112 C146,120 128,150 126,200 C123,250 126,300 120,356" + tips(120, 158, 360, 8, 6, 2) +
                       " C154,300 150,246 150,200 C150,166 156,136 170,112 Z", fill: "url(#hairG)", filter: "url(#hairSoft)" }, el.head);
      svg("path", { d: "M200,96 C240,96 274,130 276,200 C278,250 274,300 282,356" + tips(282, 244, 360, 8, 6, 4) +
                       " C246,300 250,246 250,200 C250,164 236,130 200,96 Z", fill: "url(#hairG)", filter: "url(#hairSoft)" }, el.head);
      // fine strands, a mix of lighter and darker, following how straight hair falls
      var rs = 3;
      function rnd() { rs = (rs * 9301 + 49297) % 233280; return rs / 233280; }
      [[128, 148, 150], [254, 274, 150]].forEach(function (sec) {
        for (var k = 0; k < 9; k++) {
          var x = sec[0] + rnd() * (sec[1] - sec[0]), y0 = sec[2] + rnd() * 30, y1 = 320 + rnd() * 35;
          svg("path", { d: "M" + x.toFixed(1) + "," + y0.toFixed(1) + " C" + (x - 3).toFixed(1) + "," + ((y0 + y1) / 2).toFixed(1) +
                           " " + (x + 3).toFixed(1) + "," + (y1 - 30).toFixed(1) + " " + (x - 1).toFixed(1) + "," + y1.toFixed(1),
                        stroke: k % 3 ? C.hairLight : (C.hairShine || "#c07a52"), "stroke-width": 0.9,
                        fill: "none", opacity: k % 3 ? 0.45 : 0.3 }, el.head);
        }
      });
    } else if (layered) {
      // crown with a side part and a soft sweep of volume across the top
      svg("path", { d: "M118,204 C112,124 150,84 198,82 C252,80 290,120 284,204 C278,164 262,136 230,126 " +
                       "C208,120 190,114 180,100 C174,124 152,144 134,170 C126,182 121,192 118,204 Z",
                    fill: "url(#hairG)" }, el.head);
      // face-framing layers that curve in toward the chin, then fall over the shoulders
      svg("path", { d: "M134,168 C118,196 114,236 122,272 C128,302 122,336 104,372 C128,384 156,376 166,352 " +
                       "C158,318 156,286 152,254 C145,222 143,198 152,174 C148,168 140,165 134,168 Z",
                    fill: "url(#hairG)" }, el.head);
      svg("path", { d: "M266,160 C284,192 288,236 280,272 C274,302 280,336 298,372 C274,384 246,376 236,352 " +
                       "C244,318 246,286 250,254 C256,220 258,194 248,166 C252,160 260,158 266,160 Z",
                    fill: "url(#hairG)" }, el.head);
      // a few soft strands following the flow of the cut
      [["M182,104 C210,112 246,124 268,170", 1.4], ["M176,112 C156,130 140,152 132,190", 1.2],
       ["M150,200 C146,240 150,290 136,350", 1.1], ["M256,196 C262,240 254,290 270,350", 1.1]].forEach(function (k) {
        svg("path", { d: k[0], stroke: C.hairLight, "stroke-width": k[1], fill: "none", opacity: 0.45, "stroke-linecap": "round" }, el.head);
      });
    } else if (longHair) {
      // one smooth hair shape over the top of the head, with a soft middle part at the hairline
      svg("path", { d: "M124,205 C118,120 154,88 203,88 C252,88 284,120 278,205 C272,166 258,140 228,128 C214,122 207,116 203,110 C199,116 192,122 178,128 C148,140 132,166 124,205 Z",
                    fill: "url(#hairG)" }, el.head);
      if (C.bangs) {
        // soft bangs: full fringe across the forehead, ending just above the brows in gentle points
        svg("path", { d: "M124,190 C126,124 166,100 203,100 C240,100 280,124 280,190 C270,170 260,158 250,160 " +
                         "C244,152 236,152 228,159 C220,151 210,151 202,158 C194,151 184,151 176,159 " +
                         "C168,152 160,152 154,160 C146,158 134,170 124,190 Z", fill: "url(#hairG)" }, el.head);
        [[160, 112, 156, 156], [182, 106, 178, 154], [203, 104, 202, 154], [224, 106, 228, 154], [246, 112, 250, 156]].forEach(function (k) {
          svg("path", { d: "M" + k[0] + "," + k[1] + " Q" + ((k[0] + k[2]) / 2 + 2) + "," + ((k[1] + k[3]) / 2) + " " + k[2] + "," + k[3],
                        stroke: C.hairLight, "stroke-width": 1.2, fill: "none", opacity: 0.4 }, el.head);
        });
      }
      svg("path", { d: lock(132, 165, C.hairLength || 210, -1, 44, 0.4, 1.2, 0.3), fill: "url(#hairG)" }, el.head);
      svg("path", { d: lock(268, 165, C.hairLength || 210, 1, 44, 1.9, 1.2, 0.3), fill: "url(#hairG)" }, el.head);
    } else if (straight) {
    // straight hair: off-center part, long front section swept over one temple, long side locks
    var L = C.hairLength || 150;
    svg("path", { d: "M124,210 C114,128 150,94 214,96 L200,106 C160,114 138,150 132,200 Z", fill: "url(#hairG)" }, el.head);
    svg("path", { d: "M206,96 C252,96 280,126 276,210 C272,186 266,170 260,162 C254,180 252,204 256,238 C244,204 242,166 248,140 C236,120 220,106 206,96 Z",
                  fill: "url(#hairG)" }, el.head);
    svg("path", { d: "M214,104 C240,110 256,130 262,170", stroke: C.hairLight, "stroke-width": 1.5, fill: "none", opacity: 0.55 }, el.head);
    svg("path", { d: "M200,108 C168,114 148,140 140,180", stroke: C.hairLight, "stroke-width": 1.3, fill: "none", opacity: 0.45 }, el.head);
    svg("path", { d: lock(130, 160, L, -1, 26, 0.5, 1.5), fill: "url(#hairG)" }, el.head);
    svg("path", { d: lock(268, 160, L + 20, 1, 30, 2.1, 2.0), fill: "url(#hairG)" }, el.head);
    } else {
    // front hair: top with a middle part + wavy locks framing the face
    svg("path", { d: "M126,200 C118,118 165,88 200,96 C235,88 282,118 274,200 C266,160 246,132 212,126 L200,108 L188,126 C154,132 134,160 126,200 Z",
                  fill: "url(#hairG)" }, el.head);
    svg("path", { d: lock(132, 150, 150, -1, 30, 0.5), fill: "url(#hairG)" }, el.head);
    svg("path", { d: lock(268, 150, 150, 1, 30, 2.1), fill: "url(#hairG)" }, el.head);
    for (var k = 0; k < 7; k++) {   // strand highlights
      var x = 150 + k * 17;
      svg("path", { d: "M" + x + ",108 Q" + (x + (k < 3.5 ? -14 : 14)) + ",125 " + (x + (k < 3.5 ? -22 : 22)) + ",150",
                    stroke: C.hairLight, "stroke-width": 1.4, fill: "none", opacity: 0.55 }, el.head);
    }
    }
    if (C.hat === "beanie") {
      var hat = svg("g", {}, el.head);
      svg("path", { d: "M124,168 C120,100 150,52 200,40 C250,52 280,100 276,168 Z", fill: C.hatColor || "#ece7dc" }, hat);
      for (var r = 0; r < 13; r++) {          // knit ribs
        var x3 = 134 + r * 11;
        svg("path", { d: "M" + x3 + ",166 Q" + (200 + (x3 - 200) * 0.55) + ",90 200,46", stroke: "#d4cdbf",
                      "stroke-width": 1.2, fill: "none", opacity: 0.7 }, hat);
      }
      svg("rect", { x: 118, y: 140, width: 164, height: 34, rx: 16, fill: C.hatColor || "#ece7dc" }, hat);   // cuff
      for (var r2 = 0; r2 < 20; r2++) {
        svg("line", { x1: 124 + r2 * 8, y1: 144, x2: 124 + r2 * 8, y2: 170, stroke: "#d4cdbf", "stroke-width": 1.4 }, hat);
      }
    }
  }

  // ---------- animation ----------
  var S = { mouthOpen: 0, mouthW: 1, smile: 0.7, brow: 0, browT: 0, gazeX: 0, gazeY: 0, gx: 0, gy: 0,
            nextGaze: 0, gestureUntil: 0, nextGesture: 0 };

  function mouth(open, smile, wf) {
    var cx = 200, cy = 243, hw = 17 * wf;
    var cornerY = cy - smile * 5;
    var topY = cy - 1 - open * 3;
    var botY = cy + 1 + smile * 4 + open * 18;
    var inner = "M" + (cx - hw) + "," + cornerY + " Q" + cx + "," + topY + " " + (cx + hw) + "," + cornerY +
                " Q" + cx + "," + botY + " " + (cx - hw) + "," + cornerY + " Z";
    el.mouthInner.setAttribute("d", inner);
    el.mouthClipPath.setAttribute("d", inner);
    el.upperLip.setAttribute("d", "M" + (cx - hw - 1) + "," + cornerY + " Q" + cx + "," + (topY - 2) + " " + (cx + hw + 1) + "," + cornerY);
    el.lowerLip.setAttribute("d", "M" + (cx - hw + 3) + "," + (cornerY + 2) + " Q" + cx + "," + (botY + 4) + " " + (cx + hw - 3) + "," + (cornerY + 2));
    el.lipShine.setAttribute("cx", cx + 3); el.lipShine.setAttribute("cy", botY + 3);
    el.teeth.setAttribute("y", topY - 1);
    el.teeth.setAttribute("opacity", open > 0.2 ? 1 : 0);
    el.tongue.setAttribute("cy", botY + 2);
  }

  function setArm(a) {
    a.g.setAttribute("transform", "rotate(" + (a.angle * a.s * -1) + " " + (a.px - 12 * a.s) + " 440)");
  }

  function update(st) {
    // st: { t (s), talking, mouthTarget, closure, wordPulse }
    var t = st.t;

    // mouth: speech envelope + per-word shape changes
    S.mouthOpen += (Math.max(st.mouthTarget, st.talking ? 0 : (C.bigSmile ? 0.22 : 0)) - S.mouthOpen) * 0.4;
    if (st.wordPulse > 0.9) { S.mouthW = 0.78 + Math.random() * 0.38; if (Math.random() < 0.18) S.browT = 1; }
    if (!st.talking) S.mouthW += (1 - S.mouthW) * 0.1;
    var smileT = st.talking ? 0.45 : (C.bigSmile ? 1.0 : 0.75) + 0.15 * Math.sin(t * 0.7);
    S.smile += (smileT - S.smile) * 0.08;
    mouth(S.mouthOpen, S.smile, S.mouthW);

    // eyebrows: quick raise, slow fall; also a gentle raise when starting to talk
    S.brow += (S.browT - S.brow) * 0.25; S.browT *= 0.93;
    el.brows.setAttribute("transform", "translate(0," + (-S.brow * 5) + ")");

    // blink
    el.eyes.forEach(function (e) { e.lid.setAttribute("height", (st.closure * 22).toFixed(2)); });

    // gaze: glance around when idle, mostly look at the viewer when talking
    if (t > S.nextGaze) {
      var lookAway = st.talking ? Math.random() < 0.25 : Math.random() < 0.6;
      S.gx = lookAway ? (Math.random() * 7 - 3.5) : 0;
      S.gy = lookAway ? (Math.random() * 3 - 1.8) : 0;
      S.nextGaze = t + 0.7 + Math.random() * 2.2;
    }
    S.gazeX += (S.gx - S.gazeX) * 0.35; S.gazeY += (S.gy - S.gazeY) * 0.35;
    el.eyes.forEach(function (e) { e.iris.setAttribute("transform", "translate(" + S.gazeX.toFixed(2) + "," + S.gazeY.toFixed(2) + ")"); });

    // head: idle sway, livelier tilts and nods while talking, follows gaze a little
    var rot = 1.6 * Math.sin(t * 0.9) + S.gazeX * 0.35 + (st.talking ? 2.6 * Math.sin(t * 2.2) + 1.2 * Math.sin(t * 5.3) : 0);
    var nod = (st.talking ? 2.2 * Math.sin(t * 4.4) : 0.8 * Math.sin(t * 1.3)) + st.wordPulse * 1.2;
    var breathe = Math.sin(t * 2 * Math.PI / 4);
    el.head.setAttribute("transform", "translate(0," + (nod - breathe * 1.2).toFixed(2) + ") rotate(" + rot.toFixed(2) + " 200 280)");
    el.body.setAttribute("transform", "translate(0," + (-breathe * 1.5).toFixed(2) + ")");

    // hand gestures while talking: raise one or both hands, small movements, then lower
    if (st.talking && t > S.nextGesture) {
      var pick = Math.random();
      el.armL.target = pick < 0.45 || pick > 0.8 ? 4 + Math.random() * 10 : 125;
      el.armR.target = pick >= 0.45 ? 4 + Math.random() * 10 : 125;
      S.gestureUntil = t + 1.1 + Math.random() * 0.9;
      S.nextGesture = S.gestureUntil + 0.6 + Math.random() * 1.8;
    }
    if (t > S.gestureUntil || !st.talking) { el.armL.target = 125; el.armR.target = 125; }
    [el.armL, el.armR].forEach(function (a, i) {
      var wiggle = a.target < 30 ? 3 * Math.sin(t * 6 + i) : 0;
      a.angle += (a.target + wiggle - a.angle) * 0.1;
      setArm(a);
    });
  }

  window.Character = { mount: mount, update: update };
})();
