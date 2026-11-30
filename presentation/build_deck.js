/*
 * T18/T19: the 10-minute talk, black text on white (conference style), with
 * the report's own figures (figures/fig_network, fig_compare, fig_waits, in
 * colour, as in report/main.tex).
 *
 *   npm install pptxgenjs@3.12.0          (once, anywhere on NODE_PATH)
 *   python experiments/fig_network.py     (and fig_compare, fig_waits)
 *   node presentation/build_deck.js
 *
 * Writes presentation/heat_aware_ev_talk.pptx. The slides say what the report
 * says (T19 checked every number and claim against report/main.tex); speaker
 * notes hold the script and timing.
 */
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const FIG = (name) => path.join(ROOT, "figures", name);        // the report's figures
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
  text(s, "Waiting for the cool hours",
    { x: M, y: 2.95, w: W - 2 * M, h: 0.6, fontSize: 22, color: DARK, align: "center" });
  s.addShape(pres.shapes.LINE, { x: 4.67, y: 3.85, w: 4.0, h: 0, line: { color: RULE, width: 0.75 } });
  text(s, "Turki Alsuhaibani   ·   Mohammed Balkhair", { x: M, y: 4.2, w: W - 2 * M, h: 0.5, fontSize: 20, align: "center" });
  text(s, "King Abdullah University of Science and Technology (KAUST)",
    { x: M, y: 4.75, w: W - 2 * M, h: 0.4, fontSize: 16, color: DARK, align: "center" });
  text(s, "CS 220 course project report", { x: M, y: 5.2, w: W - 2 * M, h: 0.4, fontSize: 16, color: DARK, align: "center" });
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
  text(s, "Both effects follow the clock. For a 926 km summer trip from Riyadh to Jeddah:",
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
    "Trip: origin, destination, start time, start charge", "Hourly temperatures along the roads T(place, hour), known before departure"], { paraSpaceAfter: 6 }),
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
    { text: "What is the fastest safe EV trip plan when heat changes driving energy and charging speed hour by hour, and how often do today’s planning assumptions fail in a hot climate?" }],
    { x: M, y: 4.85, w: W - 2 * M, h: 1.4, fontSize: 17, paraSpaceAfter: 8 });
  s.addNotes("(0:40) The input is a road graph with DC chargers, a vehicle whose driving energy and charging power depend on temperature, the trip, and the hourly temperatures along the roads. The output is one plan: route, stops, how much to charge, and how long to wait. We want the earliest arrival that never goes below a 10 percent reserve.");
}

