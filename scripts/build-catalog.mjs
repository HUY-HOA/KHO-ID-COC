#!/usr/bin/env node
import { readFile, readdir, mkdir, writeFile, stat } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join, relative, dirname, extname, basename } from 'node:path';
import process from 'node:process';
import { decompress } from 'sc-compression';

const [inputRootArg, outputRootArg] = process.argv.slice(2);
if (!inputRootArg || !outputRootArg) {
  console.error('Usage: node scripts/build-catalog.mjs <unzipped-source-root> <output-root>');
  process.exit(2);
}

const inputRoot = inputRootArg;
const outputRoot = outputRootArg;
const EXCLUDED_3D_PATH = /(^|[\/_.-])3d([\/_.-]|$)|particle_effects_3d/i;
const EXCLUDED_3D_VALUE = /(^|[^a-z0-9])3d([^a-z0-9]|$)|(?:^|[_-])3d(?:[_-]|$)/i;
const IDENTIFIER_FIELD = /(^id$|id$|^tid$|^name$|asset|export|file|resource|icon|sprite|texture|effect|deco|skin|object|building|character|projectile|scenery|background|part|variant|layout|model|prefab|visual)/i;
const PRIMARY_ID_FIELDS = new Set(['id', 'dataid', 'globalid', 'uniqueid', 'objectid', 'itemid', 'instanceid']);
const NAME_FIELDS = new Set(['name', 'internalname', 'exportname', 'filename', 'objectname']);
const TID_FIELDS = new Set(['tid', 'textid', 'nametid', 'displaytid']);

async function walkFiles(root) {
  const result = [];
  async function walk(dir) {
    let items;
    try { items = await readdir(dir, { withFileTypes: true }); }
    catch { return; }
    for (const item of items) {
      const full = join(dir, item.name);
      if (item.isDirectory()) await walk(full);
      else if (item.isFile()) result.push(full);
    }
  }
  await walk(root);
  return result;
}

async function findDataRoot(root) {
  const candidates = [root, join(root, 'Dữ liệu game'), join(root, 'Dá»¯ liá»‡u game')];
  for (const candidate of candidates) {
    try {
      const a = await stat(join(candidate, 'logic'));
      const b = await stat(join(candidate, 'csv'));
      if (a.isDirectory() && b.isDirectory()) return candidate;
    } catch {}
  }
  const queue = [root];
  while (queue.length) {
    const current = queue.shift();
    try {
      const items = await readdir(current, { withFileTypes: true });
      const names = new Set(items.filter(x => x.isDirectory()).map(x => x.name));
      if (names.has('logic') && names.has('csv')) return current;
      for (const item of items) if (item.isDirectory()) queue.push(join(current, item.name));
    } catch {}
  }
  throw new Error('Could not locate extracted game root containing logic/ and csv/.');
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = '';
  let quoted = false;
  const source = text.replace(/^\uFEFF/, '');
  for (let i = 0; i < source.length; i++) {
    const ch = source[i];
    if (quoted) {
      if (ch === '"') {
        if (source[i + 1] === '"') { field += '"'; i++; }
        else quoted = false;
      } else field += ch;
      continue;
    }
    if (ch === '"' && field.length === 0) { quoted = true; continue; }
    if (ch === ',') { row.push(field); field = ''; continue; }
    if (ch === '\n') {
      row.push(field);
      if (row.some(value => value.length > 0)) rows.push(row);
      row = [];
      field = '';
      continue;
    }
    if (ch === '\r') continue;
    field += ch;
  }
  row.push(field);
  if (row.some(value => value.length > 0)) rows.push(row);
  return rows;
}

const TYPE_TOKENS = new Set([
  '', 'string', 'int', 'integer', 'bool', 'boolean', 'float', 'double',
  'long', 'short', 'byte', 'char', 'text', 'file', 'exportname',
  'resource', 'csv', 'json', 'array', 'vector', 'int8', 'int16',
  'int32', 'int64', 'uint', 'uint8', 'uint16', 'uint32', 'uint64'
]);

function isTypeRow(row, headerCount) {
  if (!row || row.length !== headerCount) return false;
  return row.every(value => TYPE_TOKENS.has(String(value).trim().toLowerCase()));
}

