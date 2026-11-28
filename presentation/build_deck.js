/*
 * T18: the 10-minute talk, black on white (conference style).
 *
 *   npm install pptxgenjs@3.12.0          (once, anywhere on NODE_PATH)
 *   FIG_MONO=1 python experiments/fig_trips.py   (and fig_waits, fig_trip_time,
 *       sensitivity.py --plot-only: the black-and-white figures in figures/mono/)
 *   node presentation/build_deck.js
 *
 * Writes presentation/heat_aware_ev_talk.pptx. Every number on the slides
 * comes from docs/T17-more-trips.md, the report (report/main.tex) and
 * experiments/results/; speaker notes hold the script and timing.
 */
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { addAnimations } = require("./animate.js");

const ROOT = path.resolve(__dirname, "..");
// colour figures (figures/); DECK_MONO=1 uses the black-and-white ones (figures/mono/)
const FIG = (name) => path.join(ROOT, "figures", process.env.DECK_MONO === "1" ? "mono" : "", name);
// width / height of a PNG, read from its header
const pngRatio = (file) => { const b = fs.readFileSync(file); return b.readUInt32BE(16) / b.readUInt32BE(20); };
const OUT = path.join(__dirname, "heat_aware_ev_talk.pptx");

// ---------------------------------------------------------------- theme
const THEME = {
  name: "Conference Mono",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "000000", lt1: "FFFFFF", dk2: "404040", lt2: "F2F2F2",
    accent1: "000000", accent2: "595959", accent3: "808080",
    accent4: "A6A6A6", accent5: "D9D9D9", accent6: "262626",
    hlink: "000000", folHlink: "404040",
  },
};
const BLACK = "000000", DARK = "404040", MID = "595959", RULE = "BFBFBF", FILL = "F2F2F2";
const W = 13.333, H = 7.5, M = 0.6;           // LAYOUT_WIDE, margin
const FOOTER = "Alsuhaibani & Balkhair  ·  Heat-Aware EV Trip Planning  ·  CS 220, KAUST";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Heat-Aware EV Trip Planning";
pres.author = "Turki Alsuhaibani, Mohammed Balkhair";
pres.subject = "CS 220 course project, 10-minute talk";

pres.defineSlideMaster({
  title: "TITLE_SLIDE",
  background: { color: "FFFFFF" },
  objects: [],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  margin: [0.5, M, 0.7, M],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.8,
        fontSize: 30, bold: true, color: BLACK, align: "left", valign: "middle", margin: 0 },
      text: "" } },
    { line: { x: M, y: 6.95, w: W - 2 * M, h: 0, line: { color: RULE, width: 0.75 } } },
    { text: { text: FOOTER, options: { x: M, y: 7.0, w: 9, h: 0.3, fontSize: 11, color: MID, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 11, color: MID, align: "right" },
});

// ---------------------------------------------------------------- helpers
// a number never breaks away from its unit ("90 %", "381 km", "15 min")
const nb = (s) => s.replace(/(\d) (?=%|km\b|min\b|h\b|°C|kWh\b|kW\b|m\b)/g, "$1 ");
const nbAll = (t) => (typeof t === "string" ? nb(t) : t.map((r) => ({ ...r, text: nb(r.text) })));
const text = (slide, t, o) => slide.addText(nbAll(t), { isTextBox: true, margin: 0, color: BLACK, fontSize: 18, valign: "top", ...o });
const bullets = (items, o = {}) => items.map((it, i) => {
  const t = typeof it === "string" ? it : it.text;
  const extra = typeof it === "string" ? {} : it.options;
  return { text: t, options: { bullet: { indent: 18 }, paraSpaceAfter: 8, breakLine: i < items.length - 1, ...o, ...extra } };
});
const cite = (slide, t) => text(slide, t, { x: M, y: 6.5, w: W - 2 * M, h: 0.35, fontSize: 11, color: MID, italic: true });
// Click animations: give a shape objectName "anim:N" and it appears on click N
// of its slide (shapes with the same N appear together); "animp:N" makes the
// paragraphs of a text box appear one per click from N on (animate.js).
const A = (n) => ({ objectName: `anim:${n}` });
const AP = (n) => ({ objectName: `animp:${n}` });
const box = (slide, x, y, w, h, o = {}) => slide.addShape(pres.shapes.RECTANGLE,
  { x, y, w, h, fill: { color: o.fill || "FFFFFF" }, line: { color: o.line || BLACK, width: o.lw || 1 },
    ...(o.objectName ? { objectName: o.objectName } : {}) });
const arrow = (slide, x1, y1, x2, y2, o = {}) => slide.addShape(pres.shapes.LINE,
  { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipV: y2 < y1, line: { color: BLACK, width: 1.25, endArrowType: "triangle" }, ...o });
const image = (slide, file, x, y, w, ratio, o = {}) =>
  slide.addImage({ path: FIG(file), x, y, w, h: w / (ratio || pngRatio(FIG(file))), ...o });
// a figure as large as fits in the box (x, y, maxW, maxH), centred across it
const fitImage = (slide, file, x, y, maxW, maxH, o = {}) => {
  const r = pngRatio(FIG(file));
  const w = Math.min(maxW, maxH * r), h = w / r;
  slide.addImage({ path: FIG(file), x: x + (maxW - w) / 2, y, w, h, ...o });
  return { w, h };
};
const content = (title, section) => {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
};