// ================================================================ 4. related work
pres.addSection({ title: "Related work and contribution" });
{
  const s = content("Related work: no planner covers all five pieces", "Related work and contribution");
  // the report's Table 1 (report/main.tex, tab:related)
  const Y = "✓", N = "–";
  const hdr = ["Closest work", "Hourly heat", "Heat slows charging", "Waiting as a decision", "Exact search", "Hot climate", "Where it stops"];
  const rows = [
    ["Baum et al. 2019 (CHArge)", N, N, N, Y, N, "energy and charging fixed in time"],
    ["Zhang et al. 2025", N, N, N, N, N, "heat by place; cold; heuristic"],
    ["Aghalari et al. 2021", N, Y, N, N, N, "one fixed temperature; cold"],
    ["Osorio-Castañeda et al. 2025", Y, N, Y, "?", "?", "no charging stops"],
    ["Lera-Romero et al. 2020", N, N, Y, Y, N, "time effects from traffic, not heat"],
    ["Ours", Y, Y, Y, Y, Y, "single EV trip in hourly heat"],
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
  s.addTable(tbl, { x: M, y: 1.45, w: W - 2 * M, colW: [3.2, 1.0, 1.2, 1.25, 1.0, 1.0, 3.483], rowH: 0.52 });
  text(s, "Once costs change with the hour, arriving earlier is no longer always better (FIFO fails), so waiting can be part of the fastest plan [Orda & Rom 1990]. No prior work combines hourly heat, heat-dependent charging, waiting and an exact search for one EV trip.",
    { x: M, y: 5.6, w: W - 2 * M, h: 0.85, fontSize: 15 });
  cite(s, "✓ covered   – not covered   ? not stated in the parts we read");
  s.addNotes("(0:55) We judged the closest work against five pieces. CHArge is the strongest exact EV planner, but nothing in it depends on the hour. Zhang and Aghalari model temperature, but for cold climates, without time, and with heuristics. The refrigerated-routing work has hourly heat and waiting but no charging stops, and Lera-Romero's exact time-dependent routing has waiting, but its time effects come from traffic, not heat. Orda and Rom showed that when arriving earlier is not always better, waiting can be optimal. No work combines all five: that is our gap.");
}

// ================================================================ 5. contributions
{
  const s = content("Our contributions", "Related work and contribution");
  // the report's three contributions (report/main.tex, Introduction)
  const items = [
    ["1", "Waiting is a decision", "We plan over place, battery and clock time, with drive, charge and wait actions whose costs depend on the hourly temperature. Hourly heat breaks the FIFO property that exact EV planners rely on."],
    ["2", "Exact and fast search", "A* with a heuristic h₂ that is admissible and consistent at every hour, and a pruning rule that never removes the optimal plan when FIFO fails. Same answer as uniform-cost search, with 94.6 % fewer states."],
    ["3", "Evidence on real data", "Six long Saudi trips with real roads, chargers and ERA5 temperatures, against a heat-blind planner and a heat-aware planner that cannot wait: ours is safe on 99.8 % of departures, against 28 % and 55 %."],
  ];
  items.forEach(([n, head, body], i) => {
    const y = 1.55 + i * 1.6;
    s.addShape(pres.shapes.OVAL, { x: M, y: y + 0.05, w: 0.6, h: 0.6, fill: { color: "FFFFFF" }, line: { color: BLACK, width: 1.25 } });
    text(s, n, { x: M, y: y + 0.05, w: 0.6, h: 0.6, fontSize: 20, bold: true, align: "center", valign: "middle" });
    text(s, head, { x: M + 0.9, y, w: 3.3, h: 0.7, fontSize: 20, bold: true, valign: "middle" });
    text(s, body, { x: M + 4.4, y: y - 0.2, w: W - 2 * M - 4.4, h: 1.25, fontSize: 16, valign: "middle" });
  });
  s.addNotes("(0:35) From that review, our contributions are three: a model in which waiting is a decision, because hourly heat breaks the FIFO property; an exact and fast A* search; and evidence on real Saudi data, where ours is safe on 99.8 percent of departures against 28 and 55 for the others.");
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
    { text: "Driving energy: φ = 1.0 at 20–25 °C up to 1.085 at 44 °C (Kuwait data, highway speed) and 1.09 at 10 °C (cabin heater). Charging: full power to 40 °C, down to 0.51 at 50 °C (Qatar). Battery in 0.1 % steps, time in 15-min slots, waits of 15/60/120 min at chargers and the start." }],
    { x: M, y: 5.5, w: W - 2 * M, h: 0.95, fontSize: 15 });
  s.addNotes("(0:45) A state is place, battery and clock time. Drive uses energy that depends on the temperature at the hours driven. Charge takes a time that depends on the charging power at that temperature. Wait uses no energy but moves the hour of the next action. So heat enters only through the clock.");
}

