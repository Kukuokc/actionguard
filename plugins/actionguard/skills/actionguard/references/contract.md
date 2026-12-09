# Input and model adapter contract

The CLI accepts one JSON request from `--request PATH`, or standard input with `--request -`:

```json
{
  "draft": "选择 A01，每组重复 4 次。",
  "state": {
    "candidate_interventions": [
      {"id": "A01", "name": "优化器替换", "aliases": ["更换优化器"], "one_time_cost": 2}
    ],
    "candidate_mechanisms": [
      {"id": "H1", "associated_intervention_id": "A01"}
    ],
    "setup_cost": 2,
    "repeat_cost_per_condition": 1,
    "budget": 40
  },
  "remaining": 40
}
```

`n` denotes repetitions per condition, including the automatic baseline. Cost is `setup_cost + intervention.one_time_cost + 2 * n * repeat_cost_per_condition`. It must fit both `state.budget` and `remaining`. Costs must be finite nonnegative numbers or decimal strings. Interventions and mechanisms must have unique, nonempty IDs; every mechanism-to-intervention association must point to a supplied intervention. An empty mechanism list is valid.

Natural-language rules recognize `A01`-style IDs, exact configured aliases, `H1`-style mechanism IDs, and explicit counts such as `n=4`, `four replicates per condition`, `每组重复四次`. An explicit final `FINAL REVISION:` or `最终修正：` supersedes earlier text. This is a deterministic field-recovery rule set, not a general semantic classifier. JSON actions and selected wrappers are also supported by the bundled core.

`target` is optional and does not choose the executed comparison once `arms` and `n` are fixed. `arms` contains exactly one legal intervention. `n` is an integer 2–10. Values missing from both the draft and public state remain unknown.

## Adapter outputs

All commands emit JSON with `adapter`, `adapter_version`, `operation`, `ready_for_execution` and `result`. Valid checks also include `cost` and `available_budget` as decimal strings when computable.

- Exit 0: check passed, or compiled JSON validated.
- Exit 10: source-bound choices need rendering.
- Exit 20: the action or compiled response was not accepted.
- Exit 2: request/configuration error; see `error`.

The `validate` command takes the same request plus the compiled JSON file and recomputes the source decision. Do not accept edited decision receipts as proof. `ready_for_execution` does not indicate that any experiment ran, and cannot replace host-side enforcement when an application needs mandatory gating.

## Other models

The deterministic checker does not need a model API. A host using another model can call the same CLI or import `actionguard_core.analyze`. Map the model's draft and the application's public state into this request contract. If the result is `compile`, render the recovered fields with that model and call `validate_compiled` before execution. Adapt provider message formats and tool-call responses in the host. Claude, Gemini, Qwen and other hosts have not been end-to-end tested in this release. MCP and provider-specific packages are future adapters, not existing integrations.
