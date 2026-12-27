#!/usr/bin/env node
/**
 * Small TypeScript conformance runner for CCE vector suites.
 *
 * - Reproduces rule digests from rules/manifest.json (canonical JSON + SHA-256).
 * - Runs all vector suites/cases and reports pass/fail.
 * - No Python dependency; uses Node built-ins only.
 *
 * Usage:
 *   node scripts/run_vectors.ts [--dir vectors] [--manifest rules/manifest.json] [--json]
 */
import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";

type Json = null | boolean | number | string | Json[] | { [k: string]: Json };

const SCHEMA_VERSION = "cce/0.1";
const REPLAY_PREFIX = "cce1_";

function die(msg: string): never {
  console.error(msg);
  process.exit(2);
}

// ---------------- canonical JSON + digest ----------------
function canonicalJson(value: Json): string {
  if (value === null) return "null";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new Error("non-finite number in canonical json");
    // Vectors/spec digests use strings/ints; numbers here should be safe JSON ints.
    return Object.is(value, -0) ? "0" : JSON.stringify(value);
  }
  if (typeof value === "string") return JSON.stringify(value);
  if (Array.isArray(value)) return "[" + value.map((v) => canonicalJson(v as Json)).join(",") + "]";
  const obj = value as { [k: string]: Json };
  const keys = Object.keys(obj).sort();
  return "{" + keys.map((k) => JSON.stringify(k) + ":" + canonicalJson(obj[k] as Json)).join(",") + "}";
}

function digestObj(obj: Json): string {
  const h = createHash("sha256");
  h.update(canonicalJson(obj), "utf8");
  return "sha256:" + h.digest("hex");
}

// ---------------- decimal (exact string) math ----------------
// Minimal decimal arithmetic on rational numbers represented as {n, d} bigints (d > 0).
// For sqrt/cbrt/power we use high-precision fixed-point (SCALE decimals).

type Rat = { n: bigint; d: bigint }; // n/d, d > 0

const ZERO: Rat = { n: 0n, d: 1n };
const ONE: Rat = { n: 1n, d: 1n };

function bgcd(a: bigint, b: bigint): bigint {
  while (b !== 0n) {
    const t = a % b;
    a = b;
    b = t;
  }
  return a < 0n ? -a : a;
}

function rat(n: bigint, d: bigint = 1n): Rat {
  if (d === 0n) throw new Error("division by zero");
  if (d < 0n) {
    n = -n;
    d = -d;
  }
  const g = bgcd(n < 0n ? -n : n, d);
  return { n: n / g, d: d / g };
}

function parseDec(s: unknown): Rat {
  if (typeof s === "number") {
    if (!Number.isFinite(s) || Object.is(s, -0)) throw new Error("bad number");
    if (!Number.isInteger(s)) {
      // shouldn't happen in vectors; fall back to string
      s = String(s);
    } else {
      return rat(BigInt(s), 1n);
    }
  }
  if (typeof s !== "string") throw new Error(`unsupported decimal value type: ${typeof s}`);
  const t = s.trim();
  if (t === "" || t === "NaN" || t === "Infinity" || t === "-Infinity" || t === "+Infinity") {
    throw new Error("invalid decimal");
  }
  const m = t.match(/^([+-])?(\d+)(?:\.(\d+))?$/);
  if (!m) throw new Error(`invalid decimal: ${s}`);
  const sign = m[1] === "-" ? -1n : 1n;
  const intp = m[2] ?? "0";
  const frac = m[3] ?? "";
  const scale = BigInt(frac.length);
  const n = sign * BigInt(intp + frac);
  const d = 10n ** scale;
  return rat(n, d);
}

function ratAdd(a: Rat, b: Rat): Rat { return rat(a.n * b.d + b.n * a.d, a.d * b.d); }
function ratSub(a: Rat, b: Rat): Rat { return rat(a.n * b.d - b.n * a.d, a.d * b.d); }
function ratMul(a: Rat, b: Rat): Rat { return rat(a.n * b.n, a.d * b.d); }
function ratDiv(a: Rat, b: Rat): Rat { return rat(a.n * b.d, a.d * b.n); }
function ratNeg(a: Rat): Rat { return { n: -a.n, d: a.d }; }
function ratAbs(a: Rat): Rat { return a.n < 0n ? ratNeg(a) : a; }
function ratCmp(a: Rat, b: Rat): number {
  const left = a.n * b.d;
  const right = b.n * a.d;
  if (left < right) return -1;
  if (left > right) return 1;
  return 0;
}
function ratIsZero(a: Rat): boolean { return a.n === 0n; }
function ratIsInt(a: Rat): boolean { return a.d === 1n; }
function ratToString(a: Rat): string {
  if (a.d === 1n) return a.n.toString();
  // convert to decimal string (exact when denominator is power of 10; otherwise long division)
  const neg = a.n < 0n;
  let num = neg ? -a.n : a.n;
  const den = a.d;
  const intp = num / den;
  let rem = num % den;
  if (rem === 0n) return (neg ? "-" : "") + intp.toString();
  // long division
  let digits = "";
  const seen = new Map<bigint, number>();
  while (rem !== 0n) {
    if (seen.has(rem)) {
      // shouldn't happen for our cases, but mark cycle
      const i = seen.get(rem)!;
      digits = digits.slice(0, i) + "(" + digits.slice(i) + ")";
      break;
    }
    seen.set(rem, digits.length);
    rem *= 10n;
    digits += (rem / den).toString();
    rem = rem % den;
  }
  return (neg ? "-" : "") + intp.toString() + "." + digits;
}

function ratScaleOf(a: Rat): number {
  // minimal decimal places in canonical decimal representation (no trailing zero requirement beyond rational form)
  // compute by reducing denominator factors of 2/5
  let d = a.d;
  let twos = 0;
  let fives = 0;
  while (d % 2n === 0n) { d /= 2n; twos++; }
  while (d % 5n === 0n) { d /= 5n; fives++; }
  if (d !== 1n) {
    // not a terminating decimal; fall back to string length
    const s = ratToString(ratAbs(a));
    const idx = s.indexOf(".");
    return idx < 0 ? 0 : s.length - idx - 1;
  }
  return Math.max(twos, fives);
}

