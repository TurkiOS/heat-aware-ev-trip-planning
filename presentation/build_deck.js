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
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const FIG = (name) => path.join(ROOT, "figures", "mono", name);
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
const box = (slide, x, y, w, h, o = {}) => slide.addShape(pres.shapes.RECTANGLE,
  { x, y, w, h, fill: { color: o.fill || "FFFFFF" }, line: { color: o.line || BLACK, width: o.lw || 1 } });
const arrow = (slide, x1, y1, x2, y2) => slide.addShape(pres.shapes.LINE,
  { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipV: y2 < y1, line: { color: BLACK, width: 1.25, endArrowType: "triangle" } });
const image = (slide, file, x, y, w, ratio) => slide.addImage({ path: FIG(file), x, y, w, h: w / ratio });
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
    "air-cooled charger in Qatar cuts its power to protect itself [Krama 2026]"]].forEach(([x, big, what, src]) => {
    box(s, x, 1.45, cw, 2.35, { line: RULE });
    text(s, big, { x: x + 0.3, y: 1.6, w: cw - 0.6, h: 0.95, fontSize: 48, bold: true });
    text(s, what, { x: x + 0.3, y: 2.6, w: cw - 0.6, h: 0.5, fontSize: 18 });
    text(s, src, { x: x + 0.3, y: 3.1, w: cw - 0.6, h: 0.55, fontSize: 14, color: MID });
  });
  text(s, "Both effects follow the clock. For a 950 km summer trip from Riyadh to Jeddah:",
    { x: M, y: 4.15, w: W - 2 * M, h: 0.45, fontSize: 18, bold: true });
  text(s, bullets(["When should the car leave?",
    "At which chargers should it stop, and how much should it charge at each?",
    "Is it worth waiting at a charger for a cooler hour?"]),
    { x: M, y: 4.7, w: W - 2 * M, h: 1.6, fontSize: 18 });
  s.addNotes("(0:45) An EV's range depends on the weather. In Kuwait, data from 3,000 trips show 22 percent more energy per kilometre at 40 degrees. In Qatar, the same fast charge took 86 minutes in winter and 169 in peak summer. Both effects follow the clock. So for a summer trip from Riyadh to Jeddah: when to leave, where to charge and how much, and is it worth waiting for a cooler hour?");
}

// ================================================================ 3. problem
{
  const s = content("Problem: the earliest safe arrival under hourly heat", "Introduction");
  const y = 1.5, h = 3.05;
  box(s, M, y, 4.3, h, { line: BLACK });
  text(s, "Inputs", { x: M + 0.25, y: y + 0.15, w: 3.8, h: 0.4, fontSize: 18, bold: true });
  text(s, bullets(["Road graph with DC fast chargers", "Vehicle: driving energy e(edge, °C), charging power p(battery, °C)",
    "Trip: origin, destination, start time, start charge", "Hourly temperature forecast T(place, hour)"], { paraSpaceAfter: 6 }),
    { x: M + 0.25, y: y + 0.6, w: 3.85, h: h - 0.75, fontSize: 15 });
  box(s, 5.55, y + 0.9, 2.2, 1.25, { fill: FILL });
  text(s, "Planner", { x: 5.55, y: y + 0.9, w: 2.2, h: 1.25, fontSize: 20, bold: true, align: "center", valign: "middle" });
  arrow(s, M + 4.3, y + 1.52, 5.55, y + 1.52);
  arrow(s, 7.75, y + 1.52, 8.43, y + 1.52);
  box(s, 8.43, y, 4.3, h, { line: BLACK });
  text(s, "Output: one plan", { x: 8.68, y: y + 0.15, w: 3.8, h: 0.4, fontSize: 18, bold: true });
  text(s, bullets(["Route and charging stops", "How much to charge at each stop",
    "How long to wait at the start or at a stop", "Arrival time"], { paraSpaceAfter: 6 }),
    { x: 8.68, y: y + 0.6, w: 3.85, h: h - 0.75, fontSize: 15 });
  text(s, [
    { text: "Objective: ", options: { bold: true } },
    { text: "minimise arrival time (driving + charging + waiting), never going below a 10 % battery reserve.", options: { breakLine: true } },
    { text: "Research question: ", options: { bold: true } },
    { text: "What is the fastest feasible plan when heat changes driving energy and charging speed hour by hour, and what do today’s assumptions cost in summer?" }],
    { x: M, y: 4.85, w: W - 2 * M, h: 1.4, fontSize: 17, paraSpaceAfter: 8 });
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
    ["Refrigerated EV 2025", Y, N, Y, "?", "?", "no charging stops to plan"],
    ["TD-EVRPTW 2020", N, N, Y, "?", N, "time effects not from heat; fleet"],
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
    { x: M, y: 5.35, w: W - 2 * M, h: 1.0, fontSize: 16 });
  cite(s, "✓ covered   – not covered   ? not stated in the parts we read");
  s.addNotes("(0:55) We judged the closest work against five pieces. CHArge is the strongest exact EV planner, but nothing in it depends on the hour. Zhang and Aghalari model temperature, but for cold climates, without time, and with heuristics. The refrigerated-routing paper has hourly heat and waiting but no charging stops, and TD-EVRPTW has waiting but its time effects are not heat. Orda and Rom showed that when arriving earlier is not always better, waiting can be optimal. No work combines all five: that is our gap.");
}

