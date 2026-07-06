import fs from "node:fs/promises";
import { Workbook, SpreadsheetFile, Presentation, PresentationFile } from "@oai/artifact-tool";

const outDir = "D:/Rep/ダイバーシティ推進/outputs/dei_research_map";
const jsonPath = `${outDir}/saitama_dei_candidates_utf8.json`;
const xlsxPath = `${outDir}/saitama_dei_research_network.xlsx`;
const pptxPath = `${outDir}/saitama_dei_research_network.pptx`;

const J = {
  title: "\u57fc\u7389\u5927\u5b66\u30c0\u30a4\u30d0\u30fc\u30b7\u30c6\u30a3\u79d1\u5b66\u7814\u7a76\u30cd\u30c3\u30c8\u30ef\u30fc\u30af",
  subtitle: "\u7814\u7a76\u8005\u7dcf\u89a7\u3092\u8d77\u70b9\u306b\u3001\u5168\u5b66\u6559\u54e1\u306e\u95a2\u9023\u6027\u3092\u63a2\u7d22\u3059\u308b\u66ab\u5b9a\u30de\u30c3\u30d7",
  temp: "\u66ab\u5b9a",
  note: "\u516c\u958b\u30fb\u914d\u5e03\u524d\u306b\u3001\u5404\u6559\u54e1\u3078\u306e\u63b2\u8f09\u78ba\u8a8d\u3068\u7814\u7a76\u30c6\u30fc\u30de\u78ba\u8a8d\u304c\u5fc5\u8981\u3002",
  source: "\u53c2\u7167\u5143",
  date: "\u53d6\u5f97\u65e5\u6642",
  searchWords: "\u691c\u7d22\u8a9e\u6570",
  rawHits: "\u5ef6\u3079\u30d2\u30c3\u30c8\u6570",
  candidates: "\u91cd\u8907\u7d71\u5408\u5f8c\u5019\u88dc\u8005\u6570",
  detailed: "\u8a73\u7d30\u53d6\u5f97",
  purpose: "\u7528\u9014",
  purposeText: "WG\u5185\u90e8\u691c\u8a0e\u3001\u5019\u88dc\u8005\u63a2\u7d22\u3001\u30b7\u30f3\u30dd\u30b8\u30a6\u30e0\u4f01\u753b\u3001researchmap\u8ffd\u88dc\u4f5c\u696d\u306e\u8d77\u70b9\u3002",
  group: "\u5206\u985e",
  count: "\u5019\u88dc\u8005\u6570",
  examples: "\u4ee3\u8868\u5019\u88dc",
  theme: "\u30c6\u30fc\u30de",
  keys: "\u691c\u7d22\u30fb\u5206\u985e\u30ad\u30fc\u30ef\u30fc\u30c9",
  rank: "\u9806\u4f4d",
  name: "\u6c0f\u540d",
  affiliation: "\u6240\u5c5e\u30fb\u8077\u4f4d",
  orgGroup: "\u7d44\u7e54\u30b0\u30eb\u30fc\u30d7",
  score: "\u30b9\u30b3\u30a2",
  matched: "\u4e00\u81f4\u30ad\u30fc\u30ef\u30fc\u30c9",
  fields: "\u7814\u7a76\u5206\u91ce\u8868\u793a",
  profile: "\u30d7\u30ed\u30d5\u30a3\u30fc\u30eb\u629c\u7c8b",
  snippet: "\u691c\u7d22\u30b9\u30cb\u30da\u30c3\u30c8",
  summary: "\u6982\u8981",
  method: "\u65b9\u6cd5",
  next: "\u6b21\u306e\u4e00\u6b69",
  noDirect: "\u672a\u78ba\u8a8d",
  exists: "\u3042\u308a",
  themeFoundation: "DEI\u57fa\u76e4\u30fb\u63a8\u9032",
  themeGender: "\u30b8\u30a7\u30f3\u30c0\u30fc\u30fb\u30bb\u30af\u30b7\u30e5\u30a2\u30ea\u30c6\u30a3",
  themeAccess: "\u969c\u304c\u3044\u30fb\u30a2\u30af\u30bb\u30b7\u30d3\u30ea\u30c6\u30a3",
  themeMulti: "\u591a\u6587\u5316\u30fb\u5171\u751f",
  themeNature: "\u81ea\u7136\u30fb\u74b0\u5883\u306e\u591a\u69d8\u6027",
  themeTech: "\u6280\u8853\u30fb\u5236\u5ea6\u30fb\u30d0\u30a4\u30a2\u30b9",
};