// ================================================================ 7. why waiting
{
  const s = content("Why waiting must be an action", "Method");
  // the report's Section 3.3 (real ERA5 temperatures, 23 July 2025)
  text(s, "Riyadh → Jeddah without Tesla’s planned sites: Al Quwayiyah (km 147) to Zalim (km 528) is 381 km with no charger. A full car may use at most 90 % (10 % reserve).",
    { x: M, y: 1.45, w: 6.2, h: 1.0, fontSize: 17 });
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 17, color: BLACK, align: "center", valign: "middle", ...o } });
  const head = (t) => cell(t, { bold: true, border: [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }] });
  const rule = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: RULE }, { type: "none" }];
  const rows = [["14:00", "94.1 %", "no"], ["18:00", "92.2 %", "no"], ["21:00", "90.7 %", "no"], ["22:15", "89.9 %", "yes"]];
  s.addTable([[head("Leave at"), head("Battery used"), head("Fits?")],
    ...rows.map((r, i) => r.map((t) => cell(t, { bold: i === 3, border: i === 3 ? [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1.5, color: BLACK }, { type: "none" }] : rule })))],
    { x: M, y: 2.6, w: 6.2, colW: [2.0, 2.2, 2.0], rowH: 0.55 });
  const rx = 7.5, rw = W - M - rx;
  box(s, rx, 1.5, rw, 1.6, { line: RULE });
  text(s, "Planner without waiting", { x: rx + 0.25, y: 1.6, w: rw - 0.5, h: 0.45, fontSize: 18, bold: true });
  text(s, "Reaches Al Quwayiyah in the afternoon and can only drive on (the battery is already full): breaks the reserve, so no plan.", { x: rx + 0.25, y: 2.05, w: rw - 0.5, h: 0.9, fontSize: 16 });
  box(s, rx, 3.35, rw, 1.6, { line: BLACK, lw: 1.5 });
  text(s, "Our planner", { x: rx + 0.25, y: 3.45, w: rw - 0.5, h: 0.45, fontSize: 18, bold: true });
  text(s, "Charges, waits until 22:15, when the stretch is at 36.0 °C instead of 43.6 °C at 15:00, and crosses.", { x: rx + 0.25, y: 3.9, w: rw - 0.5, h: 0.9, fontSize: 16 });
  text(s, "Hourly heat breaks FIFO: being at Al Quwayiyah at 22:15 is better than being there at 15:45. The usual shortcut (discard a later arrival at a visited place) would throw that plan away, so time must be part of the state.",
    { x: M, y: 5.65, w: W - 2 * M, h: 0.8, fontSize: 16 });
  s.addNotes("(0:40) Why must waiting be an action? On Riyadh to Jeddah without Tesla's planned sites, there are 381 kilometres with no charger after Al Quwayiyah. Under the real temperatures, leaving at 14:00 uses 94.1 percent of the battery, more than the 90 allowed; 22:15 is the first hour that fits. A planner that cannot wait has no plan; ours waits and crosses. This also breaks the usual FIFO shortcut, so time must be part of the state.");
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
  cite(s, "A* is about 17 times faster than UCS. Our planner takes 0.12 s per plan (median; at most 6.7 s) on one laptop core in Python.");
  s.addNotes("(0:40) We search with A*. The heuristic adds the fastest remaining drive and the energy still to be charged at the fastest power, so it never overestimates and A* returns the fastest plan. Pruning skips only states that provably cannot help. On all real test searches A* matched uniform-cost search, with 95 percent fewer states, and a plan takes about a tenth of a second.");
}