function ratToFixed(a: Rat, places: number): string {
  const q = roundDecimal(a, places, "half_even");
  const neg = q.n < 0n;
  const absN = neg ? -q.n : q.n;
  const scale = 10n ** BigInt(places);
  // q is rounded to `places` so absN*scale/q.d is an integer.
  const num = (absN * scale) / q.d;
  const s = num.toString().padStart(places + 1, "0");
  const intp = s.slice(0, s.length - places);
  const frac = s.slice(s.length - places);
  return (neg ? "-" : "") + intp + (places > 0 ? "." + frac : "");
}

const ROUNDING_MODES = new Set([
  "half_even", "half_away_from_zero", "half_toward_zero", "toward_zero", "away_from_zero", "ceiling", "floor",
]);

function roundDecimal(x: Rat, places: number, mode: string): Rat {
  if (!ROUNDING_MODES.has(mode)) throw new Error(`unknown rounding mode: ${mode}`);
  const quantum = 10n ** BigInt(places); // we want value * quantum to be integer
  // scaled = x * quantum
  const scaledNum = x.n * quantum;
  const scaledDen = x.d;
  // divide with rounding
  const neg = scaledNum < 0n;
  let n = neg ? -scaledNum : scaledNum;
  const q = n / scaledDen;
  const rem = n % scaledDen; // remainder >= 0
  let roundedQ: bigint;
  if (rem === 0n) {
    roundedQ = q;
  } else {
    const twiceRem = rem * 2n;
    const cmp = twiceRem === scaledDen ? 0 : twiceRem < scaledDen ? -1 : 1; // compare rem to 0.5
    switch (mode) {
      case "half_even":
        if (cmp < 0) roundedQ = q;
        else if (cmp > 0) roundedQ = q + 1n;
        else roundedQ = q % 2n === 0n ? q : q + 1n;
        break;
      case "half_away_from_zero":
        roundedQ = cmp < 0 ? q : q + 1n;
        break;
      case "half_toward_zero":
        roundedQ = cmp <= 0 ? q : q + 1n;
        break;
      case "toward_zero":
        roundedQ = q;
        break;
      case "away_from_zero":
        roundedQ = q + 1n;
        break;
      case "ceiling":
        // toward +inf
        roundedQ = neg ? q : q + 1n;
        break;
      case "floor":
        // toward -inf
        roundedQ = neg ? q + 1n : q;
        break;
      default:
        throw new Error(`unknown rounding mode: ${mode}`);
    }
  }
  let out = rat(roundedQ, quantum);
  if (neg) out = ratNeg(out);
  // avoid -0.0
  if (out.n === 0n) out = ZERO;
  return out;
}

const FP_PREC = 80; // decimal digits
const FP_SCALE = 10n ** BigInt(FP_PREC);

function isqrt(n: bigint): bigint {
  if (n < 0n) throw new Error("sqrt of negative");
  if (n < 2n) return n;
  // Newton's method
  let x0 = n;
  let x1 = (x0 + 1n) / 2n;
  while (x1 < x0) {
    x0 = x1;
    x1 = (x1 + n / x1) / 2n;
  }
  return x0;
}

function sqrtRat(x: Rat): Rat {
  if (x.n < 0n) throw new Error("sqrt of negative value");
  if (x.n === 0n) return ZERO;
  // sqrt(x.n/x.d) scaled by FP_SCALE
  // = isqrt(x.n * FP_SCALE^2 / x.d)
  const scaled = isqrt((x.n * FP_SCALE * FP_SCALE) / x.d);
  return rat(scaled, FP_SCALE);
}

function cbrtRat(x: Rat): Rat {
  if (x.n === 0n) return ZERO;
  if (x.n < 0n) throw new Error("cbrt of negative value");
  // cbrt(x.n/x.d) * FP_SCALE = integer cbrt of (x.n * FP_SCALE^3 / x.d)
  const target = (x.n * FP_SCALE * FP_SCALE * FP_SCALE) / x.d;
  // integer cube root via Newton
  let lo = 0n;
  let hi = target + 1n;
  // better initial guess
  let x0 = 1n;
  while (x0 * x0 * x0 < target) x0 *= 2n;
  lo = x0 / 2n;
  hi = x0;
  // Newton on integer cbrt
  let y = hi;
  while (true) {
    const y2 = y * y;
    const yNext = (2n * y + target / y2) / 3n;
    if (yNext >= y) {
      // y or y+? check
      let r = y;
      while ((r + 1n) * (r + 1n) * (r + 1n) <= target) r++;
      while (r * r * r > target) r--;
      return rat(r, FP_SCALE);
    }
    y = yNext;
  }
}

// Fixed-point helpers (value = n / FP_SCALE)
type Fp = bigint;

function ratToFp(x: Rat): Fp {
  return (x.n * FP_SCALE) / x.d;
}
function fpToRat(x: Fp): Rat {
  return rat(x, FP_SCALE);
}
function fpMul(a: Fp, b: Fp): Fp {
  return (a * b) / FP_SCALE;
}
function fpDiv(a: Fp, b: Fp): Fp {
  return (a * FP_SCALE) / b;
}

function fpExp(x: Fp): Fp {
  // exp(x) via Taylor series with range reduction
  // reduce: exp(x) = exp(x/2^k)^(2^k), choose k so |x/2^k| < 1
  if (x === 0n) return FP_SCALE;
  const neg = x < 0n;
  let v = neg ? -x : x;
  // range reduction
  let k = 0;
  while (v > FP_SCALE) { // > 1.0
    v = v / 2n;
    k++;
  }
  // Taylor: exp(v) = 1 + v + v^2/2! + ...
  let term: Fp = FP_SCALE; // 1.0
  let sum: Fp = FP_SCALE;
  for (let i = 1n; i < 300n; i++) {
    term = fpMul(term, v) / i;
    sum += term;
    if (term === 0n) break;
  }
  // square k times
  for (let i = 0; i < k; i++) {
    sum = fpMul(sum, sum);
  }
  if (neg) {
    // 1/sum
    return fpDiv(FP_SCALE, sum);
  }
  return sum;
}

function fpLn(x: Fp): Fp {
  if (x <= 0n) throw new Error("ln of non-positive");
  // range reduction to bring x near 1: x = m * 2^p, ln(x)=ln(m)+p*ln2
  // then use atanh series: ln(m) = 2*atanh((m-1)/(m+1))
  let p = 0;
  let m = x;
  // bring m into [0.5, 2)
  while (m < FP_SCALE / 2n) { m = m * 2n; p--; }
  while (m >= 2n * FP_SCALE) { m = m / 2n; p++; }
  // atanh series
  // z = (m-1)/(m+1)
  const z = fpDiv(m - FP_SCALE, m + FP_SCALE);
  const z2 = fpMul(z, z);
  let term = z;
  let sum = z;
  for (let i = 1n; i < 400n; i++) {
    term = fpMul(term, z2);
    const add = term / (2n * i + 1n);
    sum += add;
    if (add === 0n) break;
  }
  let result = 2n * sum;
  // add p * ln(2)
  if (p !== 0) {
    result = result + BigInt(p) * LN2_FP;
  }
  return result;
}