// ================================================================ 1. title
pres.addSection({ title: "Introduction" });
{
  const s = pres.addSlide({ masterName: "TITLE_SLIDE", sectionTitle: "Introduction" });
  text(s, "Heat-Aware EV Trip Planning", { x: M, y: 1.9, w: W - 2 * M, h: 1.0, fontSize: 40, bold: true, align: "center" });
  text(s, "When to leave, where to charge, and when to wait in a hot climate",
    { x: M, y: 2.95, w: W - 2 * M, h: 0.6, fontSize: 22, color: DARK, align: "center" });
  s.addShape(pres.shapes.LINE, { x: 4.67, y: 3.85, w: 4.0, h: 0, line: { color: RULE, width: 0.75 } });
  text(s, "Turki Alsuhaibani   ·   Mohammed Balkhair", { x: M, y: 4.2, w: W - 2 * M, h: 0.5, fontSize: 20, align: "center" });
  text(s, "King Abdullah University of Science and Technology (KAUST)",
    { x: M, y: 4.75, w: W - 2 * M, h: 0.4, fontSize: 16, color: DARK, align: "center" });
  text(s, "CS 220 course project", { x: M, y: 5.2, w: W - 2 * M, h: 0.4, fontSize: 16, color: DARK, align: "center" });
  s.addNotes("(0:15) Good morning. We are Turki Alsuhaibani and Mohammed Balkhair. Our project is about planning an electric-vehicle trip in a hot climate: when to leave, where to charge, and when to wait for a cooler hour.");
}

// ================================================================ 2. motivation
{
  const s = content("Heat changes an EV trip hour by hour", "Introduction");
  const cw = (W - 2 * M - 0.5) / 2;
  [[M, "+22 %", "energy per km at 40 °C vs 22–23 °C",
    "more than 3,000 trips of an EV in Kuwait: air-conditioning and battery cooling [Hamwi 2022]"],
   [M + cw + 0.5, "86 → 169 min", "same fast charge, winter vs peak summer",
    "air-cooled charger in Qatar cuts its power to protect itself [Krama 2026]"]].forEach(([x, big, what, src], k) => {
    box(s, x, 1.45, cw, 2.35, { line: RULE, ...A(k + 1) });
    text(s, big, { x: x + 0.3, y: 1.6, w: cw - 0.6, h: 0.95, fontSize: 48, bold: true, ...A(k + 1) });
    text(s, what, { x: x + 0.3, y: 2.6, w: cw - 0.6, h: 0.5, fontSize: 18, ...A(k + 1) });
    text(s, src, { x: x + 0.3, y: 3.1, w: cw - 0.6, h: 0.55, fontSize: 14, color: MID, ...A(k + 1) });
  });
  text(s, "Both effects follow the clock. For a 926 km summer trip from Riyadh to Jeddah:",
    { x: M, y: 4.15, w: W - 2 * M, h: 0.45, fontSize: 18, bold: true, ...A(3) });
  text(s, bullets(["When should the car leave?",
    "At which chargers should it stop, and how much should it charge at each?",
    "Is it worth waiting at a charger for a cooler hour?"]),
    { x: M, y: 4.7, w: W - 2 * M, h: 1.6, fontSize: 18, ...AP(4) });
  s.addNotes("(0:45) An EV's range depends on the weather. In Kuwait, data from 3,000 trips show 22 percent more energy per kilometre at 40 degrees. In Qatar, the same fast charge took 86 minutes in winter and 169 in peak summer. Both effects follow the clock. So for a summer trip from Riyadh to Jeddah: when to leave, where to charge and how much, and is it worth waiting for a cooler hour?");
}

// ================================================================ 3. problem
{
  const s = content("Problem: the earliest safe arrival under hourly heat", "Introduction");
  const y = 1.5, h = 3.05;
  box(s, M, y, 4.3, h, { line: BLACK, ...A(1) });
  text(s, "Inputs", { x: M + 0.25, y: y + 0.15, w: 3.8, h: 0.4, fontSize: 18, bold: true, ...A(1) });
  text(s, bullets(["Road graph with DC fast chargers", "Vehicle: driving energy e(edge, °C), charging power p(battery, °C)",
    "Trip: origin, destination, start time, start charge", "Hourly temperature forecast T(place, hour)"], { paraSpaceAfter: 6 }),
    { x: M + 0.25, y: y + 0.6, w: 3.85, h: h - 0.75, fontSize: 15, ...A(1) });
  box(s, 5.55, y + 0.9, 2.2, 1.25, { fill: FILL, ...A(2) });
  text(s, "Planner", { x: 5.55, y: y + 0.9, w: 2.2, h: 1.25, fontSize: 20, bold: true, align: "center", valign: "middle", ...A(2) });
  arrow(s, M + 4.3, y + 1.52, 5.55, y + 1.52, A(2));
  arrow(s, 7.75, y + 1.52, 8.43, y + 1.52, A(3));
  box(s, 8.43, y, 4.3, h, { line: BLACK, ...A(3) });
  text(s, "Output: one plan", { x: 8.68, y: y + 0.15, w: 3.8, h: 0.4, fontSize: 18, bold: true, ...A(3) });
  text(s, bullets(["Route and charging stops", "How much to charge at each stop",
    "How long to wait at the start or at a stop", "Arrival time"], { paraSpaceAfter: 6 }),
    { x: 8.68, y: y + 0.6, w: 3.85, h: h - 0.75, fontSize: 15, ...A(3) });
  text(s, [
    { text: "Objective: ", options: { bold: true } },
    { text: "minimise arrival time (driving + charging + waiting), never going below a 10 % battery reserve.", options: { breakLine: true } },
    { text: "Research question: ", options: { bold: true } },
    { text: "What is the fastest feasible plan when heat changes driving energy and charging speed hour by hour, and what do today’s assumptions cost in summer?" }],
    { x: M, y: 4.85, w: W - 2 * M, h: 1.4, fontSize: 17, paraSpaceAfter: 8, ...A(4) });
  s.addNotes("(0:40) The input is a road graph with DC chargers, a vehicle whose driving energy and charging power depend on temperature, the trip, and an hourly forecast. The output is one plan: route, stops, how much to charge, and how long to wait. We want the earliest arrival that never goes below a 10 percent reserve.");
}

