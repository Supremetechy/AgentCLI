# AgentCLI
Evidence-driven application-to-CLI compiler. Prototype supports local OpenAPI 3 JSON with inline path/query parameters and JSON request bodies. HTML inspection inventories controls but does not infer executable behavior.

```sh
pip install .
agentcli convert examples/tasks.json --output tasks.py
python tasks.py --help
python tasks.py --base-url https://example.com createtask --body '{}'
```
Mutations default to dry run; use `--apply` before the subcommand to execute. Use only authorized endpoints. Bearer credentials are read from AGENTCLI_TOKEN. Redirects disabled; HTTPS required except loopback. No automatic discovery, OAuth, schema validation, reference resolution, desktop automation, or AI inference yet. Parameter values are strings; complex serialization unsupported. Inspect generated code and manifest before execution. API spec is untrusted data. Remote CI and independent review pending.
