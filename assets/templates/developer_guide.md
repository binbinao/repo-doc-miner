# {{PROJECT_NAME}} 开发者文档 / Developer Guide

> TODO(doc-miner): no remaining `{{...}}` placeholders before publishing. The `{{PROJECT_NAME}}` slot is filled by the scaffolder; every other `{{...}}` slot below is for the writing agent to fill from the Phase 2 evidence scratch note.

> Baseline: `{{GIT_BRANCH_OR_COMMIT}}`. For contributors who need to read source, extend the framework, or submit upstream PRs.

---

## 1. Project positioning & scope / 项目定位与范围

{{ONE_PARAGRAPH_POSITIONING}}

Headline capabilities:
- {{HEADLINE_CAPABILITY_1}}
- {{HEADLINE_CAPABILITY_2}}
- {{HEADLINE_CAPABILITY_3}}

## 2. Metadata snapshot / 元数据快照

- Package name: `{{PKG_NAME}}`
- License: `{{LICENSE}}`
- Language runtime: `{{LANG_VERSION_CONSTRAINT}}`
- Core dependencies: {{DEPS_LIST}}
- Version source: `{{VERSION_SOURCE_FILE}}`
- Repo homepage: `{{REPO_URL_OR_TODO}}`
- Latest release / tag: `{{LATEST_RELEASE_OR_TODO}}`
- Last commit: {{LAST_COMMIT_DATE_OR_TODO}} (vitality signal)

## 3. Repository layout / 仓库布局

```
{{REPO_TREE_ANNOTATED}}
```
<!-- flavor: monorepo -->
### 3.1 Package boundaries

List every independently versioned or released package in the monorepo.

| Package | Language / runtime | Manifest | Owning path | Public entry point |
| --- | --- | --- | --- | --- |
| `{{MONOREPO_PACKAGE_1}}` | {{MONOREPO_PACKAGE_1_RUNTIME}} | `{{MONOREPO_PACKAGE_1_MANIFEST}}` | `{{MONOREPO_PACKAGE_1_PATH}}` | `{{MONOREPO_PACKAGE_1_ENTRY}}` |
| `{{MONOREPO_PACKAGE_2}}` | {{MONOREPO_PACKAGE_2_RUNTIME}} | `{{MONOREPO_PACKAGE_2_MANIFEST}}` | `{{MONOREPO_PACKAGE_2_PATH}}` | `{{MONOREPO_PACKAGE_2_ENTRY}}` |

Cross-package dependency policy: {{MONOREPO_DEPENDENCY_POLICY}}.

Shared build / release orchestration: `{{MONOREPO_ORCHESTRATION_PATH}}`.
<!-- /flavor: monorepo -->
## 4. Runtime architecture overview / 运行时架构总览

```
{{ASCII_ARCHITECTURE_DIAGRAM}}
```

Narrative: {{ARCHITECTURE_NARRATIVE}}

### 4.1 Entry-point map

Where execution starts, per surface:

| Surface | Entry point | What it does |
| --- | --- | --- |
| CLI | `{{ENTRY_CLI_OR_TODO}}` | {{ENTRY_CLI_DESC}} |
| API / service | `{{ENTRY_API_OR_TODO}}` | {{ENTRY_API_DESC}} |
| Library import | `{{ENTRY_LIB}}` | {{ENTRY_LIB_DESC}} |
| Plugin / hook registration | `{{ENTRY_HOOK_OR_TODO}}` | {{ENTRY_HOOK_DESC}} |
<!-- flavor: cli -->
### 4.2 Command-line execution path

Trace one invocation from the installed executable to the implementation:

1. Console script / executable: `{{CLI_EXECUTABLE_PATH}}`.
2. Argument parser: `{{CLI_PARSER_PATH}}::{{CLI_PARSER_SYMBOL}}`.
3. Command dispatch: `{{CLI_DISPATCH_PATH}}::{{CLI_DISPATCH_SYMBOL}}`.
4. Process exit contract: {{CLI_EXIT_CONTRACT}}.