function makeUniqueHeaders(headers) {
  const counts = new Map();
  return headers.map((raw, index) => {
    const base = String(raw ?? '').trim() || ('column_' + (index + 1));
    const count = (counts.get(base) || 0) + 1;
    counts.set(base, count);
    return count === 1 ? base : base + '__' + count;
  });
}

function valueFor(row, headerNames, candidates) {
  for (const header of headerNames) {
    const key = header.toLowerCase().replace(/[^a-z0-9]/g, '');
    if (candidates.has(key)) {
      const value = row[header];
      if (value !== undefined && value !== '') return value;
    }
  }
  return null;
}

function isExplicit3DRow(record) {
  for (const [key, value] of Object.entries(record)) {
    if (key.startsWith('_')) continue;
    if (EXCLUDED_3D_VALUE.test(String(value ?? ''))) return true;
  }
  return false;
}

function categoryFor(tableName) {
  const n = tableName.toLowerCase();
  if (/building|townhall|village_object|building_part|building_variant/.test(n)) return 'buildings';
  if (/character|troop|squad|siege/.test(n)) return 'troops_and_units';
  if (/hero/.test(n)) return 'heroes';
  if (/spell/.test(n)) return 'spells';
  if (/pet/.test(n)) return 'pets';
  if (/trap/.test(n)) return 'traps';
  if (/skin|equipment|character_item/.test(n)) return 'skins_and_equipment';
  if (/obstacle/.test(n)) return 'obstacles';
  if (/deco|decoration|collection_item/.test(n)) return 'decorations_and_collections';
  if (/capital/.test(n)) return 'clan_capital';
  if (/scenery|background/.test(n)) return 'scenery';
  if (/resource|projectile|guardian|emote|achievement/.test(n)) return 'other_game_entities';
  if (/localization/.test(n)) return 'localization';
  return 'other_game_data';
}

function cleanVersion(value) {
  return String(value || 'unknown').trim().replace(/[^A-Za-z0-9._-]+/g, '_').replace(/^_+|_+$/g, '') || 'unknown';
}

function findVersionDeep(value, depth = 0) {
  if (depth > 8 || value == null) return null;
  if (Array.isArray(value)) {
    for (const item of value) {
      const found = findVersionDeep(item, depth + 1);
      if (found) return found;
    }
    return null;
  }
  if (typeof value !== 'object') return null;
  for (const [key, item] of Object.entries(value)) {
    if (/^(game)?version$|clientversion|buildversion/i.test(key) && (typeof item === 'string' || typeof item === 'number')) {
      return String(item);
    }
  }
  for (const item of Object.values(value)) {
    const found = findVersionDeep(item, depth + 1);
    if (found) return found;
  }
  return null;
}

async function decodeBuffer(buffer) {
  return await decompress(buffer);
}

async function writeJson(path, value) {
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, JSON.stringify(value, null, 2) + '\n', 'utf8');
}

function sha256(buffer) {
  return createHash('sha256').update(buffer).digest('hex');
}

const dataRoot = await findDataRoot(inputRoot);
const allFiles = await walkFiles(dataRoot);
const relativeFiles = allFiles.map(file => relative(dataRoot, file).replaceAll('\\', '/'));
const excluded3DPaths = relativeFiles.filter(path => EXCLUDED_3D_PATH.test(path));
const csvFiles = allFiles.filter(file => file.toLowerCase().endsWith('.csv') && !EXCLUDED_3D_PATH.test(relative(dataRoot, file).replaceAll('\\', '/')));
const binaryCandidates = allFiles.filter(file => {
  const rel = relative(dataRoot, file).replaceAll('\\', '/');
  return (/\.scindex$/i.test(rel) || /(^|\/)assets\.scdb$/i.test(rel)) && !EXCLUDED_3D_PATH.test(rel);
});

const fingerprintPath = allFiles.find(file => basename(file).toLowerCase() === 'fingerprint.json');
let fingerprint = null;
let fingerprintError = null;
let detectedVersion = 'unknown';
if (fingerprintPath) {
  try {
    const raw = await decodeBuffer(await readFile(fingerprintPath));
    fingerprint = JSON.parse(raw.toString('utf8').replace(/^\uFEFF/, ''));
    detectedVersion = findVersionDeep(fingerprint) || 'unknown';
  } catch (error) {
    fingerprintError = String(error?.message || error);
  }
}
const version = cleanVersion(detectedVersion);
const versionRoot = join(outputRoot, version);
const tablesRoot = join(versionRoot, 'tables');
const errors = [];
const excluded3DRows = [];
const tables = [];
const allIdRecords = [];
const idIndex = [];
let totalRows = 0;
let retainedRows = 0;
let primaryIdRows = 0;
let rowsWithoutPrimaryId = 0;
let idLikeReferences = 0;
let parsedCsvCount = 0;