// ================================================================ 4. related work
pres.addSection({ title: "Related work and contribution" });
{
  const s = content("Related work: no planner covers all five pieces", "Related work and contribution");
  const Y = "✓", N = "–";
  const hdr = ["Closest work", "Hourly heat", "Heat slows charging", "Waiting as a decision", "Exact search", "Hot climate", "Where it stops"];
  const rows = [
    ["CHArge [Baum 2019]", N, N, N, Y, N, "energy and charging fixed in time"],
    ["Zhang 2025", N, N, N, N, N, "heat per place, cold climate, heuristic"],
    ["Aghalari 2021", N, Y, N, N, N, "one temperature per instance, cold"],
    ["Osorio-Castañeda 2025", Y, N, Y, "?", "?", "no charging stops to plan"],
    ["Lera-Romero 2020", N, N, Y, Y, N, "time effects from traffic, not heat; fleet"],
    ["This work", Y, Y, Y, Y, Y, "single EV trip, Saudi Arabia"],
  ];
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 15, color: BLACK, valign: "middle", ...o } });
  const sym = (t, last) => cell(t, { align: "center", fontFace: "Segoe UI Symbol", fontSize: 17, bold: last });
  const tbl = [hdr.map((t, i) => cell(t, { bold: true, align: i && i < 6 ? "center" : "left", fontSize: 14,
    border: [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }] }))];
  rows.forEach((r, k) => {
    const last = k === rows.length - 1;
    const b = [{ type: last ? "solid" : "none", pt: 1, color: BLACK }, { type: "none" },
      { type: "solid", pt: last ? 1.5 : 0.5, color: last ? BLACK : RULE }, { type: "none" }];
    tbl.push(r.map((t, i) => (i && i < 6 ? sym(t, last) : cell(t, { bold: last && i === 0, color: i === 6 ? DARK : BLACK, fontSize: i === 6 ? 14 : 15 })))
      .map((c) => ({ text: c.text, options: { ...c.options, border: b } })));
  });
  s.addTable(tbl, { x: M, y: 1.45, w: W - 2 * M, colW: [2.6, 1.05, 1.25, 1.3, 1.05, 1.05, 3.833], rowH: 0.52 });
  text(s, "Once costs change with the hour, arriving earlier is no longer always better (FIFO fails), so waiting can be part of the fastest plan [Orda & Rom 1990]. No prior work combines hourly heat, heat-dependent charging, waiting and an exact search for one EV trip.",
    { x: M, y: 5.35, w: W - 2 * M, h: 1.0, fontSize: 16, ...A(1) });
  cite(s, "✓ covered   – not covered   ? not stated in the parts we read");
  s.addNotes("(0:55) We judged the closest work against five pieces. CHArge is the strongest exact EV planner, but nothing in it depends on the hour. Zhang and Aghalari model temperature, but for cold climates, without time, and with heuristics. Osorio-Castañeda and colleagues have hourly heat and waiting but no charging stops, and Lera-Romero and colleagues solve a time-dependent EV routing problem exactly, but their time effects come from traffic, not heat. Orda and Rom showed that when arriving earlier is not always better, waiting can be optimal. No work combines all five: that is our gap.");
}

