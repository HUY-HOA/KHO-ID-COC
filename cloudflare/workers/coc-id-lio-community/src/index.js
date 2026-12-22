const GH_BASE = "https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main";
const API_BASE = "https://coc-id-lio-api.coc-id-lio.workers.dev";
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Range",
  "X-Content-Type-Options": "nosniff"
};

function makeResponse(body, status, type, extra = {}) {
  const headers = new Headers(CORS);
  headers.set("Content-Type", type || "application/octet-stream");
  for (const [key, value] of Object.entries(extra)) {
    if (value !== undefined && value !== null && value !== "") headers.set(key, value);
  }
  return new Response(body, { status: status || 200, headers });
}

function safeRelativePath(path) {
  let decoded;
  try { decoded = decodeURIComponent(path); } catch { return null; }
  if (!decoded.startsWith("/") || decoded.includes("\\") ||
      decoded.split("/").some(part => part === "." || part === "..") ||
      !/^\/[A-Za-z0-9._/-]+$/.test(decoded)) return null;
  return decoded.slice(1);
}

function mapStaticPath(path) {
  if (path === "/community" || path === "/community/") return "docs/community/index.html";
  if (path === "/INTEGRATION.md") return "docs/INTEGRATION.md";
  if (path === "/CURRENT-STATUS.md") return "docs/CURRENT-STATUS.md";
  if (path.startsWith("/community/")) {
    const name = path.slice("/community/".length);
    if (["index.html", "styles.css", "app.js", "manifest.webmanifest", "service-worker.js",
         "github-static-client.mjs", "icon.svg", "icon-192.png", "icon-512.png"].includes(name)) {
      return "docs/community/" + name;
    }
  }
  if (path.startsWith("/data/")) return safeRelativePath(path);
  return null;
}

function typeFor(path, upstreamType) {
  const known = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".glb": "model/gltf-binary",
    ".sc": "application/octet-stream",
    ".sctx": "application/octet-stream",
    ".ogg": "audio/ogg",
    ".mp3": "audio/mpeg",
    ".mp4": "video/mp4"
  };
  const extension = path.includes(".") ? "." + path.split(".").pop().toLowerCase() : "";
  return known[extension] || upstreamType || "application/octet-stream";
}

async function fetchCatalogData(path, request) {
  const headers = new Headers();
  const accept = request.headers.get("Accept");
  const range = request.headers.get("Range");
  if (accept) headers.set("Accept", accept);
  if (range) headers.set("Range", range);
  const upstream = await fetch(API_BASE + "/" + path, {
    method: request.method === "HEAD" ? "HEAD" : "GET",
    headers
  });
  const responseHeaders = new Headers(upstream.headers);
  for (const [key, value] of Object.entries(CORS)) responseHeaders.set(key, value);
  responseHeaders.set("X-COC-ID-Delivery", "API Worker + KV");
  return new Response(request.method === "HEAD" ? null : upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders
  });
}

async function fetchGitHubFile(path, request) {
  const upstream = await fetch(GH_BASE + "/" + path, {
    method: request.method === "HEAD" ? "HEAD" : "GET",
    headers: { "User-Agent": "COC-ID-LIO-Community/1.0" }
  });
  if (!upstream.ok) {
    return makeResponse(JSON.stringify({
      error: "Community archive source unavailable",
      status: upstream.status,
      path
    }), upstream.status === 404 ? 404 : 502, "application/json; charset=utf-8", {
      "Cache-Control": "no-store"
    });
  }
  let body = request.method === "HEAD" ? null : upstream.body;
  let responseType = typeFor(path, upstream.headers.get("Content-Type"));
  if (path === "docs/community/app.js" && request.method !== "HEAD") {
    let source = await upstream.text();
    source = source.replace(
      'const RAW_BASE = "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main/";',
      'const RAW_BASE = new URL("/", window.location.href).toString();'
    );
    body = source;
    responseType = "text/javascript; charset=utf-8";
  }
  return makeResponse(body, upstream.status, responseType, {
    "Cache-Control": ["docs/community/index.html", "docs/community/app.js", "docs/community/service-worker.js", "docs/community/manifest.webmanifest", "docs/community/styles.css"].includes(path) ? "no-cache" : "public, max-age=86400",
    "X-COC-ID-Source": "GitHub main"
  });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const path = url.pathname;
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (!["GET", "HEAD"].includes(request.method)) {
      return makeResponse(JSON.stringify({
        error: "Read-only community archive. Only GET, HEAD and OPTIONS are allowed."
      }), 405, "application/json; charset=utf-8", { "Allow": "GET, HEAD, OPTIONS" });
    }
    if (path === "/" || path === "/community") {
      return Response.redirect(new URL("/community/", url), 302);
    }
    if (path === "/health") {
      return makeResponse(JSON.stringify({
        status: "ok",
        service: "coc-id-lio-community",
        frontend: "/community/",
        api: API_BASE,
        source: "github-public",
        generated_at: new Date().toISOString()
      }), 200, "application/json; charset=utf-8", { "Cache-Control": "no-store" });
    }
    if (path.startsWith("/v1/")) {
      const upstream = await fetch(API_BASE + path + url.search, {
        method: request.method,
        headers: { "Accept": request.headers.get("Accept") || "*/*" }
      });
      const headers = new Headers(upstream.headers);
      for (const [key, value] of Object.entries(CORS)) headers.set(key, value);
      headers.set("X-COC-ID-Delivery", "API Worker");
      return new Response(request.method === "HEAD" ? null : upstream.body, {
        status: upstream.status,
        statusText: upstream.statusText,
        headers
      });
    }
    if (path.startsWith("/data/")) {
      const relativeDataPath = safeRelativePath(path);
      if (!relativeDataPath) return makeResponse(JSON.stringify({ error: "Path not allowed" }),
        400, "application/json; charset=utf-8", { "Cache-Control": "no-store" });
      try { return await fetchCatalogData(relativeDataPath, request); }
      catch (error) {
        return makeResponse(JSON.stringify({ error: "Catalog API unavailable", message: String(error) }),
          502, "application/json; charset=utf-8", { "Cache-Control": "no-store" });
      }
    }
    const relative = mapStaticPath(path);
    if (!relative) return makeResponse(JSON.stringify({ error: "Not found", path }),
      404, "application/json; charset=utf-8");
    try { return await fetchGitHubFile(relative, request); }
    catch (error) {
      return makeResponse(JSON.stringify({ error: "Upstream request failed", message: String(error) }),
        502, "application/json; charset=utf-8", { "Cache-Control": "no-store" });
    }
  }
};