for (const file of csvFiles) {
  const sourceFile = relative(dataRoot, file).replaceAll('\\', '/');
  const folder = sourceFile.split('/')[0] || 'root';
  const tableName = basename(file, extname(file));
  try {
    const compressed = await readFile(file);
    const decoded = await decodeBuffer(compressed);
    const csvText = decoded.toString('utf8');
    if (csvText.includes('\uFFFD')) throw new Error('Decoded CSV contains replacement characters; possible unsupported encoding.');
    const parsed = parseCsv(csvText);
    if (parsed.length === 0) throw new Error('CSV has no rows.');
    const originalHeaders = parsed[0];
    const headers = makeUniqueHeaders(originalHeaders);
    const hasTypes = isTypeRow(parsed[1], headers.length);
    const types = hasTypes ? parsed[1] : null;
    const start = hasTypes ? 2 : 1;
    const rows = [];
    let excludedRowCount = 0;
    let missingIdCount = 0;
    for (let i = start; i < parsed.length; i++) {
      const cells = parsed[i];
      if (cells.every(value => value === '')) continue;
      const record = {};
      headers.forEach((header, index) => {
        record[header] = cells[index] ?? '';
      });
      if (cells.length > headers.length) record.__extra_columns = cells.slice(headers.length);
      const rowIndex = i + 1;
      totalRows++;
      if (isExplicit3DRow(record)) {
        excludedRowCount++;
        excluded3DRows.push({ source_file: sourceFile, row_index: rowIndex, reason: 'explicit_3d_marker' });
        continue;
      }
      retainedRows++;
      rows.push({ _row_index: rowIndex, ...record });
      const primaryId = valueFor(record, headers, PRIMARY_ID_FIELDS);
      const internalName = valueFor(record, headers, NAME_FIELDS);
      const textId = valueFor(record, headers, TID_FIELDS);
      const idFields = {};
      for (const header of headers) {
        if (IDENTIFIER_FIELD.test(header) && record[header] !== '') idFields[header] = record[header];
      }
      if (primaryId !== null) primaryIdRows++; else { rowsWithoutPrimaryId++; missingIdCount++; }
      for (const [field, value] of Object.entries(idFields)) {
        idIndex.push({
          value: String(value),
          field,
          table: folder + '/' + tableName,
          source_file: sourceFile,
          row_index: rowIndex,
          internal_name: internalName,
          text_id: textId
        });
        idLikeReferences++;
      }
      allIdRecords.push({
        record_id: sourceFile + '#' + rowIndex,
        category: categoryFor(folder + '/' + tableName),
        table: folder + '/' + tableName,
        source_file: sourceFile,
        row_index: rowIndex,
        primary_id: primaryId,
        internal_name: internalName,
        text_id: textId,
        identifier_fields: idFields,
        fields: record
      });
    }
    const tableDoc = {
      source_file: sourceFile,
      table: folder + '/' + tableName,
      source_headers: originalHeaders,
      headers,
      source_types_row: types,
      row_count: rows.length,
      rows_excluded_3d: excludedRowCount,
      rows
    };
    const target = join(tablesRoot, folder, tableName + '.json');
    await writeJson(target, tableDoc);
    parsedCsvCount++;
    tables.push({
      source_file: sourceFile,
      table: folder + '/' + tableName,
      status: 'decoded',
      row_count: rows.length,
      rows_excluded_3d: excludedRowCount,
      rows_without_primary_id: missingIdCount
    });
  } catch (error) {
    errors.push({ source_file: sourceFile, kind: 'csv_decode_or_parse', error: String(error?.message || error) });
    tables.push({ source_file: sourceFile, table: folder + '/' + tableName, status: 'failed', error: String(error?.message || error) });
  }
}