// ================================================================ 5. contributions
{
  const s = content("Our contributions", "Related work and contribution");
  const items = [
    ["1", "Formulation", "A state is (place, battery, clock time). Waiting is an action like driving and charging; heat enters driving energy and charging power through the clock time of each action."],
    ["2", "Exact search", "A* with an admissible heuristic h₂ and a safe pruning rule that, unlike the usual FIFO shortcut, never loses a plan."],
    ["3", "Real Saudi evaluation", "OpenStreetMap roads, 98 DC chargers, ERA5 hourly temperatures; 6 long trips between 6 cities, every departure hour, summer and winter."],
    ["4", "Evidence", "Heat-blind plans run below the reserve, even for careful drivers who fill up or leave at night; heat-aware plans without waiting often find nothing; ours is safe on 575 of 576 departures."],
  ];
  items.forEach(([n, head, body], i) => {
    const y = 1.5 + i * 1.22;
    s.addShape(pres.shapes.OVAL, { x: M, y: y + 0.05, w: 0.6, h: 0.6, fill: { color: "FFFFFF" }, line: { color: BLACK, width: 1.25 }, ...A(i + 1) });
    text(s, n, { x: M, y: y + 0.05, w: 0.6, h: 0.6, fontSize: 20, bold: true, align: "center", valign: "middle", ...A(i + 1) });
    text(s, head, { x: M + 0.9, y, w: 3.3, h: 0.7, fontSize: 20, bold: true, valign: "middle", ...A(i + 1) });
    text(s, body, { x: M + 4.4, y: y - 0.05, w: W - 2 * M - 4.4, h: 0.95, fontSize: 16, valign: "middle", ...A(i + 1) });
  });
  s.addNotes("(0:35) From that review, our contributions are four: a formulation where time is part of the state and waiting is an action; an exact A* search with a pruning rule that never loses a plan; an evaluation on real Saudi data; and the evidence, which I show in the results.");
}

// ================================================================ 6. method: state and actions
pres.addSection({ title: "Method" });
{
  const s = content("Method: search over place, battery and time", "Method");
  // state box and three actions
  const sx = M, sy = 2.75;
  box(s, sx, sy, 1.9, 0.8, { fill: FILL });
  text(s, "(v, b, t)", { x: sx, y: sy, w: 1.9, h: 0.8, fontSize: 22, bold: true, align: "center", valign: "middle" });
  text(s, "place, battery, clock", { x: sx - 0.2, y: sy + 0.85, w: 2.3, h: 0.35, fontSize: 13, color: MID, align: "center" });
  const acts = [
    ["drive", "(u, b − e, t + τ)", "energy e = κ · length · φ(°C at the hours driven)"],
    ["charge", "(v, b′, t + Δ)", "time Δ from power p(b, °C at the hours charged)"],
    ["wait", "(v, b, t + w)", "no energy; moves the hour of the next action"],
  ];
  acts.forEach(([a, st, note], i) => {
    const y = 1.55 + i * 1.3, an = A(i + 1);
    arrow(s, sx + 1.9, sy + 0.4, 4.4, y + 0.4, an);
    const lab = [[2.85, 2.05], [3.0, 2.82], [2.6, 4.15]][i];       // beside each arrow
    text(s, a, { x: lab[0], y: lab[1], w: 1.0, h: 0.35, fontSize: 16, italic: true, align: "center", ...an });
    box(s, 4.4, y, 2.6, 0.8, an);
    text(s, st, { x: 4.4, y, w: 2.6, h: 0.8, fontSize: 17, align: "center", valign: "middle", ...an });
    text(s, note, { x: 7.2, y, w: 5.5, h: 0.8, fontSize: 15, valign: "middle", color: DARK, ...an });
  });
  text(s, [
    { text: "Heat enters only through the clock time of an action. ", options: { bold: true } },
    { text: "Driving energy: φ = 1.0 at 20–25 °C up to 1.085 at 44 °C (Kuwait data, highway speed). Charging: full power to 40 °C, down to 0.51 at 50 °C (Qatar). Battery in 0.1 % steps, time in 15-min slots, waits of 15/60/120 min at chargers and the start." }],
    { x: M, y: 5.5, w: W - 2 * M, h: 0.95, fontSize: 15, ...A(4) });
  s.addNotes("(0:45) A state is place, battery and clock time. Drive uses energy that depends on the temperature at the hours driven. Charge takes a time that depends on the charging power at that temperature. Wait uses no energy but moves the hour of the next action. So heat enters only through the clock.");
}

// ================================================================ 7. why waiting
{
  const s = content("Why waiting must be an action", "Method");
  text(s, "Riyadh → Jeddah without Tesla’s planned sites: a full car at Al Quwayiyah, 381 km before the next charger (Zalim). Real ERA5 heat, 23 July 2025. It may use at most 90 % of the battery (10 % reserve).",
    { x: M, y: 1.45, w: 6.2, h: 1.05, fontSize: 16 });
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 17, color: BLACK, align: "center", valign: "middle", ...o } });
  const head = (t) => cell(t, { bold: true, border: [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }] });
  const rule = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: RULE }, { type: "none" }];
  const rows = [["14:00", "94.1 %", "no"], ["18:00", "92.2 %", "no"], ["21:00", "90.7 %", "no"], ["22:15", "89.9 %", "yes"]];
  s.addTable([[head("Leave at"), head("Battery used"), head("Fits?")],
    ...rows.map((r, i) => r.map((t) => cell(t, { bold: i === 3, border: i === 3 ? [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1.5, color: BLACK }, { type: "none" }] : rule })))],
    { x: M, y: 2.6, w: 6.2, colW: [2.0, 2.2, 2.0], rowH: 0.55 });
  const rx = 7.5, rw = W - M - rx;
  box(s, rx, 1.5, rw, 1.6, { line: RULE, ...A(1) });
  text(s, "Planner without waiting", { x: rx + 0.25, y: 1.6, w: rw - 0.5, h: 0.45, fontSize: 18, bold: true, ...A(1) });
  text(s, "Can only drive now; the battery is already full. Breaks the reserve: no plan.", { x: rx + 0.25, y: 2.05, w: rw - 0.5, h: 0.9, fontSize: 16, ...A(1) });
  box(s, rx, 3.35, rw, 1.6, { line: BLACK, lw: 1.5, ...A(2) });
  text(s, "Our planner", { x: rx + 0.25, y: 3.45, w: rw - 0.5, h: 0.45, fontSize: 18, bold: true, ...A(2) });
  text(s, "Charges, waits until 22:15, when the air on the stretch is 36 °C instead of 43.6 °C at 15:00, and crosses safely.", { x: rx + 0.25, y: 3.9, w: rw - 0.5, h: 0.9, fontSize: 16, ...A(2) });
  text(s, "Hourly heat breaks FIFO: being at the charger at 22:15 is better than being there at 14:00. The usual shortcut (discard a later arrival at a visited place) would throw that plan away, so time must be part of the state.",
    { x: M, y: 5.45, w: W - 2 * M, h: 0.95, fontSize: 16, ...A(3) });
  s.addNotes("(0:40) Why must waiting be an action? Take Riyadh to Jeddah without Tesla's planned sites: a full car at Al Quwayiyah, 381 kilometres before the next charger. Under the real temperatures of 23 July, leaving at 14:00 uses 94.1 percent of the battery, more than the 90 allowed; only from 22:15 does it fit. A planner that cannot wait has no plan; ours waits and crosses. This also breaks the usual FIFO shortcut, so time must be part of the state.");
}

