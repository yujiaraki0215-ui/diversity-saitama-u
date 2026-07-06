import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const outDir = "D:/Rep/ダイバーシティ推進/outputs/dei_research_map";
const buildDir = path.join(outDir, "_xlsx_build");
const finalPath = path.join(outDir, "saitama_dei_potential_map_v0.xlsx");
const localExportPath = "saitama_dei_potential_map_v0.xlsx";

const readText = (name) => fs.readFile(path.join(outDir, name), "utf8");

const summary = JSON.parse(await readText("potential_map_v0_summary.json"));
const facultyCsv = await readText("potential_map_v0_faculty_concepts.csv");
const edgesCsv = await readText("potential_map_v0_edges.csv");
const dictionaryCsv = await readText("potential_map_v0_concept_dictionary.csv");

const workbook = await Workbook.fromCSV(facultyCsv, { sheetName: "FacultyConcepts" });
await workbook.fromCSV(edgesCsv, { sheetName: "Edges" });
await workbook.fromCSV(dictionaryCsv, { sheetName: "ConceptDictionary" });
const summarySheet = workbook.worksheets.add("Summary");

summarySheet.showGridLines = false;
summarySheet.getRange("A1:F1").merge();
summarySheet.getRange("A1").values = [["埼玉大学 ダイバーシティ科学ポテンシャルマップ Ver.0"]];
summarySheet.getRange("A1").format = {
  fill: "#1F2937",
  font: { bold: true, color: "#FFFFFF", size: 16 },
};

summarySheet.getRange("A3:B10").values = [
  ["母集団", `${summary.allFaculty}名`],
  ["詳細取得", `${summary.detailedFaculty}名`],
  ["抽出閾値", summary.potentialFacultyThreshold],
  ["ポテンシャル該当", `${summary.potentialFaculty}名`],
  ["教員間エッジ", summary.edges],
  ["収集日", summary.collectedAt],
  ["参照元", summary.source],
  ["方法", summary.method],
];
summarySheet.getRange("A3:A10").format = {
  fill: "#E5E7EB",
  font: { bold: true },
};
summarySheet.getRange("B3:B10").format = { wrapText: true };

summarySheet.getRange("D3:E8").values = [
  ["軸ID", "軸名"],
  ["human_social", summary.axes.human_social],
  ["nature_environment", summary.axes.nature_environment],
  ["learning", summary.axes.learning],
  ["technology_inclusion", summary.axes.technology_inclusion],
  ["policy_economy", summary.axes.policy_economy],
];
summarySheet.getRange("D9:E9").values = [["cocreation", summary.axes.cocreation]];
summarySheet.getRange("D3:E3").format = {
  fill: "#374151",
  font: { bold: true, color: "#FFFFFF" },
};

summarySheet.getRange("A12:B17").values = [
  ["成果物", "ファイル"],
  ["全体図 PNG", "potential_map_v0_overall_network.png"],
  ["人間・社会", "potential_map_v0_human_social.png"],
  ["自然・環境", "potential_map_v0_nature_environment.png"],
  ["学び", "potential_map_v0_learning.png"],
  ["技術と包摂", "potential_map_v0_technology_inclusion.png"],
];
summarySheet.getRange("A18:B19").values = [
  ["制度・政策・経済", "potential_map_v0_policy_economy.png"],
  ["共創・実装", "potential_map_v0_cocreation.png"],
];
summarySheet.getRange("A12:B12").format = {
  fill: "#374151",
  font: { bold: true, color: "#FFFFFF" },
};

for (const sheetName of ["FacultyConcepts", "Edges", "ConceptDictionary"]) {
  const sheet = workbook.worksheets.getItem(sheetName);
  sheet.showGridLines = false;
  const used = sheet.getUsedRange();
  used.format.wrapText = false;
  const header = sheet.getRangeByIndexes(0, 0, 1, used.columnCount);
  header.format = {
    fill: "#374151",
    font: { bold: true, color: "#FFFFFF" },
  };
  header.format.borders = { preset: "bottom", style: "medium", color: "#111827" };
  sheet.freezePanes.freezeRows(1);
  used.format.autofitColumns();
}

summarySheet.getRange("A:E").format.autofitColumns();
summarySheet.getRange("A1:F19").format.borders = { preset: "outside", style: "thin", color: "#D1D5DB" };

await fs.mkdir(buildDir, { recursive: true });
const errorScan = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});
console.log(errorScan.ndjson);

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(localExportPath);
await fs.copyFile(path.join(buildDir, localExportPath), finalPath);
console.log(finalPath);
