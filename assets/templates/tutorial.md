# {{PROJECT_NAME}} 从入门到精通 / From Beginner to Expert Tutorial

> TODO(doc-miner): no remaining `{{...}}` placeholders before publishing. The `{{PROJECT_NAME}}` slot is filled by the scaffolder; every other `{{...}}` slot below is for the writing agent to fill from the Phase 2 evidence scratch note.

> Each chapter is anchored in at least one real script or command session under `examples/`. Chapters 2+ are flavor-specific: `pinn` gets the ten-chapter ML path, `cli`/`lib`/`monorepo` each get their own four-chapter path.

## Table of contents / 目录

- Chapter 1 — Environment setup & Hello example / 环境搭建与 Hello 示例
<!-- flavor: pinn -->
- Chapter 2 — Domain / input space basics / 领域与输入空间基础
- Chapter 3 — Constraints: soft vs. hard / 约束：软约束与硬约束
- Chapter 4 — Time-dependent problem / 时间相关问题
- Chapter 5 — Convergence techniques / 收敛技巧
- Chapter 6 — Inverse problems / 反问题
- Chapter 7 — Complex geometry / high-dim / multiscale / fractional / 复杂几何与高维、多尺度、分数阶
- Chapter 8 — Operator learning / 算子学习
- Chapter 9 — Acceleration / 加速技术
- Chapter 10 — Mastery / 精通之路
<!-- /flavor: pinn -->
<!-- flavor: cli -->
- Chapter 2 — First command & help system / 第一个命令与帮助系统
- Chapter 3 — Common workflows / 常用工作流
- Chapter 4 — Configuration & scripting / 配置与脚本化
- Chapter 5 — Extending & automating / 扩展与自动化
<!-- /flavor: cli -->
<!-- flavor: lib -->
- Chapter 2 — First import & minimal use / 第一个 import 与最小用法
- Chapter 3 — Core objects & lifecycle / 核心对象与生命周期
- Chapter 4 — Errors & edge cases / 错误与边界情况
- Chapter 5 — Extending & integrating / 扩展与集成
<!-- /flavor: lib -->
<!-- flavor: monorepo -->
- Chapter 2 — Repository tour / 仓库导览
- Chapter 3 — Building & running locally / 本地构建与运行
- Chapter 4 — Cross-package workflows / 跨包工作流
- Chapter 5 — Contributing across packages / 跨包贡献
<!-- /flavor: monorepo -->

---

## Chapter 1 · Environment setup & Hello example / 环境搭建与 Hello 示例

Install:

```bash
{{INSTALL_SHORT}}
```

First runnable script (adapted from `{{HELLO_EXAMPLE_PATH}}`):

```python
{{HELLO_EXAMPLE_CODE}}
```

Run:

```bash
{{HELLO_RUN_COMMAND}}
```

Expected result: {{HELLO_EXPECTED}}.

**Exercise** — {{HELLO_EXERCISE}}.

---

<!-- flavor: pinn -->

## Chapter 2 · Domain / input space basics / 领域与输入空间基础

{{CH2_NARRATIVE}}

Representative example: `{{CH2_EXAMPLE_PATH}}`.

**Exercise** — {{CH2_EXERCISE}}.

---

## Chapter 3 · Constraints: soft vs. hard / 约束：软约束与硬约束

{{CH3_NARRATIVE}}

**Exercise** — {{CH3_EXERCISE}}.

---

## Chapter 4 · Time-dependent problem / 时间相关问题

Example: `{{CH4_EXAMPLE_PATH}}`.

```python
{{CH4_EXAMPLE_CODE}}
```

Workflow: {{CH4_WORKFLOW}}.

**Exercise** — {{CH4_EXERCISE}}.

---

## Chapter 5 · Convergence techniques / 收敛技巧

- Adaptive sampling: {{CH5_ADAPTIVE}}
- Two-stage optimizer pipeline (Adam → L-BFGS): {{CH5_PIPELINE}}
- Loss weighting: {{CH5_WEIGHTS}}
- Learning-rate decay: {{CH5_DECAY}}
- Early stopping: {{CH5_EARLY_STOP}}

**Exercise** — {{CH5_EXERCISE}}.

---

## Chapter 6 · Inverse problems / 反问题

Example: `{{CH6_EXAMPLE_PATH}}`.

```python
{{CH6_EXAMPLE_CODE}}
```

The five ingredients of an inverse problem in {{PROJECT_NAME}}:
1. {{CH6_ITEM_1}}
2. {{CH6_ITEM_2}}
3. {{CH6_ITEM_3}}
4. {{CH6_ITEM_4}}
5. {{CH6_ITEM_5}}

**Exercise** — {{CH6_EXERCISE}}.

---

## Chapter 7 · Complex geometry / high-dim / multiscale / fractional / 复杂几何与高维、多尺度、分数阶

{{CH7_NARRATIVE}}

Pointers into `examples/`:
- {{CH7_POINTER_1}}
- {{CH7_POINTER_2}}

**Exercise** — {{CH7_EXERCISE}}.

---

## Chapter 8 · Operator learning / 算子学习

### 8.1 Data-driven

Example: `{{CH8_DATA_EXAMPLE_PATH}}`.

```python
{{CH8_DATA_CODE}}
```

### 8.2 Physics-informed

Example: `{{CH8_PI_EXAMPLE_PATH}}`.

```python
{{CH8_PI_CODE}}
```

**Exercise** — {{CH8_EXERCISE}}.

---