// ================================================================ 8. A* and pruning
{
  const s = content("Exact and fast: A* with h₂ and a safe pruning rule", "Method");
  const cw = (W - 2 * M - 0.5) / 2;
  box(s, M, 1.45, cw, 2.35, { line: RULE, ...A(1) });
  text(s, "Heuristic (lower bound on minutes left)", { x: M + 0.25, y: 1.55, w: cw - 0.5, h: 0.45, fontSize: 18, bold: true, ...A(1) });
  const f = { fontFace: "Cambria Math", fontSize: 17 }, sub = { ...f, subscript: true };
  text(s, [{ text: "h", options: f }, { text: "2", options: sub }, { text: "(v, b) = D(v) + max(0, E", options: f },
    { text: "min", options: sub }, { text: "(v) − (b − r)·B) / P", options: f }, { text: "max", options: sub }],
    { x: M + 0.25, y: 2.05, w: cw - 0.5, h: 0.5, ...A(1) });
  text(s, "fastest remaining drive + the energy that must still be charged at the fastest possible power. Never overestimates at any hour, so the first goal A* reaches is the fastest plan.",
    { x: M + 0.25, y: 2.6, w: cw - 0.5, h: 1.1, fontSize: 15, color: DARK, ...A(1) });
  const x2 = M + cw + 0.5;
  box(s, x2, 1.45, cw, 2.35, { line: RULE, ...A(2) });
  text(s, "Safe pruning (skip a state that cannot help)", { x: x2 + 0.25, y: 1.55, w: cw - 0.5, h: 0.45, fontSize: 18, bold: true, ...A(2) });
  text(s, bullets(["Where the car may wait: an earlier visit with at least as much charge could wait until now",
    "Elsewhere: only the same place at the same time with at least as much charge"], { paraSpaceAfter: 6 }),
    { x: x2 + 0.25, y: 2.05, w: cw - 0.5, h: 1.65, fontSize: 15, ...A(2) });
  // checks: three stat callouts
  const stats = [["96 / 96", "real-trip searches: A* returns the same cost as UCS (h = 0)"],
    ["94.6 %", "fewer states than UCS"],
    ["0", "cost changes from pruning (random and real graphs)"]];
  const sw = (W - 2 * M - 1.0) / 3;
  stats.forEach(([big, small], i) => {
    const x = M + i * (sw + 0.5);
    text(s, big, { x, y: 4.2, w: sw, h: 0.9, fontSize: 40, bold: true, align: "center", ...A(i + 3) });
    text(s, small, { x, y: 5.1, w: sw, h: 0.7, fontSize: 15, color: DARK, align: "center", ...A(i + 3) });
  });
  cite(s, "All 1,728 runs (6 trips × 2 charger cases × 2 days × 24 hours × 3 planners) take minutes on a laptop.");
  s.addNotes("(0:40) We search with A*. The heuristic adds the fastest remaining drive and the energy still to be charged at the fastest power, so it never overestimates and A* returns the fastest plan. Pruning skips only states that provably cannot help. On all real test searches A* matched uniform-cost search, with 95 percent fewer states.");
}

