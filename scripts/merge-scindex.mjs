import { readFile, readdir, mkdir, writeFile, stat } from 'node:fs/promises';
import { join, dirname, basename } from 'node:path';
import process from 'node:process';

const [workRoot, outputRoot, logPath] = process.argv.slice(2);
if (!workRoot || !outputRoot) {
  console.error('Usage: node scripts/merge-scindex.mjs <scindex-work-root> <generated-root> [decode-log]');
  process.exit(2);
}
const CHUNK_SIZE = 1000;
const ID_CHUNK_SIZE = 5000;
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
const globalIdMap = new Map();
let decodedCount = 0;
let failedCount = 0;
let parsedRows = 0;
let scindexGlobalIdCount = 0;
let rowsWithoutGlobalId = 0;
const scindexGlobalIdDistinct = new Set();

function addGlobalId(value, reference) {
  const id = String(value ?? '').trim();
  if (!id) return;
  if (!globalIdMap.has(id)) globalIdMap.set(id, { global_id: id, references: [], _seen: new Set() });
  const record = globalIdMap.get(id);
  const uniqueKey = [
    reference.source_type,
    reference.source_file,
    reference.row_index === undefined ? '' : reference.row_index
  ].join('|');
  if (!record._seen.has(uniqueKey)) {
    record._seen.add(uniqueKey);
    record.references.push(reference);
  }
}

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
        const validIndex = sourceIndex !== null && sourceIndex !== undefined && Number.isInteger(Number(sourceIndex));
        const entry = validIndex ? meta.entries?.[Number(sourceIndex)] : null;
        if (Array.isArray(entry) && Number(entry[1]) === 0 && Number(entry[2]) === 0 &&
            ((Number(entry[3]) >>> 0) === 0x80000000)) {
          globalId = entry[0];
        } else {
          globalId = null;
        }
      }
      if (globalId !== null && globalId !== undefined && globalId !== '') {
        scindexGlobalIdCount++;
        scindexGlobalIdDistinct.add(String(globalId));
        const ref = {
          source_type: 'scindex',
          source_file: item.source_file,
          row_index: i,
          source_index: sourceIndex,
          name: row.Name ?? row.Str1 ?? null
        };
        idEntries.push({ global_id: String(globalId), row_index: i, source_index: sourceIndex, name: row.Name ?? row.Str1 ?? null, source_file: item.source_file });
        addGlobalId(globalId, ref);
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
    for (let offset = 0; offset < idEntries.length; offset += ID_CHUNK_SIZE) {
      const part = idEntries.slice(offset, offset + ID_CHUNK_SIZE);
      const number = String(Math.floor(offset / ID_CHUNK_SIZE) + 1).padStart(4, '0');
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

let csvGlobalIdReferences = 0;
try {
  const csvManifest = await readJson(join(versionRoot, 'id-index', 'manifest.json'));
  for (const table of csvManifest.tables ?? []) {
    for (const chunkInfo of table.chunks ?? []) {
      const chunk = await readJson(join(versionRoot, chunkInfo.path));
      for (const entry of chunk.entries ?? []) {
        if (!Array.isArray(entry) || String(entry[1]).toLowerCase() !== 'globalid') continue;
        if (entry[0] === undefined || entry[0] === null || entry[0] === '') continue;
        csvGlobalIdReferences++;
        addGlobalId(entry[0], {
          source_type: 'csv',
          source_file: table.source_file,
          table: table.table,
          row_index: entry[2],
          name: entry[3] ?? null,
          text_id: entry[4] ?? null
        });
      }
    }
  }
} catch (error) {
  outcomes.push({ source_file: 'CSV GlobalID merge', status: 'failed', error: String(error?.message || error) });
}

let scdbGlobalIdReferences = 0;
let scdbDistinctGlobalIds = 0;
let scdbIdentifierEntries = 0;
let scdbShortidReferences = 0;
let scdbDistinctShortids = 0;
let scdbStatus = 'missing';
try {
  const scdbManifest = await readJson(join(versionRoot, 'assets-scdb', 'manifest.json'));
  scdbStatus = scdbManifest.status;
  scdbDistinctGlobalIds = scdbManifest.distinct_global_id_count ?? 0;
  scdbIdentifierEntries = scdbManifest.identifier_entry_count ?? 0;
  const shortidManifest = await readJson(join(versionRoot, 'assets-scdb', 'shortid-index', 'manifest.json'));
  scdbShortidReferences = shortidManifest.entry_count ?? 0;
  scdbDistinctShortids = shortidManifest.distinct_shortid_count ?? 0;
  const scdbIndex = await readJson(join(versionRoot, 'assets-scdb', 'id-index', 'manifest.json'));
  for (const table of scdbIndex.tables ?? []) {
    for (const chunkInfo of table.chunks ?? []) {
      const chunk = await readJson(join(versionRoot, chunkInfo.path));
      for (const entry of chunk.entries ?? []) {
        if (!Array.isArray(entry) || String(entry[1]).toLowerCase() !== 'globalid') continue;
        if (entry[0] === undefined || entry[0] === null || entry[0] === '') continue;
        scdbGlobalIdReferences++;
        addGlobalId(entry[0], {
          source_type: 'assets.scdb',
          source_file: 'assets.scdb',
          table: table.table,
          row_index: entry[2],
          name: entry[3] ?? null,
          text_id: entry[4] ?? null
        });
      }
    }
  }
} catch (error) {
  outcomes.push({ source_file: 'assets.scdb', status: 'not_decoded', error: String(error?.message || error) });
}

const unifiedIds = Array.from(globalIdMap.values())
  .map(record => ({ global_id: record.global_id, references: record.references }))
  .sort((a, b) => a.global_id.localeCompare(b.global_id, undefined, { numeric: true }));
for (let offset = 0; offset < unifiedIds.length; offset += ID_CHUNK_SIZE) {
  const part = unifiedIds.slice(offset, offset + ID_CHUNK_SIZE);
  const number = String(Math.floor(offset / ID_CHUNK_SIZE) + 1).padStart(4, '0');
  await writeJson(join(versionRoot, 'global-id-index', 'part-' + number + '.json'), {
    first_id_index: offset,
    id_count: part.length,
    ids: part
  });
}
const unifiedReferenceCount = unifiedIds.reduce((sum, item) => sum + item.references.length, 0);
await writeJson(join(versionRoot, 'global-id-index', 'manifest.json'), {
  game_version: version,
  description: 'Deduplicated GlobalID index. Each ID points to every matching source table/row from CSV, decoded SCINDEX, and assets.scdb. TID, internal names, file refs and other string keys remain in id-index/.',
  unique_global_id_count: unifiedIds.length,
  reference_count: unifiedReferenceCount,
  csv_global_id_reference_count: csvGlobalIdReferences,
  scindex_global_id_reference_count: scindexGlobalIdCount,
  scindex_distinct_global_id_count: scindexGlobalIdDistinct.size,
  assets_scdb_global_id_reference_count: scdbGlobalIdReferences,
  assets_scdb_distinct_global_id_count: scdbDistinctGlobalIds,
  assets_scdb_identifier_entry_count: scdbIdentifierEntries,
  assets_scdb_shortid_reference_count: scdbShortidReferences,
  assets_scdb_distinct_shortid_count: scdbDistinctShortids,
  assets_scdb_status: scdbStatus,
  chunk_size: ID_CHUNK_SIZE,
  chunks: Array.from({ length: Math.ceil(unifiedIds.length / ID_CHUNK_SIZE) }, (_, i) => ({
    path: 'global-id-index/part-' + String(i + 1).padStart(4, '0') + '.json',
    id_count: Math.min(ID_CHUNK_SIZE, unifiedIds.length - i * ID_CHUNK_SIZE)
  }))
});

let logTail = null;
if (logPath) {
  try {
    const log = await readFile(logPath, 'utf8');
    logTail = log.split('\n').slice(-80).join('\n');
  } catch {}
}
const scindexManifest = {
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
  global_id_entry_count: scindexGlobalIdCount,
  distinct_global_id_count: scindexGlobalIdDistinct.size,
  rows_without_global_id: rowsWithoutGlobalId,
  chunk_size: CHUNK_SIZE,
  outcomes,
  parser_log_tail: logTail
};
await writeJson(join(outputDir, 'manifest.json'), scindexManifest);

const binaryPath = join(versionRoot, 'binary-indexes.json');
let binaryManifest = await readJson(binaryPath);
const outcomeBySource = new Map(outcomes.map(x => [x.source_file, x]));
for (const binary of binaryManifest.indexes ?? []) {
  const outcome = outcomeBySource.get(binary.source_file);
  if (outcome?.status === 'decoded') {
    binary.status = 'decoded';
    binary.parsed_output = 'scindex-catalog/' + outcome.output_key;
  } else if (outcome?.status === 'failed' || outcome?.parser_status === 'input_prepare_failed') {
    binary.status = 'failed';
    binary.error = outcome.error ?? outcome.parser_status;
  }
  if (binary.source_file === 'assets.scdb' && scdbStatus === 'decoded') {
    binary.status = 'decoded_sqlite';
    binary.parsed_output = 'assets-scdb/';
  } else if (binary.source_file === 'assets.scdb' && scdbStatus !== 'decoded') {
    binary.status = 'preserved_unparsed';
  }
}
await writeJson(binaryPath, binaryManifest);

const unparsedBinaries = (binaryManifest.indexes ?? []).filter(x => x.status === 'preserved_unparsed');
const failedBinaries = (binaryManifest.indexes ?? []).filter(x => x.status === 'failed');
const decodedBinaries = (binaryManifest.indexes ?? []).filter(x => x.status === 'decoded' || x.status === 'decoded_sqlite');
const coveragePath = join(versionRoot, 'coverage.json');
const coverage = await readJson(coveragePath);
coverage.scindex_source_file_count = inputManifest.scindex_file_count;
coverage.scindex_prepared_count = inputManifest.prepared_count;
coverage.scindex_decoded_count = decodedCount;
coverage.scindex_failed_count = failedCount;
coverage.scindex_parsed_row_count = parsedRows;
coverage.scindex_global_id_entry_count = scindexGlobalIdCount;
coverage.scindex_distinct_global_id_count = scindexGlobalIdDistinct.size;
coverage.scindex_rows_without_global_id = rowsWithoutGlobalId;
coverage.csv_global_id_reference_count = csvGlobalIdReferences;
coverage.assets_scdb_status = scdbStatus;
coverage.assets_scdb_global_id_reference_count = scdbGlobalIdReferences;
coverage.assets_scdb_identifier_entry_count = scdbIdentifierEntries;
coverage.assets_scdb_shortid_reference_count = scdbShortidReferences;
coverage.assets_scdb_distinct_shortid_count = scdbDistinctShortids;
coverage.global_id_unique_count = unifiedIds.length;
coverage.global_id_reference_count = unifiedReferenceCount;
coverage.binary_index_decoded_count = decodedBinaries.length;
coverage.binary_index_failed_count = failedBinaries.length;
coverage.binary_index_unparsed_count = unparsedBinaries.length;
coverage.binary_index_unparsed_sources = unparsedBinaries.map(x => x.source_file);
coverage.binary_index_failed_sources = failedBinaries.map(x => x.source_file);
coverage.status = (coverage.failed_csv_file_count === 0 && failedCount === 0 && scdbStatus === 'decoded')
  ? (unparsedBinaries.length === 0 && failedBinaries.length === 0
      ? 'csv_scindex_and_scdb_decoded'
      : 'csv_scindex_and_scdb_decoded_with_unparsed_binary')
  : 'partial';
await writeJson(coveragePath, coverage);

console.log(JSON.stringify({
  game_version: version,
  source_binary_indexes: inputManifest.scindex_file_count,
  prepared_inputs: inputManifest.prepared_count,
  decoded_indexes: decodedCount,
  failed_indexes: failedCount,
  parsed_rows: parsedRows,
  scindex_global_id_entries: scindexGlobalIdCount,
  scindex_distinct_global_ids: scindexGlobalIdDistinct.size,
  csv_global_id_references: csvGlobalIdReferences,
  assets_scdb_global_id_references: scdbGlobalIdReferences,
  assets_scdb_shortid_references: scdbShortidReferences,
  assets_scdb_distinct_shortids: scdbDistinctShortids,
  assets_scdb_status: scdbStatus,
  unique_global_ids: unifiedIds.length,
  total_global_id_references: unifiedReferenceCount,
  binary_index_unparsed_count: unparsedBinaries.length,
  binary_index_failed_count: failedBinaries.length,
  output: outputDir
}, null, 2));
