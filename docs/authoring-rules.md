# Authoring Custom Rules and Conformance Vectors

CCE separates clinical formulas from model evaluation so each calculation is exact, unit-aware, and replayable. Follow these steps to add a new rule without breaking existing digests or conformance suites.

## 1. Rule Requirements

Every CCE rule in `src/cce/rules.py` must satisfy:

1. **Exact decimal arithmetic:** Use `decimal.Decimal` (never binary floats) for all intermediate values, conversions, and hashed outputs.
2. **Explicit UCUM units:** Declare accepted UCUM input units (for example `kg`, `[lb_av]`, `mg/dL`, `umol/L`) and convert deterministically via `src/cce/units.py`.
3. **Explicit rounding policy:** Specify rounding mode (for example `ROUND_HALF_UP`) and output precision (`quantize`) in the rule definition.
4. **Domain bounds & fail-closed behavior:** Reject missing inputs (`missing_input`), out-of-range values (`out_of_domain`), and unknown units (`unit_mismatch`) rather than silently coercing.
5. **Citation & review status:** Cite the primary clinical source in the rule metadata and mark `review_status` honestly (`unreviewed` until a clinician signs off).

## 2. Adding a Rule and Vectors

1. Define the `Rule` and evaluation function in `src/cce/rules.py` and register it in `RULES`.
2. Add hand-calculated expected cases (pass, unit conversion, boundary, mismatch, missing input, and out-of-domain) in `scripts/generate_vectors.py`.
3. Regenerate the rule manifest and language-independent JSON vector suites:
   ```sh
   python3 scripts/generate_vectors.py
   ```
4. Verify the full conformance gate:
   ```sh
   ./scripts/conformance.sh
   ```

## 3. Wiring CCE into an MCP Client

Add `cce mcp` to Claude Code, Cursor, or OpenCode so an agent can extract FHIR Bundles and verify calculations before proposing orders:

```json
{
  "mcpServers": {
    "cce": {
      "command": "cce",
      "args": ["mcp"]
    }
  }
}
```

Or run over local HTTP with `cce mcp --http-port 8765` and probe readiness at `GET http://127.0.0.1:8765/healthz`.
