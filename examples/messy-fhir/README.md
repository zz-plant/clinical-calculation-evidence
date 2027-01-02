# Failing closed on messy and incomplete FHIR R4 feeds

Real EHR feeds frequently omit required labs, return preliminary results, or carry conflicting units for the same observation. `examples/messy-fhir/run.py` runs three synthetic cases through CCE's MCP tools (`cce_extract_fhir` and `cce_verify`):

1. **Preliminary serum creatinine (`LOINC:2160-0`)** — skipped as `non_final_status`, returning `status: "incomplete"` and `missing_inputs: ["serum_creatinine"]`.
2. **Conflicting patient weights (`44 [lb_av]` and `44 kg` at the same timestamp)** — flagged as `status: "conflict"` with both conflicting observations listed, rather than silently picking the last array entry.
3. **Dropped unit on a valid `[lb_av]` weight (`660 mg` proposed vs `299 mg` expected)** — `cce_verify` returns `fail` with `value_mismatch` and a `cce1_` replay token.

Run from the CCE repository root:

```sh
.venv/bin/python examples/messy-fhir/run.py
```

Synthetic data only. Rules await clinician review; not medical advice or clinical decision support.
