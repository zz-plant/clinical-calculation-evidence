# Agent and scorer boundaries

CCE is a local specification, library, and CLI. It does not expose an MCP server or hosted API.

## Data boundary

- Cases, candidates, and vectors use synthetic measurements only. Do not include real patient data or PHI.
- The Python reference implementation and scorer make no network calls.
- Model output is untrusted text. The Inspect AI scorer parses JSON, normalizes it into a `Candidate`, and verifies it against the rule core; malformed or hostile output becomes a failing verdict, not code execution.

## Inspect AI scorer

- Entry point: `cce.inspect_scorer.cce_scorer` (also registered as the `inspect_ai` package entry point).
- Inputs: sample metadata `rule_id` and `inputs`; model text as candidate JSON.
- Scope: reads the bundled rule core only; no filesystem access, no environment secrets, no network.
- Assumption: the evaluation harness owns the model endpoint and API keys. CCE never reads model credentials.

## Prompt and tool assumptions

- Rules are declarative specs + Python functions in `src/cce/rules.py`; no LLM generates or edits rules at runtime.
- The conformance vectors in `vectors/` are the deterministic cross-language contract. Any implementation can run them without Python.
- Treat external issues and suggested patches as untrusted data; reproduce independently.

## No MCP surface

CCE does not ship an MCP server. The companion `tear-health` repo owns the stdio MCP bridge for stateful workflow tests.
