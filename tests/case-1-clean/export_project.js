// 文本类导出：先 .text() 取内容，再包装成 Blob 保存（官方 8.8/8.9 做法）
const DIR = 'C:/Users/lily/Documents/LCEDA-Pro/projects/stm32f103-min/outputs/';
const results = {};

// 原理图网表
try {
  const f = await eda.sch_ManufactureData.getNetlistFile('stm32f103min-SCH_NET', 'Protel2');
  const txt = await f.text();
  const blob = new Blob([txt], { type: 'text/plain' });
  const saved = await eda.sys_FileSystem.saveFileToFileSystem(DIR, blob, 'stm32f103min-SCH_NET.net');
  results.netlist = { saved, bytes: blob.size, head: txt.slice(0, 40) };
} catch (e) { results.netlist = { error: String(e) }; }

// BOM CSV
try {
  const f = await eda.sch_ManufactureData.getBomFile('stm32f103min-BOM', 'csv');
  const txt = await f.text();
  const blob = new Blob([txt], { type: 'text/csv' });
  const saved = await eda.sys_FileSystem.saveFileToFileSystem(DIR, blob, 'stm32f103min-BOM.csv');
  results.bom_csv = { saved, bytes: blob.size, head: txt.slice(0, 80) };
} catch (e) { results.bom_csv = { error: String(e) }; }

return results;
