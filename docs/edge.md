# Isolated edge replay

Live demo: https://cce.kanav.net

The [workers.dev address](https://clinical-calculation-evidence-edge.kanavj.workers.dev) remains available. Keep both hostnames on the Turnstile widget and in `TURNSTILE_HOSTNAMES` when deploying.

The optional Cloudflare Worker in this repo runs `cce replay <token> --json` inside a network-isolated Python container. The browser inspector on the static site decodes and compares a token; this Worker executes the reference checker off the host and returns the verdict, expected vs candidate values, and digests.

## What runs where

- **Worker** (`edge/src/index.ts`): validates the `cce1_` token, verifies Turnstile, and calls the `ReplaySandbox` Durable Object.
- **ReplaySandbox** (`edge/src/index.ts`): starts the Python 3.12 container from `Dockerfile` with `enableInternet: false`, runs `python3 -m cce.cli replay <token> --json` via argv (no shell), and summarizes stdout.
- **Container** (`Dockerfile`): copies `src/`, `rules/`, `schema/`, and `vectors/` into `/app` with `PYTHONPATH=/app/src`. No network is needed at runtime.
- **Demo page** (`edge/public/index.html`): prefilled pediatric dose token, Turnstile widget, and a verdict plate.

## Local development

```sh
bun install --frozen-lockfile
cp .dev.vars.example .dev.vars
bun run check
bun test
bun run dev
```

Docker must be running for the local container. `ALLOW_INSECURE_DEV=true` in `.dev.vars.example` skips Turnstile for local testing; never set it in production.

To verify the image directly with no network:

```sh
docker build -t cce-replay .
docker run --rm --network none cce-replay python3 -m cce.cli replay <cce1_token> --json
```

## Deploy

```sh
bunx wrangler deploy
bunx wrangler secret put TURNSTILE_SECRET
```

Set `TURNSTILE_SITEKEY` and `TURNSTILE_HOSTNAMES` (comma-separated allowlist) in `wrangler.jsonc` or the dashboard. Create the Turnstile widget with `data-action="cce-replay"` or change `TURNSTILE_ACTION` to match.

## Boundaries

- Synthetic data only. Do not paste real patient data into tokens.
- The 16 reference rules remain unreviewed clinical content; replay proves implementation conformance, not clinical correctness.
- Turnstile verification is fail-closed when `TURNSTILE_SECRET` is missing unless `ALLOW_INSECURE_DEV=true` is explicitly set for local development.
- The Worker caps token length and passes the token as an argv element; the container has no network access and a 5-minute inactivity timeout.