## Chapter 9 · Acceleration / 加速技术

- Mixed precision: {{CH9_MIXED}}
- Forward-mode AD: {{CH9_FWD}}
- Caching / shift tricks: {{CH9_ZCS}}
- Multi-GPU: {{CH9_MULTI_GPU}}

**Exercise** — {{CH9_EXERCISE}}.

---

## Chapter 10 · Mastery / 精通之路

Pick any of the following extension points and implement a small patch:

1. Custom callback — {{CH10_CUSTOM_CB}}
2. Custom network — {{CH10_CUSTOM_NET}}
3. Custom BC / constraint — {{CH10_CUSTOM_BC}}
4. Custom loss / metric — {{CH10_CUSTOM_LOSS}}
5. Custom backend (advanced) — {{CH10_CUSTOM_BACKEND}}

**Exercise** — {{CH10_EXERCISE}}.

---

<!-- /flavor: pinn -->

<!-- flavor: cli -->
## Chapter 2 · First command & help system / 第一个命令与帮助系统

{{CLI_CH2_NARRATIVE}}

Representative session (adapted from `{{CLI_CH2_EXAMPLE_PATH}}`):

```bash
{{CLI_CH2_CODE}}
```

**Exercise** — {{CLI_CH2_EXERCISE}}.

---

## Chapter 3 · Common workflows / 常用工作流

{{CLI_CH3_NARRATIVE}}

Representative session (adapted from `{{CLI_CH3_EXAMPLE_PATH}}`):

```bash
{{CLI_CH3_CODE}}
```

**Exercise** — {{CLI_CH3_EXERCISE}}.

---

## Chapter 4 · Configuration & scripting / 配置与脚本化

{{CLI_CH4_NARRATIVE}}

Representative session (adapted from `{{CLI_CH4_EXAMPLE_PATH}}`):

```bash
{{CLI_CH4_CODE}}
```

**Exercise** — {{CLI_CH4_EXERCISE}}.

---

## Chapter 5 · Extending & automating / 扩展与自动化

{{CLI_CH5_NARRATIVE}}

Representative session (adapted from `{{CLI_CH5_EXAMPLE_PATH}}`):

```bash
{{CLI_CH5_CODE}}
```

**Exercise** — {{CLI_CH5_EXERCISE}}.
<!-- /flavor: cli -->

<!-- flavor: lib -->
## Chapter 2 · First import & minimal use / 第一个 import 与最小用法

{{LIB_CH2_NARRATIVE}}

Representative example (adapted from `{{LIB_CH2_EXAMPLE_PATH}}`):

```python
{{LIB_CH2_CODE}}
```

**Exercise** — {{LIB_CH2_EXERCISE}}.

---

## Chapter 3 · Core objects & lifecycle / 核心对象与生命周期

{{LIB_CH3_NARRATIVE}}

Representative example (adapted from `{{LIB_CH3_EXAMPLE_PATH}}`):

```python
{{LIB_CH3_CODE}}
```

**Exercise** — {{LIB_CH3_EXERCISE}}.

---

## Chapter 4 · Errors & edge cases / 错误与边界情况

{{LIB_CH4_NARRATIVE}}

Representative example (adapted from `{{LIB_CH4_EXAMPLE_PATH}}`):

```python
{{LIB_CH4_CODE}}
```

**Exercise** — {{LIB_CH4_EXERCISE}}.

---

## Chapter 5 · Extending & integrating / 扩展与集成

{{LIB_CH5_NARRATIVE}}

Representative example (adapted from `{{LIB_CH5_EXAMPLE_PATH}}`):

```python
{{LIB_CH5_CODE}}
```

**Exercise** — {{LIB_CH5_EXERCISE}}.
<!-- /flavor: lib -->

<!-- flavor: monorepo -->
## Chapter 2 · Repository tour / 仓库导览

{{MONOREPO_CH2_NARRATIVE}}

Representative session (adapted from `{{MONOREPO_CH2_EXAMPLE_PATH}}`):

```bash
{{MONOREPO_CH2_CODE}}
```

**Exercise** — {{MONOREPO_CH2_EXERCISE}}.

---

## Chapter 3 · Building & running locally / 本地构建与运行

{{MONOREPO_CH3_NARRATIVE}}

Representative session (adapted from `{{MONOREPO_CH3_EXAMPLE_PATH}}`):

```bash
{{MONOREPO_CH3_CODE}}
```

**Exercise** — {{MONOREPO_CH3_EXERCISE}}.

---

## Chapter 4 · Cross-package workflows / 跨包工作流

{{MONOREPO_CH4_NARRATIVE}}

Representative session (adapted from `{{MONOREPO_CH4_EXAMPLE_PATH}}`):

```bash
{{MONOREPO_CH4_CODE}}
```

**Exercise** — {{MONOREPO_CH4_EXERCISE}}.

---

## Chapter 5 · Contributing across packages / 跨包贡献

{{MONOREPO_CH5_NARRATIVE}}

Representative session (adapted from `{{MONOREPO_CH5_EXAMPLE_PATH}}`):

```bash
{{MONOREPO_CH5_CODE}}
```

**Exercise** — {{MONOREPO_CH5_EXERCISE}}.
<!-- /flavor: monorepo -->

## After this tutorial / 教程之后

- Deep source reading: [`developer_guide.md`](./developer_guide.md).
- API lookup: [`user_guide.md`](./user_guide.md).
- Official docs: {{DOCS_URL_OR_TODO}}.
