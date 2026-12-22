# CoC ID LIO Community Shell (optional)

This Worker is now an **optional static-shell host only** for the community PWA. The browser app reads all catalog JSON, localization tables and binary assets directly from the public GitHub repository:

https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/

It does not forward /v1/* or /data/* requests, does not call the old API Worker, and has no KV, D1 or R2 bindings. The PWA does not depend on Cloudflare as a data cache or data store.

## Hosting choices

Preferred static hosting is GitHub Pages using the repository docs/ directory. The PWA paths and service-worker scope are relative so the app works under a project-site path such as /KHO-ID-COC/community/ as well as a root custom domain.

This Worker may still be used as an optional static front-end host. It is not necessary for catalog lookup and it must never be treated as a data API.

## Optional deploy

A production deployment is a separate action and is not performed by catalog/integration changes. Only deploy this Worker after the owner explicitly authorizes a production rollout.

From this directory, in the correct Cloudflare account:

~~~sh
npx wrangler deploy
~~~

## Public routes

- / redirects to /community/.
- /health reports static-shell mode and the canonical GitHub data source.
- /community/ serves the PWA shell.
- /community/* serves the PWA HTML, JavaScript modules, CSS, manifest, service worker and icons.
- /v1/* and /data/* are not proxied by this Worker.

## Cache policy

HTML, app JS, bundled static GitHub client, styles, manifest and service-worker script use Cache-Control: no-cache. When changing the shell, increment the cache name in docs/community/service-worker.js.

The browser's actual catalog requests and asset URLs go directly to raw.githubusercontent.com. Keep the repository public for anonymous access. Never embed a GitHub PAT, personal credential or Discord bot token in the PWA.

## Security

- Only GET, HEAD and OPTIONS are allowed.
- No write endpoints or credentials are embedded.
- The Worker serves only an allow-list of static shell files from the canonical GitHub main branch.
- No user APK upload or private game-data storage is provided.
- This static shell is not a substitute for the GitHub source repository.