// compute ln(2) constant
function computeLn2(): Fp {
  // ln(2) = 2*atanh(1/3)
  const z = fpDiv(FP_SCALE, 3n * FP_SCALE);
  // z = 1/3
  const zfp = (FP_SCALE) / 3n;
  const z2 = fpMul(zfp, zfp);
  let term = zfp;
  let sum = zfp;
  for (let i = 1n; i < 400n; i++) {
    term = fpMul(term, z2);
    const add = term / (2n * i + 1n);
    sum += add;
    if (add === 0n) break;
  }
  return 2n * sum;
}
const LN2_FP = computeLn2();

function powerRat(base: Rat, exp: Rat): Rat {
  if (base.n <= 0n) {
    if (exp.n === 0n) return ONE;
    throw new Error("power base must be positive");
  }
  // fast path: integer exponent
  if (exp.d === 1n) {
    const e = exp.n;
    if (e === 0n) return ONE;
    if (e > 0n) {
      let result = ONE;
      let b = base;
      let k = e;
      while (k > 0n) {
        if (k & 1n) result = ratMul(result, b);
        k >>= 1n;
        if (k > 0n) b = ratMul(b, b);
      }
      return result;
    } else {
      // negative int
      const pos = powerRat(base, rat(-e, 1n));
      return ratDiv(ONE, pos);
    }
  }
  // general case: exp(y * ln(x))
  const bfp = ratToFp(base);
  const lnx = fpLn(bfp);
  const yfp = ratToFp(exp);
  const prod = fpMul(yfp, lnx);
  const res = fpExp(prod);
  return fpToRat(res);
}

// ---------------- units (minimal UCUM subset) ----------------
type UnitDef = { code: string; dimension: string; factor: Rat };
function u(code: string, dimension: string, factor: string): UnitDef {
  return { code, dimension, factor: parseDec(factor) };
}
const UNITS: Record<string, UnitDef> = {};
for (const d of [
  u("kg", "mass", "1"),
  u("g", "mass", "0.001"),
  u("mg", "mass", "0.000001"),
  u("[lb_av]", "mass", "0.45359237"),
  u("[oz_av]", "mass", "0.028349523125"),
  u("m", "length", "1"),
  u("cm", "length", "0.01"),
  u("mm", "length", "0.001"),
  u("[in_i]", "length", "0.0254"),
  u("[ft_i]", "length", "0.3048"),
  u("s", "time", "1"),
  u("ms", "time", "0.001"),
  u("min", "time", "60"),
  u("h", "time", "3600"),
  u("a", "age", "1"),
  u("L", "volume", "1"),
  u("dL", "volume", "0.1"),
  u("mL", "volume", "0.001"),
  u("mg/dL", "mass_concentration", "0.00001"),
  u("g/dL", "mass_concentration", "0.01"),
  u("mg/L", "mass_concentration", "0.000001"),
  u("meq/L", "charge_concentration", "1"),
  u("mmol/L", "amount_concentration", "1"),
  u("mm[Hg]", "pressure", "1"),
  u("mL/min/{1.73_m2}", "gfr", "1"),
  u("mL/min", "volume_flow", "1"),
  u("L/min", "volume_flow", "1000"),
  u("kg/m2", "bmi", "1"),
  u("m2", "area", "1"),
  u("/min", "frequency", "1"),
  u("mg/kg", "mass_per_mass", "1"),
  u("g/kg", "mass_per_mass", "1000"),
  u("1", "dimensionless", "1"),
]) { UNITS[d.code] = d; }

function knownUnit(code: string): boolean { return Object.prototype.hasOwnProperty.call(UNITS, code); }

type UnitErr = { code: string; message: string };
function convertUnit(value: Rat, fromCode: string, toCode: string): Rat {
  if (fromCode === toCode) {
    if (!knownUnit(fromCode)) throw { code: "unknown_unit", message: `unknown UCUM code: ${JSON.stringify(fromCode)}` } as UnitErr;
    return value;
  }
  const src = UNITS[fromCode];
  if (!src) throw { code: "unknown_unit", message: `unknown UCUM code: ${JSON.stringify(fromCode)}` } as UnitErr;
  const dst = UNITS[toCode];
  if (!dst) throw { code: "unknown_unit", message: `unknown UCUM code: ${JSON.stringify(toCode)}` } as UnitErr;
  if (src.dimension !== dst.dimension) {
    throw { code: "unit_mismatch", message: `cannot convert ${JSON.stringify(fromCode)} (${src.dimension}) to ${JSON.stringify(toCode)} (${dst.dimension})` } as UnitErr;
  }
  return ratDiv(ratMul(value, src.factor), dst.factor);
}

// ---------------- rule computations ----------------
type Inputs = Record<string, any>; // Rat for decimal, boolean, string for enum
type RawOutputs = Record<string, Rat>;

function step(v: Rat): void { /* steps not needed for runner */ }