const rawText = await fs.readFile(jsonPath, "utf8");
const data = JSON.parse(rawText.replace(/^\uFEFF/, ""));
const K = Object.fromEntries(data.keywords.map((k, i) => [i, k]));

const themeRules = [
  { theme: J.themeFoundation, keys: [K[0], K[7], K[23], K[24]] },
  { theme: J.themeGender, keys: [K[4], K[5], K[6], K[18], K[19]] },
  { theme: J.themeAccess, keys: [K[8], K[9], K[10], K[13], K[14], K[20]] },
  { theme: J.themeMulti, keys: [K[15], K[16], K[17], K[26], K[27]] },
  { theme: J.themeNature, keys: [K[2], K[3]] },
  { theme: J.themeTech, keys: [K[21], K[22], K[12], K[11], K[25]] },
];

function themesFor(c) {
  return themeRules.filter((r) => r.keys.some((k) => c.matchedKeywords.includes(k))).map((r) => r.theme);
}

function orgGroup(text = "") {
  if (text.includes("\u30c0\u30a4\u30d0\u30fc\u30b7\u30c6\u30a3\u63a8\u9032\u30bb\u30f3\u30bf\u30fc")) return "\u30c0\u30a4\u30d0\u30fc\u30b7\u30c6\u30a3\u63a8\u9032\u30bb\u30f3\u30bf\u30fc";
  if (text.includes("\u4eba\u6587\u793e\u4f1a\u79d1\u5b66\u7814\u7a76\u79d1") || text.includes("\u6559\u990a\u5b66\u90e8") || text.includes("\u7d4c\u6e08\u5b66\u90e8")) return "\u4eba\u6587\u793e\u4f1a\u30fb\u7d4c\u6e08";
  if (text.includes("\u6559\u80b2\u5b66\u90e8") || text.includes("\u6559\u80b2\u5b66\u7814\u7a76\u79d1")) return "\u6559\u80b2";
  if (text.includes("\u7406\u5de5\u5b66\u7814\u7a76\u79d1") || text.includes("\u5de5\u5b66\u90e8") || text.includes("\u7406\u5b66\u90e8")) return "\u7406\u5de5";
  if (text.includes("\u6559\u80b2\u6a5f\u69cb")) return "\u6559\u80b2\u6a5f\u69cb\u30fb\u652f\u63f4";
  return "\u305d\u306e\u4ed6";
}

const candidates = data.candidates.map((c, i) => ({
  rank: i + 1,
  ...c,
  score: c.matchedKeywords.length,
  themes: themesFor(c),
  orgGroup: orgGroup(c.affiliationPosition),
  researchmap: c.detail?.researchmapLinks?.[0]?.href || "",
  hasResearchmap: c.detail?.hasResearchmap ? J.exists : J.noDirect,
  profile: c.detail?.profile || "",
  detailKeywords: c.detail?.keywordsText || "",
}));

const topCandidates = candidates.slice(0, 40);
const keywordCounts = data.keywords.map((kw) => [
  kw,
  candidates.filter((c) => c.matchedKeywords.includes(kw)).length,
  candidates.filter((c) => c.matchedKeywords.includes(kw)).slice(0, 8).map((c) => c.name).join("\u3001"),
]);
const themeRows = themeRules.map((r) => {
  const members = candidates.filter((c) => c.themes.includes(r.theme));
  return [r.theme, r.keys.filter(Boolean).join("\u3001"), members.length, members.slice(0, 12).map((c) => c.name).join("\u3001")];
});
const orgRows = [...new Set(candidates.map((c) => c.orgGroup))].map((g) => [
  g,
  candidates.filter((c) => c.orgGroup === g).length,
  candidates.filter((c) => c.orgGroup === g).slice(0, 10).map((c) => c.name).join("\u3001"),
]);

const edges = [];
for (let i = 0; i < topCandidates.length; i++) {
  for (let j = i + 1; j < topCandidates.length; j++) {
    const a = topCandidates[i];
    const b = topCandidates[j];
    const sharedKeywords = a.matchedKeywords.filter((k) => b.matchedKeywords.includes(k));
    const sharedThemes = a.themes.filter((t) => b.themes.includes(t));
    if (sharedKeywords.length >= 2 || sharedThemes.length >= 1) {
      edges.push([a.name, b.name, sharedKeywords.length, sharedKeywords.join("\u3001"), sharedThemes.join("\u3001")]);
    }
  }
}
edges.sort((a, b) => b[2] - a[2]);

