# Bilingual Paper Reader · 英文论文精读

**[立即在线试读 ↗](https://libenxier-beep.github.io/bilingual-paper-reader/)** · [![Reader CI](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml/badge.svg)](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml) · [下载离线示例](https://github.com/libenxier-beep/bilingual-paper-reader/raw/refs/heads/main/docs/demo.html) · [安装说明](#安装) · [Skill 源码](skills/bilingual-paper-reader/SKILL.md)

**我想自己读完一篇英文论文，只在读不下去的地方请 AI 搭把手。**

把英文 PDF 交给 Codex，拿回一个可以离线打开的 HTML。先读原文，卡在哪一句就点开哪一句。遇到陌生概念，往右看一眼旁注。想核对作者究竟怎么写的，打开对应的 PDF 原页。

An Agent Skill for Codex that turns an English paper into a self-contained HTML reader with Chinese translations on demand, margin notes and original page images.

## 先试读两段

![点开第一段译文，右栏解释为什么选择对照组会影响结论](docs/preview.png)

[在线打开](https://libenxier-beep.github.io/bilingual-paper-reader/)或[下载演示 HTML](https://github.com/libenxier-beep/bilingual-paper-reader/raw/refs/heads/main/docs/demo.html)。试着点第一段英文，再切到「沉浸阅读」。这两段是专为演示写的例文，没有论文影印页，也不代表任何研究结果。

| 读到这里 | 可以怎么做 |
| --- | --- |
| 一句长句绕了三层 | 点英文展开译文，读懂后再收起。几处译文可以同时打开。 |
| 认识每个词，还是没看懂作者在比什么 | 看段落旁边的中文提示。窄屏上旁注跟在原文下方。 |
| 想重读一节 | 在原文精读、双语对照和沉浸阅读之间切换。浏览器允许本地存储时会记住阅读位置。 |
| 长论文制作到一半中断 | 保留工作目录，让 Codex 从原目录继续，复用已提交的批次。 |

[查看图表与双语阅读示例](skills/bilingual-paper-reader/README.md)。简单表格可以复制和查找，宽图可切换到「原尺寸」查看细节。

## 安装

复制这一句给 **Codex**。适用于 macOS 或 Linux，需要本机有 Node.js、npm、Chrome，以及 uv 或 Python 3.10+。

```text
请用 $skill-installer 从 https://github.com/libenxier-beep/bilingual-paper-reader/tree/main/skills/bilingual-paper-reader 安装 Skill，已有同名版本先不要覆盖。进入新安装的技能目录，Linux 先设置 CHROME_BIN 指向本机 Chrome，运行 bash setup.sh，检查 doctor 返回 ok 为 true，并告诉我如何开始。
```

安装后开启新对话，附上有权处理的英文 PDF，发送下面这句。

```text
请用 $bilingual-paper-reader 把这篇 PDF 做成离线精读 HTML。保留英文原文，难句加中文旁注，交付前核对原页，告诉我哪些地方还需要人工确认。
```

### Claude Code 和 Cursor 本地试用

以下是宿主支持的目录。Codex 已验证安装，Claude Code 和 Cursor 尚未完成端到端验证。需要允许宿主读写工作目录并运行本地脚本。

| 工具 | 把完整的 `bilingual-paper-reader` 文件夹放入 |
| --- | --- |
| Codex | `~/.codex/skills/` 或 `$CODEX_HOME/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` |
| [Cursor](https://cursor.com/docs/context/skills) | `~/.cursor/skills/` |

进入复制后的技能文件夹，运行下方安装脚本。重新打开会话，附上 PDF，告诉助手「请按 bilingual-paper-reader 的 SKILL.md 制作双语精读 HTML」。若工具未发现技能，可直接提供 SKILL.md 的完整路径。

## 安装脚本做了什么

[setup.sh](skills/bilingual-paper-reader/setup.sh) 在 Skill 内建立独立的 .venv，安装 PDF 和图像处理依赖，用 npm ci 安装锁定版本的 Playwright，最后运行环境检查。首次配置需要联网，无需全局安装 Python 包。优先使用 uv 创建 Python 3.12 环境并直接安装依赖。没有 uv 时使用 venv 和 pip。Linux 每次启动制作环境都需要能找到 CHROME_BIN。

手动安装可下载仓库，将 [skills/bilingual-paper-reader](skills/bilingual-paper-reader) 整个目录复制到上表对应目录，再运行以下命令。自定义 CODEX_HOME 时替换对应目录。

```bash
# 以下以 Codex 为例，其他工具按上表替换目录
cd "${CODEX_HOME:-$HOME/.codex}/skills/bilingual-paper-reader"
# Linux 示例，按本机安装位置调整
# export CHROME_BIN="$(command -v google-chrome)"
bash setup.sh
```

**阅读可以离线，制作需要模型。** 脚本负责提取、校验、排版与浏览器检查，翻译和旁注由 Codex 完成。长论文需要更多时间和模型额度。扫描页、复杂公式、跨栏脚注尤其需要人工核对。请按所用模型的隐私设置处理未公开稿件，分享成品前确认原文和影印页的分发权限。

## 验证与开发

在技能目录完成安装后运行以下命令。测试使用合成 PDF 和预设译文，不消耗模型额度。它能检查交互、断点恢复、漏句提示和过期交付拦截，无法衡量真实论文的翻译质量。

```bash
bash setup.sh --test
.venv/bin/python -B evals/bad_cases.py -v
.venv/bin/python -B evals/smoke.py
```

[反例集](skills/bilingual-paper-reader/evals/BAD_CASES.md) · [原文还原](skills/bilingual-paper-reader/references/source.md) · [翻译规范](skills/bilingual-paper-reader/references/translation.md) · [交付检查](skills/bilingual-paper-reader/references/checks.md)

源自 [Codex Custom Skills](https://github.com/libenxier-beep/codex-custom-skills/tree/b63b5e789b9040b65ea6a03d2229c33357d2e190/skills/bilingual-paper-reader)。代码沿用 [MIT](LICENSE)，嵌入字体遵循各自许可。
