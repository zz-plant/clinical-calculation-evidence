/**
 * Pure helpers for the isolated CCE replay Worker. The Worker passes a
 * validated token to a Python container as an argv element (no shell).
 */

const TOKEN_PATTERN = /^cce1_[A-Za-z0-9_-]{10,8192}$/;

export function isValidReplayToken(token: unknown): token is string {
  return typeof token === "string" && TOKEN_PATTERN.test(token);
}

export function buildReplayArgv(token: string): string[] {
  if (!isValidReplayToken(token)) {
    throw new Error("invalid cce1_ replay token");
  }
  return ["python3", "-m", "cce.cli", "replay", token, "--json"];
}

export interface ReplaySummary {
  ok: boolean;
  exitCode: number;
  status?: string;
  ruleId?: string;
  ruleVersion?: string;
  explanation?: string;
  reasonCodes?: string[];
  expected?: unknown[];
  candidate?: unknown[];
  ruleDigest?: string;
  verdictDigest?: string;
  error?: string;
}

function truncate(value: string, limit = 2000): string {
  return value.length > limit ? `${value.slice(0, limit)}…` : value;
}

export function summarizeReplayResult(
  exitCode: number,
  stdout: string,
  stderr: string,
): ReplaySummary {
  // `cce replay` exits 0 when a pass is reproduced and 1 when the recorded
  // failure is reproduced; both carry a valid JSON verdict on stdout.
  if (exitCode !== 0 && exitCode !== 1) {
    return {
      ok: false,
      exitCode,
      error: truncate(stderr.trim() || stdout.trim() || `replay exited ${exitCode}`),
    };
  }
  let parsed: Record<string, unknown>;
  try {
    parsed = JSON.parse(stdout) as Record<string, unknown>;
  } catch {
    return {
      ok: false,
      exitCode,
      error: truncate(stderr.trim() || "replay produced invalid JSON"),
    };
  }
  const verdict = (parsed.verdict ?? {}) as Record<string, unknown>;
  const provenance = (parsed.provenance ?? {}) as Record<string, unknown>;
  return {
    ok: true,
    exitCode,
    status: typeof verdict.status === "string" ? verdict.status : undefined,
    ruleId: typeof verdict.rule_id === "string" ? verdict.rule_id : undefined,
    ruleVersion: typeof verdict.rule_version === "string" ? verdict.rule_version : undefined,
    explanation: typeof verdict.explanation === "string" ? verdict.explanation : undefined,
    reasonCodes: Array.isArray(verdict.reason_codes)
      ? verdict.reason_codes.filter((value): value is string => typeof value === "string")
      : undefined,
    expected: Array.isArray(verdict.expected) ? verdict.expected : undefined,
    candidate: Array.isArray(verdict.candidate) ? verdict.candidate : undefined,
    ruleDigest: typeof verdict.rule_digest === "string" ? verdict.rule_digest : undefined,
    verdictDigest:
      typeof provenance.verdict_digest === "string" ? provenance.verdict_digest : undefined,
  };
}
