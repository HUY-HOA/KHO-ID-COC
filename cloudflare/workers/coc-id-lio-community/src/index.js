const GH_BASE = "https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main";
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
  return makeResponse(body, upstream.status, responseType, {
    "Cache-Control": ["docs/community/index.html", "docs/community/app.js", "docs/community/github-static-client.mjs", "docs/community/service-worker.js", "docs/community/manifest.webmanifest", "docs/community/styles.css"].includes(path) ? "no-cache" : "public, max-age=86400",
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
        data_source: "raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main",
        mode: "static-shell-only",
        generated_at: new Date().toISOString()
      }), 200, "application/json; charset=utf-8", { "Cache-Control": "no-store" });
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