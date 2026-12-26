# Examples

| File | What it shows |
| --- | --- |
| [`case_bmi.json`](case_bmi.json) | A CCE case: rule id, UCUM inputs, seed, metadata |
| [`candidate_bmi_ok.json`](candidate_bmi_ok.json) | A passing candidate |
| [`candidate_bmi_wrong.json`](candidate_bmi_wrong.json) | A failing candidate |
| [`record_bmi_ok.json`](record_bmi_ok.json) | Full passing record with provenance |
| [`record_bmi_wrong.json`](record_bmi_wrong.json) | Full failing record with a replayable mismatch witness |
| [`fhir_provenance.json`](fhir_provenance.json) | FHIR R4 `Provenance` mapping of the failing record |
| [`w3c_prov.json`](w3c_prov.json) | W3C PROV-JSON mapping of the failing record |

Regenerate with:

```sh
cce verify --case examples/case_bmi.json --candidate examples/candidate_bmi_ok.json \
  --recorded 2026-12-26T00:00:00Z --out examples/record_bmi_ok.json
cce verify --case examples/case_bmi.json --candidate examples/candidate_bmi_wrong.json \
  --recorded 2026-12-26T00:00:00Z --out examples/record_bmi_wrong.json
cce provenance --record examples/record_bmi_wrong.json --format fhir \
  --recorded 2026-12-26T00:00:00Z > examples/fhir_provenance.json
cce provenance --record examples/record_bmi_wrong.json --format prov \
  --recorded 2026-12-26T00:00:00Z > examples/w3c_prov.json
```

The failing record's `witness.replay_token` can be replayed with `cce replay TOKEN`; the `recorded_at` timestamp is metadata outside the hashed verdict.