const binaryIndexes = [];
for (const file of binaryCandidates) {
  const sourceFile = relative(dataRoot, file).replaceAll('\\', '/');
  const ext = extname(file);
  const targetName = sourceFile.replaceAll('/', '__') + '.bin';
  try {
    const raw = await readFile(file);
    const decoded = await decodeBuffer(raw);
    const target = join(versionRoot, 'binary-indexes', targetName);
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, decoded);
    binaryIndexes.push({
      source_file: sourceFile,
      output_file: relative(versionRoot, target).replaceAll('\\', '/'),
      status: 'preserved_unparsed',
      source_bytes: raw.length,
      decoded_bytes: decoded.length,
      sha256: sha256(decoded),
      scope: 'unclassified_may_include_mixed_assets'
    });
  } catch (error) {
    errors.push({ source_file: sourceFile, kind: 'binary_decode', error: String(error?.message || error) });
    binaryIndexes.push({ source_file: sourceFile, status: 'failed', error: String(error?.message || error) });
  }
}

await writeJson(join(versionRoot, 'all-id-records.json'), {
  game_version: version,
  record_count: allIdRecords.length,
  records: allIdRecords
});
await writeJson(join(versionRoot, 'id-index.json'), {
  game_version: version,
  entry_count: idIndex.length,
  entries: idIndex
});
await writeJson(join(versionRoot, 'binary-indexes.json'), {
  game_version: version,
  note: 'Opaque decoded binary indexes are retained for future interpretation. They are not yet treated as verified 2D ID mappings.',
  indexes: binaryIndexes
});
await writeJson(join(versionRoot, 'coverage.json'), {
  game_version: version,
  status: errors.length === 0 && parsedCsvCount === csvFiles.length ? 'decoded_all_supported_csv' : (parsedCsvCount > 0 ? 'partial' : 'failed'),
  source_csv_file_count: csvFiles.length,
  decoded_csv_file_count: parsedCsvCount,
  failed_csv_file_count: csvFiles.length - parsedCsvCount,
  source_data_row_count_before_3d_filter: totalRows,
  retained_row_count: retainedRows,
  rows_excluded_by_3d_marker: excluded3DRows.length,
  all_id_record_count: allIdRecords.length,
  rows_with_primary_id_field: primaryIdRows,
  rows_without_detected_primary_id_field: rowsWithoutPrimaryId,
  identifier_like_reference_count: idLikeReferences,
  binary_index_count: binaryIndexes.length,
  binary_index_unparsed_count: binaryIndexes.filter(x => x.status === 'preserved_unparsed').length,
  excluded_3d_paths: excluded3DPaths,
  excluded_3d_rows: excluded3DRows,
  table_results: tables,
  errors
});
await writeJson(join(versionRoot, 'source-manifest.json'), {
  game_version: version,
  fingerprint: fingerprint,
  fingerprint_parse_error: fingerprintError,
  source: {
    repository: 'https://github.com/HUY-HOA/COC-LIO',
    path: 'Dữ liệu game.zip',
    git_blob_sha: '7f863377ff910f70fc3f6bd9b56ceca992700662',
    zip_sha256: process.env.SOURCE_ZIP_SHA256 || null,
    zip_bytes: Number(process.env.SOURCE_ZIP_BYTES || 0) || null,
    known_zip_entry_count: 172,
    extracted_file_count: allFiles.length
  },
  generated_at_utc: new Date().toISOString(),
  decoder: { package: 'sc-compression', version: '2.1.0' },
  filters: {
    excluded_3d_path_pattern: EXCLUDED_3D_PATH.source,
    excluded_3d_value_pattern: EXCLUDED_3D_VALUE.source,
    policy: 'Explicitly marked 3D files and rows are excluded. Opaque binary indexes are kept separate and labelled unclassified.'
  }
});

console.log(JSON.stringify({
  data_root: dataRoot,
  game_version: version,
  csv_files: csvFiles.length,
  decoded_csv_files: parsedCsvCount,
  failed_csv_files: csvFiles.length - parsedCsvCount,
  total_source_rows: totalRows,
  retained_rows: retainedRows,
  excluded_3d_rows: excluded3DRows.length,
  id_records: allIdRecords.length,
  id_index_entries: idIndex.length,
  binary_indexes_preserved: binaryIndexes.filter(x => x.status === 'preserved_unparsed').length,
  errors: errors.length,
  output: versionRoot
}, null, 2));

if (parsedCsvCount === 0) process.exit(1);
