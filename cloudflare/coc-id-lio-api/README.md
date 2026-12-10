# COC-ID-LIO Cloudflare Worker

This directory stores a source-controlled mirror of the read-only Worker deployed in the separate COC-ID-LIO Cloudflare account.

- Entry point: src/index.js
- Wrangler binding configuration: wrangler.jsonc
- Contract tests: tests/cloudflare-worker.test.mjs
- API operations and current limitations: docs/CLOUDFLARE-API.md

The configuration binds only the existing Workers KV namespace and D1 database. It does not create or reference R2, paid products, secrets, GitHub tokens, or any other Cloudflare account.

Important: this source mirror is not an automatic deployment pipeline. A Git commit or passing test does not modify the running Worker. Do not run a deploy command until a separate deployment request is explicitly authorized. The current Worker is a public, read-only proxy to the public GitHub archive; it is not a private-repository gateway.