function setHeader(range) {
  range.format = { fill: "#12343B", font: { bold: true, color: "#FFFFFF" }, wrapText: true };
}
function finishSheet(sheet, range) {
  sheet.showGridLines = false;
  range.format = { wrapText: true };
  range.format.borders = { preset: "outside", style: "thin", color: "#B8BCC4" };
  range.format.autofitColumns();
  range.format.autofitRows();
}

const workbook = Workbook.create();
const summary = workbook.worksheets.add("Summary");
summary.getRange("A1:H1").merge();
summary.getRange("A1").values = [[`${J.title}\uff08${J.temp}\uff09`]];
summary.getRange("A1").format = { fill: "#0B1F2A", font: { bold: true, color: "#FFFFFF", size: 16 } };
summary.getRange("A3:B10").values = [
  [J.source, data.source],
  [J.date, data.searchedAt],
  [J.searchWords, data.keywords.length],
  [J.rawHits, data.totalRaw],
  [J.candidates, data.totalCandidates],
  [J.detailed, `\u4e0a\u4f4d${data.detailedCount || 0}\u540d`],
  [J.note, J.note],
  [J.purpose, J.purposeText],
];
setHeader(summary.getRange("A3:A10"));
summary.getRange("B3:B10").format = { fill: "#F4F7F8", wrapText: true };
summary.getRange("D3:F3").values = [[J.group, J.count, J.examples]];
summary.getRange(`D4:F${orgRows.length + 3}`).values = orgRows;
setHeader(summary.getRange("D3:F3"));
summary.getRange("A12:D12").values = [[J.theme, J.keys, J.count, J.examples]];
summary.getRange(`A13:D${themeRows.length + 12}`).values = themeRows;
setHeader(summary.getRange("A12:D12"));
finishSheet(summary, summary.getRange("A1:H20"));

const candSheet = workbook.worksheets.add("Candidates");
candSheet.getRange("A1:N1").values = [[J.rank, J.name, J.affiliation, J.orgGroup, J.score, J.theme, J.matched, J.fields, "RDB URL", "researchmap", "researchmap URL", J.profile, "\u8a73\u7d30\u30ad\u30fc\u30ef\u30fc\u30c9\u6b04", J.snippet]];
candSheet.getRange(`A2:N${candidates.length + 1}`).values = candidates.map((c) => [
  c.rank,
  c.name,
  c.affiliationPosition,
  c.orgGroup,
  c.score,
  c.themes.join("\u3001"),
  c.matchedKeywords.join("\u3001"),
  c.fields,
  c.url,
  c.hasResearchmap,
  c.researchmap,
  c.profile,
  c.detailKeywords,
  c.matchSnippets.slice(0, 3).map((s) => `${s.keyword}: ${s.snippet}`).join("\n"),
]);
setHeader(candSheet.getRange("A1:N1"));
candSheet.freezePanes.freezeRows(1);
finishSheet(candSheet, candSheet.getRange(`A1:N${candidates.length + 1}`));

const keySheet = workbook.worksheets.add("Keyword Summary");
keySheet.getRange("A1:C1").values = [["\u691c\u7d22\u8a9e", J.count, J.examples]];
keySheet.getRange(`A2:C${keywordCounts.length + 1}`).values = keywordCounts;
setHeader(keySheet.getRange("A1:C1"));
keySheet.freezePanes.freezeRows(1);
finishSheet(keySheet, keySheet.getRange(`A1:C${keywordCounts.length + 1}`));

const themeSheet = workbook.worksheets.add("Theme Map");
themeSheet.getRange("A1:D1").values = [[J.theme, J.keys, J.count, J.examples]];
themeSheet.getRange(`A2:D${themeRows.length + 1}`).values = themeRows;
setHeader(themeSheet.getRange("A1:D1"));
finishSheet(themeSheet, themeSheet.getRange(`A1:D${themeRows.length + 1}`));

const edgeSheet = workbook.worksheets.add("Network Edges");
edgeSheet.getRange("A1:E1").values = [["\u6559\u54e1A", "\u6559\u54e1B", "\u5171\u6709\u30ad\u30fc\u30ef\u30fc\u30c9\u6570", "\u5171\u6709\u30ad\u30fc\u30ef\u30fc\u30c9", "\u5171\u6709\u30c6\u30fc\u30de"]];
edgeSheet.getRange(`A2:E${Math.min(edges.length, 300) + 1}`).values = edges.slice(0, 300);
setHeader(edgeSheet.getRange("A1:E1"));
edgeSheet.freezePanes.freezeRows(1);
finishSheet(edgeSheet, edgeSheet.getRange(`A1:E${Math.min(edges.length, 300) + 1}`));

