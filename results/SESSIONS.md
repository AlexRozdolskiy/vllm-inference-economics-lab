# Sessions

`results/catalog.json` is the index. Directories are not renamed, because they already have history.

| Id | Role | Where | Use in the primary table |
| --- | --- | --- | --- |
| `2026-12-12-grid` | Primary sitting | Printout for concurrency 1. JSON in `c2`, `c4`, `c8`, `c16` | Yes |
| `2026-12-12-thermal-check` | Same sitting, concurrency 1 again | `c1-after/` | No |
| `2026-12-12-c1-rerun` | Later sitting | `c1/` | No |

New benchmark invocations write `results/sessions/<LAB_SESSION>/c<N>/` and refuse to replace an existing directory. They do not write `results/c2` or the other historical folders.
