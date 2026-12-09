
import { readFile, readdir, mkdir, writeFile, stat } from 'node:fs/promises';
import { join, relative, dirname, basename } from 'node:path';
import process from 'node:process';

const [workRoot, outputRoot, logPath] = process.argv.slice(2);
if (!workRoot || !outputRoot) {
  console.error('Usage: node scripts/merge-scindex.mjs <scindex-work-root> <generated-root> [decode-log]');
  process.exit(2);
}
const CHUNK_SIZE = 1000;
async function writeJson(path, value) {
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, JSON.stringify(value, null, 2) + '\n', 'utf8');
}
async function readJson(path) {
  return JSON.parse(await readFile(path, 'utf8'));
}
const versions = await readdir(outputRoot, { withFileTypes: true });
let versionRoot = null;
for (const item of versions) {
  if (!item.isDirectory()) continue;
  const candidate = join(outputRoot, item.name);
  try {
    await stat(join(candidate, 'source-manifest.json'));
    versionRoot = candidate;
    break;
  } catch {}
}
if (!versionRoot) throw new Error('No generated version found; run the CSV catalog step first.');
const version = basename(versionRoot);
const inputManifest = await readJson(join(workRoot, 'inputs-manifest.json'));
const outputDir = join(versionRoot, 'scindex-catalog');
const outcomes = [];
let decodedCount = 0;
let failedCount = 0;
let parsedRows = 0;
let globalIdCount = 0;
let rowsWithoutGlobalId = 0;
for (const item of inputManifest.items) {
  if (item.status !== 'prepared') {
    failedCount++;
    outcomes.push({ ...item, parser_status: 'input_prepare_failed' });
    continue;
  }
  const stem = item.input_file.replace(/\.scindex$/i, '').replace(/_logic$/i, '');
  const parsedPath = join(workRoot, 'csv', stem + '.json');
  try {
    const payload = await readJson(parsedPath);
    if (!payload || !Array.isArray(payload.rows) || !payload.meta) {
      throw new Error('Parser output missing meta or rows array.');
    }
    const rows = payload.rows;
    const meta = payload.meta;
    const key = item.source_file.replace(/\.scindex$/i, '').replaceAll('/', '__');
    const tableRoot = join(outputDir, key);
    await writeJson(join(tableRoot, 'meta.json'), {
      source_file: item.source_file,
      reference_csv: item.reference_csv,
      game_version: version,
      parser_table: meta.table ?? stem,
      parser_version: meta.version ?? null,
      columns: meta.cols ?? [],
      schema: meta.schema ?? null,
      entries: meta.entries ?? [],
      flags: meta.flags ?? null,
      flagnames: meta.flagnames ?? {},
      format: meta.format ?? null,
      file: meta.file ?? item.input_file
    });
    const idEntries = [];
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i] ?? {};
      const sourceIndex = row._x?.idx ?? null;
      let globalId = row.GlobalID;
      if (globalId === undefined || globalId === null || globalId === '') {
        const entry = Number.isInteger(Number(sourceIndex)) ? meta.entries?.[Number(sourceIndex)] : null;
        if (Array.isArray(entry) && Number(entry[1]) === 0 && Number(entry[2]) === 0 &&
            ((Number(entry[3]) >>> 0) === 0x80000000)) {
          globalId = entry[0];
        } else {
          globalId = null;
        }
      }
      if (globalId !== null && globalId !== undefined && globalId !== '') {
        globalIdCount++;
        idEntries.push({
          global_id: String(globalId),
          row_index: i,
          source_index: sourceIndex,
          name: row.Name ?? row.Str1 ?? null,
          source_file: item.source_file
        });
      } else {
        rowsWithoutGlobalId++;
      }
    }
    for (let offset = 0; offset < rows.length; offset += CHUNK_SIZE) {
      const part = rows.slice(offset, offset + CHUNK_SIZE);
      const number = String(Math.floor(offset / CHUNK_SIZE) + 1).padStart(4, '0');
      await writeJson(join(tableRoot, 'rows', 'part-' + number + '.json'), {
        source_file: item.source_file,
        first_row_index: offset,
        row_count: part.length,
        rows: part
      });
    }
    for (let offset = 0; offset < idEntries.length; offset += 5000) {
      const part = idEntries.slice(offset, offset + 5000);
      const number = String(Math.floor(offset / 5000) + 1).padStart(4, '0');
      await writeJson(join(tableRoot, 'global-id-index', 'part-' + number + '.json'), {
        source_file: item.source_file,
        entry_count: part.length,
        entries: part
      });
    }
    parsedRows += rows.length;
    decodedCount++;
    outcomes.push({
      source_file: item.source_file,
      status: 'decoded',
      output_key: key,
      row_count: rows.length,
      global_id_count: idEntries.length,
      rows_without_global_id: rows.length - idEntries.length,
      reference_csv: item.reference_csv
    });
  } catch (error) {
    failedCount++;
    outcomes.push({
      source_file: item.source_file,
      status: 'failed',
      error: String(error?.message || error),
      reference_csv: item.reference_csv
    });
  }
}
let logTail = null;
if (logPath) {
  try {
    const log = await readFile(logPath, 'utf8');
    logTail = log.split('\n').slice(-80).join('\n');
  } catch {}
}
await writeJson(join(outputDir, 'manifest.json'), {
  game_version: version,
  parser: {
    repository: 'https://github.com/Enjoyop2/SC_INDEX_TOOL',
    commit: '90718b8d8461d9617fc1e37dd0b6232bb9631f61',
    license: 'AGPL-3.0',
    role: 'decoder only; no community sample ID data is imported'
  },
  source_binary_indexes: inputManifest.scindex_file_count,
  prepared_inputs: inputManifest.prepared_count,
  decoded_indexes: decodedCount,
  failed_indexes: failedCount,
  parsed_row_count: parsedRows,
  global_id_entry_count: globalIdCount,
  rows_without_global_id: rowsWithoutGlobalId,
  chunk_size: CHUNK_SIZE,
  outcomes,
  parser_log_tail: logTail
});
console.log(JSON.stringify({
  game_version: version,
  source_binary_indexes: inputManifest.scindex_file_count,
  prepared_inputs: inputManifest.prepared_count,
  decoded_indexes: decodedCount,
  failed_indexes: failedCount,
  parsed_rows: parsedRows,
  global_id_entries: globalIdCount,
  rows_without_global_id: rowsWithoutGlobalId,
  output: outputDir
}, null, 2));