const methodSheet = workbook.worksheets.add("Method");
methodSheet.getRange("A1:B8").values = [
  [J.method, "\u5185\u5bb9"],
  ["1", "\u7814\u7a76\u8005\u7dcf\u89a7\u306e\u30d5\u30ea\u30fc\u30ef\u30fc\u30c9\u691c\u7d22\u3067DEI\u95a2\u9023\u8a9e\u3092\u691c\u7d22\u3002"],
  ["2", "\u691c\u7d22\u7d50\u679c\u304b\u3089\u6c0f\u540d\u3001\u6240\u5c5e\u3001\u7814\u7a76\u5206\u91ce\u3001\u500b\u4eba\u30da\u30fc\u30b8URL\u3092\u62bd\u51fa\u3002"],
  ["3", "systemId\u3067\u91cd\u8907\u7d71\u5408\u3057\u3001\u4e00\u81f4\u30ad\u30fc\u30ef\u30fc\u30c9\u6570\u3092\u66ab\u5b9a\u30b9\u30b3\u30a2\u5316\u3002"],
  ["4", "\u4e0a\u4f4d40\u540d\u306e\u500b\u4eba\u8a73\u7d30\u30da\u30fc\u30b8\u3092\u8aad\u307f\u3001researchmap\u76f4\u63a5\u30ea\u30f3\u30af\u306e\u6709\u7121\u3092\u8a18\u9332\u3002"],
  ["5", "\u30ad\u30fc\u30ef\u30fc\u30c9\u898f\u5247\u30676\u30c6\u30fc\u30de\u3078\u4eee\u5206\u985e\u3002"],
  ["6", "\u4e0a\u4f4d40\u540d\u306b\u3064\u3044\u3066\u5171\u6709\u30ad\u30fc\u30ef\u30fc\u30c9\u30fb\u5171\u6709\u30c6\u30fc\u30de\u306b\u3088\u308b\u6559\u54e1\u9593\u30a8\u30c3\u30b8\u3092\u4f5c\u6210\u3002"],
  ["\u5236\u7d04", "\u691c\u7d22\u8a9e\u4f9d\u5b58\u306e\u66ab\u5b9a\u62bd\u51fa\u3002\u516c\u958b\u524d\u306b\u672c\u4eba\u78ba\u8a8d\u304c\u5fc5\u8981\u3002"],
];
setHeader(methodSheet.getRange("A1:B1"));
finishSheet(methodSheet, methodSheet.getRange("A1:B8"));

const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(xlsxPath);
const xlsxPreview = await workbook.render({ sheetName: "Summary", autoCrop: "all", scale: 1, format: "png" });
await fs.writeFile(`${outDir}/xlsx_network_summary_preview.png`, new Uint8Array(await xlsxPreview.arrayBuffer()));

const presentation = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const ink = "#111111";
const muted = "#555555";
const panel = "#EFEFEF";
const accent = "#1F7A8C";
const orange = "#E66A2C";
const rule = "#B8BCC4";

function addText(slide, text, left, top, width, height, fontSize = 22, bold = false, color = ink) {
  const s = slide.shapes.add({ geometry: "textbox", position: { left, top, width, height }, fill: "none", line: { style: "solid", fill: "none", width: 0 } });
  s.text = text;
  s.text.style = { fontSize, bold, color };
}
function addPanel(slide, left, top, width, height, fill = panel) {
  slide.shapes.add({ geometry: "rect", position: { left, top, width, height }, fill, line: { style: "solid", fill: "#D0D4D8", width: 1 } });
}
function addRule(slide) {
  slide.shapes.add({ geometry: "rect", position: { left: 42, top: 132, width: 1196, height: 1 }, fill: rule, line: { style: "solid", fill: rule, width: 0 } });
}
function footer(slide, n) {
  addText(slide, `${J.title}\uff08${J.temp}\uff09`, 42, 672, 720, 22, 14, false, muted);
  addText(slide, String(n).padStart(2, "0"), 1190, 672, 50, 22, 14, false, muted);
}

