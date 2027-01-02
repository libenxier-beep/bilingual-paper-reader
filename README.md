# Bilingual Paper Reader · 英文论文精读

**Bilingual Paper Reader** 是一款面向中文读者的开源 Agent Skill，把英文论文 PDF 制作成一个可离线阅读的英中双语 HTML 文件。英文正文居中，点一段看一段中文译文，遇到图表和公式可以随时翻回原页。

**把 PDF 和下面这句话一起发给能运行本地命令的 Agent。** 已经装过也可以直接用。

```text
请从 https://github.com/libenxier-beep/bilingual-paper-reader 安装或复用 skills/bilingual-paper-reader，按 SKILL.md 自动检查环境，缺什么就补什么，然后把附件 PDF 做成可离线阅读的英中双语精读 HTML，保留原文、图表和原页，验收通过后交付。
```

**[立即在线试读 ↗](https://libenxier-beep.github.io/bilingual-paper-reader/demo.html#u01)** · [![Reader CI](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml/badge.svg)](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml) · [下载离线示例](https://github.com/libenxier-beep/bilingual-paper-reader/raw/refs/heads/main/docs/demo.html) · [快速上手](https://libenxier-beep.github.io/bilingual-paper-reader/zh/) · [安装说明](#安装) · [Skill 源码](skills/bilingual-paper-reader/SKILL.md)

[设计哲学](#设计哲学) · [实读展示](#论文实读) · [在线体验](#在线体验) · [使用说明](#使用说明) · [常见问题](#常见问题) · [整体架构](#整体架构) · [工程设计](#工程设计) · [验证与开发](#验证与开发)

## 设计哲学

**第一遍的摩擦不能少，第一遍的浅薄很重要。**

在 AI 时代，各种精读、速读、总结层出不穷。一篇论文还没翻开，就已经知道了它最重要的三个观点。再回去读原文，很容易一路都在找这三个观点。至于第一次读到某一段，自己原本会想到什么，就很难再知道了。

「换个解释也说得通啊。」读到一个实验结果，你也许就冒出这么一个念头。往下读了好几页，才发现作者费了这么大劲，恰恰是为了排除你刚才想到的那种解释。

这几页，AI 用一句话就能概括。可自己硬着头皮，从那些枯燥乏味的冗长论证里径直穿过去，才对作者为什么要这么做有了切身体感。最初那个念头哪怕很浅，甚至是错的，也值得留住。顺着它想下去，才有机会长出属于自己的东西。

> 这是一种自底向上的自组织学习，是我对优质材料的尊敬。

所以，阅读器让译文和原页一点就开，把那几页论证完整地留给读者。

## 论文实读

**《自动化的反讽》** · Lisanne Bainbridge，[Ironies of Automation](https://doi.org/10.1016/0005-1098(83)90046-8)，*Automatica* 19(6)，1983 年，第 775–779 页。

先读第 777 页上相邻的两句话。

![精读页原文。已关闭旁注与高亮，34a 和 34b 的译文均收起](docs/ironies-original.png)

<details>
<summary><strong>读完再展开</strong>　看第 34b 段的译文、高亮和旁注</summary>

![同一处原文。34a 保持英文，34b 展开译文，旁注解释日常练习的机会](docs/ironies-notes.png)

**34a** 讲的是件很平常的事。警报经常响，操作员上班时就有机会练习。等到系统很少需要人插手，这些练习的机会也跟着少了。再看 **34b**，就能明白作者为什么说，自动化最成功的系统，可能恰恰需要在培训上投入最多。

读到这里，不妨也想想眼前这个阅读器。假如每次都让 AI 替我们理清论证，我们平时还有多少机会练习这件事？

</details>

## 在线体验

[从《怎样才算读过？》第 01 段开始读 ↗](https://libenxier-beep.github.io/bilingual-paper-reader/demo.html#u01)

1. 在「Aa 阅读设置」里关掉「显示旁注」和「显示高亮」，顺着读完 **01** 和 **02**。
2. 回到 **01**，点英文展开译文。再读 **02** 里的 *a different choice*，看看它指的是前面哪个选择。
3. 点「纯中文」连读两段，再切回「精读」，第 **01** 段的译文仍然展开。
4. 打开「显示旁注」，看看页边举的晨读和晚读的例子。回到「导读」，点「重点原文」里的 **02**，就能再回到那句话。

[![精读页。第一段已展开译文，第二段保留英文，左右旁注解释对照组的选择](docs/preview.png)](https://libenxier-beep.github.io/bilingual-paper-reader/demo.html#u01)

这两段是专为演示写的例文，与上面的论文节选相互独立。晨读和晚读的例子是旁注补充的，原文和译文里都没有。演示页不含论文影印页。下面的表格来自另一份教学样例，数字均为虚构。

<details>
<summary><strong>看纯中文版</strong>　直接阅读中文，随时切回同一段英文</summary>

![纯中文视图。中文标题、章节和正文居中排版，译文不再放在英文下方](skills/bilingual-paper-reader/assets/chinese.png)

</details>

<details>
<summary><strong>看导读页</strong>　从研究问题、章节或重点原文进入正文</summary>

![导读页包含研究背景、核心问题、主要观点、章节导航和可点击的重点原文](skills/bilingual-paper-reader/assets/overview.png)

</details>

<details>
<summary><strong>看图表页</strong>　从正文引用跳到表格，核对原表和双语题注</summary>

![时间线示例，含表格、查看原表入口、双语题注和图内文字对照](skills/bilingual-paper-reader/assets/table.png)

表里的两分钟和五分钟指的是距离截止时间还剩多久。只读到「响应时间」很容易误以为它们是人实际花掉的时间。简单表格可查找、复制，有原表影像时还可以点「查看原表」核对列名。复杂表格和公式可保留原图。

</details>

## 使用说明

**第一次制作**，把仓库开头的提示词和有权处理的英文 PDF 一起发给能运行本地命令的 Agent。制作完成后，下载 HTML，用浏览器打开。阅读端无需安装 Skill、Python 或浏览器扩展。

| 场景 | 可以直接发给 Agent 的话 |
| --- | --- |
| 已经安装 | 请用 `$bilingual-paper-reader` 把附件做成离线双语精读 HTML，交付时列出还需核对的地方。 |
| 想先确认环境 | 请检查并准备 `$bilingual-paper-reader` 的运行环境，确认浏览器可用后就停。 |
| 论文做到一半中断 | 请从上次的工作目录继续做这篇论文。先查进度和已提交批次，保留已完成的译文。 |

**两种进度分别保存。** 读者保留 HTML 即可。制作者若要续做，还要保留原来的任务目录。换会话时，把目录路径也发给 Agent。

**第一次打开 HTML**，点「开始精读」就能从正文读起。想找某一节时，切回「导读」，按章节或重点原文跳转。导读也列出了 AI 整理的研究背景、问题和主要观点，可以留到读完再看。

「纯中文」沿用同一份译文，隐藏英文正文、点译按钮和旁注，保留图表、原页和参考文献。与「精读」切换时按段落对齐，原先点开的译文也会保留。

精读页的旁注在宽屏上左右交替，窄屏或大字号下移到对应段落下方，按需展开。译文和旁注可以分别开关。

| 拿到 HTML 后想做什么 | 操作 |
| --- | --- |
| 连续阅读中文 | 选「纯中文」。中文译文直接排成正文，点击「精读」回到同一段英文。 |
| 对照几处难句 | 逐段点英文，几段译文可以同时展开。再点一次收起。 |
| 搜一个术语的所有译法 | 选「纯中文」，用 Ctrl+F 或 ⌘F 查找。想同时看英文时，切回「精读」并在「Aa 阅读设置」里打开「展开全部译文」。 |
| 只看原文 | 关闭「展开全部译文」「显示旁注」「显示高亮」，收起之前点开的译文。 |
| 核对原始证据 | 点页码看影印页。点图后可切换到「原尺寸」，横向滚动查看宽图。 |
| 下次接着读 | 开启「记住阅读位置」，用同一浏览器打开同一文件。浏览器需允许本地存储。 |

## 常见问题

### 支持哪些语言？

输入是英文论文 PDF，正文保留英文，译文、导读、旁注和阅读器界面使用简体中文。

### 制作和阅读都能离线吗？

成品可以离线阅读。译文、旁注、字体和原页已经嵌入 HTML，打开译文时无需调用模型。长论文的文件会更大。制作时首次补依赖可能需要联网，模型也可能接收论文内容。处理未公开稿件前请核对宿主和模型的数据处理方式，分享前确认分发权限。

### 扫描件和双栏论文怎样处理？

需要按页对照原图，核对阅读顺序、脚注和公式。文字层不可用时，由 Agent 对照原页还原文字，遇到无法辨认的地方应标明范围。交付检查可以定位疑点，转录和译文仍需核实。详见[原文还原](skills/bilingual-paper-reader/references/source.md)。

### 点英文没有反应怎么办？

先把文件下载到本机，用允许 JavaScript 的浏览器打开。聊天软件和网盘预览可能禁用脚本。网页旁注在制作时写入，公开版不提供个人笔记同步。

## 整体架构

制作时，Agent 负责还原版面、翻译和校对，Python 脚本负责保存每一步的结果、核对输入和生成页面。交付后，浏览器直接运行文件里的阅读器。点开一段译文时，显示的是制作阶段已经写好的中文，不会再请求模型。

```mermaid
flowchart LR
    PDF["英文 PDF"] -->|逐页核对| Source["英文底稿"]
    Source -->|批次与邻文| Agent["Agent 翻译"]
    Source -->|原文与页码| Review["组装与审校"]
    Agent -->|译文与旁注| Review
    Review -->|受影响的段落| Agent
    Review -->|审校稿| Build["渲染与离线验收"]
    PDF -->|原页与裁图| Build
    Build -->|副本复测| Output["单文件 HTML"]
```

| 阶段 | Agent 需要判断什么 | 脚本留下什么 |
| --- | --- | --- |
| [还原原文](skills/bilingual-paper-reader/references/source.md) | 双栏先读哪边，脚注归谁，哪些公式要留原图 | [提取与规划](skills/bilingual-paper-reader/scripts/reader.py)生成逐页清单和候选文字。核对后，以 `layout.json` 记录原文、页码和裁图位置。 |
| [分批翻译](skills/bilingual-paper-reader/references/translation.md) | 术语在这里是什么意思，限定条件管到哪一句 | `plan.json` 固定批次和原件版本。[提交脚本](skills/bilingual-paper-reader/scripts/reader.py)校验批次和段号，将有效答卷写入 `laneN.jsonl`。 |
| [组装与审校](skills/bilingual-paper-reader/references/checks.md) | 中文能否独立读懂，对照原文后有没有改变论点 | [组装脚本](skills/bilingual-paper-reader/scripts/assemble.py)生成 `book.json` 和逐块对照稿。[审校检查](skills/bilingual-paper-reader/scripts/check_review.py)记录覆盖范围和待处理意见。 |
| [构建与交付](skills/bilingual-paper-reader/scripts/pipeline.py) | 视觉排版是否合适，还有哪些证据没核实 | [渲染脚本](skills/bilingual-paper-reader/scripts/render.py)把内容写入[阅读器模板](skills/bilingual-paper-reader/assets/reader.html)。浏览器检查候选页，交付时对实际副本再跑一次。 |

译文和旁注分别写入页面。译文只传达作者的意思，补充的例子和解释放在旁注里。

底稿、批次、审校意见和验收报告留在任务目录。读者只需拿到 HTML 和一段说明，知道哪些地方已核实、哪些还需要回看原件。

## 工程设计

### 为什么译者不用把英文再抄一遍

长段落需要切成几个可以分别点开的单元。译者交回中文，再给出下一句开头的几个英文词作为切分位置。脚本在底稿中定位，切出英文，按原顺序拼回去核对。定位不唯一或拼回去与底稿不符，就停下来检查。

这项检查能发现切分时丢了句子。如果最初抽取 PDF 时就漏了一栏，拼得再准确也发现不了。所以在翻译开始前，还有一轮[按页核对原文](skills/bilingual-paper-reader/scripts/source_check.py)，结合原页检查缺文、重复和阅读顺序。

### 长论文分批做，怎样保住上下文

如果新一批开头写着 *this effect*，只看这一句很难知道它指什么。每批任务因此把**要翻译的段落**和**只供理解的邻文**分开。Agent 可以回看紧邻的上文，提交时只回答本批段号，避免把相邻正文翻译两遍。

- **全篇共用**。制稿前先看摘要、章节脉络和结尾，把作者的主张、限定和易错处写进 `translation_focus`，每批都会收到这段提示。反复出现的术语记在 `glossary.json`，遇到多义词先回查定义。
- **按论证切分**。默认由一个 Agent 分批完成。确需多人协作时，先找能独立理解的章节边界。下游还要用到的定义或前提，随[交接说明](skills/bilingual-paper-reader/references/workflow.md)给出原文依据。
- **按回执续做**。每批都有自己的提交凭证 `ticket`。漏段、批次不符或重复提交不同答案都会被拦住。中断后从未完成批次继续。原件、底稿或术语表变了，就保留旧目录，另开任务。

### 一段译文怎样过审

先遮住英文顺读中文，找出绕口或指代不清的句子。再拿回原文，核对主语、否定、条件和比较方向。改稿后，[对照工具](skills/bilingual-paper-reader/scripts/evidence.py)可以列出前一版译文和当前译文，让审校者检查改动有没有引入新的误读。

例如，下面这句里的 *may* 和 *rather than* 都会影响读者对结果的判断。

> The alert may delay rather than speed up the response.

「警报延误了响应，没能加快响应」把一种可能写成了已经发生的结果。「发出警报后，响应速度可能不升反降」保留了可能性和反差。这样的差别需要回读原句才能判断。

| 发现的问题 | 系统怎样处理 |
| --- | --- |
| 原文的 30% 译成了 3% | [数字检查](skills/bilingual-paper-reader/scripts/spotcheck.py)提示复核。数字也可能换了表达方式，是否误译要看上下文。 |
| 原文引用 Figure 2，译文指向表 2 | 明确的编号冲突必须处理。修正后复查，确有依据保留时需要说明原因。 |
| 修改一段后，邻段还在用旧定义 | 复核范围包括改动块、相邻正文和已登记的依赖。没有登记的远距离关系仍需审校者留意。 |
| 审校后又换了 HTML，或交付副本打不开 | 版本不一致会阻止交付。副本复测失败时撤回本次新建的文件，保留候选页和失败报告。 |

### 页面能打开，还要检查什么

[浏览器测试](skills/bilingual-paper-reader/scripts/browser.py)在断网环境中打开页面，检查从 320 到 1360 像素的多种视口，实际操作导读跳转、点译、阅读设置和进度恢复。有原页的成品还会检查影像能否解码。视口模拟不能覆盖所有真机，自动测试也无法判定每句话都译对了。

<details>
<summary><strong>制作者工具</strong>　怎样看双栏原页、检查裁图范围和恢复进度</summary>

在论文任务目录中执行。<code>PY</code> 是安装入口返回的解释器路径，<code>SK</code> 是技能目录的绝对路径。以下命令使用 POSIX shell。

```sh
"$PY" -B "$SK/scripts/layout_hints.py" --pages 2,5-8 --preview
"$PY" -B "$SK/scripts/pipeline.py" status
```

第一条把指定页的 PNG 保存到任务目录的 `previews/` 下。已有正式裁图坐标时，红框标出图表范围，便于发现漏掉的坐标轴或误裁进去的题注。去掉 `--preview` 可以单独生成候选阅读顺序和裁框提示。第二条查看当前任务还差哪一步。

</details>

## 安装

制作支持 Windows、macOS 和 Linux。只读成品的用户直接用浏览器打开 HTML 即可。

Agent 先检查现有 Python 环境和浏览器。已经就绪就直接制稿。缺少 Python 包时，在技能目录的 `.venv` 中补齐。优先使用本机 Chrome、Edge 或 Chromium，找不到可用浏览器时自动下载 Playwright 的无界面 Chromium。无需单独安装 Node.js、npm 或 Bash。

首次补依赖需要联网，制作需要模型和宿主允许执行本地命令。翻译与旁注由 Agent 完成。无安装权限、网络受限或缺少 Linux 系统库时，Agent 会指出具体问题并保留进度。长文、扫描页、复杂公式与脚注仍需对照原件复核。

已有同名技能时先核对来源与版本，避免覆盖本地修改。

### Claude Code 和 Cursor 本地试用

以下是宿主支持的目录。Codex 已验证安装，Claude Code 和 Cursor 尚未完成端到端验证。需要允许宿主读写工作目录并运行本地脚本。

| 工具 | 把完整的 `bilingual-paper-reader` 文件夹放入 |
| --- | --- |
| Codex | `~/.codex/skills/` 或 `$CODEX_HOME/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` |
| [Cursor](https://cursor.com/docs/context/skills) | `~/.cursor/skills/` |

## 手动安装与排障

<details>
<summary>查看命令、解释器选择和浏览器设置</summary>

在技能目录运行以下任意一条命令，选择本机可用的 Python 3.10+ 或 uv。可继续沿用 macOS 和 Linux 旧入口 `bash setup.sh`。

```sh
python scripts/setup.py
python3 scripts/setup.py
py -3 scripts/setup.py
uv run --no-project --python 3.12 python scripts/setup.py
```

[安装入口](skills/bilingual-paper-reader/scripts/setup.py) 返回 JSON。`ok` 为 true 表示已实际启动浏览器，后续用 `python` 字段里的解释器绝对路径运行脚本。已就绪时不会运行包管理器。环境检查不等于论文验收，交付时还会离线检查候选页和实际副本。若需手动指定浏览器，用 `CHROME_BIN` 传可执行文件的绝对路径。指定值无效会停止并报告。

没有合适的 Python 时，Agent 可通过 [uv](https://docs.astral.sh/uv/getting-started/installation/) 在用户目录准备 Python。Linux 缺少系统共享库、企业策略限制浏览器或宿主禁止安装时，需要先处理对应的环境问题。详见[安装与排障](skills/bilingual-paper-reader/references/installation.md)。

</details>

## 验证与开发

[自动回归](.github/workflows/ci.yml)覆盖 Windows、macOS 和 Linux。安装后禁用包索引，再跑一次安装入口，检查能否复用现有环境。合成论文走完整交付流程，仓库里的[演示文件](docs/demo.html)也会从[示例数据](docs/demo-data.json)重新生成并逐字节比对。

在技能目录运行 `python scripts/setup.py --test`，再用它返回的解释器执行以下命令。集成测试使用 reportlab 合成 PDF 和预设译文，无须模型额度。

```sh
python -B evals/bad_cases.py -v
python -B evals/smoke.py
```

[阅读操作速查](skills/bilingual-paper-reader/README.md) · [排版设计](skills/bilingual-paper-reader/references/design.md) · [原文还原](skills/bilingual-paper-reader/references/source.md) · [翻译规范](skills/bilingual-paper-reader/references/translation.md) · [交付检查](skills/bilingual-paper-reader/references/checks.md) · [反例集](skills/bilingual-paper-reader/evals/BAD_CASES.md)

源自 [Codex Custom Skills](https://github.com/libenxier-beep/codex-custom-skills/tree/b63b5e789b9040b65ea6a03d2229c33357d2e190/skills/bilingual-paper-reader)。代码沿用 [MIT](LICENSE)，嵌入字体遵循各自许可。论文节选的权利归原权利人所有。
