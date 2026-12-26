# {{PROJECT_NAME}} 用户文档 / User Guide

> TODO(doc-miner): no remaining `{{...}}` placeholders before publishing. The `{{PROJECT_NAME}}` slot is filled by the scaffolder; every other `{{...}}` slot below is for the writing agent to fill from the Phase 2 evidence scratch note.

> For end users and applied engineers who want to solve real problems with {{PROJECT_NAME}}.

---

## 1. What {{PROJECT_NAME}} can do / {{PROJECT_NAME}} 能做什么

- {{CAPABILITY_1}}
- {{CAPABILITY_2}}
- {{CAPABILITY_3}}

In one sentence: {{ONE_SENTENCE_PITCH}}.

**What it does NOT do (non-goals):**

- {{NON_GOAL_1}}
- {{NON_GOAL_2}}

## 2. Installation / 安装

{{INSTALL_MATRIX}}

```bash
{{INSTALL_COMMANDS}}
```
<!-- flavor: cli -->
### 2.1 Command-line invocation

Verify the installed executable and its version before running a command:

```bash
{{CLI_VERSION_COMMAND}}
```

| Command | Purpose | Example |
| --- | --- | --- |
| `{{CLI_COMMAND_1}}` | {{CLI_COMMAND_1_PURPOSE}} | `{{CLI_COMMAND_1_EXAMPLE}}` |
| `{{CLI_COMMAND_2}}` | {{CLI_COMMAND_2_PURPOSE}} | `{{CLI_COMMAND_2_EXAMPLE}}` |

Exit codes users can act on: {{CLI_USER_EXIT_CODES}}.

Shell completion and non-interactive usage: {{CLI_COMPLETION_AND_SCRIPTING}}.
<!-- /flavor: cli -->
## 3. Choosing a backend / runtime / 选择后端与运行时

> Delete this section if the project has no multi-backend support.

{{BACKEND_CHOICE_TABLE}}
<!-- flavor: pinn -->
### 3.1 Physics-informed workflow

For each supported numerical backend, record the backend selection command and the backend-specific behavior users must know.

| Backend | Selection | Supported AD operations | Known limitations |
| --- | --- | --- | --- |
| `{{PINN_BACKEND_1}}` | `{{PINN_BACKEND_1_SELECT}}` | {{PINN_BACKEND_1_AD}} | {{PINN_BACKEND_1_LIMITS}} |
| `{{PINN_BACKEND_2}}` | `{{PINN_BACKEND_2_SELECT}}` | {{PINN_BACKEND_2_AD}} | {{PINN_BACKEND_2_LIMITS}} |

Minimum reproducible PINN example: `{{PINN_EXAMPLE_PATH}}`.
<!-- /flavor: pinn -->
## 4. Global configuration / 全局配置

```python
{{CONFIG_SNIPPET}}
```

Key knobs:
- `{{CONFIG_KEY_1}}` — {{CONFIG_KEY_1_DESC}}
- `{{CONFIG_KEY_2}}` — {{CONFIG_KEY_2_DESC}}

> List every user-facing knob here — exhaustive, not a sample (harvest from the config module).
<!-- flavor: lib -->
### 4.1 Library integration

Show the smallest supported import and call sequence, then identify the integration boundary.

```{{LIB_EXAMPLE_LANGUAGE}}
{{LIB_INTEGRATION_SNIPPET}}
```

Public import path: `{{LIB_PUBLIC_IMPORT_PATH}}`.

Thread-safety / global-state guarantees: {{LIB_STATE_GUARANTEES}}.

Version-compatibility expectations: {{LIB_COMPATIBILITY_EXPECTATIONS}}.
<!-- /flavor: lib -->
## 5. Core-object map / 核心对象地图

```
{{CORE_OBJECT_DIAGRAM}}
```

<!-- flavor: pinn -->

## 6. Geometry / domain definition / 几何与域定义

{{GEOMETRY_SECTION}}

## 7. Boundary / initial conditions / 边界与初始条件