function computeRule(ruleId: string, v: Inputs): RawOutputs {
  switch (ruleId) {
    case "bmi": {
      const heightM = ratDiv(v["height_cm"], parseDec("100"));
      const bmi = ratDiv(v["weight_kg"], ratMul(heightM, heightM));
      return { bmi };
    }
    case "bsa_mosteller": {
      const bsa = sqrtRat(ratDiv(ratMul(v["height_cm"], v["weight_kg"]), parseDec("3600")));
      return { bsa };
    }
    case "cockcroft_gault": {
      const sexFactor = v["sex"] === "female" ? parseDec("0.85") : ONE;
      const numerator = ratMul(ratSub(parseDec("140"), v["age_years"]), v["weight_kg"]);
      const crcl = ratMul(ratDiv(numerator, ratMul(parseDec("72"), v["serum_creatinine"])), sexFactor);
      return { crcl };
    }
    case "egfr_ckd_epi_2021": {
      const female = v["sex"] === "female";
      const kappa = female ? parseDec("0.7") : parseDec("0.9");
      const alpha = female ? parseDec("-0.241") : parseDec("-0.302");
      const sexFactor = female ? parseDec("1.012") : ONE;
      const ratio = ratDiv(v["serum_creatinine"], kappa);
      const low = ratCmp(ratio, ONE) < 0 ? ratio : ONE;
      const high = ratCmp(ratio, ONE) > 0 ? ratio : ONE;
      const egfr = ratMul(
        ratMul(
          ratMul(
            ratMul(parseDec("142"), powerRat(low, alpha)),
            powerRat(high, parseDec("-1.2"))
          ),
          powerRat(parseDec("0.9938"), v["age_years"])
        ),
        sexFactor
      );
      return { egfr };
    }
    case "ideal_body_weight_devine": {
      const base = v["sex"] === "male" ? parseDec("50") : parseDec("45.5");
      const ibw = ratAdd(base, ratMul(parseDec("2.3"), ratSub(v["height_in"], parseDec("60"))));
      return { ibw };
    }
    case "anion_gap": {
      const gap = ratSub(v["sodium"], ratAdd(v["chloride"], v["bicarbonate"]));
      return { anion_gap: gap };
    }
    case "pao2_fio2_ratio": {
      const ratio = ratDiv(v["pao2"], v["fio2"]);
      return { pf_ratio: ratio };
    }
    case "qtc_bazett": {
      const rrS = ratDiv(parseDec("60"), v["heart_rate"]);
      const qtc = ratDiv(v["qt"], sqrtRat(rrS));
      return { qtc };
    }
    case "mean_arterial_pressure": {
      const map = ratAdd(v["dbp"], ratDiv(ratSub(v["sbp"], v["dbp"]), parseDec("3")));
      return { map };
    }
    case "cha2ds2_vasc": {
      const age = v["age_years"] as Rat;
      const agePoints = ratCmp(age, parseDec("75")) >= 0 ? parseDec("2") : (ratCmp(age, parseDec("65")) >= 0 ? ONE : ZERO);
      let score = agePoints;
      if (v["chf"]) score = ratAdd(score, ONE);
      if (v["hypertension"]) score = ratAdd(score, ONE);
      if (v["diabetes"]) score = ratAdd(score, ONE);
      if (v["stroke_tia_thromboembolism"]) score = ratAdd(score, parseDec("2"));
      if (v["vascular_disease"]) score = ratAdd(score, ONE);
      if (v["sex"] === "female") score = ratAdd(score, ONE);
      return { score };
    }
    case "wells_dvt": {
      const names = [
        "active_cancer",
        "paralysis_or_paresis_or_plaster_immobilization",
        "bedridden_ge_3_days_or_major_surgery_within_12_weeks",
        "localized_tenderness_deep_venous_system",
        "entire_leg_swollen",
        "calf_swelling_gt_3cm",
        "pitting_edema_confined_to_symptomatic_leg",
        "collateral_superficial_veins",
        "previously_documented_dvt",
      ];
      let score: Rat = ZERO;
      for (const n of names) if (v[n]) score = ratAdd(score, ONE);
      if (v["alternative_diagnosis_at_least_as_likely"]) score = ratSub(score, parseDec("2"));
      return { score };
    }
    case "vancomycin_loading_dose": {
      const uncapped = ratMul(parseDec("25"), v["weight_kg"]);
      const dose = ratCmp(uncapped, parseDec("3000")) < 0 ? uncapped : parseDec("3000");
      return { dose };
    }
    case "qtc_fridericia": {
      const rrS = ratDiv(parseDec("60"), v["heart_rate"]);
      const qtc = ratDiv(v["qt"], cbrtRat(rrS));
      return { qtc };
    }
    case "corrected_anion_gap": {
      const rawAg = ratSub(v["sodium"], ratAdd(v["chloride"], v["bicarbonate"]));
      const corrected = ratAdd(rawAg, ratMul(parseDec("2.5"), ratSub(parseDec("4.0"), v["albumin"])));
      return { corrected_anion_gap: corrected };
    }
    case "corrected_calcium": {
      const corrected = ratAdd(v["calcium"], ratMul(parseDec("0.8"), ratSub(parseDec("4.0"), v["albumin"])));
      return { corrected_calcium: corrected };
    }
    case "pediatric_mg_kg_dose": {
      const uncapped = ratMul(v["weight_kg"], v["dose_per_kg"]);
      const cap = v["max_single_dose"];
      const dose = ratCmp(uncapped, cap) < 0 ? uncapped : cap;
      return { dose };
    }
    default:
      throw new Error(`unknown rule: ${ruleId}`);
  }
}

function ruleValidate(ruleId: string, v: Inputs): [string, string][] {
  if (ruleId === "mean_arterial_pressure") {
    if (ratCmp(v["sbp"], v["dbp"]) <= 0) return [["out_of_domain", "sbp must be greater than dbp"]];
  }
  return [];
}

// ---------------- engine ----------------
type ManifestRule = {
  rule_id: string;
  rule_version: string;
  rule_digest: string;
  inputs: Array<{
    name: string; kind: string; unit?: string;
    minimum?: string; maximum?: string; quantum?: string; choices?: string[];
  }>;
  outputs: Array<{ name: string; unit: string; places: number; rounding: string }>;
};

type EvalResult = {
  status: "ok" | "invalid" | "error";
  reason_codes: string[];
  messages: string[];
  values: Inputs;
  rounded_outputs: Record<string, Rat>;
  expected_outputs: Array<{ name: string; value: string; unit: string }>;
  raw_outputs: Record<string, Rat>;
};

function dedupeSorted(xs: string[]): string[] { return Array.from(new Set(xs)).sort(); }

