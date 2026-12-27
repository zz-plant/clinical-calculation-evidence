import { describe, expect, test } from "bun:test";
import {
  buildReplayArgv,
  isValidReplayToken,
  summarizeReplayResult,
} from "../src/replay-core.ts";

const TOKEN =
  "cce1_eyJjIjpbeyJuYW1lIjoiYm1pIiwidW5pdCI6ImtnL20yIiwidmFsdWUiOiIyNS4wIn1dLCJkIjoic2hhMjU2OmMxNDZhN2U3ZGExZTdiNzgwODdjNmYzMThmZWY4ODQzNzQ1YmRmZTE0MjZkNTUyNGM2OTkxZDQ5YzRjNjVhMzYiLCJlIjpbeyJuYW1lIjoiYm1pIiwidW5pdCI6ImtnL20yIiwidmFsdWUiOiIyMi45In1dLCJpIjpbeyJuYW1lIjoiaGVpZ2h0X2NtIiwidW5pdCI6ImNtIiwidmFsdWUiOiIxNzUifSx7Im5hbWUiOiJ3ZWlnaHRfa2ciLCJ1bml0Ijoia2ciLCJ2YWx1ZSI6IjcwIn1dLCJrIjoibWlzbWF0Y2giLCJyIjoiYm1pIiwicmMiOlsidmFsdWVfbWlzbWF0Y2giXSwicyI6MCwidiI6ImNjZS8wLjEifQ";

describe("isolated CCE replay core", () => {
  test("validates cce1_ tokens and builds argv without a shell", () => {
    expect(isValidReplayToken(TOKEN)).toBe(true);
    expect(isValidReplayToken("cce1_short")).toBe(false);
    expect(isValidReplayToken("rm -rf /")).toBe(false);
    expect(buildReplayArgv(TOKEN)).toEqual([
      "python3",
      "-m",
      "cce.cli",
      "replay",
      TOKEN,
      "--json",
    ]);
    expect(() => buildReplayArgv("bad token")).toThrow("invalid cce1_");
  });

  test("summarizes a mismatch verdict from cce replay JSON", () => {
    const stdout = JSON.stringify({
      verdict: {
        status: "fail",
        rule_id: "bmi",
        rule_version: "1.0.0",
        explanation: "candidate output 'bmi'=25.0 does not equal expected 22.9 kg/m2",
        reason_codes: ["value_mismatch"],
        expected: [{ name: "bmi", value: "22.9", unit: "kg/m2" }],
        candidate: [{ name: "bmi", value: "25.0", unit: "kg/m2" }],
        rule_digest: "sha256:abc",
      },
      provenance: { verdict_digest: "sha256:def" },
    });
    const summary = summarizeReplayResult(1, stdout, "");
    expect(summary.ok).toBe(true);
    expect(summary.exitCode).toBe(1);
    expect(summary.status).toBe("fail");
    expect(summary.ruleId).toBe("bmi");
    expect(summary.reasonCodes).toEqual(["value_mismatch"]);
    expect(summary.expected?.[0]).toMatchObject({ value: "22.9" });
    expect(summary.verdictDigest).toBe("sha256:def");
  });

  test("reports invalid tokens and non-JSON output as failures", () => {
    const badToken = summarizeReplayResult(2, "", "error: invalid token");
    expect(badToken.ok).toBe(false);
    expect(badToken.exitCode).toBe(2);
    expect(badToken.error).toContain("invalid token");

    const badJson = summarizeReplayResult(0, "not json", "");
    expect(badJson.ok).toBe(false);
    expect(badJson.error).toContain("invalid JSON");
  });
});
