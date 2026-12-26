#!/usr/bin/env node
import { readFile, readdir, mkdir, writeFile, stat, rm } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join, relative, dirname, extname, basename } from 'node:path';
import process from 'node:process';
import { decompress } from 'sc-compression';

const [inputRoot, outputRoot] = process.argv.slice(2);
if (!inputRoot || !outputRoot) {
  console.error('Usage: node scripts/build-catalog.mjs <unzipped-source-root> <output-root>');
  process.exit(2);
}
const INCLUDE_3D = process.env.COC_INCLUDE_3D === '1';
const EX3D = /(^|[\/_.-])3d([\/_.-]|$)|particle_effects_3d/i;
const EX3D_VALUE = /(?:^|[\\/])sc3d(?:[\\/]|$)|(?:^|[\\/])3d(?:[\\/]|$)|(?:^|[_/.-])3d(?:$|[_/.-])|_3d(?:_|\.|$)|\.(?:glb|gltf|fbx|obj)(?:$|[?#])/i;
const EX3D_FIELD = /(?:^|[^a-z0-9])3d(?:$|[^a-z0-9])|geometry|normalmap|materialmap|emissionmap|particleeffect3d|abilityeffect3d/i;
const IDENTIFIER_FIELD = /(^id$|id$|^tid$|^name$|asset|export|file|resource|icon|sprite|texture|effect|deco|skin|object|building|character|projectile|scenery|background|part|variant|layout|model|prefab|visual)/i;
const PRIMARY_ID = new Set(['globalid']);
const NAME_KEYS = new Set(['name','internalname','exportname','filename','objectname']);
const TID_KEYS = new Set(['tid','textid','nametid','displaytid']);
const CHUNK_SIZE = 5000;
const TYPE_TOKENS = new Set(['','string','int','integer','bool','boolean','float','double','long','short','byte','char','text','file','exportname','resource','csv','json','array','vector','int8','int16','int32','int64','uint','uint8','uint16','uint32','uint64']);

async function walk(root) {
  const files=[];
  async function visit(dir) {
    let items=[];
    try { items=await readdir(dir,{withFileTypes:true}); } catch { return; }
    for (const item of items) {
      const full=join(dir,item.name);
      if (item.isDirectory()) await visit(full);
      else if (item.isFile()) files.push(full);
    }
  }
  await visit(root);
  return files;
}
async function locateRoot(root) {
  const queue=[root];
  while(queue.length) {
    const dir=queue.shift();
    try {
      const items=await readdir(dir,{withFileTypes:true});
      const dirs=new Set(items.filter(x=>x.isDirectory()).map(x=>x.name));
      if(dirs.has('logic') && dirs.has('csv')) return dir;
      for(const x of items) if(x.isDirectory()) queue.push(join(dir,x.name));
    } catch {}
  }
  throw new Error('Cannot find extracted game directory containing logic/ and csv/.');
}
function parseCsv(source) {
  const rows=[]; let row=[]; let cell=''; let quote=false;
  const text=source.replace(/^\uFEFF/,'');
  for(let i=0;i<text.length;i++) {
    const c=text[i];
    if(quote) {
      if(c==='"' && text[i+1]==='"') { cell+='"'; i++; }
      else if(c==='"') quote=false;
      else cell+=c;
    } else if(c==='"' && cell.length===0) quote=true;
    else if(c===',') { row.push(cell); cell=''; }
    else if(c==='\n') { row.push(cell); if(row.some(v=>v!=='')) rows.push(row); row=[]; cell=''; }
    else if(c!=='\r') cell+=c;
  }
  row.push(cell); if(row.some(v=>v!=='')) rows.push(row);
  return rows;
}
function typeRow(row,n) {
  return !!row && row.length===n && row.every(v=>TYPE_TOKENS.has(String(v).trim().toLowerCase()));
}
function uniqueHeaders(list) {
  const used=new Map();
  return list.map((v,i)=>{
    const base=String(v??'').trim()||('column_'+(i+1));
    const n=(used.get(base)||0)+1; used.set(base,n);
    return n===1?base:base+'__'+n;
  });
}
function findValue(row,headers,set) {
  for(const h of headers) {
    const k=h.toLowerCase().replace(/[^a-z0-9]/g,'');
    if(set.has(k) && row[h]!==undefined && row[h]!=='') return row[h];
  }
  return null;
}
function strip3DAssetFields(row) {
  const stripped = [];
  for (const [key, value] of Object.entries(row)) {
    if (key.startsWith('_')) continue;
    if (EX3D_FIELD.test(key) || EX3D_VALUE.test(String(value ?? ''))) {
      row[key] = '';
      stripped.push(key);
    }
  }
  return stripped;
}
function category(table) {
  const n=table.toLowerCase();
  if(/building|townhall|village_object|building_part|building_variant/.test(n)) return 'buildings';
  if(/character|troop|squad|siege/.test(n)) return 'troops_and_units';
  if(/hero/.test(n)) return 'heroes';
  if(/spell/.test(n)) return 'spells';
  if(/pet/.test(n)) return 'pets';
  if(/trap/.test(n)) return 'traps';
  if(/skin|equipment|character_item/.test(n)) return 'skins_and_equipment';
  if(/obstacle/.test(n)) return 'obstacles';
  if(/deco|decoration|collection_item/.test(n)) return 'decorations_and_collections';
  if(/capital/.test(n)) return 'clan_capital';
  if(/scenery|background/.test(n)) return 'scenery';
  if(/localization/.test(n)) return 'localization';
  return 'other_game_data';
}
function findVersion(value,depth=0) {
  if(depth>8 || value==null) return null;
  if(Array.isArray(value)) { for(const v of value){const f=findVersion(v,depth+1);if(f)return f;} return null; }
  if(typeof value!=='object') return null;
  for(const [k,v] of Object.entries(value)) if(/^(game)?version$|clientversion|buildversion/i.test(k) && (typeof v==='string'||typeof v==='number')) return String(v);
  for(const v of Object.values(value)){const f=findVersion(v,depth+1);if(f)return f;}
  return null;
}
async function decode(buf) { return await decompress(buf); }
async function writeJson(path,data) {
  await mkdir(dirname(path),{recursive:true});
  await writeFile(path,JSON.stringify(data,null,2)+'\n','utf8');
}
function hash(buf){return createHash('sha256').update(buf).digest('hex');}
function chunkName(kind,table,n) {
  return join(kind,table,'part-'+String(n).padStart(4,'0')+'.json');
}
async function writeChunks(root,kind,table,source,cat,records,isIndex=false) {
  const chunks=[];
  for(let i=0;i<records.length;i+=CHUNK_SIZE) {
    const n=Math.floor(i/CHUNK_SIZE)+1;
    const rel=chunkName(kind,table,n);
    const part=records.slice(i,i+CHUNK_SIZE);
    const body=isIndex
      ? {table,source_file:source,columns:['value','field','row_index','internal_name','text_id'],entry_count:part.length,entries:part}
      : {category:cat,table,source_file:source,record_count:part.length,records:part};
    await writeJson(join(root,rel),body);
    chunks.push({path:rel.replaceAll('\\\\','/'),count:part.length});
  }
  return {table,source_file:source,category:cat,record_count:records.length,chunk_count:chunks.length,chunks};
}

const dataRoot=await locateRoot(inputRoot);
const files=await walk(dataRoot);
const relFiles=files.map(f=>relative(dataRoot,f).replaceAll('\\\\','/'));
const excluded3DPaths=INCLUDE_3D?[]:relFiles.filter(p=>EX3D.test(p));
const csvFiles=files.filter(f=>f.toLowerCase().endsWith('.csv') && (INCLUDE_3D || !EX3D.test(relative(dataRoot,f).replaceAll('\\\\','/'))));
const binaryFiles=files.filter(f=>{
  const p=relative(dataRoot,f);
  return (p.toLowerCase().endsWith('.scindex') || p.toLowerCase()==='assets.scdb') && (INCLUDE_3D || !EX3D.test(p));
});
const fingerprintFile=files.find(f=>basename(f).toLowerCase()==='fingerprint.json');
let fingerprint=null, fingerprintError=null, gameVersion=process.env.GAME_VERSION||'unknown';
if(fingerprintFile) {
  try {
    const b=await decode(await readFile(fingerprintFile));
    fingerprint=JSON.parse(b.toString('utf8').replace(/^\\uFEFF/,''));
    gameVersion=findVersion(fingerprint)||process.env.GAME_VERSION||'unknown';
  } catch(e) { fingerprintError=String(e?.message||e); }
}
gameVersion=String(gameVersion).trim().replace(/[^A-Za-z0-9._-]+/g,'_')||'unknown';
const versionRoot=join(outputRoot,gameVersion);
await rm(versionRoot,{recursive:true,force:true});

const errors=[], excluded3DRows=[], tableResults=[], recordManifests=[], indexManifests=[];
let sourceRows=0,retainedRows=0,primaryIdRows=0,rowsWithoutPrimaryId=0,idIndexCount=0,idRecordCount=0,decodedCsv=0,fieldsStripped3DAssetRefs=0;
const uniquePrimary=new Set();

for(const file of csvFiles) {
  const source=relative(dataRoot,file).replaceAll('\\\\','/');
  const folder=source.split('/')[0]||'root';
  const tableName=basename(file,extname(file));
  const table=folder+'/'+tableName;
  const cat=category(table);
  try {
    const decoded=await decode(await readFile(file));
    const csv=decoded.toString('utf8');
    if(csv.includes('\\uFFFD')) throw new Error('Decoded CSV contains replacement characters.');
    const parsed=parseCsv(csv);
    if(!parsed.length) throw new Error('CSV is empty.');
    const sourceHeaders=parsed[0],headers=uniqueHeaders(sourceHeaders);
    const hasTypes=typeRow(parsed[1],headers.length);
    const types=hasTypes?parsed[1]:null,start=hasTypes?2:1;
    const rows=[],idRecords=[],indexEntries=[];
    let excluded=0,missingKey=0,tableFieldsStripped3D=0;
    for(let i=start;i<parsed.length;i++) {
      const cells=parsed[i];
      if(cells.every(v=>v==='')) continue;
      const row={};
      headers.forEach((h,j)=>{row[h]=cells[j]??'';});
      if(cells.length>headers.length) row.__extra_columns=cells.slice(headers.length);
      const rowIndex=i+1; sourceRows++;
      const stripped3DFields = INCLUDE_3D ? [] : strip3DAssetFields(row);
      tableFieldsStripped3D += stripped3DFields.length;
      fieldsStripped3DAssetRefs += stripped3DFields.length;
      retainedRows++;
      rows.push({_row_index:rowIndex,...row});
      const primary=findValue(row,headers,PRIMARY_ID);
      const internalName=findValue(row,headers,NAME_KEYS);
      const textId=findValue(row,headers,TID_KEYS);
      const idFields={};
      for(const h of headers) if(IDENTIFIER_FIELD.test(h)&&row[h]!=='') idFields[h]=row[h];
      if(primary!==null) { primaryIdRows++; uniquePrimary.add(table+'|'+String(primary)); }
      else { rowsWithoutPrimaryId++; missingKey++; }
      for(const [field,value] of Object.entries(idFields)) {
        indexEntries.push([String(value),field,rowIndex,internalName,textId]);
        idIndexCount++;
      }
      idRecords.push({row_index:rowIndex,primary_id:primary,internal_name:internalName,text_id:textId,identifier_fields:idFields});
      idRecordCount++;
    }
    await writeJson(join(versionRoot,'tables',folder,tableName+'.json'),{
      source_file:source,table,source_headers:sourceHeaders,headers,source_types_row:types,
      row_count:rows.length,rows_excluded_3d:excluded,fields_stripped_3d_asset_refs:tableFieldsStripped3D,rows
    });
    const recManifest=await writeChunks(versionRoot,'all-id-records',table,source,cat,idRecords,false);
    const idxManifest=await writeChunks(versionRoot,'id-index',table,source,cat,indexEntries,true);
    recordManifests.push(recManifest);indexManifests.push(idxManifest);
    tableResults.push({source_file:source,table,status:'decoded',row_count:rows.length,rows_excluded_3d:excluded,fields_stripped_3d_asset_refs:tableFieldsStripped3D,rows_without_global_id:missingKey,id_record_chunks:recManifest.chunk_count,id_index_chunks:idxManifest.chunk_count});
    decodedCsv++;
  } catch(e) {
    errors.push({source_file:source,kind:'csv_decode_or_parse',error:String(e?.message||e)});
    tableResults.push({source_file:source,table,status:'failed',error:String(e?.message||e)});
  }
}

const binaryIndexes=[];
for(const file of binaryFiles) {
  const source=relative(dataRoot,file).replaceAll('\\\\','/');
  try {
    const raw=await readFile(file),decoded=await decode(raw);
    const output='binary-indexes/'+source.replaceAll('/','__')+'.bin';
    const target=join(versionRoot,output);
    await mkdir(dirname(target),{recursive:true}); await writeFile(target,decoded);
    binaryIndexes.push({source_file:source,output_file:output,status:'preserved_unparsed',source_bytes:raw.length,decoded_bytes:decoded.length,sha256:hash(decoded),scope:'unclassified_may_include_mixed_assets'});
  } catch(e) {
    errors.push({source_file:source,kind:'binary_decode',error:String(e?.message||e)});
    binaryIndexes.push({source_file:source,status:'failed',error:String(e?.message||e)});
  }
}

await writeJson(join(versionRoot,'all-id-records','manifest.json'),{
  game_version:gameVersion,note:'Split by source table and chunk. Complete table rows are stored under tables/. ID records keep only key and identifier-like columns.',
  record_count:idRecordCount,chunk_size:CHUNK_SIZE,tables:recordManifests
});
await writeJson(join(versionRoot,'id-index','manifest.json'),{
  game_version:gameVersion,note:'Each entry is [value, field, row_index, internal_name, text_id]. Parent table and source path are in each chunk header.',
  entry_count:idIndexCount,chunk_size:CHUNK_SIZE,tables:indexManifests
});
await writeJson(join(versionRoot,'binary-indexes.json'),{
  game_version:gameVersion,note:'Opaque decoded binary indexes are preserved but not interpreted as verified game-entity or asset mappings.',indexes:binaryIndexes
});
const csvComplete=decodedCsv===csvFiles.length && errors.every(e=>e.kind!=='csv_decode_or_parse');
await writeJson(join(versionRoot,'coverage.json'),{
  game_version:gameVersion,
  status:csvComplete?'csv_tables_decoded_binary_indexes_unparsed':(decodedCsv>0?'partial':'failed'),
  source_csv_file_count:csvFiles.length,decoded_csv_file_count:decodedCsv,failed_csv_file_count:csvFiles.length-decodedCsv,
  source_data_row_count_before_3d_filter:sourceRows,retained_row_count:retainedRows,rows_excluded_by_3d_marker:excluded3DRows.length,fields_stripped_3d_asset_refs:fieldsStripped3DAssetRefs,
  all_id_record_count:idRecordCount,rows_with_global_id_field:primaryIdRows,rows_without_global_id_field:rowsWithoutPrimaryId,
  distinct_global_id_values:uniquePrimary.size,identifier_like_reference_count:idIndexCount,
  binary_index_count:binaryIndexes.length,binary_index_unparsed_count:binaryIndexes.filter(x=>x.status==='preserved_unparsed').length,
  excluded_3d_paths:excluded3DPaths,excluded_3d_rows:excluded3DRows,table_results:tableResults,errors
});
await writeJson(join(versionRoot,'source-manifest.json'),{
  game_version:gameVersion,fingerprint,fingerprint_parse_error:fingerprintError,
  source:process.env.SOURCE_TYPE==='apk'?{
    repository:process.env.SOURCE_REPOSITORY_URL||'',
    release:process.env.SOURCE_RELEASE_TAG||'',
    path:process.env.SOURCE_APK_NAME||basename(process.env.SOURCE_APK_PATH||'source.apk'),
    release_url:process.env.SOURCE_RELEASE_URL||'',
    apk_sha256:process.env.SOURCE_APK_SHA256||null,
    apk_bytes:Number(process.env.SOURCE_APK_BYTES||0)||null,
    signing_certificate_sha256:process.env.APK_SIGNING_CERT_SHA256||null,
    version_name:process.env.GAME_VERSION||null,
    version_code:process.env.SOURCE_APK_VERSION_CODE||null,
    extracted_asset_file_count:files.length,
    catalog_policy:'2D and 3D rows, fields, paths and SCINDEX references retained; extracted 2D/3D binaries are stored in their versioned asset directories.'
  }:{
    repository:process.env.SOURCE_REPOSITORY_URL||'',
    path:process.env.SOURCE_PACKAGE_NAME||'legacy-source-package.zip',
    git_blob_sha:process.env.SOURCE_GIT_BLOB_SHA||null,
    zip_sha256:process.env.SOURCE_ZIP_SHA256||null,
    zip_bytes:Number(process.env.SOURCE_ZIP_BYTES||0)||null,
    known_zip_entry_count:Number(process.env.SOURCE_PACKAGE_ENTRY_COUNT||0)||null,
    extracted_file_count:files.length
  },
  generated_at_utc:new Date().toISOString(),decoder:{package:'sc-compression',version:'2.1.0'},
  filters:{excluded_3d_path_pattern:EX3D.source,stripped_3d_field_pattern:EX3D_FIELD.source,stripped_3d_asset_value_pattern:EX3D_VALUE.source,policy:INCLUDE_3D?'Full APK catalog: dedicated 3D tables, 3D-only fields, 3D paths and SCINDEX records are retained alongside 2D data. Extracted 2D/3D binaries are stored in their versioned asset directories; other APK entries remain available in the path inventory.':'Dedicated 3D files are excluded. Within mixed tables, only explicit 3D-only fields and 3D asset paths are blanked; the source row, IDs, TIDs and 2D icon references are retained. Opaque binary indexes are separate and unclassified.'}
});
console.log(JSON.stringify({
  game_version:gameVersion,csv_files:csvFiles.length,decoded_csv_files:decodedCsv,failed_csv_files:csvFiles.length-decodedCsv,
  total_source_rows:sourceRows,retained_rows:retainedRows,excluded_3d_rows:excluded3DRows.length,
  id_records:idRecordCount,id_index_entries:idIndexCount,distinct_global_id_values:uniquePrimary.size,
  binary_indexes_preserved:binaryIndexes.filter(x=>x.status==='preserved_unparsed').length,fields_stripped_3d_asset_refs:fieldsStripped3DAssetRefs,errors:errors.length,output:versionRoot
},null,2));
if(decodedCsv===0) process.exit(1);