// ================================================================ 9. setup
pres.addSection({ title: "Evaluation" });
{
  const s = content("Experimental setup: real Saudi data", "Evaluation");
  // the report's Figure 2 (fig_network) and Section 4
  image(s, "fig_network.png", M, 1.3, 6.9, 1.652);                    // ends at 5.48
  text(s, "Roads, the 98 DC chargers and the air at 15:00 on 23 July 2025. Dashed: 381 km stretches with no charger.",
    { x: M, y: 5.55, w: 6.9, h: 0.6, fontSize: 12, color: MID });
  const rx = 7.85, rw = W - M - rx;
  text(s, bullets(["Roads: OpenStreetMap motorway and trunk, 694 places, 926 road pieces",
    "Chargers: 98 DC (80 open, 12 coming soon, 6 Tesla planned)",
    "Heat: ERA5 hourly, 23 July and 12 January 2025",
    "Car: 75 kWh, 150 kW peak, start at 90 %, 10 % reserve",
    "576 departures: 6 trips × 24 hours × 2 days × 2 charger cases (with and without Tesla’s planned sites)"],
    { paraSpaceAfter: 5 }), { x: rx, y: 1.35, w: rw, h: 2.95, fontSize: 14 });
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 14, color: BLACK, valign: "middle", ...o } });
  const top = [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }];
  const mid = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: RULE }, { type: "none" }];
  const end = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1.5, color: BLACK }, { type: "none" }];
  s.addTable([
    [cell("Planner", { bold: true, border: top }), cell("Temperatures", { bold: true, border: top }), cell("Waits?", { bold: true, border: top })],
    [cell("P1: heat-blind", { border: mid }), cell("assumes 25 °C", { border: mid }), cell("no", { border: mid })],
    [cell("P2: heat-aware", { border: mid }), cell("real hourly ERA5", { border: mid }), cell("no", { border: mid })],
    [cell("P3: ours", { bold: true, border: end }), cell("real hourly ERA5", { bold: true, border: end }), cell("yes", { bold: true, border: end })],
  ], { x: rx, y: 4.4, w: rw, colW: [1.75, 2.13, 1.0], rowH: 0.4 });
  cite(s, "Every plan is replayed under the real temperatures: safe, below the 10 % reserve, or no plan within 48 h.");
  s.addNotes("(0:40) Everything is real data: OpenStreetMap roads, 98 DC chargers, and ERA5 hourly temperatures for a hot July day and a January day, on six long trips between six cities. The map shows the two 381 kilometre stretches without a charger, in the hottest part of the country. P1 assumes 25 degrees, P2 uses the real heat but cannot wait, and P3 is ours. Every plan is replayed under the real temperatures, at every departure hour.");
}

// ================================================================ 10. results: safety
{
  // the report's Figure 3 (fig_compare) and Table 2
  const s = content("Results: safe plans on 576 departures", "Evaluation");
  image(s, "fig_compare.png", M, 1.35, 8.7, 2.278);                   // ends at 5.17
  const rx = M + 8.7 + 0.35, rw = W - M - rx;
  const stats = [["99.8 %", "ours (575 / 576); the other departure has no safe plan at all"],
    ["28 %", "P1: always a plan, but 72 % go below the reserve, and every one on the Dammam trips"],
    ["55 %", "P2: always safe, but no plan on 45 %; on the Dammam trips, a plan on only 11–27 %"]];
  stats.forEach(([big, small], i) => {
    const y = 1.35 + i * 1.6;
    text(s, big, { x: rx, y, w: rw, h: 0.65, fontSize: 32, bold: true });
    text(s, small, { x: rx, y: y + 0.65, w: rw, h: 0.85, fontSize: 13, color: DARK });
  });
  cite(s, "Wherever P2 has a plan (318 departures), ours arrives at exactly the same time: it waits only where nothing else is safe.");
  s.addNotes("(0:55) This is the main result: the share of departures with a safe plan, per trip and over all six. Ours is safe on 575 of 576; the one exception has no safe plan at all, and since our search is exact, that means none exists. The heat-blind P1 always has a plan, but 72 percent go below the reserve, and on the three Dammam trips every one does. P2 is always safe but has no plan on 45 percent of departures. And where P2 has a plan, ours arrives at exactly the same time.");
}