let slide = presentation.slides.add();
slide.background.fill = "#FFFFFF";
addText(slide, J.title, 42, 68, 1080, 135, 52, true);
addText(slide, J.subtitle, 46, 220, 980, 42, 25, false, muted);
[[String(data.totalCandidates), J.candidates, 62, accent], [String(data.keywords.length), J.searchWords, 430, accent], [String(data.detailedCount || 0), J.detailed, 798, orange]].forEach(([num, label, x, color]) => {
  addPanel(slide, x, 358, 310, 116, "#F4F7F8");
  addText(slide, num, x + 30, 375, 140, 58, 52, true, color);
  addText(slide, label, x + 32, 435, 235, 28, 20, false, ink);
});
addText(slide, J.note, 130, 560, 980, 34, 23, true, ink);
footer(slide, 1);

slide = presentation.slides.add();
slide.background.fill = "#FFFFFF";
addText(slide, "\u5168\u5b66\u5019\u88dc\u306f6\u3064\u306eDEI\u30c6\u30fc\u30de\u3067\u4eee\u5206\u985e\u3067\u304d\u308b", 42, 42, 1120, 68, 38, true);
addRule(slide);
themeRows.forEach((r, i) => {
  const x = 58 + (i % 3) * 392;
  const y = 180 + Math.floor(i / 3) * 190;
  addPanel(slide, x, y, 340, 145, i === 4 ? "#F1F7EA" : "#F4F7F8");
  addText(slide, r[0], x + 22, y + 20, 280, 32, 22, true);
  addText(slide, `${r[2]}\u540d`, x + 22, y + 62, 100, 40, 30, true, accent);
  addText(slide, r[1], x + 118, y + 62, 190, 60, 16, false, muted);
});
footer(slide, 2);

slide = presentation.slides.add();
slide.background.fill = "#FFFFFF";
addText(slide, "\u7d44\u7e54\u3092\u8d8a\u3048\u3066\u5019\u88dc\u8005\u304c\u5e83\u304c\u308b", 42, 42, 1120, 68, 38, true);
addRule(slide);
orgRows.forEach((r, i) => {
  const x = 80 + i * 190;
  const h = Math.min(330, 35 + r[1] * 3.5);
  addPanel(slide, x, 535 - h, 120, h, i === 3 ? "#F1F7EA" : "#EAF5F7");
  addText(slide, String(r[1]), x + 18, 548 - h, 85, 36, 28, true, accent);
  addText(slide, r[0], x - 20, 560, 160, 48, 17, true, ink);
});
addText(slide, "\u7406\u5de5\u7cfb\u306fAI\u30fb\u8a2d\u8a08\u30fb\u652f\u63f4\u6280\u8853\u306a\u3069\u306e\u8ffd\u52a0\u8a9e\u3067\u3055\u3089\u306b\u6398\u308c\u308b\u53ef\u80fd\u6027\u304c\u3042\u308b\u3002", 120, 620, 980, 34, 21, false, muted);
footer(slide, 3);

slide = presentation.slides.add();
slide.background.fill = "#FFFFFF";
addText(slide, "\u30cd\u30c3\u30c8\u30ef\u30fc\u30af\u306e\u4e2d\u5fc3\u306f\u8907\u6570\u30c6\u30fc\u30de\u306b\u307e\u305f\u304c\u308b\u6559\u54e1", 42, 42, 1080, 68, 38, true);
addRule(slide);
topCandidates.slice(0, 10).forEach((c, i) => {
  const x = i < 5 ? 70 : 670;
  const y = 168 + (i % 5) * 88;
  addText(slide, `${i + 1}. ${c.name}`, x, y, 240, 30, 22, true, ink);
  addText(slide, `${c.score}\u8a9e | ${c.themes.slice(0, 2).join("\u3001")}`, x + 255, y + 2, 300, 28, 17, false, muted);
});
addText(slide, "\u4e0a\u4f4d\u8005\u306f\u63a8\u9032\u30fb\u6559\u80b2\u652f\u63f4\u30fb\u30b8\u30a7\u30f3\u30c0\u30fc\u30fb\u591a\u6587\u5316\u30fb\u81ea\u7136\u74b0\u5883\u3092\u6a2a\u65ad\u3059\u308b\u3002", 110, 610, 1020, 48, 22, true, accent);
footer(slide, 4);