```python
{{ICBC_SIGNATURES}}
```

## 8. Data objects / 数据对象

| Class | When to use |
| --- | --- |
| `{{DATA_1}}` | {{DATA_1_USE}} |
| `{{DATA_2}}` | {{DATA_2_USE}} |

## 9. PDE residual / constraint authoring / PDE 残差与约束编写

```python
{{AD_SNIPPET}}
```

## 10. Networks / 网络

```python
{{NET_SNIPPET}}
```

Built-ins: {{NET_CATALOG}}.

## 11. Training / 训练

```python
{{TRAIN_SNIPPET}}
```

Key options: `{{OPT_OPTIONS}}`.

## 12. Inverse problems / 反问题

{{INVERSE_NARRATIVE}}

```python
{{INVERSE_SNIPPET}}
```

## 13. Operator learning / 算子学习

{{OPERATOR_NARRATIVE}}

## 14. Uncertainty quantification & multifidelity / 不确定性量化与多保真

{{UQ_NARRATIVE}}

<!-- /flavor: pinn -->

## 15. Persistence / 持久化

```python
{{PERSIST_SNIPPET}}
```

## 16. Visualization & post-processing / 可视化与后处理

```python
{{VIZ_SNIPPET}}
```

<!-- flavor: pinn -->

## 17. Parallel training / 并行训练

{{PARALLEL_SECTION}}

<!-- /flavor: pinn -->

## 18. Troubleshooting / 故障排查

| Symptom | Suggestion |
| --- | --- |
| `{{FAQ_SYMPTOM_1}}` | {{FAQ_FIX_1}} |
| `{{FAQ_SYMPTOM_2}}` | {{FAQ_FIX_2}} |

### 18.1 Error triage / 报错急救

Deeper than the quick FAQ above: what the error actually means, in plain language, and the exact fix.

| Error message | What it actually means | Fix |
| --- | --- | --- |
| `{{FAQ_SYMPTOM_3}}` | {{FAQ_PLAIN_3}} | {{FAQ_FIX_3}} |
| `{{FAQ_SYMPTOM_4}}` | {{FAQ_PLAIN_4}} | {{FAQ_FIX_4}} |

## 19. Glossary / 术语表

Domain jargon this project uses, in plain language, mapped to the code that defines it.

| Term | Plain-language meaning | Defined at |
| --- | --- | --- |
| `{{TERM_1}}` | {{TERM_1_PLAIN}} | `{{TERM_1_SYMBOL}}` |
| `{{TERM_2}}` | {{TERM_2_PLAIN}} | `{{TERM_2_SYMBOL}}` |
| `{{TERM_3}}` | {{TERM_3_PLAIN}} | `{{TERM_3_SYMBOL}}` |

## 20. Getting help / 求助渠道

- Issue tracker: {{ISSUE_TRACKER_URL_OR_TODO}} — search open issues before filing a new one.
- Discussions / community: {{COMMUNITY_URL_OR_TODO}}.
- **How to ask a good question:** include the version, a minimal runnable snippet, and the exact error text.

## 21. Common pitfalls & misconceptions / 避坑清单

| Misconception ("don't panic when…") | What is actually going on |
| --- | --- |
| {{PITFALL_1}} | {{PITFALL_1_TRUTH}} |
| {{PITFALL_2}} | {{PITFALL_2_TRUTH}} |

<!-- flavor: pinn -->

## 22. Minimal runnable templates / 最小可运行模板

### 22.1 Forward problem

```python
{{FORWARD_EXAMPLE}}
```

### 22.2 Inverse problem

```python
{{INVERSE_EXAMPLE}}
```

<!-- /flavor: pinn -->

## 23. Further reading / 延伸阅读

- Developer guide: [`developer_guide.md`](./developer_guide.md)
- Tutorial: [`tutorial.md`](./tutorial.md)
- Official docs: {{DOCS_URL_OR_TODO}}
- Support channels: see §20 (Getting help).