// ================================================================ 11. results: waiting
{
  const s = content("Where the gain comes from: waiting for the right hour", "Evaluation");
  image(s, "fig_waits.png", M, 1.25, 7.9, 1.701);
  const rx = M + 7.9 + 0.4, rw = W - M - rx;
  text(s, "Riyadh → Jeddah without Tesla’s planned sites: a 381 km leg with no charger.", { x: rx, y: 1.35, w: rw, h: 0.9, fontSize: 16, bold: true });
  text(s, bullets(["Summer: P3 waits at Al Quwayiyah until 22:15 and crosses at night (16 of 24 departures)",
    "Winter: it waits until the morning warms up (07:45 or 09:45), when cabin heating costs less (13 of 24)",
    "P2 cannot wait: no plan on 16 of 24 summer departures",
    "P1 drives on and goes below the reserve"], { paraSpaceAfter: 8 }),
    { x: rx, y: 2.35, w: rw, h: 3.6, fontSize: 15 });
  cite(s, "Green: waiting at Al Quwayiyah. Over all six trips, ours waits on 257 of 576 departures (median 11.25 h), all where P2 has no plan.");
  s.addNotes("(0:45) Where does the gain come from? Riyadh to Jeddah without Tesla's planned sites has a 381 kilometre leg with no charger. Each bar is one departure; green is waiting. In summer P3 waits until 22:15 and crosses at night; in winter it waits until the morning warms up. P2 cannot wait, so it has no plan on 16 summer hours, and P1 simply goes, below the reserve.");
}

const backupRobustness = () => {
  // the report's Section 5.5 (experiments/results/sensitivity.csv)
  const s = content("Backup: robust to the heat model", "Backup");
  text(s, "Both heat effects (extra driving energy above 25 °C and the charger derating) scaled to 50 % and 150 % of our model; everything rerun.",
    { x: M, y: 1.4, w: W - 2 * M, h: 0.75, fontSize: 17 });
  const cell = (t, o = {}) => ({ text: nb(t), options: { fontSize: 18, color: BLACK, align: "center", valign: "middle", ...o } });
  const top = [{ type: "solid", pt: 1.5, color: BLACK }, { type: "none" }, { type: "solid", pt: 1, color: BLACK }, { type: "none" }];
  const mid = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.5, color: RULE }, { type: "none" }];
  const end = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 1.5, color: BLACK }, { type: "none" }];
  const rows = [["50 %", "39 %", "66 %", "99.8 %"], ["100 % (our model)", "28 %", "55 %", "99.8 %"], ["150 %", "24 %", "51 %", "76 %"]];
  s.addTable([
    ["Heat effect", "P1 safe", "P2 safe", "P3 (ours) safe"].map((t) => cell(t, { bold: true, border: top })),
    ...rows.map((r, k) => r.map((t, i) => cell(t, { bold: i === 3, border: k === rows.length - 1 ? end : mid }))),
  ], { x: (W - 8.4) / 2, y: 2.4, w: 8.4, colW: [2.7, 1.9, 1.9, 1.9], rowH: 0.55 });
  text(s, bullets(["The ordering of the planners does not change at any scale",
    "Ours drops at 150 % only because the summer Dammam trips almost never have a safe plan (8 of their 144 departures): even at night the 381 km stretch is too long",
    "Where a safe plan exists, ours finds it at every scale"], { paraSpaceAfter: 6 }),
    { x: M, y: 4.85, w: W - 2 * M, h: 1.5, fontSize: 16 });
  s.addNotes("(backup, if asked how sure the heat numbers are) Our heat numbers come from a few field studies, so we scaled both heat effects to half and to one and a half times and reran everything. The ordering never changes. At one and a half times ours drops to 76 percent, because the summer Dammam trips almost never have a safe plan; where one exists, ours finds it.");
};

