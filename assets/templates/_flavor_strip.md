# Flavor-Strip Contract (`_flavor_strip.md`)

This file documents the implemented `--flavor FLAVOR_NAME` behavior of
`scripts/scaffold_docs.py`. The scaffolder does not parse this file at runtime;
it applies the marker convention below to every materialized template.

1. Keep blocks in the core templates that are tagged with the selected flavor's
   `<!-- flavor: FLAVOR_NAME -->` marker.
2. Strip every other `<!-- flavor: ... -->` block, including both markers and
   the wrapped content.
3. With `--flavor general`, strip every flavor-tagged block. This preserves the
   default, flavor-neutral scaffold.

Usage:

```bash
python3 scripts/scaffold_docs.py <repo-root> \
    --project-name "MyProject" --flavor cli
```

## Reserved flavor names

| Name | Reserved for |
|---|---|
| `general` | Default. With `--flavor general`, every flavor-tagged block is stripped. |
| `pinn` | Physics-Informed Neural Networks (DeepXDE-shaped libraries). Keeps PINN backend and workflow blocks. |
| `cli` | Command-line tools (Click / Typer / argparse-shaped). Keeps command execution and invocation blocks. |
| `lib` | Plain libraries (no CLI, no web service). Keeps public API and integration blocks. |
| `monorepo` | Monorepos with multiple language packages. Keeps package-boundary blocks. |

Blocks currently shipped:

| Flavor | Template | Section | Semantics |
|---|---|---|---|
| `pinn` | `developer_guide.md` | §6 + §7–§14 (ML/PINN core) | Backend interface/selection/AD APIs/test matrix; data & domain layer; AD core; networks catalog; optimizers; training loop; callbacks; loss & metric registries; parallel training. |
| `pinn` | `user_guide.md` | §3.1 + §6–§14, §17, §22 | Physics-informed workflow; geometry, BC/IC, data objects, PDE authoring, networks, training, inverse, operator learning, UQ; parallel training; runnable forward & inverse templates. |
| `pinn` | `tutorial.md` | Chapters 2–10 (body + ToC entries) | PINN-shaped tutorial path from domain basics to mastery. |
| `cli` | `tutorial.md` | Chapters 2–5 (body + ToC entries) | CLI path: first command, common workflows, configuration & scripting, extending & automating. |
| `lib` | `tutorial.md` | Chapters 2–5 (body + ToC entries) | Library path: first import, core objects & lifecycle, errors & edge cases, extending & integrating. |
| `monorepo` | `tutorial.md` | Chapters 2–5 (body + ToC entries) | Monorepo path: repository tour, building & running, cross-package workflows, contributing. |
| `cli` | `developer_guide.md` | §4.2 Command-line execution path | Executable-to-dispatch trace, command contract, and configuration precedence. |
| `cli` | `user_guide.md` | §2.1 Command-line invocation | Version check, commands, exit codes, completion, and scripting. |
| `lib` | `developer_guide.md` | §5.1 Public API contract | Supported imports, stability, internal namespaces, and deprecation policy. |
| `lib` | `user_guide.md` | §4.1 Library integration | Minimal integration, state guarantees, and compatibility expectations. |
| `monorepo` | `developer_guide.md` | §3.1 Package boundaries | Package manifests, ownership, entry points, dependencies, and orchestration. |

The scaffolder's `choices=` list is authoritative. A block whose name is not
selected is always stripped, including blocks reserved for future flavors.

## How to add a flavor section

In any of the 5 core templates, wrap the flavor-specific prose in a `<!-- flavor: FLAVOR_NAME -->` ... `<!-- /flavor: FLAVOR_NAME -->` pair:

```markdown
<!-- flavor: pinn -->
PINN-specific prose here. Kept only when `--flavor pinn` is set.
<!-- /flavor: pinn -->
```

The `<!-- /flavor: FLAVOR_NAME -->` close marker is required; without it the stripper cannot determine where the flavor block ends.

## When this file changes

If you add or remove a flavor, also:
- Add the new `<!-- flavor: FLAVOR_NAME -->` blocks to the relevant templates.
- Update `scripts/scaffold_docs.py` argparse to add the new `--flavor` choice.
- Update the reserved-name and shipped-block tables above.
- Update the `--flavor` description in `SKILL.md` and `README.md`.
- Extend `scripts/smoke.py` so every flavor still produces a distinct,
  strict-mode pristine `developer_guide.md`.
