# Experimental reference interface (round 3)

`evaluator.experimental_reference` provides a comparison interface independent
of task release readiness. It can compare a numerical 参考基准 candidate with an
applicable experimental reference without an Agent run. This does not promote
the candidate to `gold_validated` or freeze a contract.

```powershell
python -m evaluator.experimental_reference --root . --reference reference.json --prediction gold_series.json --contract comparison.json --comparison-kind gold_vs_experiment --output comparison_result.json
```

The other explicit comparison kinds are `agent_vs_gold` and
`agent_vs_experiment`. `agent_vs_gold` requires R0. Experimental comparisons
require R1, R2 or R3. History defaults remain compatible with existing R0
metric callers; the standalone experimental interface defaults to R1 for
histories and R2 for published observation tables. Explicit `data_tier` is
recommended for all new references. R3 cannot be relabelled R1 while retaining
digitization metadata.

Inputs are JSON/YAML metadata objects. A history may contain `path` pointing
to a CSV relative to `--root`, or inline SI `time_s` and `overpressure_pa` for
numerical predictions. CSV supports `time_s,overpressure_pa,sensor_id` and
`time,pressure,time_unit,pressure_unit,sensor_id`; the latter requires row units
`s,Pa`. When both formats occur, values must agree exactly. This loader never
converts absolute pressure to overpressure, changes pressure orientation, or
fits a time shift. The existing metric comparability checks require identical
condition, coordinate system, sensor identity, position, sampling kind, normal,
and pressure definition, with SI units. Table observations continue to support
only explicitly supplied peak, arrival and impulse quantities and definitions.

Every R3 reference must declare `data_tier: R3`, identify its actual CSV `path`,
and contain `digitization` with the following proof records:

| Field | Formal comparison requirement |
|---|---|
| `quality_status` | `high_confidence` or `moderate_confidence` |
| `review` | `status: approved`, named reviewer, hashed review files, `reviewed_curve_sha256` matching the CSV |
| `provenance` | Hashed files with roles `source_image`, `calibration`, `picked_points`, `digitized_csv` |
| `overlay` | `{path, sha256}` for the review overlay |
| `physical_match` | `status: verified`, matching `condition_id` and `sensor_id`, hashed `evidence` |
| `time_basis`, `pressure_basis` | `status: verified`, nonempty `definition`, hashed `evidence` |
| `uncertainty` | `status: within_predeclared_limits`; finite nonnegative `pressure_abs_pa` and `time_abs_s` no larger than `maximum_pressure_abs_pa` and `maximum_time_abs_s`; hashed `limits_evidence` |
| `excluded_intervals_s` | Optional unobserved intervals; no comparison or impulse window may cross them |

All hash records use `{path, sha256}`, with paths relative to `--root`.
Provenance records additionally use `role`. The CSV hash must bind the actual
reference path. Inline samples must agree with its contents. For R3 scalar
tables, the hashed CSV supplies `sensor_id,quantity,value,unit`; these rows
must match the declared `observations`. Duplicate quantities for a single
sensor are rejected instead of silently overwriting observations.

The interface accepts only `alignment_method: fixed_metadata_offset` for R3.
A nonzero `trigger_offset_s` additionally requires hashed
`trigger_offset_evidence`. No optimizer can establish that offset.

An ineligible R3 reference returns `status: not_evaluable`,
`formal_scoring_eligible: false`, explicit reasons, and empty metrics; the CLI
returns 2. Current extracted Johansson curves intentionally remain in this
state. `python tools/check_r3_release_controls.py` runs the actual CSV files
through that negative control and records each CLI stdout/stderr and input
hash. It does not calculate a 参考基准 error against an unmatched experiment.

`scoring.evaluate` now keeps 参考基准 vs experiment results when an Agent solver
fails or its execution receipt is invalid. Missing Agent results remain
`missing_due_to_agent_failure`. Several references for the same sensor retain
separate `reference_id` entries. Scalar summaries choose R1, then R2, then R3
per sensor before considering errors; same-tier repeated trials require an
explicit aggregation contract and otherwise have no aggregate scalar score.
Thus R2 tables take precedence over R3 plot peaks even if the plot yields a
smaller error. The full per-reference results remain available for audit.

Software controls and actual Linux C/M/E/O/P component controls are separate
from scientific validation. Their synthetic approval fixtures are labelled
as unit-test controls and never populate actual experimental approvals.