// ================================================================ 9. setup
pres.addSection({ title: "Evaluation" });
{
  const s = content("Experimental setup: real Saudi data", "Evaluation");
  const steps = [["Roads", "OpenStreetMap motorways and trunk roads, each trip on its own 25 km corridor"],
    ["Chargers", "98 DC chargers (18 coming soon): EVIQ, Tesla, OSM, PlugShare"],
    ["Heat", "ERA5 hourly 2 m temperature: hottest July day and a median January day, 2025"],
    ["Trips", "6 long trips between 6 cities, 736–1,328 km"]];
  const bw = 2.75, gap = (W - 2 * M - 4 * bw) / 3;
  steps.forEach(([h, b], i) => {
    const x = M + i * (bw + gap), an = A(i + 1);
    box(s, x, 1.5, bw, 1.9, { line: BLACK, ...an });
    text(s, h, { x: x + 0.2, y: 1.6, w: bw - 0.4, h: 0.45, fontSize: 18, bold: true, ...an });
    text(s, b, { x: x + 0.2, y: 2.05, w: bw - 0.4, h: 1.25, fontSize: 14, ...an });
    if (i < 3) arrow(s, x + bw, 2.45, x + bw + gap, 2.45, A(i + 2));
  });
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 14, color: BLACK, valign: "middle", ...o } });
  const top = [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }];
  const mid = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: RULE }, { type: "none" }];
  const end = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1.5, color: BLACK }, { type: "none" }];
  const row = (a, b, c, o) => [cell(a, o), cell(b, o), cell(c, o)];
  s.addTable([
    row("Planner", "What it plans with", "May wait?", { bold: true, border: top }),
    row("P1: heat-blind", "assumes 25 °C everywhere", "no", { border: mid }),
    row("B1: careful driver", "as P1, but always charges to 100 %", "no", { border: mid }),
    row("B2: + travels at night", "as B1; summer trips leave at 20:00", "at home only", { border: mid }),
    row("P2: heat-aware", "real hourly ERA5", "no", { border: mid }),
    row("P3: ours", "real hourly ERA5", "yes", { bold: true, border: end }),
  ], { x: M, y: 3.7, w: 7.6, colW: [2.35, 3.75, 1.5], rowH: 0.4 });
  text(s, bullets(["Every plan replayed in a simulator under the real temperatures",
    "24 departure hours × 2 days × 2 charger cases (with and without Tesla’s planned sites)",
    "75 kWh car, 150 kW peak charging, start at 90 %, 10 % reserve"], { paraSpaceAfter: 6 }),
    { x: 8.6, y: 3.75, w: W - M - 8.6, h: 2.6, fontSize: 15, ...AP(5) });
  s.addNotes("(0:50) Everything is real data: OpenStreetMap roads, 98 DC chargers, and ERA5 hourly temperatures for a hot July day and a January day. Six long trips between six cities. P1 assumes 25 degrees, as ordinary planners do. Because a careful driver would do better than that, we added two realistic drivers: B1 always charges to 100 percent, and B2 also waits at home and leaves at 20:00 in summer. P2 uses the real heat but cannot wait, and P3 is ours. Every plan is replayed under the real temperatures, at every departure hour.");
}

// ================================================================ 10. the network
{
  const s = content("The setting: six trips, 98 chargers, afternoon heat", "Evaluation");
  const { w } = fitImage(s, "fig_network.png", M, 1.2, 8.3, 5.3);
  const rx = M + 8.3 + 0.3, rw = W - M - rx;
  text(s, bullets(["Colour: air temperature at 15:00 on 23 July 2025, 43–45 °C inland",
    "Dashed: 381 km with no DC charger, Riyadh → Dammam, and Riyadh → Jeddah without Tesla’s planned sites (blue)",
    "The car’s range from 100 % to the 10 % reserve: 397 km at best, about 365 km at 44 °C"], { paraSpaceAfter: 10 }),
    { x: rx, y: 1.45, w: rw, h: 4.6, fontSize: 15, ...AP(1) });
  s.addNotes("(0:40) Here is the setting on one map: the roads of the six trips, the 98 DC chargers, and the temperature at three in the afternoon of our summer day, 43 to 45 degrees inland. The dashed stretches are 381 kilometres with no DC charger: on the way to Dammam always, and to Jeddah if Tesla's planned sites are not built. The car's range is 397 kilometres at best and about 365 at 44 degrees, so these stretches can only be crossed at the right hour.");
}

// ================================================================ 11. results: the comparison
{
  const s = content("Results: ours is safe where every other approach fails", "Evaluation");
  fitImage(s, "fig_compare.png", M, 1.2, W - 2 * M, 3.95);
  const stats = [["99.8 %", "ours: safe on 575 of 576 departures"],
    ["41–46 %", "careful heat-blind drivers (fill up, travel at night)"],
    ["55 %", "heat-aware without waiting: the rest have no plan"]];
  const sw = (W - 2 * M - 1.0) / 3;
  stats.forEach(([big, small], i) => {
    const x = M + i * (sw + 0.5);
    text(s, big, { x, y: 5.2, w: sw, h: 0.75, fontSize: 36, bold: true, align: "center", ...A(i + 1) });
    text(s, small, { x, y: 5.95, w: sw, h: 0.5, fontSize: 15, color: DARK, align: "center", ...A(i + 1) });
  });
  s.addNotes("(0:55) This is the main result. Each bar is one trip's 96 departures; the filled part is the share with a safe plan under the real temperatures. Ignoring the heat, P1 is safe on 28 percent. The careful drivers do better, 41 and 46 percent, but not one Dammam departure is safe: a full battery still arrives below the reserve, and leaving at night does not control when the long stretch is crossed. P2 is always safe but has no plan on 45 percent of departures. Ours is safe on 575 of 576, and on the last one no safe plan exists.");
}

