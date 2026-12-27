import { DurableObject } from "cloudflare:workers";
import {
  buildReplayArgv,
  isValidReplayToken,
  summarizeReplayResult,
  type ReplaySummary,
} from "./replay-core.ts";
import {
  allowedTurnstileHostnames,
  verifyTurnstile,
  type TurnstileVerification,
} from "./turnstile.ts";

export interface Env {
  ASSETS?: Fetcher;
  REPLAY_SANDBOX: DurableObjectNamespace<ReplaySandbox>;
  TURNSTILE_SECRET?: string;
  TURNSTILE_SITEKEY?: string;
  TURNSTILE_ACTION?: string;
  TURNSTILE_HOSTNAMES?: string;
  ALLOW_INSECURE_DEV?: string;
}

const CONTAINER_TIMEOUT_MS = 5 * 60 * 1000;

function json(payload: unknown, status = 200): Response {
  return Response.json(payload, { status });
}

function errorJson(message: string, status: number, details?: string[]): Response {
  return json({ ok: false, error: message, ...(details ? { details } : {}) }, status);
}

async function readJson(request: Request): Promise<Record<string, unknown>> {
  try {
    const value = await request.json();
    return value && typeof value === "object" ? (value as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

async function checkTurnstile(
  request: Request,
  env: Env,
  body: Record<string, unknown>,
): Promise<TurnstileVerification> {
  if (!env.TURNSTILE_SECRET) {
    if (env.ALLOW_INSECURE_DEV === "true") return { ok: true, errors: [] };
    return { ok: false, errors: ["TURNSTILE_SECRET is not configured"] };
  }
  const token =
    (typeof body.turnstileToken === "string" && body.turnstileToken) ||
    (typeof body["cf-turnstile-response"] === "string" && body["cf-turnstile-response"]) ||
    request.headers.get("x-turnstile-token") ||
    "";
  return verifyTurnstile({
    secret: env.TURNSTILE_SECRET,
    token,
    remoteIp: request.headers.get("cf-connecting-ip") ?? undefined,
    expectedAction: env.TURNSTILE_ACTION ?? "cce-replay",
    allowedHostnames: allowedTurnstileHostnames(env.TURNSTILE_HOSTNAMES),
  });
}

/**
 * Runs `cce replay` inside a network-isolated Python container. The token is
 * validated and passed as an argv element; no shell interpolation.
 */
export class ReplaySandbox extends DurableObject<Env> {
  async replay(token: string): Promise<ReplaySummary> {
    if (!isValidReplayToken(token)) {
      return { ok: false, exitCode: 2, error: "invalid cce1_ replay token" };
    }
    const container = this.ctx.container;
    if (!container) {
      return { ok: false, exitCode: 2, error: "sandbox container is unavailable" };
    }
    if (!container.running) {
      container.start({
        image: container.images.sandbox,
        instance: "lite",
        enableInternet: false,
      });
      await container.setInactivityTimeout(CONTAINER_TIMEOUT_MS);
    }
    const process = await container.exec(buildReplayArgv(token), { cwd: "/app/src" });
    const output = await process.output();
    const decoder = new TextDecoder();
    return summarizeReplayResult(
      output.exitCode,
      decoder.decode(output.stdout),
      decoder.decode(output.stderr),
    );
  }
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    if (url.pathname === "/api/health") {
      return json({
        ok: true,
        service: "cce-edge",
        turnstileConfigured: Boolean(env.TURNSTILE_SECRET),
        containerIsolated: true,
      });
    }

    if (url.pathname === "/api/config" && request.method === "GET") {
      return json({
        turnstileSiteKey: env.TURNSTILE_SITEKEY ?? "",
        turnstileAction: env.TURNSTILE_ACTION ?? "cce-replay",
        replayPath: "/api/replay",
      });
    }

    if (url.pathname === "/api/replay" && request.method === "POST") {
      const body = await readJson(request);
      const turnstile = await checkTurnstile(request, env, body);
      if (!turnstile.ok) {
        return errorJson("Turnstile verification failed", 403, turnstile.errors);
      }
      if (!isValidReplayToken(body.token)) {
        return errorJson("token must be a cce1_ replay token", 400);
      }
      try {
        const sandbox = env.REPLAY_SANDBOX.getByName("replay") as unknown as {
          replay(token: string): Promise<ReplaySummary>;
        };
        const result = await sandbox.replay(body.token);
        return json(result);
      } catch (error) {
        return errorJson(
          `isolated replay failed: ${error instanceof Error ? error.message : String(error)}`,
          502,
        );
      }
    }

    if (env.ASSETS) {
      return env.ASSETS.fetch(request);
    }
    return errorJson("Not found", 404);
  },
} satisfies ExportedHandler<Env>;