// ================================================================ 12. conclusion
pres.addSection({ title: "Conclusion" });
{
  const s = content("Conclusion", "Conclusion");
  const cw = (W - 2 * M - 0.5) / 2;
  text(s, "Takeaways", { x: M, y: 1.4, w: cw, h: 0.45, fontSize: 20, bold: true });
  text(s, bullets(["Ignoring heat is unsafe: 72 % of heat-blind plans break the reserve",
    "Knowing the heat removes every unsafe plan, but leaves 45 % of departures without one",
    "Waiting fills that gap: safe on 99.8 %, at no cost where it is not needed",
    "Exact and fast: the fastest plan in the model, in about a tenth of a second"], { paraSpaceAfter: 10 }),
    { x: M, y: 1.95, w: cw, h: 3.4, fontSize: 17 });
  const x2 = M + cw + 0.5;
  text(s, "Limitations and future work", { x: x2, y: 1.4, w: cw, h: 0.45, fontSize: 20, bold: true });
  text(s, bullets(["Temperatures known in advance (in practice, a forecast)",
    "Heat model from two field studies (results hold from 50 % to 150 %)",
    "Fixed speed, no charger queues; two days and six trips",
    "Next: forecasts and their uncertainty, choosing the speed, charger queues"], { paraSpaceAfter: 10 }),
    { x: x2, y: 1.95, w: cw, h: 3.4, fontSize: 17 });
  text(s, "Code, data and results: github.com/TurkiOS/heat-aware-ev-trip-planning",
    { x: M, y: 5.75, w: W - 2 * M, h: 0.45, fontSize: 15, color: DARK });
  s.addNotes("(0:30) To conclude: ignoring heat is unsafe; knowing the heat removes unsafe plans but often leaves no plan; waiting fills that gap, at no cost where it is not needed, and the search is exact and fast. The main limitations are known temperatures, the heat model, and a fixed speed without queues. Thank you.");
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
  // the report's bibliography (report/main.bbl), in its order
  const refs = [
    "ABB E-mobility. Terra 360 UL data sheet. Document 9AKK108468A2521.",
    "A. Aghalari, D. E. Salamah, C. Marino, M. Marufuzzaman. Electric vehicles fast charger location-routing problem under ambient temperature. Annals of Operations Research, 2021.",
    "M. Baum, J. Dibbelt, A. Gemsa, D. Wagner, T. Zündorf. Shortest feasible paths with charging stops for battery electric vehicles. Transportation Science, 2019.",
    "H. Hamwi, T. Rushby, M. Mahdy, A. S. Bahaj. Effects of high ambient temperature on electric vehicle efficiency and range: case study of Kuwait. Energies 15(9):3178, 2022.",
    "H. Hersbach et al. The ERA5 global reanalysis. Quarterly Journal of the Royal Meteorological Society 146(730):1999–2049, 2020.",
    "P. Iora, L. Tribioli. Effect of ambient temperature on electric vehicles’ energy consumption and range: model definition and sensitivity analysis based on Nissan Leaf data. World Electric Vehicle Journal 10(1):2, 2019.",
    "A. Krama, N. F. Kamal, N. Sezer, S. Bayhan. Impact of extreme climatic conditions on fast EV charger performance: field experimental insights from Qatar. Energy Conversion and Management: X, 2026.",
    "G. Lera-Romero, J. J. Miranda-Bront, F. J. Soulignac. A branch-cut-and-price algorithm for the time-dependent electric vehicle routing problem with time windows. Optimization Online preprint 8026, 2020.",
    "OpenStreetMap contributors. OpenStreetMap. https://www.openstreetmap.org, 2025.",
    "A. Orda, R. Rom. Shortest-path and minimum-delay algorithms in networks with time-dependent edge-length. Journal of the ACM 37(3):607–625, 1990.",
    "C. D. Osorio-Castañeda, J. P. Orejuela-Cabrera, J. J. Bravo-Bastidas. Refrigerated electric vehicle routing considering time-dependent temperature energy consumption models. Annals of Operations Research 349(3), 2025.",
    "S. Russell, P. Norvig. Artificial Intelligence: A Modern Approach. Pearson, 4th edition, 2020.",
    "L. Zhang, M. Zhang, H. Shan, G. Xu, J. Dong, X. Bai. Co-optimization of charging strategies and route planning for variable-ambient-temperature long-haul electric vehicles based on an electrochemical–vehicle dynamics model. Sustainability 17(16):7349, 2025.",
  ];
  text(s, refs.map((r, i) => ({ text: r, options: { bullet: { type: "number" }, paraSpaceAfter: 3, breakLine: i < refs.length - 1 } })),
    { x: M, y: 1.25, w: W - 2 * M, h: 5.6, fontSize: 11.5, valign: "top" });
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