// ================================================================ 10. results: all trips
{
  const s = content("Results: P3 is safe whenever a safe plan exists", "Evaluation");
  fitImage(s, "fig_trips.png", M, 1.25, W - 2 * M, 3.0);
  const stats = [["575 / 576", "P3 departures with a safe plan; on the other one, no safe plan exists"],
    ["24 / 24", "Dammam trips: P1 hours below the reserve (down to 1.6 %)"],
    ["1–8 / 24", "Dammam trips: P2 hours with any plan at all"]];
  const sw = (W - 2 * M - 1.0) / 3;
  stats.forEach(([big, small], i) => {
    const x = M + i * (sw + 0.5);
    text(s, big, { x, y: 4.45, w: sw, h: 0.8, fontSize: 36, bold: true, align: "center", ...A(i + 1) });
    text(s, small, { x, y: 5.25, w: sw, h: 0.65, fontSize: 15, color: DARK, align: "center", ...A(i + 1) });
  });
  cite(s, "Where no wait is needed (Riyadh → Madinah, Makkah → Buraydah), P2 and P3 are both safe and equally fast; P3 is never slower than P2.");
  s.addNotes("(0:55) Each cell counts how many of the 24 departure hours fail. P3, the third column of each block, is zero almost everywhere: 575 of 576 departures are safe, and on the one exception no safe plan exists at all. The Dammam trips are the strongest evidence: the heat-blind P1 goes below the reserve on every hour, down to 1.6 percent, and P2 finds a plan on only 1 to 8 hours. Where waiting is not needed, like Riyadh to Madinah, P2 and P3 are both safe and equally fast.");
}

// ================================================================ 11. results: waiting
{
  const s = content("Where the gain comes from: waiting for the right hour", "Evaluation");
  fitImage(s, "fig_waits.png", M, 1.2, 7.9, 5.2);
  const rx = M + 7.9 + 0.4, rw = W - M - rx;
  text(s, "Riyadh → Jeddah without Tesla’s planned sites: a 381 km leg with no charger.", { x: rx, y: 1.35, w: rw, h: 0.9, fontSize: 16, bold: true, ...A(1) });
  text(s, bullets(["Summer: P3 waits at Al Quwayiyah until 22:15 and crosses at night (16 of 24 departures)",
    "Winter: it waits until the morning warms up (07:45 or 09:45), when cabin heating costs less (13 of 24)",
    "P2 cannot wait: no plan on 16 of 24 summer departures",
    "P1 leaves anyway: below the reserve on 16 of 24"], { paraSpaceAfter: 8 }),
    { x: rx, y: 2.35, w: rw, h: 3.6, fontSize: 15, ...AP(2) });
  cite(s, "Grey: driving and charging; green: waiting. Top: temperature on the 381 km leg over two days.");
  s.addNotes("(0:45) Where does the gain come from? Riyadh to Jeddah without Tesla's planned sites has a 381 kilometre leg with no charger. Each bar is one departure; green is waiting. In summer P3 waits until 22:15 and crosses at night; in winter it waits until the morning warms up. P2 cannot wait, so it has no plan on 16 summer hours, and P1 simply goes, below the reserve.");
}

const backupRobustness = () => {
  const s = content("Backup: robust to the heat model", "Backup");
  fitImage(s, "fig_sensitivity.png", M, 1.2, W - 2 * M, 3.95);
  text(s, bullets([
    { text: "Heat effect at 50 %, 100 % and 150 % of our model (driving energy and charger derating together)" },
    { text: "At 50 % and 100 %, P3 never fails where a plan exists; P1 and P2 fail more as heat grows" },
    { text: "At 150 %, the summer Dammam trips almost never have a safe plan: P3 finds one on 8 of 144 departures and says so on the rest; P1 still plans, runs below the reserve, and strands on 20" }], { paraSpaceAfter: 6 }),
    { x: M, y: 5.3, w: W - 2 * M, h: 1.2, fontSize: 15 });
  s.addNotes("(backup, if asked how sure the heat numbers are) Our heat numbers come from two field studies, so we scaled the heat effect to half and to one and a half times. At half and full strength P3 never fails where a plan exists, while P1 and P2 fail more as the heat grows. At one and a half times, the summer Dammam trips almost never have a safe plan; P3 says so, while P1 still produces a plan that runs below the reserve or strands.");
};

// ================================================================ 12. conclusion
pres.addSection({ title: "Conclusion" });
{
  const s = content("Conclusion", "Conclusion");
  const cw = (W - 2 * M - 0.5) / 2;
  text(s, "Takeaways", { x: M, y: 1.4, w: cw, h: 0.45, fontSize: 20, bold: true });
  text(s, bullets(["Ignoring heat is unsafe: heat-blind plans run below the reserve",
    "Careful habits are not enough: filling up and leaving at night reach 41–46 %",
    "Knowing the heat is not enough: without waiting, many trips have no plan",
    "Waiting is the missing decision: it costs nothing when not needed",
    "Exact and fast: A* with h₂ and safe pruning, all runs in minutes"], { paraSpaceAfter: 10 }),
    { x: M, y: 1.95, w: cw, h: 3.6, fontSize: 17, ...AP(1) });
  const x2 = M + cw + 0.5;
  text(s, "Limitations and future work", { x: x2, y: 1.4, w: cw, h: 0.45, fontSize: 20, bold: true, ...A(6) });
  text(s, bullets(["Forecast assumed known; no queues at chargers",
    "Motorways and trunk roads only; coming-soon chargers counted as open",
    "Next: forecast uncertainty, charger queues, more routes as the DC network grows"], { paraSpaceAfter: 10 }),
    { x: x2, y: 1.95, w: cw, h: 3.4, fontSize: 17, ...A(6) });
  text(s, "Code, data and results: github.com/TurkiOS/heat-aware-ev-trip-planning",
    { x: M, y: 5.75, w: W - 2 * M, h: 0.45, fontSize: 15, color: DARK });
  s.addNotes("(0:30) To conclude: ignoring heat is unsafe, and careful habits like filling up or leaving at night do not fix it; knowing the heat is not enough without waiting; waiting is the missing decision, and it costs nothing when it is not needed. The main limitations are a known forecast and no queues at chargers. Thank you.");
}

