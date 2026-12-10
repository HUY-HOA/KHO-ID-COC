(() => {
  "use strict";

  const OWNER = "HUY-HOA";
  const REPOSITORY = "Clash-of-Clans-ID";
  const requestedRef = new URLSearchParams(window.location.search).get("ref") || "main";
  const encodedRef = requestedRef.split("/").map(encodeURIComponent).join("/");
  const RAW_BASE = "https://raw.githubusercontent.com/" + OWNER + "/" + REPOSITORY + "/" + encodedRef + "/";
  const state = {
    versionRoot: "",
    gameVersion: "",
    globalIds: [],
    assetMapById: new Map(),
    assetMapManifest: null,
    assetKeyIndex: null,
    selectedId: null
  };

  let deferredInstallPrompt = null;
  const installButton = document.getElementById("install-app");

  const ui = {
    form: document.getElementById("search-form"),
    input: document.getElementById("search-input"),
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
    const response = await fetch(rawUrl(path), { headers: { "Accept": "application/json" } });
    if (!response.ok) throw new Error("Không tải được " + path + " (HTTP " + response.status + ").");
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
    setStatus("Đang tải version pointer và chỉ mục ID…");
    const latest = await getJson("data/latest.json");
    const active = latest.active_catalog;
    if (!active || !active.game_data_version) throw new Error("data/latest.json không có active_catalog hợp lệ.");
    state.gameVersion = String(active.game_data_version);
    state.versionRoot = "data/generated/" + encodeURIComponent(state.gameVersion) + "/";

    const [globalManifest, assetMapManifest] = await Promise.all([
      getJson(state.versionRoot + "global-id-index/manifest.json"),
      getJson(state.versionRoot + "asset-map/manifest.json")
    ]);
    state.assetMapManifest = assetMapManifest;

    const globalChunks = await Promise.all((globalManifest.chunks || []).map(chunk =>
      getJson(state.versionRoot + safePath(chunk.path))
    ));
    state.globalIds = globalChunks.flatMap(chunk => Array.isArray(chunk.ids) ? chunk.ids : []);

    const mapChunkInfo = (((assetMapManifest.chunks || {}).by_global_id) || []);
    const mapChunks = await Promise.all(mapChunkInfo.map(chunk =>
      getJson(state.versionRoot + "asset-map/" + safePath(chunk.path))
    ));
    for (const chunk of mapChunks) {
      for (const item of (chunk.items || [])) {
        if (item && item.global_id !== undefined) state.assetMapById.set(String(item.global_id), item);
      }
    }

    const counts = active.counts || {};
    ui.stats.replaceChildren();
    [
      "Fingerprint " + state.gameVersion,
      formatCount(globalManifest.unique_global_id_count) + " GlobalID",
      formatCount(counts.game_asset_references) + " asset references",
      formatCount(counts.matched_asset_references) + " matched",
      formatCount(counts.unresolved_asset_references) + " unresolved"
    ].forEach(value => ui.stats.appendChild(makeElement("span", value, "stat")));

    setStatus("Đã tải " + formatCount(state.globalIds.length) + " GlobalID từ catalog " +
      state.gameVersion + ". Nhập ID, tên, TID hoặc bảng nguồn để tìm.");
    ui.results.replaceChildren(makeElement("p", "Nhập từ khóa để bắt đầu tra cứu.", "empty-state"));
    ui.resultCount.textContent = "0";
  }

  function searchRecords(query) {
    const q = query.trim().toLocaleLowerCase();
    if (!q) return [];
    const exact = [];
    const partial = [];
    for (const record of state.globalIds) {
      const id = String(record.global_id || "");
      const refs = Array.isArray(record.references) ? record.references : [];
      const fields = [id];
      for (const ref of refs) {
        fields.push(ref.name || "", ref.text_id || "", ref.table || "", ref.source_file || "");
      }
      if (id === query.trim()) exact.push(record);
      else if (fields.some(value => String(value).toLocaleLowerCase().includes(q))) partial.push(record);
    }
    return exact.concat(partial).slice(0, 80);
  }

  function renderSearchResults(records) {
    ui.results.replaceChildren();
    ui.resultCount.textContent = formatCount(records.length) + (records.length === 80 ? "+" : "");
    if (!records.length) {
      ui.results.appendChild(makeElement("p", "Không tìm thấy GlobalID phù hợp trong chỉ mục hiện hành.", "empty-state"));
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

  async function loadAssetRecords(assetKeys) {
    if (!assetKeys.length) return [];
    if (!state.assetKeyIndex) {
      const indexPath = state.assetMapManifest.asset_key_index_path;
      if (!indexPath) throw new Error("Asset map chưa khai báo asset_key_index_path.");
      const index = await getJson(state.versionRoot + "asset-map/" + safePath(indexPath));
      state.assetKeyIndex = index.items || {};
    }

    const groups = new Map();
    for (const key of assetKeys) {
      const location = state.assetKeyIndex[key];
      if (!location || !location.chunk_path || !Number.isInteger(location.record_index)) continue;
      if (!groups.has(location.chunk_path)) groups.set(location.chunk_path, []);
      groups.get(location.chunk_path).push({ key, index: location.record_index });
    }

    const output = [];
    for (const [chunkPath, locations] of groups.entries()) {
      const payload = await getJson(state.versionRoot + "asset-map/" + safePath(chunkPath));
      const assets = Array.isArray(payload.assets) ? payload.assets : [];
      for (const location of locations) {
        const asset = assets[location.index];
        if (asset && String(asset.asset_key) === location.key) output.push(asset);
      }
    }
    return output;
  }

  function renderSourceReferences(globalRecord) {
    ui.sourceReferences.replaceChildren();
    const refs = Array.isArray(globalRecord.references) ? globalRecord.references : [];
    if (!refs.length) {
      ui.sourceReferences.appendChild(makeElement("p", "Không có source references trong index.", "empty-state"));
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
        "Không có binary asset lưu trong repository được liên kết trực tiếp với GlobalID này.",
        "empty-state"));
      return;
    }
    const list = makeElement("div", undefined, "asset-list");
    for (const asset of assets) {
      const card = makeElement("article", undefined, "asset-card");
      card.appendChild(makeElement("strong", asset.asset_filename || asset.asset_key || "Asset"));
      const status = asset.stored_in_repository ? "Đã lưu trong repository" : "Chỉ có metadata";
      card.appendChild(makeElement("div", status + " · " + (asset.asset_type || asset.source || "unknown type"),
        "reference-meta"));
      if (asset.storage_path && asset.stored_in_repository) {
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
      if (asset.sha256) card.appendChild(makeElement("div", "SHA-256: " + asset.sha256, "reference-meta"));
      list.appendChild(card);
    }
    ui.assetResults.appendChild(list);
  }

  async function showDetail(globalId) {
    const source = state.globalIds.find(item => String(item.global_id) === globalId);
    if (!source) return;
    state.selectedId = globalId;
    ui.detail.hidden = false;
    ui.detailTitle.textContent = "GlobalID " + globalId;
    ui.detailVersion.textContent = state.gameVersion;
    ui.detailSummary.replaceChildren();
    ui.detailSummary.appendChild(makeElement("p",
      "Tìm thấy " + formatCount((source.references || []).length) +
      " source references trong GlobalID index.", "muted"));
    renderSourceReferences(source);
    ui.assetResults.replaceChildren(makeElement("p", "Đang kiểm tra asset map…", "empty-state"));

    const mapEntry = state.assetMapById.get(globalId);
    if (!mapEntry) {
      ui.assetResults.replaceChildren(makeElement("p",
        "GlobalID có trong index APK, nhưng chưa có entity row trực tiếp trong asset map. Đây không phải lỗi mất ID.",
        "empty-state"));
      return;
    }

    const keys = new Set();
    const references = [];
    for (const entity of (mapEntry.entities || [])) {
      for (const reference of (entity.asset_references || [])) {
        references.push(reference);
        if (reference.status === "matched") {
          for (const key of (reference.asset_keys || [])) keys.add(String(key));
        }
      }
    }
    const summary = makeElement("div", undefined, "summary-row");
    addPill(summary, references.length + " asset refs");
    addPill(summary, keys.size + " exact asset keys");
    addPill(summary, references.filter(ref => ref.status === "unresolved").length + " unresolved");
    ui.detailSummary.appendChild(summary);

    try {
      const assets = await loadAssetRecords(Array.from(keys));
      renderAssets(assets);
    } catch (error) {
      ui.assetResults.replaceChildren(makeElement("p", error.message || String(error), "empty-state"));
    }
  }

  ui.form.addEventListener("submit", event => {
    event.preventDefault();
    const query = ui.input.value;
    const results = searchRecords(query);
    renderSearchResults(results);
    if (results.length === 1) showDetail(String(results[0].global_id));
    else {
      ui.detail.hidden = true;
      setStatus(results.length ? "Tìm thấy " + results.length + " kết quả (tối đa 80)." : "Không có kết quả phù hợp.", false);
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
    navigator.serviceWorker.register("/community/service-worker.js", { scope: "/community/" }).catch(() => {});
  }

  boot().catch(error => {
    setStatus(error.message || String(error), true);
    ui.results.replaceChildren(makeElement("p",
      "Không tải được catalog. Kiểm tra repository public, nhánh dữ liệu và đường truyền rồi tải lại trang.",
      "empty-state"));
  });
})();