// ================================================================ 5. contributions
{
  const s = content("Our contributions", "Related work and contribution");
  const items = [
    ["1", "Formulation", "A state is (place, battery, clock time). Waiting is an action like driving and charging; heat enters driving energy and charging power through the clock time of each action."],
    ["2", "Exact search", "A* with an admissible heuristic h₂ and a safe pruning rule that, unlike the usual FIFO shortcut, never loses a plan."],
    ["3", "Real Saudi evaluation", "OpenStreetMap roads, 98 DC chargers, ERA5 hourly temperatures; 6 long trips between 6 cities, every departure hour, summer and winter."],
    ["4", "Evidence", "Heat-blind plans run below the reserve; heat-aware plans without waiting often find nothing; ours is safe on 575 of 576 departures."],
  ];
  items.forEach(([n, head, body], i) => {
    const y = 1.5 + i * 1.22;
    s.addShape(pres.shapes.OVAL, { x: M, y: y + 0.05, w: 0.6, h: 0.6, fill: { color: "FFFFFF" }, line: { color: BLACK, width: 1.25 } });
    text(s, n, { x: M, y: y + 0.05, w: 0.6, h: 0.6, fontSize: 20, bold: true, align: "center", valign: "middle" });
    text(s, head, { x: M + 0.9, y, w: 3.3, h: 0.7, fontSize: 20, bold: true, valign: "middle" });
    text(s, body, { x: M + 4.4, y: y - 0.05, w: W - 2 * M - 4.4, h: 0.95, fontSize: 16, valign: "middle" });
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
    const y = 1.55 + i * 1.3;
    arrow(s, sx + 1.9, sy + 0.4, 4.4, y + 0.4);
    const lab = [[2.85, 2.05], [3.0, 2.82], [2.6, 4.15]][i];       // beside each arrow
    text(s, a, { x: lab[0], y: lab[1], w: 1.0, h: 0.35, fontSize: 16, italic: true, align: "center" });
    box(s, 4.4, y, 2.6, 0.8);
    text(s, st, { x: 4.4, y, w: 2.6, h: 0.8, fontSize: 17, align: "center", valign: "middle" });
    text(s, note, { x: 7.2, y, w: 5.5, h: 0.8, fontSize: 15, valign: "middle", color: DARK });
  });
  text(s, [
    { text: "Heat enters only through the clock time of an action. ", options: { bold: true } },
    { text: "Driving energy: φ = 1.0 at 20–25 °C up to 1.085 at 44 °C (Kuwait data, highway speed). Charging: full power to 40 °C, down to 0.51 at 50 °C (Qatar). Battery in 0.1 % steps, time in 15-min slots, waits of 15/60/120 min at chargers and the start." }],
    { x: M, y: 5.5, w: W - 2 * M, h: 0.95, fontSize: 15 });
  s.addNotes("(0:45) A state is place, battery and clock time. Drive uses energy that depends on the temperature at the hours driven. Charge takes a time that depends on the charging power at that temperature. Wait uses no energy but moves the hour of the next action. So heat enters only through the clock.");
}

