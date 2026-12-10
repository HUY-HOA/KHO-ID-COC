import { handleAssetLookup } from "./lookup.js";
import { handleIdentifierLookup } from "./identifier-lookup.js";

const GITHUB_ARCHIVE_BASE = "https://raw.githubusercontent.com/HUY-HOA/Clash-of-Clans-ID/main";

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "X-Content-Type-Options": "nosniff",
};

function jsonResponse(data, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      ...CORS_HEADERS,
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      ...extraHeaders,
    },
  });
}

function isAllowedArchivePath(pathname) {
  let decodedPath;
  try {
    decodedPath = decodeURIComponent(pathname);
  } catch {
    return false;
  }

  return (
    decodedPath.startsWith("/data/") &&
    !decodedPath.includes("\\") &&
    !decodedPath.split("/").includes("..") &&
    /^\/data\/[A-Za-z0-9._/-]+$/.test(decodedPath) &&
    (decodedPath.endsWith(".json") || decodedPath.startsWith("/data/generated/"))
  );
}

async function proxyArchiveFile(path, request, env, executionContext) {
  const isJson = path.endsWith(".json");
  const cacheKey = "gh:" + path;

  if (isJson) {
    try {
      const cachedBody = await env.COC_ID_CACHE.get(cacheKey);
      if (cachedBody !== null) {
        return new Response(request.method === "HEAD" ? null : cachedBody, {
          headers: {
            ...CORS_HEADERS,
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": path === "/data/latest.json" ? "public, max-age=60" : "public, max-age=300",
            "X-COC-ID-Cache": "HIT",
            "X-COC-ID-Source": "GitHub",
          },
        });
      }
    } catch {
      // KV is an optional cache layer; continue with GitHub when cache reads fail.
    }
  }

  const upstream = await fetch(GITHUB_ARCHIVE_BASE + path);
  if (!upstream.ok) {
    return jsonResponse(
      { error: "GitHub source unavailable", upstream_status: upstream.status, path },
      upstream.status === 404 ? 404 : 502,
    );
  }

  const responseHeaders = {
    ...CORS_HEADERS,
    "Content-Type": upstream.headers.get("Content-Type") || (isJson ? "application/json; charset=utf-8" : "application/octet-stream"),
    "Cache-Control": isJson ? "public, max-age=300" : "public, max-age=3600",
    "X-COC-ID-Cache": "MISS",
    "X-COC-ID-Source": "GitHub",
  };

  if (!isJson) {
    return new Response(request.method === "HEAD" ? null : upstream.body, { headers: responseHeaders });
  }

  const body = await upstream.text();
  if (body.length <= 8 * 1024 * 1024) {
    executionContext.waitUntil(
      env.COC_ID_CACHE.put(cacheKey, body, {
        expirationTtl: path === "/data/latest.json" ? 60 : 600,
      }).catch(() => {}),
    );
  }

  if (path === "/data/latest.json") {
    try {
      const pointer = JSON.parse(body);
      const catalog = pointer.active_catalog;
      if (catalog?.game_data_version && catalog?.source_apk_sha256) {
        executionContext.waitUntil(
          env.DB.prepare(
            "INSERT INTO catalog_versions (game_data_version, source_apk_build_version, source_apk_sha256, updated_at_utc, coverage_status, latest_pointer_json) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(game_data_version) DO UPDATE SET source_apk_build_version=excluded.source_apk_build_version, source_apk_sha256=excluded.source_apk_sha256, updated_at_utc=excluded.updated_at_utc, coverage_status=excluded.coverage_status, latest_pointer_json=excluded.latest_pointer_json",
          )
            .bind(
              String(catalog.game_data_version),
              String(catalog.source_apk_build_version || ""),
              String(catalog.source_apk_sha256),
              String(pointer.updated_at_utc || ""),
              String(catalog.coverage_status || "unknown"),
              body,
            )
            .run()
            .catch(() => {}),
        );
      }
    } catch {
      // Preserve the upstream response; clients validate the pointer JSON.
    }
  }

  return new Response(request.method === "HEAD" ? null : body, { headers: responseHeaders });
}