slide = presentation.slides.add();
slide.background.fill = "#FFFFFF";
addText(slide, "\u6559\u54e1\u9593\u306e\u7dda\u306f\u5171\u6709\u30ad\u30fc\u30ef\u30fc\u30c9\u3068\u5171\u6709\u30c6\u30fc\u30de\u304b\u3089\u5f15\u304f", 42, 42, 1080, 68, 38, true);
addRule(slide);
[
  ["1", "\u30ad\u30fc\u30ef\u30fc\u30c9\u985e\u4f3c", "\u540c\u3058\u691c\u7d22\u8a9e\u3067\u30d2\u30c3\u30c8\u3057\u305f\u6559\u54e1\u540c\u58eb\u3092\u63a5\u7d9a\u3002"],
  ["2", "\u30c6\u30fc\u30de\u5171\u6709", "6\u3064\u306eDEI\u30c6\u30fc\u30de\u306b\u540c\u6642\u306b\u5165\u308b\u6559\u54e1\u540c\u58eb\u3092\u63a5\u7d9a\u3002"],
  ["3", "\u6b21\u306e\u7cbe\u7dfb\u5316", "researchmap\u3001\u5171\u8457\u3001KAKEN\u3001\u672c\u4eba\u78ba\u8a8d\u3092\u8ffd\u52a0\u3059\u308b\u3002"],
].forEach((r, i) => {
  const x = 72 + i * 410;
  addPanel(slide, x, 178, 315, 300, "#F4F7F8");
  addText(slide, r[0], x + 26, 206, 60, 48, 42, true, i === 2 ? orange : accent);
  addText(slide, r[1], x + 93, 215, 190, 30, 24, true);
  addText(slide, r[2], x + 26, 292, 245, 95, 21);
});
addText(slide, `\u4eca\u56de\u306e\u66ab\u5b9a\u30a8\u30c3\u30b8\u6570\uff1a${edges.length}\u4ef6\uff08\u4e0a\u4f4d40\u540d\u5185\uff09`, 355, 560, 620, 42, 26, true, ink);
footer(slide, 5);

slide = presentation.slides.add();
slide.background.fill = "#FFFFFF";
addText(slide, "\u6b21\u306f\u5019\u88dc\u8005\u78ba\u8a8d\u3068\u4f01\u753b\u5316\u306b\u63a5\u7d9a\u3059\u308b", 42, 42, 1080, 68, 38, true);
addRule(slide);
[
  ["\u5019\u88dc\u8005\u78ba\u8a8d", "\u63b2\u8f09\u53ef\u5426\u3001\u7814\u7a76\u30c6\u30fc\u30de\u3001\u9023\u643a\u53ef\u80fd\u6027\u3001researchmap URL\u3092\u672c\u4eba\u78ba\u8a8d\u3059\u308b\u3002"],
  ["\u30de\u30c3\u30d7\u7cbe\u7dfb\u5316", "\u5171\u8457\u30fbKAKEN\u30fb\u7814\u7a76\u30ad\u30fc\u30ef\u30fc\u30c9\u3092\u52a0\u3048\u3001\u95a2\u4fc2\u6027\u306e\u6839\u62e0\u3092\u5f37\u304f\u3059\u308b\u3002"],
  ["\u4f01\u753b\u5316", "\u751f\u7269\u591a\u69d8\u6027\u3092\u5165\u53e3\u306b\u3001\u81ea\u7136\u30fb\u793e\u4f1a\u30fb\u6559\u80b2\u3092\u3064\u306a\u3050\u30b7\u30f3\u30dd\u30b8\u30a6\u30e0\u6848\u3078\u5c55\u958b\u3059\u308b\u3002"],
].forEach((r, i) => {
  const y = 175 + i * 135;
  addText(slide, String(i + 1), 90, y, 60, 54, 46, true, accent);
  addText(slide, r[0], 172, y + 6, 260, 34, 27, true);
  addText(slide, r[1], 440, y + 8, 670, 55, 22);
});
addText(slide, "\u5e74\u5ea6\u5185\u306e\u5230\u9054\u70b9\u306f\u300c\u5b8c\u6210\u7248\u300d\u3067\u306f\u306a\u304f\u3001\u5168\u5b66\u7684\u306a\u5bfe\u8a71\u3092\u59cb\u3081\u308b\u305f\u3081\u306e\u63a2\u7d22\u5730\u56f3\u3002", 112, 610, 1000, 42, 23, true, ink);
footer(slide, 6);

const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(pptxPath);
const montage = await presentation.export({ format: "webp", montage: true, scale: 1 });
await fs.writeFile(`${outDir}/pptx_network_montage.webp`, new Uint8Array(await montage.arrayBuffer()));

console.log(JSON.stringify({ xlsxPath, pptxPath, candidates: candidates.length, edges: edges.length }));
