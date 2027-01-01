# Bilingual Paper Reader · 英文论文精读

**把 PDF 和下面这句话一起发给能运行本地命令的 Agent。** 已经装过也可以直接用。

```text
请从 https://github.com/libenxier-beep/bilingual-paper-reader 安装或复用 skills/bilingual-paper-reader，按 SKILL.md 自动检查环境，缺什么就补什么，然后把附件 PDF 做成可离线阅读的英中双语精读 HTML，保留原文、图表和原页，验收通过后交付。
```

**[立即在线试读 ↗](https://libenxier-beep.github.io/bilingual-paper-reader/)** · [![Reader CI](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml/badge.svg)](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml) · [下载离线示例](https://github.com/libenxier-beep/bilingual-paper-reader/raw/refs/heads/main/docs/demo.html) · [安装说明](#安装) · [Skill 源码](skills/bilingual-paper-reader/SKILL.md)

**我想自己读完一篇英文论文，只在读不下去的地方请 AI 搭把手。**

把英文 PDF 交给 Codex，拿回一个可以离线打开的 HTML。在「导读」里看研究问题，点章节或重点原文进入「精读」。英文正文居中，卡在哪一句就点开哪一句的译文。遇到陌生概念，看看段落旁的解释。想核对作者究竟怎么写的，打开对应的 PDF 原页。

An Agent Skill for Codex that turns an English paper into a self-contained HTML reader with Chinese translations on demand, margin notes and original page images.

## 先试读两段

![精读示例。英文居中，第一段展开了译文，两条旁注分列左右](docs/preview.png)

[在线打开](https://libenxier-beep.github.io/bilingual-paper-reader/)或[下载演示 HTML](https://github.com/libenxier-beep/bilingual-paper-reader/raw/refs/heads/main/docs/demo.html)。点「开始精读」，试着点第一段英文。想看全部中文时，在「Aa 阅读设置」里打开「展开全部译文」。这两段是专为演示写的例文，没有论文影印页，也不代表任何研究结果。

| 读到这里 | 可以怎么做 |
| --- | --- |
| 一句长句绕了三层 | 点英文展开译文，读懂后再收起。几处译文可以同时打开。 |
| 认识每个词，还是没看懂作者在比什么 | 宽屏下旁注从左到右交替出现。窄屏或字号较大时，点原文下方的「旁注」展开。 |
| 想重读一节 | 从「导读」点章节名定位，或用「继续精读」回到上次读的位置。浏览器需要允许本地存储才能跨次记忆。 |
| 长论文制作到一半中断 | 保留工作目录，让 Codex 从原目录继续，复用已提交的批次。 |

[查看图表与双语阅读示例](skills/bilingual-paper-reader/README.md)。简单表格可以复制和查找，宽图可切换到「原尺寸」查看细节。

## 安装

制作支持 Windows、macOS 和 Linux。只读成品的用户直接用浏览器打开 HTML 即可。

Agent 先检查现有 Python 环境和浏览器。已经就绪就直接制稿。缺少 Python 包时，在技能目录的 `.venv` 中补齐。优先使用本机 Chrome、Edge 或 Chromium，找不到可用浏览器时自动下载 Playwright 的无界面 Chromium。无需单独安装 Node.js、npm 或 Bash。

首次补依赖需要联网，制作需要模型和宿主允许执行本地命令。翻译与旁注由 Agent 完成。无安装权限、网络受限或缺少 Linux 系统库时，Agent 会指出具体问题并保留进度。长文、扫描页、复杂公式与脚注仍需对照原件复核。

安装过的用户直接发送 `请用 $bilingual-paper-reader 把这篇 PDF 做成离线双语精读 HTML。` 即可。已有同名技能时先核对来源与版本，避免覆盖本地修改。只希望先准备环境时，可以把第一句的制稿要求改成“环境检查通过后就停”。

### Claude Code 和 Cursor 本地试用

以下是宿主支持的目录。Codex 已验证安装，Claude Code 和 Cursor 尚未完成端到端验证。需要允许宿主读写工作目录并运行本地脚本。

| 工具 | 把完整的 `bilingual-paper-reader` 文件夹放入 |
| --- | --- |
| Codex | `~/.codex/skills/` 或 `$CODEX_HOME/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` |
| [Cursor](https://cursor.com/docs/context/skills) | `~/.cursor/skills/` |

## 手动安装与排障

在技能目录运行以下任意一条命令，选择本机可用的 Python 3.10+ 或 uv。可继续沿用 macOS 和 Linux 旧入口 `bash setup.sh`。

```sh
python scripts/setup.py
python3 scripts/setup.py
py -3 scripts/setup.py
uv run --no-project --python 3.12 python scripts/setup.py
```

[安装入口](skills/bilingual-paper-reader/scripts/setup.py) 返回 JSON。`ok` 为 true 表示已实际启动浏览器，后续用 `python` 字段里的解释器绝对路径运行脚本。已就绪时不会运行包管理器。环境检查不等于论文验收，交付时还会离线检查候选页和实际副本。若需手动指定浏览器，用 `CHROME_BIN` 传可执行文件的绝对路径。指定值无效会停止并报告。

没有合适的 Python 时，Agent 可通过 [uv](https://docs.astral.sh/uv/getting-started/installation/) 在用户目录准备 Python。Linux 缺少系统共享库、企业策略限制浏览器或宿主禁止安装时，需要先处理对应的环境问题。未公开稿件请按模型隐私设置处理，分享成品前确认分发权限。

## 验证与开发

在技能目录运行 `python scripts/setup.py --test`，再用它返回的解释器执行以下命令。集成测试使用 reportlab 合成 PDF 和预设译文，无须模型额度。

```sh
python -B evals/bad_cases.py -v
python -B evals/smoke.py
```

[反例集](skills/bilingual-paper-reader/evals/BAD_CASES.md) · [原文还原](skills/bilingual-paper-reader/references/source.md) · [翻译规范](skills/bilingual-paper-reader/references/translation.md) · [交付检查](skills/bilingual-paper-reader/references/checks.md)

源自 [Codex Custom Skills](https://github.com/libenxier-beep/codex-custom-skills/tree/b63b5e789b9040b65ea6a03d2229c33357d2e190/skills/bilingual-paper-reader)。代码沿用 [MIT](LICENSE)，嵌入字体遵循各自许可。