// ================================================================ 7. why waiting
{
  const s = content("Why waiting must be an action", "Method");
  text(s, "A full car at the last charger before a 385 km gap, summer day of 31–46 °C. It may use at most 90 % of the battery (10 % reserve).",
    { x: M, y: 1.45, w: 6.2, h: 1.0, fontSize: 17 });
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 17, color: BLACK, align: "center", valign: "middle", ...o } });
  const head = (t) => cell(t, { bold: true, border: [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }] });
  const rule = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: RULE }, { type: "none" }];
  const rows = [["14:00", "95.4 %", "no"], ["18:00", "93.9 %", "no"], ["21:00", "91.8 %", "no"], ["23:45", "90.0 %", "yes"]];
  s.addTable([[head("Leave at"), head("Battery used"), head("Fits?")],
    ...rows.map((r, i) => r.map((t) => cell(t, { bold: i === 3, border: i === 3 ? [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1.5, color: BLACK }, { type: "none" }] : rule })))],
    { x: M, y: 2.6, w: 6.2, colW: [2.0, 2.2, 2.0], rowH: 0.55 });
  const rx = 7.5, rw = W - M - rx;
  box(s, rx, 1.5, rw, 1.6, { line: RULE });
  text(s, "Planner without waiting", { x: rx + 0.25, y: 1.6, w: rw - 0.5, h: 0.45, fontSize: 18, bold: true });
  text(s, "Can only drive now; the battery is already full. Breaks the reserve: no plan.", { x: rx + 0.25, y: 2.05, w: rw - 0.5, h: 0.9, fontSize: 16 });
  box(s, rx, 3.35, rw, 1.6, { line: BLACK, lw: 1.5 });
  text(s, "Our planner", { x: rx + 0.25, y: 3.45, w: rw - 0.5, h: 0.45, fontSize: 18, bold: true });
  text(s, "Waits 9.75 h, leaves at 23:45 in the cooler night air, arrives after 795 min.", { x: rx + 0.25, y: 3.9, w: rw - 0.5, h: 0.9, fontSize: 16 });
  text(s, "Hourly heat breaks FIFO: being at the charger at 23:45 is better than being there at 14:00. The usual shortcut (discard a later arrival at a visited place) would throw that plan away, so time must be part of the state.",
    { x: M, y: 5.45, w: W - 2 * M, h: 0.95, fontSize: 16 });
  s.addNotes("(0:40) Why must waiting be an action? A full car before a 385 kilometre gap on a summer day. Leaving at 14:00 uses 95.4 percent of the battery, more than the 90 allowed; only at 23:45 does it fit. A planner that cannot wait has no plan; ours waits and arrives. This also breaks the usual FIFO shortcut, so time must be part of the state.");
}

// ================================================================ 8. A* and pruning
{
  const s = content("Exact and fast: A* with h₂ and a safe pruning rule", "Method");
  const cw = (W - 2 * M - 0.5) / 2;
  box(s, M, 1.45, cw, 2.35, { line: RULE });
  text(s, "Heuristic (lower bound on minutes left)", { x: M + 0.25, y: 1.55, w: cw - 0.5, h: 0.45, fontSize: 18, bold: true });
  const f = { fontFace: "Cambria Math", fontSize: 17 }, sub = { ...f, subscript: true };
  text(s, [{ text: "h", options: f }, { text: "2", options: sub }, { text: "(v, b) = D(v) + max(0, E", options: f },
    { text: "min", options: sub }, { text: "(v) − (b − r)·B) / P", options: f }, { text: "max", options: sub }],
    { x: M + 0.25, y: 2.05, w: cw - 0.5, h: 0.5 });
  text(s, "fastest remaining drive + the energy that must still be charged at the fastest possible power. Never overestimates at any hour, so the first goal A* reaches is the fastest plan.",
    { x: M + 0.25, y: 2.6, w: cw - 0.5, h: 1.1, fontSize: 15, color: DARK });
  const x2 = M + cw + 0.5;
  box(s, x2, 1.45, cw, 2.35, { line: RULE });
  text(s, "Safe pruning (skip a state that cannot help)", { x: x2 + 0.25, y: 1.55, w: cw - 0.5, h: 0.45, fontSize: 18, bold: true });
  text(s, bullets(["Where the car may wait: an earlier visit with at least as much charge could wait until now",
    "Elsewhere: only the same place at the same time with at least as much charge"], { paraSpaceAfter: 6 }),
    { x: x2 + 0.25, y: 2.05, w: cw - 0.5, h: 1.65, fontSize: 15 });
  // checks: three stat callouts
  const stats = [["96 / 96", "real-trip searches: A* returns the same cost as UCS (h = 0)"],
    ["94.6 %", "fewer states than UCS"],
    ["0", "cost changes from pruning (random and real graphs)"]];
  const sw = (W - 2 * M - 1.0) / 3;
  stats.forEach(([big, small], i) => {
    const x = M + i * (sw + 0.5);
    text(s, big, { x, y: 4.2, w: sw, h: 0.9, fontSize: 40, bold: true, align: "center" });
    text(s, small, { x, y: 5.1, w: sw, h: 0.7, fontSize: 15, color: DARK, align: "center" });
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
    const x = M + i * (bw + gap);
    box(s, x, 1.5, bw, 1.9, { line: BLACK });
    text(s, h, { x: x + 0.2, y: 1.6, w: bw - 0.4, h: 0.45, fontSize: 18, bold: true });
    text(s, b, { x: x + 0.2, y: 2.05, w: bw - 0.4, h: 1.25, fontSize: 14 });
    if (i < 3) arrow(s, x + bw, 2.45, x + bw + gap, 2.45);
  });
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 16, color: BLACK, valign: "middle", ...o } });
  const top = [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }];
  const mid = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: RULE }, { type: "none" }];
  const end = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1.5, color: BLACK }, { type: "none" }];
  s.addTable([
    [cell("Planner", { bold: true, border: top }), cell("Temperature it plans with", { bold: true, border: top }), cell("May wait?", { bold: true, border: top })],
    [cell("P1: heat-blind", { border: mid }), cell("assumes 25 °C everywhere", { border: mid }), cell("no", { border: mid })],
    [cell("P2: heat-aware", { border: mid }), cell("real hourly ERA5", { border: mid }), cell("no", { border: mid })],
    [cell("P3: ours", { bold: true, border: end }), cell("real hourly ERA5", { bold: true, border: end }), cell("yes", { bold: true, border: end })],
  ], { x: M, y: 3.75, w: 7.2, colW: [2.2, 3.3, 1.7], rowH: 0.48 });
  text(s, bullets(["Every plan replayed in a simulator under the real temperatures",
    "24 departure hours × 2 days × 2 charger cases (with and without Tesla’s planned sites)",
    "75 kWh car, 150 kW peak charging, start at 90 %, 10 % reserve"], { paraSpaceAfter: 6 }),
    { x: 8.2, y: 3.75, w: W - M - 8.2, h: 2.4, fontSize: 15 });
  s.addNotes("(0:40) Everything is real data: OpenStreetMap roads, 98 DC chargers, and ERA5 hourly temperatures for a hot July day and a January day. Six long trips between six cities. P1 assumes 25 degrees, P2 uses the real heat but cannot wait, and P3 is ours. Every plan is replayed under the real temperatures, at every departure hour.");
}