// ================================================================ 13. questions
{
  const s = pres.addSlide({ masterName: "TITLE_SLIDE", sectionTitle: "Conclusion" });
  text(s, "Thank you", { x: M, y: 2.5, w: W - 2 * M, h: 1.0, fontSize: 40, bold: true, align: "center" });
  text(s, "Questions?", { x: M, y: 3.55, w: W - 2 * M, h: 0.7, fontSize: 26, color: DARK, align: "center" });
  text(s, "Turki Alsuhaibani  ·  Mohammed Balkhair  ·  KAUST", { x: M, y: 4.6, w: W - 2 * M, h: 0.45, fontSize: 16, color: MID, align: "center" });
}

// ================================================================ 14-15. backup: robustness, references
pres.addSection({ title: "Backup" });
backupRobustness();
{
  const s = content("Backup: safety does not cost time", "Backup");
  fitImage(s, "fig_trip_time_all.png", M, 1.2, 8.0, 5.3);
  const rx = M + 8.0 + 0.3, rw = W - M - rx;
  text(s, bullets(["Where P2 has a plan (318 departures), ours arrives at exactly the same time",
    "Where B1 or B2 is safe, ours is faster at every departure: median 30 min (charging to 100 % is slow)",
    "P1 is faster only where its plan goes below the reserve; it also arrives up to 45 min later than it promised",
    "Long waits only where nothing else is safe (the Dammam trips)"], { paraSpaceAfter: 10 }),
    { x: rx, y: 1.45, w: rw, h: 4.8, fontSize: 15 });
  s.addNotes("(backup, if asked whether waiting makes trips slower) Safety does not cost time. Wherever P2 has a plan, ours arrives at exactly the same time. Wherever the careful drivers are safe, ours is faster, by a median of 30 minutes, because charging to 100 percent is slow. P1 is faster only when its plan goes below the reserve. Our long trips are on the Dammam routes, where nothing else is safe at those hours.");
}
{
  const s = content("References", "Backup");
  const refs = [
    "M. Baum, J. Dibbelt, A. Gemsa, D. Wagner, T. Zündorf. Shortest feasible paths with charging stops for battery electric vehicles. Transportation Science, 2019.",
    "H. Hamwi, T. Rushby, M. Mahdy, A. S. Bahaj. Effects of high ambient temperature on electric vehicle efficiency and range: case study of Kuwait. Energies, 2022.",
    "A. Krama, N. F. Kamal, N. Sezer, S. Bayhan. Impact of extreme climatic conditions on fast EV charger performance: field experimental insights from Qatar. Energy Conversion and Management: X, 2026.",
    "L. Zhang et al. Co-optimization of charging strategies and route planning for variable-ambient-temperature long-haul electric vehicles. Sustainability, 2025.",
    "A. Aghalari, D. E. Salamah, C. Marino, M. Marufuzzaman. Electric vehicles fast charger location-routing problem under ambient temperature. Annals of Operations Research, 2021.",
    "C. D. Osorio-Castañeda, J. P. Orejuela-Cabrera, J. J. Bravo-Bastidas. Refrigerated electric vehicle routing considering time-dependent temperature energy consumption models. Annals of Operations Research, 2025.",
    "G. Lera-Romero, J. J. Miranda-Bront, F. J. Soulignac. A branch-cut-and-price algorithm for the time-dependent electric vehicle routing problem with time windows. Optimization Online, 2020.",
    "A. Orda, R. Rom. Shortest-path and minimum-delay algorithms in networks with time-dependent edge-length. Journal of the ACM, 1990.",
    "S. Russell, P. Norvig. Artificial Intelligence: A Modern Approach. 2020.  ·  ABB E-mobility. Terra 360 UL data sheet.",
  ];
  text(s, refs.map((r, i) => ({ text: r, options: { bullet: { type: "number" }, paraSpaceAfter: 6, breakLine: i < refs.length - 1 } })),
    { x: M, y: 1.35, w: W - 2 * M, h: 5.4, fontSize: 13, valign: "top" });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  const n = await addAnimations(OUT);           // click-to-appear builds (animate.js)
  console.log(`animations: ${n} click steps`);
  // optional: write THEME's colours and name into the deck's theme part
  // (every colour on the slides is already set directly, so the deck looks
  // the same without it)
  if (process.env.PPTX_APPLY_THEME) {
    const { applyTheme } = require(process.env.PPTX_APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("wrote", path.relative(ROOT, OUT));
})();