export default {
  async fetch(request, env, executionContext) {
    const url = new URL(request.url);
    const pathname = url.pathname;

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS_HEADERS });
    }

    if (!["GET", "HEAD"].includes(request.method)) {
      return jsonResponse(
        { error: "Read-only API. Only GET, HEAD and OPTIONS are allowed." },
        405,
        { Allow: "GET, HEAD, OPTIONS" },
      );
    }

    if (pathname === "/" || pathname === "/index.html") {
      return new Response(
        '<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>COC-ID-LIO</title><body style="font:16px system-ui;max-width:760px;margin:40px auto;padding:0 16px;background:#101722;color:#eef"><h1>COC-ID-LIO · API</h1><p>API chỉ đọc. GitHub là nguồn gốc; Worker phân phối dữ liệu, KV cache, D1 lưu lịch sử phiên bản.</p><ul><li><a href="/v1/health">Health</a></li><li><a href="/v1/catalog/latest">Latest catalog</a></li><li><a href="/v1/catalog/versions">Catalog versions</a></li><li><a href="/v1/catalog/manifest?version=19.32.2">Asset map manifest</a></li></ul><p><a href="https://github.com/HUY-HOA/Clash-of-Clans-ID">GitHub archive</a></p></body></html>',
        {
          headers: {
            ...CORS_HEADERS,
            "Content-Type": "text/html; charset=utf-8",
            "Cache-Control": "public, max-age=300",
          },
        },
      );
    }

    if (pathname === "/v1/health") {
      let d1 = "ok";
      let kv = "ok";
      try {
        await env.DB.prepare("SELECT 1 AS ok").first();
      } catch {
        d1 = "error";
      }
      try {
        await env.COC_ID_CACHE.get("__health__");
      } catch {
        kv = "error";
      }
      return jsonResponse({
        status: d1 === "ok" && kv === "ok" ? "ok" : "degraded",
        service: "coc-id-lio-api",
        mode: "free-tier-read-only",
        source: "github-public",
        kv,
        d1,
        r2: "disabled",
        generated_at: new Date().toISOString(),
      });
    }

    if (pathname === "/v1/lookup/id") {
      return handleIdentifierLookup(url, request, env, executionContext);
    }

    if (pathname === "/v1/lookup/asset") {
      return handleAssetLookup(url, request, env, executionContext);
    }

    if (pathname === "/v1/catalog/latest") {
      return proxyArchiveFile("/data/latest.json", request, env, executionContext);
    }

    if (pathname === "/v1/catalog/manifest") {
      const version = url.searchParams.get("version") || "";
      if (!/^\d+\.\d+\.\d+$/.test(version)) {
        return jsonResponse({ error: "Invalid version" }, 400);
      }
      return proxyArchiveFile(
        "/data/generated/" + version + "/asset-map/manifest.json",
        request,
        env,
        executionContext,
      );
    }

    if (pathname === "/v1/catalog/versions") {
      try {
        const result = await env.DB.prepare(
          "SELECT game_data_version,source_apk_build_version,source_apk_sha256,updated_at_utc,coverage_status FROM catalog_versions ORDER BY updated_at_utc DESC LIMIT 50",
        ).all();
        return jsonResponse({ versions: result.results || [] });
      } catch {
        return jsonResponse({ error: "D1 query failed" }, 503);
      }
    }

    if (pathname.startsWith("/data/")) {
      if (!isAllowedArchivePath(pathname)) {
        return jsonResponse({ error: "Path not allowed" }, 400);
      }
      return proxyArchiveFile(pathname, request, env, executionContext);
    }

    return jsonResponse({ error: "Not found" }, 404);
  },
};
