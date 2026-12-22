import { GitHubStaticArchiveClient } from "./github-static-client.mjs";

(() => {
  "use strict";

  const archive = new GitHubStaticArchiveClient();
  const RAW_BASE = "https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/";

  const state = {
    versionRoot: "",
    gameVersion: "",
    selectedId: null
  };

  let deferredInstallPrompt = null;
  let searchSequence = 0;
  let detailSequence = 0;
  const installButton = document.getElementById("install-app");

  const ui = {
    form: document.getElementById("search-form"),
    input: document.getElementById("search-input"),
    namespace: document.getElementById("search-namespace"),
    language: document.getElementById("localization-language"),
    entityCategory: document.getElementById("entity-category"),
    status: document.getElementById("status"),
    stats: document.getElementById("stats"),
    results: document.getElementById("results"),
    resultCount: document.getElementById("result-count"),
    detail: document.getElementById("detail-panel"),
    detailTitle: document.getElementById("detail-title"),
    detailVersion: document.getElementById("detail-version"),
    detailSummary: document.getElementById("detail-summary"),
    sourceReferences: document.getElementById("source-references"),
    assetResults: document.getElementById("asset-results")
  };

  function safePath(path) {
    const value = String(path || "").replace(/^\/+/, "");
    if (!value || value.split("/").some(part => part === "." || part === "..")) {
      throw new Error("Đường dẫn catalog không hợp lệ.");
    }
    return value;
  }

  function rawUrl(path) {
    return RAW_BASE + safePath(path).split("/").map(encodeURIComponent).join("/");
  }

  async function getJson(path) {
    const response = await fetch(rawUrl(path), {
      headers: { "Accept": "application/json" }
    });
    if (!response.ok) {
      throw new Error("Không tải được " + path + " (HTTP " + response.status + ").");
    }
    return response.json();
  }

  function makeElement(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (className) node.className = className;
    return node;
  }

  function setStatus(message, isError) {
    ui.status.textContent = message;
    ui.status.classList.toggle("error", Boolean(isError));
  }

  function addPill(container, text) {
    container.appendChild(makeElement("span", text, "pill"));
  }

  function formatCount(value) {
    return Number(value || 0).toLocaleString("en-US");
  }

  async function boot() {
    setStatus("Đang kết nối kho GitHub…");
    const catalog = await archive.getCatalogInfo();
    if (!catalog.gameDataVersion) {
      throw new Error("GitHub catalog không có fingerprint hợp lệ.");
    }

    state.gameVersion = String(catalog.gameDataVersion);
    state.versionRoot = "data/generated/" + encodeURIComponent(state.gameVersion) + "/";
    const globalManifest = await archive.readCatalogJson("global-id-index/manifest.json");
    const counts = catalog.counts || {};

    ui.stats.replaceChildren();
    [
      "Fingerprint " + state.gameVersion,
      formatCount(globalManifest.unique_global_id_count) + " GlobalID",
      formatCount(counts.game_asset_references) + " asset references",
      formatCount(counts.matched_asset_references) + " matched",
      formatCount(counts.unresolved_asset_references) + " unresolved",
      "Coverage " + String(catalog.coverageStatus || "unknown")
    ].forEach(value => ui.stats.appendChild(makeElement("span", value, "stat")));

    setStatus("Kho GitHub đã sẵn sàng · " + formatCount(globalManifest.unique_global_id_count) +
      " GlobalID · dữ liệu APK " + (catalog.sourceApkBuildVersion || "unknown") +
      " · nhập ID, tên, TID hoặc bảng nguồn để tìm.");
    ui.results.replaceChildren(makeElement("p", "Nhập từ khóa để bắt đầu tra cứu.", "empty-state"));
    ui.resultCount.textContent = "0";
  }

  function renderSearchResults(records) {
    ui.results.replaceChildren();
    ui.resultCount.textContent = formatCount(records.length);
    if (!records.length) {
      ui.results.appendChild(makeElement("p",
        "Không tìm thấy GlobalID phù hợp trong catalog hiện hành.", "empty-state"));
      return;
    }

    for (const record of records) {
      const refs = Array.isArray(record.references) ? record.references : [];
      const first = refs.find(ref => ref.name) || refs[0] || {};
      const button = makeElement("button", undefined, "result-button");
      button.type = "button";
      button.dataset.globalId = String(record.global_id);
      button.appendChild(makeElement("span", "GlobalID " + record.global_id, "result-id"));
      button.appendChild(makeElement("span",
        (first.name || "Không có tên nguồn") + " · " + (first.table || first.source_type || "source"),
        "result-name"));
      if (state.selectedId === String(record.global_id)) button.setAttribute("aria-current", "true");
      button.addEventListener("click", () => showDetail(String(record.global_id)));
      ui.results.appendChild(button);
    }
  }

  function renderSourceReferences(globalRecord) {
    ui.sourceReferences.replaceChildren();
    const refs = globalRecord && Array.isArray(globalRecord.references)
      ? globalRecord.references : [];
    if (!refs.length) {
      ui.sourceReferences.appendChild(makeElement("p",
        "Không có source references trong index.", "empty-state"));
      return;
    }

    const list = makeElement("div", undefined, "reference-list");
    for (const ref of refs) {
      const card = makeElement("article", undefined, "reference-card");
      card.appendChild(makeElement("strong", ref.name || ref.table || "Source reference"));
      const detail = [
        "Nguồn: " + (ref.source_type || "unknown"),
        "Bảng: " + (ref.table || "—"),
        "File: " + (ref.source_file || "—"),
        "Dòng: " + (ref.row_index === undefined ? "—" : ref.row_index),
        "TID: " + (ref.text_id || "—")
      ].join(" · ");
      card.appendChild(makeElement("div", detail, "reference-meta"));
      list.appendChild(card);
    }
    ui.sourceReferences.appendChild(list);
  }

  function renderAssets(assets) {
    ui.assetResults.replaceChildren();
    if (!assets.length) {
      ui.assetResults.appendChild(makeElement("p",
        "Không có binary asset được liên kết trực tiếp với GlobalID này. Có thể vẫn còn metadata hoặc tham chiếu chưa giải quyết.",
        "empty-state"));
      return;
    }

    const list = makeElement("div", undefined, "asset-list");
    for (const asset of assets) {
      const card = makeElement("article", undefined, "asset-card");
      card.appendChild(makeElement("strong", asset.asset_filename || asset.asset_key || "Asset"));
      const stored = asset.stored_in_repository === true;
      const status = stored ? "Đã lưu binary trong repository" : "Chỉ có metadata";
      card.appendChild(makeElement("div",
        status + " · " + (asset.asset_type || asset.source || "unknown type"),
        "reference-meta"));

      if (asset.storage_path && stored) {
        const path = state.versionRoot + safePath(asset.storage_path);
        const ext = String(asset.storage_path).split(".").pop().toLowerCase();
        if (["png", "jpg", "jpeg", "webp"].includes(ext)) {
          const image = document.createElement("img");
          image.className = "asset-preview";
          image.loading = "lazy";
          image.alt = asset.asset_filename || "Asset preview";
          image.src = rawUrl(path);
          card.appendChild(image);
        }
        const link = makeElement("a", "Mở / tải file ↗", "asset-link");
        link.href = rawUrl(path);
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        card.appendChild(link);
      }
      if (asset.sha256) {
        card.appendChild(makeElement("div", "SHA-256: " + asset.sha256, "reference-meta"));
      }
      list.appendChild(card);
    }
    ui.assetResults.appendChild(list);
  }

  async function searchRecords(query) {
    const normalized = query.trim();
    if (!normalized) return [];
    const payload = await archive.searchGlobalIds(normalized, { limit: 80 });
    return payload.results.map(record => ({
      global_id: record.globalId,
      references: record.references,
      source_reference_count: record.sourceReferenceCount
    }));
  }

  async function showDetail(globalId) {
    const requestId = ++detailSequence;
    state.selectedId = globalId;
    ui.detail.hidden = false;
    ui.detailTitle.textContent = "GlobalID " + globalId;
    ui.detailVersion.textContent = state.gameVersion;
    ui.detailSummary.replaceChildren(makeElement("p", "Đang lấy source provenance và asset map từ GitHub…", "muted"));
    ui.sourceReferences.replaceChildren();
    ui.assetResults.replaceChildren(makeElement("p", "Đang kiểm tra binary asset…", "empty-state"));

    try {
      const result = await archive.lookupGlobalId(globalId);
      if (requestId !== detailSequence) return;

      const catalog = await archive.getCatalogInfo();
      const assetReferences = result.references || [];
      const exactKeys = new Set(assetReferences.flatMap(reference => reference.asset_keys || []));
      const counts = {
        source_references: result.globalIdRecord?.references?.length || 0,
        asset_references: assetReferences.length,
        exact_asset_keys: exactKeys.size,
        unresolved_asset_references: result.unresolvedReferences?.length || 0,
        stored_asset_records: (result.assets || []).filter(asset => asset.stored_in_repository === true).length
      };
      const payload = {
        catalog: {
          game_data_version: result.gameDataVersion,
          source_apk_build_version: result.sourceApkBuildVersion || catalog.sourceApkBuildVersion
        },
        found: result.found,
        global_id_record: result.globalIdRecord,
        assets: result.assets || [],
        counts
      };

      if (!payload.found) {
        ui.detailSummary.replaceChildren(makeElement("p",
          "GlobalID này không có trong catalog hiện hành.", "empty-state"));
        renderSourceReferences(null);
        renderAssets([]);
        return;
      }

      state.gameVersion = String(result.gameDataVersion);
      state.versionRoot = "data/generated/" + encodeURIComponent(state.gameVersion) + "/";
      ui.detailVersion.textContent = state.gameVersion;

      ui.detailSummary.replaceChildren();
      ui.detailSummary.appendChild(makeElement("p",
        "Game data " + state.gameVersion + " · source build " +
        (payload.catalog.source_apk_build_version || "unknown"), "muted"));
      const summary = makeElement("div", undefined, "summary-row");
      addPill(summary, formatCount(counts.source_references) + " source refs");
      addPill(summary, formatCount(counts.asset_references) + " asset refs");
      addPill(summary, formatCount(counts.exact_asset_keys) + " exact asset keys");
      addPill(summary, formatCount(counts.unresolved_asset_references) + " unresolved");
      addPill(summary, formatCount(counts.stored_asset_records) + " stored binaries");
      ui.detailSummary.appendChild(summary);

      renderSourceReferences(payload.global_id_record);
      renderAssets(payload.assets);
      await append3dDependencies(globalId, state.gameVersion, requestId);
      setStatus("Đã tải chi tiết GlobalID " + globalId + " trực tiếp từ GitHub.", false);
    } catch (error) {
      if (requestId !== detailSequence) return;
      ui.detailSummary.replaceChildren(makeElement("p",
        error.message || String(error), "empty-state"));
      ui.assetResults.replaceChildren(makeElement("p",
        "Không tải được asset map từ GitHub. Thử lại khi kết nối ổn định.", "empty-state"));
    }
  }

  async function append3dDependencies(globalId, version, requestId) {
    const section = makeElement("section", undefined, "reference-list");
    section.appendChild(makeElement("h3", "Model 3D và texture trong catalog"));
    section.appendChild(makeElement("p",
      "Đang kiểm tra Geometry, Texture, NormalMap, MaterialMap và EmissionMap…",
      "muted"));
    ui.assetResults.appendChild(section);

    try {
      const payload = await archive.lookup3dAssets(globalId, { version });
      if (requestId !== detailSequence) return;
      section.replaceChildren();
      section.appendChild(makeElement("h3", "Model 3D và texture trong catalog"));

      const references = Array.isArray(payload.references) ? payload.references : [];
      const counts = [
        formatCount(payload.total_references) + " tham chiếu",
        formatCount(payload.stored_reference_count) + " binary đã lưu",
        formatCount(payload.metadata_only_count) + " chỉ metadata"
      ];
      section.appendChild(makeElement("p",
        counts.join(" · ") + " · fingerprint " + version,
        "muted"));

      if (!references.length) {
        section.appendChild(makeElement("p",
          "Chưa có tham chiếu 3D trực tiếp theo GlobalID này trong các bảng logic đã lập chỉ mục.",
          "empty-state"));
        return;
      }

      for (const reference of references) {
        const card = makeElement("article", undefined, "reference-card");
        const field = String(reference.source_field || "3D asset");
        const sourcePath = String(reference.source_value || "—");
        card.appendChild(makeElement("strong", field + " · " + sourcePath));

        const binaryStatus = String(reference.binary_status || "UNKNOWN");
        const statusText = reference.downloadable === true
          ? "Binary có trong kho và đã xác minh size/SHA-256"
          : binaryStatus === "EXACT_METADATA_ONLY"
            ? "Có metadata chính xác nhưng catalog không lưu binary"
            : "Chưa đủ điều kiện tải binary";
        card.appendChild(makeElement("div",
          statusText + " · " + String(reference.asset_type || "unknown type"),
          "reference-meta"));

        if (reference.downloadable === true && typeof reference.download_url === "string") {
          const downloadUrl = new URL(reference.download_url);
          if (downloadUrl.origin === "https://raw.githubusercontent.com" &&
              downloadUrl.pathname.startsWith("/HUY-HOA/KHO-ID-COC/main/data/generated/")) {
            const link = makeElement("a", "Mở / tải binary đã xác minh ↗", "asset-link");
            link.href = downloadUrl.toString();
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            card.appendChild(link);
          }
        }

        if (reference.sha256) {
          card.appendChild(makeElement("div",
            "SHA-256: " + reference.sha256, "reference-meta"));
        }
        if (reference.source_file || reference.source_row_index !== undefined) {
          card.appendChild(makeElement("div",
            "Nguồn: " + (reference.source_file || reference.source_table || "catalog") +
              " · dòng " + (reference.source_row_index ?? "—"),
            "reference-meta"));
        }
        section.appendChild(card);
      }
    } catch (error) {
      if (requestId !== detailSequence) return;
      section.replaceChildren(
        makeElement("h3", "Model 3D và texture trong catalog"),
        makeElement("p",
          "Không tải được danh mục phụ thuộc 3D từ GitHub: " + (error.message || String(error)),
          "muted")
      );
    }
  }

  function renderAssetIdentifierResult(payload) {
    ui.results.replaceChildren();
    const record = payload.matched_index_record || {};
    const namespace = payload.query && payload.query.namespace || "asset";
    const value = payload.query && payload.query.value || "";
    ui.resultCount.textContent = payload.found ? "1" : "0";
    if (!payload.found) {
      ui.results.appendChild(makeElement("p",
        "Không tìm thấy định danh chính xác trong namespace " + namespace + ".",
        "empty-state"));
      return;
    }

    const button = makeElement("button", undefined, "result-button");
    button.type = "button";
    button.dataset.identifierNamespace = namespace;
    button.dataset.identifierValue = value;
    const display = record[namespace] || value;
    const linked = Array.isArray(record.asset_filenames)
      ? record.asset_filenames.join(" · ")
      : Array.isArray(record.asset_keys)
        ? record.asset_keys.join(" · ")
        : "Exact reverse-index match";
    button.appendChild(makeElement("span",
      namespace.toUpperCase() + " · " + display, "result-id"));
    button.appendChild(makeElement("span", linked, "result-name"));
    button.addEventListener("click", () => renderAssetIdentifierDetail(payload));
    ui.results.appendChild(button);
  }

  function renderAssetIdentifierDetail(payload) {
    const namespace = payload.query && payload.query.namespace || "asset";
    const value = payload.query && payload.query.value || "";
    const record = payload.matched_index_record || {};
    const catalog = payload.catalog || {};
    const counts = payload.counts || {};
    state.selectedId = namespace + ":" + value;
    state.gameVersion = String(catalog.game_data_version || state.gameVersion);
    state.versionRoot = "data/generated/" + encodeURIComponent(state.gameVersion) + "/";
    ui.detail.hidden = false;
    ui.detailTitle.textContent = namespace.toUpperCase() + " · " + value;
    ui.detailVersion.textContent = state.gameVersion;
    ui.detailSummary.replaceChildren();
    ui.detailSummary.appendChild(makeElement("p",
      "Exact " + namespace + " match · Game data " + state.gameVersion +
      " · source build " + (catalog.source_apk_build_version || "unknown"), "muted"));
    const summary = makeElement("div", undefined, "summary-row");
    addPill(summary, formatCount(counts.asset_keys) + " exact asset keys");
    addPill(summary, formatCount(counts.asset_records) + " asset records");
    addPill(summary, formatCount(counts.stored_asset_records) + " stored binaries");
    ui.detailSummary.appendChild(summary);

    ui.sourceReferences.replaceChildren();
    const card = makeElement("article", undefined, "reference-card");
    card.appendChild(makeElement("strong", "Reverse-index record"));
    const fields = [];
    for (const key of ["short_id", "uuid", "path", "asset_path"]) {
      if (record[key] !== undefined && record[key] !== null) {
        fields.push(key + ": " + String(record[key]));
      }
    }
    if (Array.isArray(record.asset_keys)) {
      fields.push("Asset keys: " + record.asset_keys.join(", "));
    }
    if (Array.isArray(record.asset_filenames)) {
      fields.push("Asset files: " + record.asset_filenames.join(", "));
    }
    card.appendChild(makeElement("div", fields.join(" · ") || "Không có thêm metadata.", "reference-meta"));
    ui.sourceReferences.appendChild(card);

    renderAssets(Array.isArray(payload.assets) ? payload.assets : []);
    setStatus("Đã tra cứu exact " + namespace + " " + value + ".", false);
  }

  function renderLocalizationResult(payload) {
    ui.results.replaceChildren();
    const translations = Array.isArray(payload.translations) ? payload.translations : [];
    ui.resultCount.textContent = formatCount(translations.length);
    if (!payload.found || !translations.length) {
      ui.results.appendChild(makeElement("p",
        "Không có bản dịch chính xác cho TID này trong ngôn ngữ đã chọn.",
        "empty-state"));
      return;
    }
    for (const translation of translations) {
      const button = makeElement("button", undefined, "result-button");
      button.type = "button";
      button.appendChild(makeElement("span",
        String(translation.text_field || translation.language || "Translation") +
          " · " + String(translation.language || ""),
        "result-id"));
      button.appendChild(makeElement("span",
        translation.text === null || translation.text === undefined
          ? "Không có nội dung text"
          : String(translation.text),
        "result-name"));
      button.addEventListener("click", () => renderLocalizationDetail(payload));
      ui.results.appendChild(button);
    }
  }

  function renderLocalizationDetail(payload) {
    const catalog = payload.catalog || {};
    const query = payload.query || {};
    const translations = Array.isArray(payload.translations) ? payload.translations : [];
    const tid = String(query.value || "");
    const language = String(query.language || "vi");
    state.selectedId = "tid:" + tid + ":" + language;
    state.gameVersion = String(catalog.game_data_version || state.gameVersion);
    state.versionRoot = "data/generated/" + encodeURIComponent(state.gameVersion) + "/";
    ui.detail.hidden = false;
    ui.detailTitle.textContent = "TID · " + tid + " · " + language;
    ui.detailVersion.textContent = state.gameVersion;
    ui.detailSummary.replaceChildren();
    ui.detailSummary.appendChild(makeElement("p",
      "Localization trong catalog · " + language + " · Game data " + state.gameVersion +
      " · source build " + (catalog.source_apk_build_version || "unknown"),
      "muted"));
    for (const translation of translations) {
      const card = makeElement("article", undefined, "reference-card");
      card.appendChild(makeElement("strong",
        translation.text_field || translation.language || "Translation"));
      card.appendChild(makeElement("p",
        translation.text === null || translation.text === undefined
          ? "Không có nội dung trong hàng nguồn."
          : String(translation.text),
        "localized-value"));
      ui.detailSummary.appendChild(card);
    }

    ui.sourceReferences.replaceChildren();
    for (const translation of translations) {
      const card = makeElement("article", undefined, "reference-card");
      card.appendChild(makeElement("strong", translation.table || "Localization table"));
      const meta = [
        "Language: " + (translation.language || "—"),
        "File: " + (translation.source_file || "—"),
        "Row: " + (translation.source_row_index === undefined
          ? "—" : translation.source_row_index),
        "Field: " + (translation.text_field || "—")
      ].join(" · ");
      card.appendChild(makeElement("div", meta, "reference-meta"));
      ui.sourceReferences.appendChild(card);
    }
    ui.assetResults.replaceChildren(makeElement("p",
      "Bản ghi localization là text; không có binary asset trực tiếp cho TID này.",
      "empty-state"));
    setStatus("Đã tải bản dịch chính xác cho " + tid + " (" + language + ").", false);
  }

  function renderGameEntitySearchResults(payload) {
    ui.results.replaceChildren();
    const results = Array.isArray(payload.results) ? payload.results : [];
    ui.resultCount.textContent = formatCount(payload.total_matches || results.length);
    if (!results.length) {
      ui.results.appendChild(makeElement("p",
        "Không tìm thấy đối tượng phù hợp trong catalog hiện hành.",
        "empty-state"));
      return;
    }

    for (const entity of results) {
      const button = makeElement("button", undefined, "result-button");
      button.type = "button";
      button.dataset.entityCategory = String(entity.category || "");
      button.dataset.entityValue = String(entity.global_id || entity.tid || entity.name || "");
      const levelLabel = formatCount(entity.level_count) + " cấp";
      const identity = [
        entity.global_id ? "GlobalID " + entity.global_id : null,
        entity.tid || entity.info_tid || null,
        entity.building_class || entity.production_building || null
      ].filter(Boolean).join(" · ");
      button.appendChild(makeElement(
        "span",
        String(entity.name || "Không có tên") + " · " + String(entity.category || ""),
        "result-id"
      ));
      button.appendChild(makeElement(
        "span",
        (identity || "Không có định danh hiển thị") + " · " + levelLabel +
          " · " + String(entity.source_file || ""),
        "result-name"
      ));
      button.addEventListener("click", () => loadGameEntityProfile(entity));
      ui.results.appendChild(button);
    }
  }

  function renderGameEntityMatches(result) {
    ui.results.replaceChildren();
    const matches = Array.isArray(result.matches) ? result.matches : [];
    ui.resultCount.textContent = formatCount(matches.length);
    if (!matches.length) {
      ui.results.appendChild(makeElement("p",
        "Không tìm thấy hồ sơ đối tượng.", "empty-state"));
      return;
    }
    for (const entity of matches) {
      const button = makeElement("button", undefined, "result-button");
      button.type = "button";
      button.appendChild(makeElement("span",
        entity.name + " · " + entity.category, "result-id"));
      button.appendChild(makeElement("span",
        [
          entity.global_id ? "GlobalID " + entity.global_id : null,
          entity.tid || entity.info_tid || null,
          formatCount(entity.level_count) + " cấp",
          entity.source_file
        ].filter(Boolean).join(" · "),
        "result-name"));
      button.addEventListener("click", () => loadGameEntityProfile(entity));
      ui.results.appendChild(button);
    }
  }

  function appendEntityFieldRow(container, label, value) {
    if (value === null || value === undefined || value === "") return;
    const row = makeElement("div", undefined, "entity-meta-row");
    row.appendChild(makeElement("span", label, "entity-meta-label"));
    row.appendChild(makeElement("strong", String(value), "entity-meta-value"));
    container.appendChild(row);
  }

  function renderGameEntityProfile(payload) {
    if (payload.ambiguous || !payload.entity) {
      ui.detail.hidden = false;
      ui.detailTitle.textContent = "Định danh có nhiều kết quả";
      ui.detailVersion.textContent = payload.catalog?.game_data_version || state.gameVersion;
      ui.detailSummary.replaceChildren(makeElement("p",
        "Có " + formatCount(payload.match_count) +
        " bản ghi cùng khớp. Chọn đúng nhóm hoặc dùng GlobalID để xác định chính xác.",
        "muted"));
      ui.sourceReferences.replaceChildren();
      ui.assetResults.replaceChildren(makeElement("p",
        "Chưa chọn hồ sơ duy nhất; không tự ghép các bản ghi trùng TID.",
        "empty-state"));
      renderGameEntityMatches(payload);
      setStatus("Định danh bị trùng trong bảng nguồn; cần chọn bản ghi chính xác.", true);
      return;
    }

    const entity = payload.entity;
    const catalog = payload.catalog || {};
    const levels = Array.isArray(entity.levels) ? entity.levels : [];
    state.selectedId = String(entity.global_id || entity.tid || entity.name);
    state.gameVersion = String(catalog.game_data_version || state.gameVersion);
    state.versionRoot = "data/generated/" + encodeURIComponent(state.gameVersion) + "/";
    ui.detail.hidden = false;
    ui.detailTitle.textContent = entity.name + " · " + entity.category;
    ui.detailVersion.textContent = state.gameVersion;
    ui.detailSummary.replaceChildren();

    ui.detailSummary.appendChild(makeElement("p",
      "Bảng nguồn · " + (entity.source_table || "—") +
      " · " + (entity.source_file || "—") +
      " · Base row " + (entity.source_row_index ?? "—"),
      "muted"));

    const summary = makeElement("div", undefined, "summary-row");
    addPill(summary, formatCount(levels.length) + " cấp dữ liệu nguồn");
    if (entity.global_id) addPill(summary, "GlobalID " + entity.global_id);
    if (entity.tid) addPill(summary, entity.tid);
    if (entity.info_tid) addPill(summary, entity.info_tid);
    if (entity.building_class) addPill(summary, entity.building_class);
    if (entity.production_building) addPill(summary, entity.production_building);
    ui.detailSummary.appendChild(summary);

    ui.sourceReferences.replaceChildren();
    const identity = makeElement("article", undefined, "reference-card");
    identity.appendChild(makeElement("strong", "Định danh và nguồn"));
    const identityRows = [
      ["Category", entity.category],
      ["VillageType", entity.village_type],
      ["Source table", entity.source_table],
      ["Source file", entity.source_file],
      ["Source row", entity.source_row_index],
      ["Số cấp", levels.length]
    ];
    for (const [label, value] of identityRows) appendEntityFieldRow(identity, label, value);
    ui.sourceReferences.appendChild(identity);

    const displayFields = [
      ["Hitpoints", "HP"],
      ["DPS", "DPS"],
      ["AttackSpeed", "AttackSpeed"],
      ["AltAttackSpeed", "AltAttackSpeed"],
      ["AttackRange", "AttackRange"],
      ["Speed", "Speed"],
      ["HousingSpace", "HousingSpace"],
      ["Damage", "Damage"],
      ["Radius", "Radius"],
      ["UpgradeCost", "UpgradeCost"],
      ["UpgradeResource", "UpgradeResource"],
      ["UpgradeTimeH", "UpgradeTimeH"],
      ["TownHallLevel", "TownHallLevel"],
      ["RequiredTownHallLevel", "RequiredTownHallLevel"],
      ["LaboratoryLevel", "LaboratoryLevel"]
    ];

    ui.assetResults.replaceChildren();
    if (!levels.length) {
      ui.assetResults.appendChild(makeElement("p",
        "Không có cấp độ nào được lưu cho hồ sơ này.", "empty-state"));
    } else {
      const wrap = makeElement("div", undefined, "entity-level-table-wrap");
      const table = makeElement("table", undefined, "entity-level-table");
      const thead = document.createElement("thead");
      const headRow = document.createElement("tr");
      const columns = [
        ["Level", "Cấp"],
        ...displayFields.filter(([key]) => levels.some(level =>
          level.fields && level.fields[key] !== undefined && level.fields[key] !== ""
        ))
      ];
      for (const [, label] of columns) headRow.appendChild(makeElement("th", label));
      thead.appendChild(headRow);
      table.appendChild(thead);

      const tbody = document.createElement("tbody");
      for (const level of levels) {
        const row = document.createElement("tr");
        const cells = [level.level ?? "—",
          ...columns.slice(1).map(([key]) => level.fields?.[key] ?? "—")];
        for (const value of cells) row.appendChild(makeElement("td", String(value)));
        tbody.appendChild(row);
      }
      table.appendChild(tbody);
      wrap.appendChild(table);
      ui.assetResults.appendChild(wrap);

      const note = makeElement("p",
        "Giá trị được giữ nguyên như bảng nguồn; các trường số vẫn là chuỗi. " +
        "Đơn vị và công thức không được tự suy diễn.",
        "muted");
      ui.assetResults.appendChild(note);

      const fieldCard = makeElement("article", undefined, "reference-card");
      fieldCard.appendChild(makeElement("strong", "Toàn bộ trường nguồn theo từng cấp"));
      const details = document.createElement("details");
      const summaryNode = makeElement("summary", "Xem JSON chi tiết từng cấp");
      details.appendChild(summaryNode);
      const pre = document.createElement("pre");
      pre.className = "entity-source-json";
      pre.textContent = JSON.stringify(levels, null, 2);
      details.appendChild(pre);
      fieldCard.appendChild(details);
      ui.assetResults.appendChild(fieldCard);
    }

    setStatus("Đã tải hồ sơ " + entity.name + " với " +
      formatCount(levels.length) + " cấp nguồn.", false);
  }

  async function searchGameEntities(query, category, limit = 50) {
    const manifest = await archive.readCatalogJson("app-entity-index/manifest.json");
    const categories = category
      ? [category]
      : Object.keys(manifest.categories || {});
    const categoryResults = await Promise.all(categories.map(async categoryName => {
      const result = await archive.searchCategory(categoryName, query, { limit });
      return result.results.map(entity => ({
        ...entity,
        category: entity.category || categoryName,
        level_count: Array.isArray(entity.levels) ? entity.levels.length : 0
      }));
    }));
    const results = categoryResults.flat()
      .sort((a, b) => String(a.name || "").localeCompare(String(b.name || "")));
    return {
      catalog: { game_data_version: manifest.game_data_version },
      total_matches: results.length,
      results: results.slice(0, limit)
    };
  }

  async function loadGameEntityProfile(summary) {
    const catalog = await archive.getCatalogInfo();
    const entity = summary;
    if (!entity || !Array.isArray(entity.levels)) {
      setStatus("Hồ sơ chi tiết không có trong app-entity-index.", true);
      return;
    }
    renderGameEntityProfile({
      catalog: { game_data_version: catalog.gameDataVersion },
      entity,
      ambiguous: false,
      match_count: 1
    });
  }

  function updateSearchPlaceholder() {
    const placeholders = {
      global_id: "Nhập GlobalID, Town Hall, TID_BUILDING...",
      short_id: "Nhập ShortID, ví dụ 3788967",
      uuid: "Nhập UUID, ví dụ 1a94981f-0244-3a4c-c2af-c19c01806abd",
      path: "Nhập đường dẫn asset, ví dụ sc/buildings.sc",
      tid_localization: "Nhập TID hoặc InfoTID, ví dụ TID_BUILDING_CANNON"
    };
    if (ui.input) {
      ui.input.placeholder = placeholders[ui.namespace.value] || placeholders.global_id;
    }
    if (ui.language) ui.language.hidden = ui.namespace.value !== "tid_localization";
    if (ui.entityCategory) ui.entityCategory.hidden = ui.namespace.value !== "game_entity";
  }

  ui.namespace.addEventListener("change", updateSearchPlaceholder);
  updateSearchPlaceholder();

  ui.form.addEventListener("submit", async event => {
    event.preventDefault();
    const query = ui.input.value.trim();
    const namespace = ui.namespace.value || "global_id";
    const requestId = ++searchSequence;
    detailSequence++;
    if (!query) {
      renderSearchResults([]);
      ui.detail.hidden = true;
      setStatus("Nhập giá trị cần tra cứu.", false);
      return;
    }

    setStatus("Đang tìm trong namespace " + namespace + "…", false);
    ui.results.replaceChildren(makeElement("p", "Đang tìm kiếm…", "empty-state"));
    try {
      if (namespace === "global_id") {
        const results = await searchRecords(query);
        if (requestId !== searchSequence) return;
        renderSearchResults(results);
        if (results.length === 1) {
          await showDetail(String(results[0].global_id));
        } else {
          ui.detail.hidden = true;
          setStatus(results.length
            ? "Tìm thấy " + formatCount(results.length) + " kết quả (tối đa 80)."
            : "Không có kết quả phù hợp.", false);
        }
      } else if (namespace === "game_entity") {
        const category = ui.entityCategory.value || "";
        const payload = await searchGameEntities(query, category, 50);
        if (requestId !== searchSequence) return;
        renderGameEntitySearchResults(payload);
        ui.detail.hidden = true;
        setStatus(payload.total_matches
          ? "Tìm thấy " + formatCount(payload.total_matches) +
            " đối tượng trong catalog " + (payload.catalog?.game_data_version || "") + "."
          : "Không tìm thấy đối tượng phù hợp.", false);
      } else if (namespace === "tid_localization") {
        const result = await archive.lookupLocalization(query, ui.language.value || "vi");
        const payload = {
          catalog: {
            game_data_version: result.gameDataVersion,
            source_apk_build_version: result.sourceApkBuildVersion
          },
          query: { value: query, language: ui.language.value || "vi" },
          found: result.found,
          matched_records: result.matchedRecords,
          translations: result.translations
        };
        if (requestId !== searchSequence) return;
        renderLocalizationResult(payload);
        if (payload.found) {
          renderLocalizationDetail(payload);
        } else {
          ui.detail.hidden = true;
          setStatus("Không tìm thấy bản dịch chính xác cho " + query + ".", false);
        }
      } else {
        const result = await archive.lookupAssetIdentifier(namespace, query);
        const payload = {
          catalog: { game_data_version: result.gameDataVersion },
          query: { namespace, value: query },
          found: result.found,
          matched_index_record: result.matches[0] || null,
          matches: result.matches,
          counts: {
            asset_keys: new Set(result.matches.flatMap(item => item.asset_keys || [])).size,
            asset_records: result.assets.length,
            stored_asset_records: result.assets.filter(asset => asset.stored_in_repository === true).length
          },
          assets: result.assets
        };
        if (requestId !== searchSequence) return;
        renderAssetIdentifierResult(payload);
        if (payload.found) {
          renderAssetIdentifierDetail(payload);
        } else {
          ui.detail.hidden = true;
          setStatus("Không tìm thấy định danh chính xác trong namespace " + namespace + ".", false);
        }
      }
    } catch (error) {
      if (requestId !== searchSequence) return;
      ui.results.replaceChildren(makeElement("p",
        error.message || String(error), "empty-state"));
      setStatus("Không thể tìm kiếm. Kiểm tra kết nối GitHub rồi thử lại.", true);
    }
  });

  if (installButton) {
    window.addEventListener("beforeinstallprompt", event => {
      event.preventDefault();
      deferredInstallPrompt = event;
      installButton.hidden = false;
    });

    installButton.addEventListener("click", async () => {
      if (!deferredInstallPrompt) return;
      deferredInstallPrompt.prompt();
      const choice = await deferredInstallPrompt.userChoice;
      setStatus(choice.outcome === "accepted"
        ? "Đã chấp nhận cài kho cộng đồng."
        : "Bạn có thể cài ứng dụng từ menu trình duyệt sau.", false);
      deferredInstallPrompt = null;
      installButton.hidden = true;
    });

    window.addEventListener("appinstalled", () => {
      deferredInstallPrompt = null;
      installButton.hidden = true;
      setStatus("Kho cộng đồng đã được cài trên thiết bị.", false);
    });
  }

  if ("serviceWorker" in navigator && window.location.protocol === "https:") {
    navigator.serviceWorker.register("./service-worker.js", { scope: "./" })
      .catch(() => {});
  }

  boot().catch(error => {
    setStatus(error.message || String(error), true);
    ui.results.replaceChildren(makeElement("p",
      "Không tải được catalog. Thử tải lại trang hoặc kiểm tra kết nối GitHub.", "empty-state"));
  });
})();