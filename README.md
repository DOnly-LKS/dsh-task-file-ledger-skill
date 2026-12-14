# task-file-ledger

**[English](#english) · [中文](#中文)**

An agent skill that keeps a classified ledger of every file a task touches. It records and presents;
**it never argues for cleanup** — whether to delete process files is always your call.

A skill for [DeepSeek Harness](https://github.com/deepseek-ai) and any runtime that loads `SKILL.md`.

---

## English

### The problem

Every file-producing task leaves debris: draft scripts, intermediate conversions, temp logs, test output.
They look exactly like deliverables once the task ends. Cleaning them up by hand risks deleting the input
or the result instead.

This skill makes the agent keep a ledger from the first file operation, and put the full list in front of
you at every delivery checkpoint — so **you** decide what goes.

### What it does

- **Classifies every file** into one of six categories:

  | Category | Meaning | Delete decision |
  |---|---|---|
  | Input | Existed before the task, read only | Never |
  | Modified | Existed before, edited / moved / renamed | Never |
  | Process | Created by this task, only needed for intermediate steps | **Yours to decide — the agent never suggests it** |
  | Result | Created by this task, part of the final delivery | Never |
  | Indirect | Generated in bulk by commands, builds, installs, subagents | Never (dir-level entry) |
  | Deleted | Removed during the task; original path and reason kept | n/a |

- **Shows the ledger** as a markdown table at each delivery checkpoint, grouped by category with counts —
  plain facts only, with no file marked as "suggested for deletion".
- **Records, does not advocate.** If any `Process` files exist it asks one neutral question — *"N process
  files this time; clean them up? (yes / no)"* — with the two options presented as equals. There is no
  recommendation, no "you may clean up anytime" reminder, and silence or a timeout counts as **No**.
- **Deletes only on an explicit yes**, and only recoverably: files go to the Windows Recycle Bin, one path
  at a time, with per-path checks (must exist, must belong to this task, must be `Process`, must not be a
  root / home / system dir or `.git`).
- **Handles the awkward cases**: a file reclassified mid-task, a "not sure" that becomes `Process` marked
  *pending confirmation*, files deleted partway through (the entry stays, status flips to `Deleted`).

### Install

The skill directory name must equal the `name` field. Clone **into** a directory named `task-file-ledger`:

```powershell
git clone https://github.com/DOnly-LKS/dsh-task-file-ledger-skill.git "$env:USERPROFILE\.dsh\skills\task-file-ledger"
```

macOS / Linux:

```sh
git clone https://github.com/DOnly-LKS/dsh-task-file-ledger-skill.git ~/.dsh/skills/task-file-ledger
```

Or download the source archive and extract it so the files land directly in
`<skills-dir>/task-file-ledger/`. To pin a version, check out a tag:

```powershell
git -C "$env:USERPROFILE\.dsh\skills\task-file-ledger" checkout v0.1.0
```

Verify the install by listing the skills directory; `task-file-ledger` should appear with its
`description` in the catalog.

### Usage

No command to run. The skill is picked up by its `description` when a task is about to create, edit,
move, rename, or delete files. The agent announces "task file ledger enabled" in its first progress update
and starts recording immediately.

At a delivery checkpoint you get a table like this:

| # | File | Category | Operation | Note | Deletable |
|---|---|---|---|---|---|
| 1 | `C:\data\input.xlsx` | Input | Read | Source data | No |
| 2 | `C:\data\build_report.py` | Process | Created | Report generator script | Your call |
| 3 | `C:\data\report.docx` | Result | Created | Final deliverable | No |

…followed by one neutral question offering two equal choices: clean up the process files, or keep them.
Nothing is marked as recommended, and declining ends the matter — no repeat reminders.

### Requirements

- A runtime that loads `SKILL.md` (developed and verified on DeepSeek Harness).
- **The ledger and the checklist work on Windows, macOS and Linux.** The deletion step is **Windows-only**
  as written — it uses PowerShell's `Microsoft.VisualBasic.FileIO.FileSystem` to send files to the Recycle
  Bin. On macOS and Linux the skill records, asks, and then **keeps every file**, reporting that cleanup is
  not supported on this platform.
- **No platform ever performs an unrecoverable delete.** `rm`, `del`, `Remove-Item` and `shutil.rmtree` are
  banned outright. The whole point of asking first is that the files remain recoverable, so if the platform
  has no trash API the agent stops instead of improvising one.
- A tool for asking the user a question (`ask_user_question` in DSH). Without an answerer the skill keeps
  every file and reports it.

### Repository layout

```text
dsh-task-file-ledger-skill/
├── SKILL.md                  # Runtime entry: triggers, categories, checkpoints, deletion rules
├── README.md                 # This file (human-facing)
├── CHANGELOG.md              # Version history, Keep a Changelog format
├── LICENSE                   # MIT
├── .github/workflows/validate.yml   # CI: validates SKILL.md on every push
└── scripts/validate_skill.py # The validator CI runs (also runs locally)
```

`SKILL.md` sits at the repository root on purpose: the spec requires the directory name to equal `name`,
and cloning into `.../skills/task-file-ledger` satisfies that while keeping the runtime entry visible on
GitHub.

### Validate

```powershell
python scripts/validate_skill.py
```

Checks frontmatter rules (name format and length, description length, required fields), file presence, and
the 500-line body guideline. Exit code 1 on any failure. Runs in CI on every push and pull request.

### Contributing

Issues and pull requests are welcome. The rules the runtime actually follows live in `SKILL.md`; behaviour
changes belong there. Record every change in `CHANGELOG.md` under `Unreleased`, and make sure
`python scripts/validate_skill.py` still passes.

### License

[MIT](LICENSE) © DOnly-LKS

---

## 中文

### 解决什么问题

文件类任务结束后，工作区里常留下草稿、临时脚本、日志、中间转换件。它们不属于交付物，却和结果混在一起，难以分辨；手动清理又容易误删输入文件或最终成果。

这个技能要求 agent 从第一次文件操作起就建立台账，并在每个交付节点把完整清单摆到你面前，**由你决定**哪些可以删。

### 它做什么

- **给每个文件分类**，共六类：

  | 分类 | 定义 | 删除决定 |
  |---|---|---|
  | 输入 | 任务开始前已存在，只读使用，未改动 | 永不删除 |
  | 修改 | 任务开始前已存在，被编辑、覆盖、移动或重命名 | 永不删除 |
  | 过程 | 本次任务新建，仅服务于中间步骤 | **由你决定；agent 不主动建议删除** |
  | 结果 | 本次任务新建，属于最终交付物 | 永不删除 |
  | 间接产物 | 命令、构建、安装或子代理批量生成 | 永不删除（按目录登记） |
  | 已删除 | 任务过程中被删除，保留原路径与原因 | 不适用 |

- **展示台账**：交付节点输出 Markdown 表格，按分类分组并给出统计——只陈述事实，不把任何文件标成「建议删除」。
- **只记录，不劝删**：存在「过程」类文件时，只问一次中性问题——「本次有 N 个过程文档，是否需要清理？（是 / 否）」，两个选项对等呈现。不推荐、不预设，也不会在你拒绝后反复提醒「随时可清理」；沉默、超时或无回答者一律视为**否**。
- **只有明确选「是」才删除**，且一定可恢复：移入 Windows 回收站，逐路径执行，并逐项校验（路径存在、确属本次任务、分类为过程、不是根目录 / 用户目录 / 系统目录 / `.git`）。
- **处理边界情况**：分类中途变化（备注「原为过程，后转为结果」）、拿不准的标为「过程 + 待确认」、中途被删的文件保留条目并把状态改为「已删除」。

### 安装

技能目录名必须等于 `name` 字段。请**克隆到**名为 `task-file-ledger` 的目录：

```powershell
git clone https://github.com/DOnly-LKS/dsh-task-file-ledger-skill.git "$env:USERPROFILE\.dsh\skills\task-file-ledger"
```

macOS / Linux：

```sh
git clone https://github.com/DOnly-LKS/dsh-task-file-ledger-skill.git ~/.dsh/skills/task-file-ledger
```

也可以下载源码压缩包，解压到 `<技能目录>/task-file-ledger/`，让文件直接位于该目录下。要固定版本就切到 tag：

```powershell
git -C "$env:USERPROFILE\.dsh\skills\task-file-ledger" checkout v0.1.0
```

安装完成后列出技能目录，`task-file-ledger` 应连同它的 `description` 一起出现在技能清单中。

### 使用

无需敲命令。任务即将创建、编辑、移动、重命名或删除文件时，技能会按 `description` 自动触发。agent 会在第一条进展说明中告知「已启用任务文件台账」，并立即开始记录。

交付时会看到这样的表格：

| # | 文件 | 分类 | 操作 | 说明 | 可删除 |
|---|---|---|---|---|---|
| 1 | `C:\data\input.xlsx` | 输入 | 读取 | 原始数据 | 否 |
| 2 | `C:\data\build_report.py` | 过程 | 新建 | 生成报告脚本 | 是 |
| 3 | `C:\data\report.docx` | 结果 | 新建 | 最终交付 | 否 |

随后是一个只有两个选项的问题：删除这些过程文档，或暂时保留。

### 环境要求

- 支持 `SKILL.md` 的运行时（在 DeepSeek Harness 上开发并验证）。
- **台账与清单在 Windows / macOS / Linux 上都可用。** 删除步骤按现状**仅支持 Windows**：用 PowerShell 的 `Microsoft.VisualBasic.FileIO.FileSystem` 把文件送入回收站。在 macOS 与 Linux 上，技能会记录、会询问，然后**保留全部文件**，并说明当前平台不支持清理。
- **任何平台都不做不可恢复的删除。** `rm`、`del`、`Remove-Item`、`shutil.rmtree` 一律禁止。先询问的意义就在于文件始终可找回，所以平台没有回收站接口时，agent 应当停手，而不是另找办法。
- 一个向用户提问的工具（DSH 中是 `ask_user_question`）。没有回答者时，技能保留全部文件并如实报告。

### 目录结构

```text
dsh-task-file-ledger-skill/
├── SKILL.md                  # 运行时入口：触发、分类、交付流程、删除规则
├── README.md                 # 本文件（面向人类）
├── CHANGELOG.md              # 版本记录，Keep a Changelog 格式
├── LICENSE                   # MIT
├── .github/workflows/validate.yml   # CI：每次 push 校验 SKILL.md
└── scripts/validate_skill.py # CI 运行的校验脚本（也可本地运行）
```

`SKILL.md` 刻意放在仓库根目录：规范要求目录名等于 `name`，克隆到 `.../skills/task-file-ledger` 即满足该要求，同时仓库首页又能直接看到运行时入口。

### 校验

```powershell
python scripts/validate_skill.py
```

检查 frontmatter 规则（name 格式与长度、description 长度、必需字段）、必需文件是否存在、正文是否超过 500 行建议上限。任一失败即退出码 1。每次 push 和 PR 都会在 CI 中运行。

### 参与贡献

欢迎提 Issue 和 PR。运行时真正遵循的规则在 `SKILL.md` 里，行为变更就改那里；每次改动记入 `CHANGELOG.md` 的 `Unreleased` 段，并确认 `python scripts/validate_skill.py` 仍然通过。

### 许可

[MIT](LICENSE) © DOnly-LKS
