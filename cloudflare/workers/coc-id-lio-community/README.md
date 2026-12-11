# COC-ID-LIO Community Worker

This Worker serves the community archive/PWA and forwards API and catalog requests to the API Worker.

## Deploy

From this directory, with Wrangler authenticated to the COC-ID-LIO Cloudflare account:

```sh
npx wrangler deploy
```

No KV, D1 or R2 binding is required by this frontend Worker. It uses the API Worker as the only catalog/data delivery backend. Keep it read-only.

## Public routes

- `/` → redirect to `/community/`
- `/health` → Worker service metadata
- `/community/` → PWA page
- `/community/*` → PWA JS/CSS/manifest/service-worker/icons
- `/v1/*` → forwarded to `https://coc-id-lio-api.coc-id-lio.workers.dev`
- `/data/*` → forwarded through the API Worker (KV cache + GitHub source)

## Cache policy

The HTML, app JS, styles, manifest and service-worker script are served with `Cache-Control: no-cache` so a new PWA shell and namespace controls can be picked up promptly. Icons use a longer max-age. When making a breaking app-shell change, increment the cache name in `docs/community/service-worker.js`.

The Worker rewrites the browser app's GitHub raw-file base to the same-origin root. Therefore, app data requests use this Worker and flow through the API Worker rather than bypassing the cache.

## Security

- Only GET, HEAD and OPTIONS are allowed.
- No write endpoints or credentials are embedded in the Worker.
- Relative paths are checked before the file proxy.
- API and data requests are served through the dedicated read-only API Worker.