function parseInputs(rule: ManifestRule, rawInputs: unknown): { values: Inputs; errors: [string, string][] } {
  const errors: [string, string][] = [];
  if (!Array.isArray(rawInputs)) return { values: {}, errors: [["schema_invalid", "inputs must be an array"]] };
  const byName = new Map<string, any>();
  for (const item of rawInputs) {
    if (typeof item !== "object" || item === null || Array.isArray(item)) {
      errors.push(["schema_invalid", "each input must be an object"]);
      continue;
    }
    const name = (item as any).name;
    if (typeof name !== "string") {
      errors.push(["schema_invalid", "input name must be a string"]);
      continue;
    }
    if (byName.has(name)) {
      errors.push(["invalid_value", `duplicate input: ${name}`]);
      continue;
    }
    byName.set(name, item);
  }
  const knownNames = new Set(rule.inputs.map((i) => i.name));
  for (const name of Array.from(byName.keys()).sort()) {
    if (!knownNames.has(name)) errors.push(["unknown_input", `unknown input: ${name}`]);
  }
  const values: Inputs = {};
  for (const spec of rule.inputs) {
    const item = byName.get(spec.name);
    if (item === undefined) {
      errors.push(["missing_input", `missing input: ${spec.name}`]);
      continue;
    }
    const rawValue = item.value;
    const unit = item.unit;
    if (spec.kind === "decimal") {
      let value: Rat;
      try {
        if (typeof rawValue === "boolean" || rawValue === null || rawValue === undefined) throw new Error("bad");
        if (typeof rawValue === "number") {
          // match python: float accepted by parse_decimal? Python rejects bool, accepts int/str; float is not int but Decimal(str(float)) in our code? 
          // Python parse_decimal: bool -> error, int -> Decimal(int), str -> Decimal(str), else error. Float not accepted.
          throw new Error("unsupported decimal value type: number");
        }
        if (typeof rawValue !== "string") throw new Error(`unsupported decimal value type: ${typeof rawValue}`);
        value = parseDec(rawValue);
      } catch (e: any) {
        errors.push(["invalid_value", `input ${spec.name}: ${e?.message ?? e}`]);
        continue;
      }
      if (unit === undefined || unit === null || unit === "") {
        errors.push(["missing_unit", `input ${spec.name} requires UCUM unit ${JSON.stringify(spec.unit)}`]);
        continue;
      }
      if (typeof unit !== "string") {
        errors.push(["unit_mismatch", `input ${spec.name}: unit must be a string`]);
        continue;
      }
      if (!knownUnit(unit)) {
        errors.push(["unknown_unit", `input ${spec.name}: unknown UCUM code ${JSON.stringify(unit)}`]);
        continue;
      }
      try {
        value = convertUnit(value, unit, spec.unit!);
      } catch (e: any) {
        errors.push([e.code ?? "unit_mismatch", `input ${spec.name}: ${e.message ?? e}`]);
        continue;
      }
      if (spec.minimum !== undefined && ratCmp(value, parseDec(spec.minimum)) < 0) {
        errors.push(["out_of_domain", `input ${spec.name}=${ratToString(value)} is below minimum ${spec.minimum}`]);
        continue;
      }
      if (spec.maximum !== undefined && ratCmp(value, parseDec(spec.maximum)) > 0) {
        errors.push(["out_of_domain", `input ${spec.name}=${ratToString(value)} is above maximum ${spec.maximum}`]);
        continue;
      }
      values[spec.name] = value;
    } else if (spec.kind === "bool") {
      if (typeof rawValue !== "boolean") {
        errors.push(["invalid_value", `input ${spec.name} must be a boolean`]);
        continue;
      }
      if (unit !== undefined && unit !== null) {
        errors.push(["unit_mismatch", `input ${spec.name}: boolean input takes no unit`]);
        continue;
      }
      values[spec.name] = rawValue;
    } else if (spec.kind === "enum") {
      const choices = spec.choices ?? [];
      if (typeof rawValue !== "string" || !choices.includes(rawValue)) {
        errors.push(["invalid_value", `input ${spec.name} must be one of ${choices.join(", ")}`]);
        continue;
      }
      if (unit !== undefined && unit !== null) {
        errors.push(["unit_mismatch", `input ${spec.name}: enum input takes no unit`]);
        continue;
      }
      values[spec.name] = rawValue;
    } else {
      errors.push(["internal_error", `unsupported input kind ${JSON.stringify(spec.kind)}`]);
    }
  }
  if (errors.length === 0) {
    for (const [code, msg] of ruleValidate(rule.rule_id, values)) errors.push([code, msg]);
  }
  return { values, errors };
}

function evaluateRule(rule: ManifestRule | undefined, ruleId: string, rawInputs: unknown): EvalResult {
  if (!rule) {
    return { status: "error", reason_codes: ["unknown_rule"], messages: [`unknown rule: ${ruleId}`], values: {}, rounded_outputs: {}, expected_outputs: [], raw_outputs: {} };
  }
  const { values, errors } = parseInputs(rule, rawInputs);
  if (errors.length > 0) {
    return {
      status: "invalid",
      reason_codes: dedupeSorted(errors.map((e) => e[0])),
      messages: errors.map((e) => e[1]),
      values,
      rounded_outputs: {},
      expected_outputs: [],
      raw_outputs: {},
    };
  }
  let rawOutputs: RawOutputs;
  try {
    rawOutputs = computeRule(rule.rule_id, values);
  } catch (e: any) {
    return { status: "error", reason_codes: ["internal_error"], messages: [`rule computation failed: ${e?.message ?? e}`], values, rounded_outputs: {}, expected_outputs: [], raw_outputs: {} };
  }
  const rounded_outputs: Record<string, Rat> = {};
  const expected_outputs: Array<{ name: string; value: string; unit: string }> = [];
  for (const spec of rule.outputs) {
    const raw = rawOutputs[spec.name];
    if (raw === undefined) throw new Error(`missing raw output ${spec.name}`);
    const rounded = roundDecimal(raw, spec.places, spec.rounding);
    rounded_outputs[spec.name] = rounded;
    expected_outputs.push({ name: spec.name, value: ratToFixed(rounded, spec.places), unit: spec.unit });
  }
  return { status: "ok", reason_codes: [], messages: [], values, rounded_outputs, expected_outputs, raw_outputs: rawOutputs };
}

function parseCandidateDecimal(value: unknown): Rat {
  if (typeof value === "boolean" || value === null || value === undefined) throw new Error("candidate value must be numeric");
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new Error("non-finite candidate value");
    // match Python: Decimal(str(value))
    const s = Object.is(value, -0) ? "0" : String(value);
    // String(number) can produce scientific notation for very large/small; but unlikely here.
    // Python's Decimal(str(float)) accepts '1e-7' style? Decimal('1e-7') works in Python.
    // Our parseDec doesn't support scientific notation. Handle it.
    return parseDecScientific(s);
  }
  if (typeof value === "string") return parseDecScientific(value);
  // int-like? no other types
  return parseDecScientific(String(value));
}