// ================================================================ 10. results: all trips
{
  const s = content("Results: P3 is safe whenever a safe plan exists", "Evaluation");
  image(s, "fig_trips.png", M, 1.25, W - 2 * M, 4.104);              // ends at 4.21
  const stats = [["575 / 576", "P3 departures with a safe plan; on the other one, no safe plan exists"],
    ["24 / 24", "Dammam trips: P1 hours below the reserve (down to 1.6 %)"],
    ["1–8 / 24", "Dammam trips: P2 hours with any plan at all"]];
  const sw = (W - 2 * M - 1.0) / 3;
  stats.forEach(([big, small], i) => {
    const x = M + i * (sw + 0.5);
    text(s, big, { x, y: 4.45, w: sw, h: 0.8, fontSize: 36, bold: true, align: "center" });
    text(s, small, { x, y: 5.25, w: sw, h: 0.65, fontSize: 15, color: DARK, align: "center" });
  });
  cite(s, "Where no wait is needed (Riyadh → Madinah, Makkah → Buraydah), P2 and P3 are both safe and equally fast; P3 is never slower than P2.");
  s.addNotes("(0:55) Each cell counts how many of the 24 departure hours fail. P3, the third column of each block, is zero almost everywhere: 575 of 576 departures are safe, and on the one exception no safe plan exists at all. The Dammam trips are the strongest evidence: the heat-blind P1 goes below the reserve on every hour, down to 1.6 percent, and P2 finds a plan on only 1 to 8 hours. Where waiting is not needed, like Riyadh to Madinah, P2 and P3 are both safe and equally fast.");
}

