import { readFile, readdir, mkdir, writeFile, stat } from 'node:fs/promises';
import { join, relative, dirname, basename, sep } from 'node:path';
import process from 'node:process';
import { decompress } from 'sc-compression';

const [inputRoot, outputRoot] = process.argv.slice(2);
const INCLUDE_3D = process.env.COC_INCLUDE_3D === '1';
if (!inputRoot || !outputRoot) {
  console.error('Usage: node scripts/prepare-scindex.mjs <unzipped-source-root> <scindex-work-root>');
  process.exit(2);
}
async function walk(root) {
  const files = [];
  async function visit(dir) {
    let items = [];
    try { items = await readdir(dir, { withFileTypes: true }); } catch { return; }
    for (const item of items) {
      const full = join(dir, item.name);
      if (item.isDirectory()) await visit(full);
      else if (item.isFile()) files.push(full);
    }
  }
  await visit(root);
  return files;
}
async function locateRoot(root) {
  const queue = [root];
  while (queue.length) {
    const dir = queue.shift();
    try {
      const items = await readdir(dir, { withFileTypes: true });
      const names = new Set(items.filter(x => x.isDirectory()).map(x => x.name));
      if (names.has('logic') && names.has('csv')) return dir;
      for (const item of items) if (item.isDirectory()) queue.push(join(dir, item.name));
    } catch {}
  }
  throw new Error('Cannot locate extracted game root.');
}
const dataRoot = await locateRoot(inputRoot);
const files = await walk(dataRoot);
const scindexFiles = files.filter(file => {
  const p = relative(dataRoot, file).split(sep).join('/');
  const lower = p.toLowerCase();
  const excluded = lower.split('/').some(part =>
    part === '3d' || part.startsWith('3d_') || part.startsWith('3d.') ||
    part.includes('particle_effects_3d')
  );
  return lower.endsWith('.scindex') && (INCLUDE_3D || !excluded);
});
const scindexDir = join(outputRoot, 'scindex');
await mkdir(scindexDir, { recursive: true });
const usedNames = new Set();
const items = [];
for (const file of scindexFiles) {
  const sourceFile = relative(dataRoot, file).split(sep).join('/');
  const fileName = basename(file);
  const stem = fileName.replace(/_logic\.scindex$/i, '').replace(/\.scindex$/i, '');
  if (usedNames.has(fileName)) {
    items.push({ source_file: sourceFile, input_file: fileName, status: 'failed', error: 'duplicate_scindex_filename' });
    continue;
  }
  usedNames.add(fileName);
  try {
    const decoded = await decompress(await readFile(file));
    await writeFile(join(scindexDir, fileName), decoded);
    const refPath = join(dirname(file), stem + '.csv');
    let reference = null;
    try {
      const refBytes = await readFile(refPath);
      const refDecoded = await decompress(refBytes);
      await writeFile(join(scindexDir, stem + '.csv'), refDecoded);
      reference = relative(dataRoot, refPath).split(sep).join('/');
    } catch (error) {
      if (error?.code !== 'ENOENT') {
        reference = null;
      }
    }
    items.push({
      source_file: sourceFile,
      input_file: fileName,
      decoded_bytes: decoded.length,
      reference_csv: reference,
      status: 'prepared'
    });
  } catch (error) {
    items.push({
      source_file: sourceFile,
      input_file: fileName,
      status: 'failed',
      error: String(error?.message || error)
    });
  }
}

let assetsScdb = null;
const dbFile = files.find(file => basename(file).toLowerCase() === 'assets.scdb');
if (dbFile) {
  const sourceFile = relative(dataRoot, dbFile).split(sep).join('/');
  try {
    const decodedDb = await decompress(await readFile(dbFile));
    const target = join(outputRoot, 'assets.scdb');
    await writeFile(target, decodedDb);
    assetsScdb = {
      source_file: sourceFile,
      output_file: 'assets.scdb',
      decoded_bytes: decodedDb.length,
      signature: decodedDb.subarray(0, 16).toString('ascii'),
      status: 'prepared'
    };
  } catch (error) {
    assetsScdb = {
      source_file: sourceFile,
      status: 'failed',
      error: String(error?.message || error)
    };
  }
}

await writeFile(
  join(outputRoot, 'inputs-manifest.json'),
  JSON.stringify({
    source_repository: process.env.SOURCE_REPOSITORY_URL || '',
    source_package: process.env.SOURCE_APK_NAME || process.env.SOURCE_PACKAGE_NAME || 'unknown-source-package',
    source_release_tag: process.env.SOURCE_RELEASE_TAG || '',
    source_release_url: process.env.SOURCE_RELEASE_URL || '',
    source_apk_sha256: process.env.SOURCE_APK_SHA256 || null,
    source_signing_certificate_sha256: process.env.APK_SIGNING_CERT_SHA256 || null,
    source_apk_version_name: process.env.GAME_VERSION || null,
    source_apk_version_code: process.env.SOURCE_APK_VERSION_CODE || null,
    scindex_file_count: scindexFiles.length,
    prepared_count: items.filter(x => x.status === 'prepared').length,
    failed_count: items.filter(x => x.status === 'failed').length,
    assets_scdb: assetsScdb,
    items
  }, null, 2) + '\n'
);
console.log(JSON.stringify({
  scindex_file_count: scindexFiles.length,
  prepared_count: items.filter(x => x.status === 'prepared').length,
  failed_count: items.filter(x => x.status === 'failed').length,
  assets_scdb: assetsScdb,
  output: outputRoot
}, null, 2));