| Invocation | Required arguments | Optional flags | stdout / stderr contract |
| --- | --- | --- | --- |
| `{{CLI_COMMAND_1}}` | {{CLI_COMMAND_1_REQUIRED_ARGS}} | {{CLI_COMMAND_1_FLAGS}} | {{CLI_COMMAND_1_OUTPUT}} |
| `{{CLI_COMMAND_2}}` | {{CLI_COMMAND_2_REQUIRED_ARGS}} | {{CLI_COMMAND_2_FLAGS}} | {{CLI_COMMAND_2_OUTPUT}} |

Configuration precedence (flags, environment, config file, defaults): {{CLI_CONFIG_PRECEDENCE}}.
<!-- /flavor: cli -->
## 5. Top-level namespace / 顶层命名空间

| Alias | Real module |
| --- | --- |
| `{{ALIAS_1}}` | `{{REAL_MODULE_1}}` |
| `{{ALIAS_2}}` | `{{REAL_MODULE_2}}` |
| ... | ... |

Source: `{{TOP_INIT_PATH}}`.
<!-- flavor: lib -->
### 5.1 Public API contract

Document the supported import surface separately from internal modules.

| Public symbol | Import path | Stability promise | Since |
| --- | --- | --- | --- |
| `{{LIB_SYMBOL_1}}` | `{{LIB_SYMBOL_1_IMPORT}}` | {{LIB_SYMBOL_1_STABILITY}} | {{LIB_SYMBOL_1_SINCE}} |
| `{{LIB_SYMBOL_2}}` | `{{LIB_SYMBOL_2_IMPORT}}` | {{LIB_SYMBOL_2_STABILITY}} | {{LIB_SYMBOL_2_SINCE}} |

Internal-only namespaces: {{LIB_INTERNAL_NAMESPACES}}.

Compatibility / deprecation policy: {{LIB_DEPRECATION_POLICY}}.
<!-- /flavor: lib -->
## 6. Backend / platform abstraction / 后端与平台抽象

> Skip this section if the project has no multi-backend indirection.

<!-- flavor: pinn -->
The material below is specific to PINN / DeepXDE-shaped libraries with multiple numerical backends.

- Unified interface file: `{{BACKEND_INTERFACE_PATH}}`.
- Selection priority:
  1. {{BACKEND_PRIORITY_1}}
  2. {{BACKEND_PRIORITY_2}}
  3. {{BACKEND_PRIORITY_3}}
- Enabled-API registry mechanism: {{ENABLED_API_MECHANISM}}.
- Backend-specific AD entry points: {{PINN_BACKEND_AD_APIS}}.
- Backend-specific test matrix: `{{PINN_BACKEND_TEST_PATH}}`.
<!-- /flavor: pinn -->

<!-- flavor: pinn -->

## 7. Data & domain layer / 数据与领域层

{{DATA_LAYER_NARRATIVE}}

Full `__all__` of `{{DATA_PKG_PATH}}`:

```text
{{DATA_ALL_LIST}}
```

## 8. Automatic differentiation / computation core / 自动微分与计算核心

{{AD_NARRATIVE}}

Public API: `{{AD_PUBLIC_API_PATHS}}`.

## 9. Networks / models catalog / 网络与模型目录

| Class | Path | Constructor signature |
| --- | --- | --- |
| `{{NET_1}}` | `{{NET_1_PATH}}` | `{{NET_1_SIG}}` |
| `{{NET_2}}` | `{{NET_2_PATH}}` | `{{NET_2_SIG}}` |
| ... | ... | ... |

## 10. Optimizers & schedulers / 优化器与调度器

- Available optimizer names: {{OPT_NAMES}}.
- LR-decay matrix per backend:

| Backend | Supported decays |
| --- | --- |
| `{{BACKEND_1}}` | {{DECAYS_1}} |
| `{{BACKEND_2}}` | {{DECAYS_2}} |

## 11. Training main loop / 训练主循环