// ================================================================ 11. results: waiting
{
  const s = content("Where the gain comes from: waiting for the right hour", "Evaluation");
  image(s, "fig_waits.png", M, 1.25, 7.9, 1.597);
  const rx = M + 7.9 + 0.4, rw = W - M - rx;
  text(s, "Riyadh → Jeddah without Tesla’s planned sites: a 381 km leg with no charger.", { x: rx, y: 1.35, w: rw, h: 0.9, fontSize: 16, bold: true });
  text(s, bullets(["Summer: P3 waits at Al Quwayiyah until 22:15 and crosses at night (16 of 24 departures)",
    "Winter: it waits until the morning warms up (07:45 or 09:45), when cabin heating costs less (13 of 24)",
    "P2 cannot wait: no plan on 16 of 24 summer departures",
    "P1 leaves anyway: below the reserve on 16 of 24"], { paraSpaceAfter: 8 }),
    { x: rx, y: 2.35, w: rw, h: 3.6, fontSize: 15 });
  cite(s, "Grey: driving and charging; black: waiting. Top: temperature on the 381 km leg over two days.");
  s.addNotes("(0:45) Where does the gain come from? Riyadh to Jeddah without Tesla's planned sites has a 381 kilometre leg with no charger. Each bar is one departure; black is waiting. In summer P3 waits until 22:15 and crosses at night; in winter it waits until the morning warms up. P2 cannot wait, so it has no plan on 16 summer hours, and P1 simply goes, below the reserve.");
}

const backupRobustness = () => {
  const s = content("Backup: robust to the heat model", "Backup");
  image(s, "fig_sensitivity.png", (W - 9.8) / 2, 1.25, 9.8, 2.542);   // ends at 5.1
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
    "Knowing the heat is not enough: without waiting, many trips have no plan",
    "Waiting is the missing decision: it costs nothing when not needed",
    "Exact and fast: A* with h₂ and safe pruning, all runs in minutes"], { paraSpaceAfter: 10 }),
    { x: M, y: 1.95, w: cw, h: 3.4, fontSize: 17 });
  const x2 = M + cw + 0.5;
  text(s, "Limitations and future work", { x: x2, y: 1.4, w: cw, h: 0.45, fontSize: 20, bold: true });
  text(s, bullets(["Forecast assumed known; no queues at chargers",
    "Motorways and trunk roads only; coming-soon chargers counted as open",
    "Next: forecast uncertainty, charger queues, more routes as the DC network grows"], { paraSpaceAfter: 10 }),
    { x: x2, y: 1.95, w: cw, h: 3.4, fontSize: 17 });
  text(s, "Code, data and results: github.com/TurkiOS/heat-aware-ev-trip-planning",
    { x: M, y: 5.75, w: W - 2 * M, h: 0.45, fontSize: 15, color: DARK });
  s.addNotes("(0:30) To conclude: ignoring heat is unsafe; knowing the heat is not enough without waiting; waiting is the missing decision, and it costs nothing when it is not needed. The main limitations are a known forecast and no queues at chargers. Thank you.");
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
  const s = content("References", "Backup");
  const refs = [
    "M. Baum, J. Dibbelt, A. Gemsa, D. Wagner, T. Zündorf. Shortest feasible paths with charging stops for battery electric vehicles. Transportation Science, 2019.",
    "H. Hamwi, T. Rushby, M. Mahdy, A. S. Bahaj. Effects of high ambient temperature on electric vehicle efficiency and range: case study of Kuwait. Energies, 2022.",
    "A. Krama, N. F. Kamal, N. Sezer, S. Bayhan. Impact of extreme climatic conditions on fast EV charger performance: field experimental insights from Qatar. Energy Conversion and Management: X, 2026.",
    "L. Zhang et al. Co-optimization of charging strategies and route planning for variable-ambient-temperature long-haul electric vehicles. Sustainability, 2025.",
    "A. Aghalari, D. E. Salamah, C. Marino, M. Marufuzzaman. Electric vehicles fast charger location-routing problem under ambient temperature. Annals of Operations Research, 2021.",
    "Refrigerated electric vehicle routing with time-dependent temperature. Annals of Operations Research, 2025.",
    "Time-dependent electric vehicle routing problem with time windows and delayed departure. Preprint, 2020.",
    "A. Orda, R. Rom. Shortest-path and minimum-delay algorithms in networks with time-dependent edge-length. Journal of the ACM, 1990.",
    "S. Russell, P. Norvig. Artificial Intelligence: A Modern Approach. 2020.  ·  ABB E-mobility. Terra 360 UL data sheet.",
  ];
  text(s, refs.map((r, i) => ({ text: r, options: { bullet: { type: "number" }, paraSpaceAfter: 6, breakLine: i < refs.length - 1 } })),
    { x: M, y: 1.35, w: W - 2 * M, h: 5.4, fontSize: 13, valign: "top" });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  // optional: write THEME's colours and name into the deck's theme part
  // (every colour on the slides is already set directly, so the deck looks
  // the same without it)
  if (process.env.PPTX_APPLY_THEME) {
    const { applyTheme } = require(process.env.PPTX_APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("wrote", path.relative(ROOT, OUT));
})();