function parseDecScientific(s: string): Rat {
  const t = s.trim();
  if (t === "" || t === "NaN" || t === "Infinity" || t === "-Infinity" || t === "+Infinity") throw new Error("invalid decimal");
  const m = t.match(/^([+-])?(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/);
  if (!m) {
    // try plain parseDec
    return parseDec(t);
  }
  const sign = m[1] === "-" ? -1n : 1n;
  const intp = m[2] ?? "0";
  const frac = m[3] ?? "";
  const exp = m[4] ? parseInt(m[4], 10) : 0;
  const digits = intp + frac;
  const scale = frac.length - exp; // power of 10 in denominator
  let n = sign * BigInt(digits);
  if (scale >= 0) {
    return rat(n, 10n ** BigInt(scale));
  } else {
    return rat(n * (10n ** BigInt(-scale)), 1n);
  }
}

function candidateOutputs(candidate: unknown): Array<Record<string, unknown>> {
  if (typeof candidate === "object" && candidate !== null && !Array.isArray(candidate)) {
    const outs = (candidate as any).outputs;
    if (Array.isArray(outs)) return outs.filter((o) => typeof o === "object" && o !== null && !Array.isArray(o));
  }
  return [];
}

function compareOutputs(evalResult: EvalResult, rule: ManifestRule, candidate: unknown): { codes: string[]; messages: string[] } {
  const outputs = candidateOutputs(candidate);
  const byName = new Map<string, Record<string, unknown>>();
  for (const item of outputs) {
    const name = item.name;
    if (typeof name === "string" && !byName.has(name)) byName.set(name, item);
  }
  const codes: string[] = [];
  const messages: string[] = [];
  for (const spec of rule.outputs) {
    const expected = evalResult.rounded_outputs[spec.name];
    const raw = evalResult.raw_outputs[spec.name];
    const item = byName.get(spec.name);
    if (!item) {
      codes.push("missing_output");
      messages.push(`candidate is missing output ${JSON.stringify(spec.name)}`);
      continue;
    }
    const unit = item.unit;
    if (unit === undefined || unit === null || unit === "") {
      codes.push("missing_unit");
      messages.push(`candidate output ${JSON.stringify(spec.name)} is missing a unit (expected ${JSON.stringify(spec.unit)})`);
      continue;
    }
    if (typeof unit !== "string" || !knownUnit(unit)) {
      codes.push("unknown_unit");
      messages.push(`candidate output ${JSON.stringify(spec.name)} has unknown UCUM unit ${JSON.stringify(unit)}`);
      continue;
    }
    let candValue: Rat;
    try {
      candValue = parseCandidateDecimal(item.value);
    } catch (e: any) {
      codes.push("invalid_value");
      messages.push(`candidate output ${JSON.stringify(spec.name)}: ${e?.message ?? e}`);
      continue;
    }
    let converted: Rat;
    try {
      converted = convertUnit(candValue, unit, spec.unit);
    } catch (e: any) {
      codes.push(e.code ?? "unit_mismatch");
      messages.push(`candidate output ${JSON.stringify(spec.name)}: ${e.message ?? e}`);
      continue;
    }
    if (ratCmp(converted, expected) === 0) continue;
    // precision mismatch?
    const candPlaces = ratScaleOf(candValue);
    const rawAtCandScale = roundDecimal(raw, candPlaces, spec.rounding);
    const candAtScale = roundDecimal(converted, candPlaces, spec.rounding);
    if (ratCmp(candAtScale, rawAtCandScale) === 0) {
      codes.push("precision_mismatch");
      messages.push(
        `candidate output ${JSON.stringify(spec.name)}=${ratToString(candValue)} matches the unrounded value at ` +
        `${candPlaces} places; expected ${ratToFixed(expected, spec.places)} at ${spec.places} places`
      );
    } else {
      codes.push("value_mismatch");
      messages.push(
        `candidate output ${JSON.stringify(spec.name)}=${ratToString(candValue)} does not equal expected ` +
        `${ratToFixed(expected, spec.places)} ${spec.unit}`
      );
    }
  }
  return { codes: dedupeSorted(codes), messages };
}

// ---------------- verify + replay ----------------
type Verdict = { status: string; reason_codes: string[]; outputs?: any; expected?: any; witness?: any };

function canonicalInputs(rawInputs: unknown): any[] {
  if (!Array.isArray(rawInputs)) return [];
  return rawInputs
    .slice()
    .sort((a: any, b: any) => String(a?.name ?? "").localeCompare(String(b?.name ?? "")))
    .map((item: any) => {
      const entry: any = { name: item?.name, value: item?.value };
      if (item && Object.prototype.hasOwnProperty.call(item, "unit") && item.unit !== undefined && item.unit !== null) {
        entry.unit = item.unit;
      }
      return entry;
    });
}

function verifyCase(rule: ManifestRule | undefined, ruleId: string, caseObj: any): { status: string; reason_codes: string[]; expected_outputs?: any[]; witness?: any } {
  const rawInputs = caseObj?.inputs;
  const evalResult = evaluateRule(rule, ruleId, rawInputs);

  if (evalResult.status === "error") {
    return { status: "error", reason_codes: evalResult.reason_codes };
  }
  if (evalResult.status === "invalid") {
    const reason_codes = evalResult.reason_codes;
    // build invalid_input witness
    const inputs = canonicalInputs(rawInputs);
    const payload: any = {
      v: SCHEMA_VERSION,
      r: rule!.rule_id,
      d: rule!.rule_digest,
      i: inputs,
      s: typeof caseObj?.seed === "number" && Number.isInteger(caseObj.seed) ? caseObj.seed : 0,
      k: "invalid_input",
      rc: reason_codes,
    };
    const witness = {
      schema_version: SCHEMA_VERSION,
      kind: "invalid_input",
      rule_id: rule!.rule_id,
      rule_digest: rule!.rule_digest,
      inputs,
      reason_codes,
      seed: payload.s,
      replay_token: encodeToken(payload),
    };
    return { status: "invalid", reason_codes, witness };
  }

  // compare candidate
  const candidate = caseObj?.candidate ?? { outputs: [] };
  const { codes, messages } = compareOutputs(evalResult, rule!, candidate);
  if (codes.length === 0) {
    return { status: "pass", reason_codes: ["value_match"], expected_outputs: evalResult.expected_outputs };
  }
  const inputs = canonicalInputs(rawInputs);
  const candOuts = candidateOutputs(candidate);
  const payload: any = {
    v: SCHEMA_VERSION,
    r: rule!.rule_id,
    d: rule!.rule_digest,
    i: inputs,
    s: typeof caseObj?.seed === "number" && Number.isInteger(caseObj.seed) ? caseObj.seed : 0,
    k: "mismatch",
    e: evalResult.expected_outputs,
    c: candOuts,
    rc: codes,
  };
  const witness = {
    schema_version: SCHEMA_VERSION,
    kind: "mismatch",
    rule_id: rule!.rule_id,
    rule_digest: rule!.rule_digest,
    inputs,
    expected: evalResult.expected_outputs,
    candidate: candOuts,
    reason_codes: codes,
    seed: payload.s,
    replay_token: encodeToken(payload),
  };
  return { status: "fail", reason_codes: codes, expected_outputs: evalResult.expected_outputs, witness };
}

function encodeToken(payload: any): string {
  const raw = Buffer.from(canonicalJson(payload as Json), "utf8");
  const token = raw.toString("base64url").replace(/=+$/g, "");
  return REPLAY_PREFIX + token;
}

function decodeToken(token: string): any {
  if (typeof token !== "string" || !token.startsWith(REPLAY_PREFIX)) throw new Error("not a cce1 replay token");
  const body = token.slice(REPLAY_PREFIX.length);
  const raw = Buffer.from(body, "base64url");
  const payload = JSON.parse(raw.toString("utf8"));
  if (typeof payload !== "object" || payload === null || payload.v !== SCHEMA_VERSION) throw new Error("unsupported replay token payload");
  return payload;
}

function replayToken(token: string, manifestById: Map<string, ManifestRule>): any {
  let payload: any;
  try {
    payload = decodeToken(token);
  } catch (e: any) {
    return { status: "error", reason_codes: ["invalid_value"], explanation: String(e?.message ?? e) };
  }
  const ruleId = payload.r;
  const rule = typeof ruleId === "string" ? manifestById.get(ruleId) : undefined;
  if (!rule) return { status: "error", reason_codes: ["unknown_rule"], explanation: `unknown rule: ${ruleId}` };
  const expectedDigest = payload.d;
  if (expectedDigest !== undefined && expectedDigest !== null && expectedDigest !== rule.rule_digest) {
    return { status: "error", reason_codes: ["rule_version_mismatch"], explanation: "replay token was produced for a different rule specification", rule_id: rule.rule_id, rule_digest: rule.rule_digest };
  }
  const kind = payload.k;
  const inputs = payload.i ?? [];
  const seed = payload.s ?? 0;
  if (kind === "mismatch" || kind === "invalid_input") {
    const caseObj: any = { schema_version: SCHEMA_VERSION, case_id: "replay", rule_id: rule.rule_id, inputs, seed };
    if (kind === "mismatch") {
      caseObj.candidate = { schema_version: SCHEMA_VERSION, candidate_id: "replay", rule_id: rule.rule_id, outputs: payload.c ?? [] };
    }
    const res = verifyCase(rule, rule.rule_id, caseObj);
    // mimic python: build_record returns { verdict: {status,...}, ... }
    return { verdict: { status: res.status, reason_codes: res.reason_codes } };
  }
  if (kind === "invariant_violation") {
    // Not needed for current vectors but keep basic shape.
    return { status: "error", reason_codes: ["schema_invalid"], explanation: "invariant replay not implemented in TS runner" };
  }
  return { status: "error", reason_codes: ["schema_invalid"], explanation: `unknown witness kind: ${kind}` };
}

// ---------------- vector runner ----------------
function outputsToMap(outputs: any): Map<string, [string, string]> {
  const m = new Map<string, [string, string]>();
  if (!Array.isArray(outputs)) return m;
  for (const o of outputs) {
    if (typeof o === "object" && o !== null && typeof o.name === "string") {
      m.set(o.name, [String(o.value), String(o.unit)]);
    }
  }
  return m;
}

function mapsEqual(a: Map<string, [string, string]>, b: Map<string, [string, string]>): boolean {
  if (a.size !== b.size) return false;
  for (const [k, v] of a) {
    const bv = b.get(k);
    if (!bv || bv[0] !== v[0] || bv[1] !== v[1]) return false;
  }
  return true;
}

function runCase(rule: ManifestRule, caseObj: any): any {
  const inputs = caseObj.inputs;
  const candidate = caseObj.candidate;
  const caseId = caseObj.case_id ?? "";
  if (candidate === undefined || candidate === null) {
    const evalResult = evaluateRule(rule, rule.rule_id, inputs);
    if (evalResult.status === "ok") {
      return { case_id: caseId, status: "computed", reason_codes: ["value_match"], outputs: evalResult.expected_outputs, witness: null };
    }
    const status = evalResult.status === "invalid" ? "invalid" : "error";
    return { case_id: caseId, status, reason_codes: evalResult.reason_codes, outputs: null, witness: null };
  }
  // verify path
  const caseForVerify = { ...caseObj, rule_id: rule.rule_id, seed: caseObj.seed ?? 0 };
  const res = verifyCase(rule, rule.rule_id, caseForVerify);
  // verify returns expected_outputs on pass/fail; on invalid it has no expected
  return { case_id: caseId, status: res.status, reason_codes: res.reason_codes, outputs: res.expected_outputs ?? null, witness: res.witness ?? null };
}

function compareCase(caseObj: any, result: any, manifestById: Map<string, ManifestRule>): string[] {
  const problems: string[] = [];
  const expect = caseObj.expect ?? {};
  if (result.status !== expect.status) {
    problems.push(`status: got ${JSON.stringify(result.status)}, want ${JSON.stringify(expect.status)}`);
  }
  const wantCodes: string[] = Array.isArray(expect.reason_codes) ? dedupeSorted(expect.reason_codes.map(String)) : [];
  const gotCodes: string[] = dedupeSorted((result.reason_codes ?? []).map(String));
  if (wantCodes.length > 0 && (gotCodes.length !== wantCodes.length || gotCodes.some((c, i) => c !== wantCodes[i]))) {
    problems.push(`reason_codes: got ${JSON.stringify(gotCodes)}, want ${JSON.stringify(wantCodes)}`);
  }
  if (Object.prototype.hasOwnProperty.call(expect, "outputs")) {
    const wantOutputs = outputsToMap(expect.outputs);
    const gotOutputs = outputsToMap(result.outputs);
    if (!mapsEqual(gotOutputs, wantOutputs)) {
      const fmt = (m: Map<string, [string, string]>) => {
        const o: any = {};
        for (const [k, v] of Array.from(m.entries()).sort((a,b)=>a[0].localeCompare(b[0]))) o[k] = v;
        return JSON.stringify(o);
      };
      problems.push(`outputs: got ${fmt(gotOutputs)}, want ${fmt(wantOutputs)}`);
    }
  }
  const wantWitnessKind = expect.witness_kind;
  const witness = result.witness;
  if (wantWitnessKind) {
    if (!witness) {
      problems.push(`witness: expected kind ${JSON.stringify(wantWitnessKind)}, got none`);
    } else if (witness.kind !== wantWitnessKind) {
      problems.push(`witness: got kind ${JSON.stringify(witness.kind)}, want ${JSON.stringify(wantWitnessKind)}`);
    } else {
      const token = witness.replay_token;
      if (typeof token !== "string") {
        problems.push("witness: missing replay_token");
      } else {
        const replayed = replayToken(token, manifestById);
        const replayedStatus = (replayed && typeof replayed === "object" && replayed.verdict && typeof replayed.verdict === "object")
          ? replayed.verdict.status
          : replayed?.status;
        if (replayedStatus !== result.status) {
          problems.push(`witness replay: got status ${JSON.stringify(replayedStatus)}, want ${JSON.stringify(result.status)}`);
        }
      }
    }
  } else if (witness && (expect.status === "computed" || expect.status === "pass")) {
    problems.push(`unexpected witness of kind ${JSON.stringify(witness.kind)}`);
  }
  return problems;
}

function loadJson(p: string): any {
  return JSON.parse(readFileSync(p, "utf8"));
}

function parseArgs(argv: string[]) {
  const args = { dir: "", manifest: "", json: false };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--json") args.json = true;
    else if (a === "--dir") { args.dir = argv[++i] ?? ""; }
    else if (a.startsWith("--dir=")) args.dir = a.slice("--dir=".length);
    else if (a === "--manifest") { args.manifest = argv[++i] ?? ""; }
    else if (a.startsWith("--manifest=")) args.manifest = a.slice("--manifest=".length);
    else if (a === "--help" || a === "-h") {
      console.log("Usage: node scripts/run_vectors.ts [--dir vectors] [--manifest rules/manifest.json] [--json]");
      process.exit(0);
    } else {
      die(`unknown arg: ${a}`);
    }
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv);
  const repoRoot = resolve(join(import.meta.dirname ?? __dirname, ".."));
  const vectorsDir = resolve(args.dir || join(repoRoot, "vectors"));
  const manifestPath = resolve(args.manifest || join(repoRoot, "rules", "manifest.json"));

  const manifest = loadJson(manifestPath);
  const rules: ManifestRule[] = Array.isArray(manifest?.rules) ? manifest.rules : [];
  const manifestById = new Map<string, ManifestRule>();
  const digestFailures: string[] = [];

  for (const r of rules) {
    if (!r || typeof r !== "object" || typeof r.rule_id !== "string") continue;
    manifestById.set(r.rule_id, r);
    // Reproduce rule digest from the rule spec (manifest entry without rule_digest).
    const spec: any = {};
    for (const k of Object.keys(r).sort()) {
      if (k === "rule_digest") continue;
      spec[k] = (r as any)[k];
    }
    const recomputed = digestObj(spec as Json);
    if (recomputed !== r.rule_digest) {
      digestFailures.push(`${r.rule_id}: manifest digest mismatch (recomputed ${recomputed}, manifest ${r.rule_digest})`);
    }
  }

  // load suites
  let suiteFiles: string[] = [];
  try {
    suiteFiles = readdirSync(vectorsDir).filter((f) => f.endsWith(".json") && !f.startsWith(".")).sort();
  } catch (e: any) {
    console.error(`vectors directory not found: ${vectorsDir}`);
    process.exit(3);
  }
  const suites: Array<{ file: string; suite: any }> = [];
  for (const f of suiteFiles) {
    try {
      const suite = loadJson(join(vectorsDir, f));
      if (suite && typeof suite === "object" && "rule_id" in suite && "cases" in suite) {
        suites.push({ file: f, suite });
      }
    } catch {
      // skip non-suite json files (mirrors Python runner)
    }
  }

  const results: any[] = [];
  let totalCases = 0;
  let totalFailures = 0;

  // report digest reproduction issues as a synthetic check
  if (digestFailures.length > 0) {
    results.push({ file: "rules/manifest.json", rule_id: null, cases: rules.length, failures: digestFailures.map((p) => ({ case_id: null, problems: [p] })) });
    totalFailures += digestFailures.length;
  }

  for (const { file, suite } of suites) {
    const ruleId = suite.rule_id;
    const rule = manifestById.get(ruleId);
    const failures: Array<{ case_id: any; problems: string[] }> = [];

    if (!rule) {
      failures.push({ case_id: null, problems: [`unknown rule: ${ruleId}`] });
    } else {
      if (suite.rule_digest && suite.rule_digest !== rule.rule_digest) {
        failures.push({ case_id: null, problems: ["rule_digest in vector suite does not match the current rule specification; regenerate vectors"] });
      }
      if (suite.rule_version && suite.rule_version !== rule.rule_version) {
        failures.push({ case_id: null, problems: [`rule_version in vector suite is ${JSON.stringify(suite.rule_version)}, current is ${JSON.stringify(rule.rule_version)}`] });
      }
      if (suite.schema_version && suite.schema_version !== SCHEMA_VERSION) {
        failures.push({ case_id: null, problems: [`schema_version in vector suite is ${JSON.stringify(suite.schema_version)}`] });
      }

      const cases = Array.isArray(suite.cases) ? suite.cases : [];
      for (const c of cases) {
        const r = runCase(rule, c);
        const problems = compareCase(c, r, manifestById);
        if (problems.length > 0) failures.push({ case_id: c?.case_id ?? null, problems });
      }
      totalCases += cases.length;
    }

    totalFailures += failures.length;
    results.push({ file, rule_id: ruleId, cases: Array.isArray(suite.cases) ? suite.cases.length : 0, failures });
  }

  const out = {
    status: totalFailures === 0 && suites.length > 0 ? "pass" : "fail",
    suites: suites.length,
    cases: totalCases,
    failures: totalFailures,
    results,
  };

  if (args.json) {
    console.log(JSON.stringify(out, null, 2));
  } else {
    console.log(`status: ${out.status}`);
    console.log(`suites: ${out.suites} cases: ${out.cases} failures: ${out.failures}`);
    for (const suite of results) {
      const mark = suite.failures.length === 0 ? "ok" : "FAIL";
      console.log(`  [${mark}] ${suite.file}: ${suite.cases} cases`);
      for (const failure of suite.failures) {
        console.log(`    - ${failure.case_id ?? "(suite)"}: ${failure.problems.join("; ")}`);
      }
    }
  }
  process.exit(out.status === "pass" ? 0 : 1);
}

main();