Step-by-step narrative of `{{MODEL_PATH}}::{{MODEL_CLASS}}`:

1. `__init__` — {{TRAIN_INIT_NARRATIVE}}
2. `compile` — {{TRAIN_COMPILE_NARRATIVE}}
3. `train` — {{TRAIN_NARRATIVE}}
4. `predict` — {{PREDICT_NARRATIVE}}
5. `save` / `restore` — {{PERSIST_NARRATIVE}}

## 12. Callback / hook system / 回调与钩子系统

Base class lifecycle: {{CALLBACK_LIFECYCLE}}.

| Built-in callback | Trigger | Use case |
| --- | --- | --- |
| `{{CB_1}}` | `{{CB_1_TRIGGER}}` | {{CB_1_USE}} |
| `{{CB_2}}` | `{{CB_2_TRIGGER}}` | {{CB_2_USE}} |

## 13. Loss & metric registries / 损失与指标注册表

- Loss registry file: `{{LOSS_PATH}}`. Identifiers: {{LOSS_IDS}}.
- Metric registry file: `{{METRICS_PATH}}`. Identifiers: {{METRIC_IDS}}.

## 14. Parallel / distributed training / 并行与分布式训练

{{PARALLEL_NARRATIVE}}

<!-- /flavor: pinn -->

## 15. Contribution SOPs & debugging / 贡献流程与调试

### 15.1 Dev environment

```bash
{{DEV_SETUP_COMMANDS}}
```

### 15.2 Adding a new {{EXT_UNIT}} (template)

1. {{EXT_STEP_1}}
2. {{EXT_STEP_2}}
3. {{EXT_STEP_3}}

### 15.3 Common error → root cause

| Symptom | Check |
| --- | --- |
| `{{ERR_1}}` | {{ERR_1_FIX}} |
| `{{ERR_2}}` | {{ERR_2_FIX}} |

## 16. Test map / 测试地图

- Layout: `{{TEST_DIR_LAYOUT}}` — unit vs. integration vs. e2e split.
- Run everything: `{{TEST_RUN_ALL_CMD}}`.
- Run a single test: `{{TEST_RUN_ONE_CMD}}`.
- Coverage: `{{TEST_COVERAGE_CMD_OR_TODO}}`.
- CI gates: `{{CI_WORKFLOW_PATH}}` runs {{CI_GATES}}.

## 17. Release & compatibility policy / 发布与兼容性策略

- Versioning scheme: {{VERSION_SCHEME}} (source: `{{VERSION_SOURCE_FILE}}`).
- Changelog: `{{CHANGELOG_PATH_OR_TODO}}`.
- Breaking-change policy: {{BREAKING_POLICY_OR_TODO}}.
- Supported-version matrix: {{SUPPORT_MATRIX_OR_TODO}}.

## 18. Dependency risk surface / 依赖风险面

| Dependency | Version constraint | License | Risk notes |
| --- | --- | --- | --- |
| `{{DEP_RISK_1}}` | {{DEP_RISK_1_VER}} | {{DEP_RISK_1_LICENSE}} | {{DEP_RISK_1_NOTES}} |
| `{{DEP_RISK_2}}` | {{DEP_RISK_2_VER}} | {{DEP_RISK_2_LICENSE}} | {{DEP_RISK_2_NOTES}} |

> Risk notes cover: unmaintained/deprecated upstream, license incompatibility, pinned ceilings, known CVEs. Write `n/a — clean` when nothing applies.

## 19. Quality & debt signals / 质量与债务信号

- `TODO` / `FIXME` hotspots (top modules by count): {{TODO_HOTSPOTS}}.
- Known dead code or deprecation debt: {{DEBT_NOTES_OR_TODO}}.
- Contributor concentration (bus factor): {{BUS_FACTOR_OR_TODO}} — from `git shortlog -sn`.

---

## References / 参考资料

- Main paper / canonical citation: {{CITATION_OR_TODO}}
- Online docs: {{DOCS_URL_OR_TODO}}
