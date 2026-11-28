/*
 * Click-to-appear animations for the deck written by build_deck.js.
 *
 * pptxgenjs cannot write animations, so this adds them to the saved .pptx.
 * A shape whose name (objectName) is
 *   "anim:N"   fades in on click N of its slide; shapes with the same N
 *              appear together, on one click;
 *   "animp:N"  is a text box whose paragraphs fade in one per click,
 *              the first on click N, the next on N + 0.01, ... (so a list
 *              tagged animp:2 comes before anything tagged anim:3).
 * Untagged shapes (title, footer, figures) are on the slide from the start.
 * Uses JSZip, which pptxgenjs already depends on.
 */
const fs = require("fs");
const JSZip = require("jszip");

const FADE_MS = 400;

function effects(slideXml) {
  const steps = new Map();                       // click key -> [{ spid, para, kind }]
  const add = (key, t) => { if (!steps.has(key)) steps.set(key, []); steps.get(key).push(t); };
  const re = /<p:cNvPr id="(\d+)" name="(anim|animp):(\d+)"/g;
  let m;
  while ((m = re.exec(slideXml))) {
    const [, spid, mode, n] = m;
    const before = slideXml.slice(0, m.index);
    const kind = before.lastIndexOf("<p:pic>") > before.lastIndexOf("<p:sp>") ? "pic" : "sp";
    if (mode === "anim") { add(Number(n), { spid, kind }); continue; }
    const end = slideXml.indexOf("</p:sp>", m.index);
    const body = slideXml.slice(m.index, end);
    const paras = (body.match(/<a:p[ >]/g) || []).length;
    for (let k = 0; k < paras; k++) add(Number(n) + k / 100, { spid, kind, para: k });
  }
  return [...steps.entries()].sort((a, b) => a[0] - b[0]).map(([, t]) => t);
}

function timingXml(steps) {
  let id = 2;
  const next = () => ++id;
  const tgt = (t) => (t.para === undefined
    ? `<p:spTgt spid="${t.spid}"/>`
    : `<p:spTgt spid="${t.spid}"><p:txEl><p:pRg st="${t.para}" end="${t.para}"/></p:txEl></p:spTgt>`);
  const effect = (t, first) =>
    `<p:par><p:cTn id="${next()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="${first ? "clickEffect" : "withEffect"}">` +
    `<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>` +
    `<p:set><p:cBhvr><p:cTn id="${next()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>` +
    `<p:tgtEl>${tgt(t)}</p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>` +
    `<p:to><p:strVal val="visible"/></p:to></p:set>` +
    `<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="${next()}" dur="${FADE_MS}"/>` +
    `<p:tgtEl>${tgt(t)}</p:tgtEl></p:cBhvr></p:animEffect>` +
    `</p:childTnLst></p:cTn></p:par>`;
  const clicks = steps.map((targets) =>
    `<p:par><p:cTn id="${next()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>` +
    `<p:par><p:cTn id="${next()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>` +
    targets.map((t, i) => effect(t, i === 0)).join("") +
    `</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>`).join("");
  // one build entry per shape (pictures need none); "p" = by paragraph
  const builds = new Map();
  steps.flat().forEach((t) => { if (t.kind === "sp") builds.set(t.spid, t.para === undefined ? "whole" : "p"); });
  const bld = [...builds].map(([spid, b]) => (b === "p"
    ? `<p:bldP spid="${spid}" grpId="0" build="p"/>`
    : `<p:bldP spid="${spid}" grpId="0" animBg="1"/>`)).join("");
  return `<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>` +
    `<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>${clicks}</p:childTnLst></p:cTn>` +
    `<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>` +
    `<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>` +
    `</p:childTnLst></p:cTn></p:par></p:tnLst>${bld ? `<p:bldLst>${bld}</p:bldLst>` : ""}</p:timing>`;
}

async function addAnimations(file) {
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  let total = 0;
  for (const name of Object.keys(zip.files).filter((f) => /^ppt\/slides\/slide\d+\.xml$/.test(f))) {
    let xml = await zip.file(name).async("string");
    xml = uniqueTableIds(xml);
    zip.file(name, xml);
    const steps = effects(xml);
    if (!steps.length) continue;
    // shape ids must be unique on the slide for the targets to be unambiguous
    const ids = [...xml.matchAll(/<p:cNvPr id="(\d+)"/g)].map((m) => m[1]);
    const dup = ids.filter((v, i) => ids.indexOf(v) !== i);
    const used = new Set(steps.flat().map((t) => t.spid));
    if (dup.some((d) => used.has(d))) throw new Error(`${name}: animated shape id repeated (${dup})`);
    if (xml.includes("<p:timing>")) throw new Error(`${name} already has animations`);
    const at = xml.indexOf("</p:clrMapOvr>");
    if (at < 0) throw new Error(`${name}: no clrMapOvr`);
    const cut = at + "</p:clrMapOvr>".length;
    const rest = xml.slice(cut);
    const trans = rest.match(/^\s*<p:transition[\s\S]*?(<\/p:transition>|\/>)/);
    const pos = cut + (trans ? trans[0].length : 0);
    xml = xml.slice(0, pos) + timingXml(steps) + xml.slice(pos);
    zip.file(name, xml);
    total += steps.length;
  }
  // repack without folder entries (Office handles them, some cloud services do not)
  const out = new JSZip();
  for (const [name, entry] of Object.entries(zip.files)) {
    if (!entry.dir) out.file(name, await entry.async("nodebuffer"), { createFolders: false });
  }
  fs.writeFileSync(file, await out.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  return total;
}

// pptxgenjs numbers a table "table index x slide number + 1", which can equal
// another shape's id on the slide; give such a table a fresh id
function uniqueTableIds(xml) {
  const ids = [...xml.matchAll(/<p:cNvPr id="(\d+)"/g)].map((m) => Number(m[1]));
  let free = Math.max(0, ...ids) + 1;
  return xml.replace(/<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="(\d+)"/g, (s, id) =>
    (ids.filter((v) => v === Number(id)).length > 1 ? s.replace(`id="${id}"`, `id="${free++}"`) : s));
}

module.exports = { addAnimations };
