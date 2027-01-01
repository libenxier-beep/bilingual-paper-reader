# Bilingual Paper Reader

[简体中文](README.md) · English　|　[Quickstart](https://libenxier-beep.github.io/bilingual-paper-reader/en/) · [中文快速上手](https://libenxier-beep.github.io/bilingual-paper-reader/zh/)

**Bilingual Paper Reader** is an open-source Agent Skill that turns an English research paper in PDF format into a single offline HTML file. Read the original English, click a passage for its Chinese translation, and check a figure or equation against the original page.

**Attach a PDF and send this prompt to an agent that can run local commands.** The same prompt works if you already have the skill.

```text
Install or reuse skills/bilingual-paper-reader from https://github.com/libenxier-beep/bilingual-paper-reader. Follow SKILL.md to check the environment and install missing dependencies. Turn the attached English PDF into one offline English–Chinese HTML reader. Keep the original text, figures, tables and page images. Run the delivery checks before handing me the file.
```

**[Try the reader ↗](https://libenxier-beep.github.io/bilingual-paper-reader/demo.html#u01)** · [![Reader CI](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml/badge.svg)](https://github.com/libenxier-beep/bilingual-paper-reader/actions/workflows/ci.yml) · [Download the sample](https://github.com/libenxier-beep/bilingual-paper-reader/raw/refs/heads/main/docs/demo.html) · [Installation](#installation) · [Skill instructions](skills/bilingual-paper-reader/SKILL.md)

[Design philosophy](#design-philosophy) · [A passage from a paper](#a-passage-from-a-paper) · [Interactive demo](#interactive-demo) · [How to use it](#how-to-use-it) · [FAQ](#faq) · [Architecture](#architecture) · [Engineering decisions](#engineering-decisions) · [Development and testing](#development-and-testing)

## Design philosophy

**The friction of a first read matters. So does your first impression, however shallow.**

With AI, you can get a close reading, a speed read, or a summary before you even open a paper. Once you know its “three key ideas,” it’s easy to spend the whole paper looking for those three ideas. What would have caught your eye the first time around? It’s hard to find out now.

“There’s another way to explain that.” You might have just that one thought when you see the result of an experiment. Several pages later, you realize the authors went to all that trouble to rule out the very explanation you had in mind.

AI could condense those pages into a sentence. But as you work your way through a long, tedious argument, you start to feel why the authors had to go to such lengths. That first thought is worth keeping, however tentative or even mistaken. Follow it far enough and something of your own can grow out of it.

> This is a bottom-up, self-organizing way of learning. It’s how I show respect for work worth reading.

The reader puts a translation or an original page one click away. You still get to work through every page of the argument.

## A passage from a paper

Lisanne Bainbridge, [*Ironies of Automation*](https://doi.org/10.1016/0005-1098(83)90046-8), *Automatica* 19(6), 1983, pp. 775–779.

Start with these two consecutive sentences on page 777.

![English passages 34a and 34b with translations, highlighting and notes hidden](docs/ironies-original.png)

<details>
<summary><strong>After reading, expand to see the translation, highlight and note for 34b</strong></summary>

![Passage 34a stays in English. A translation of 34b appears below it with a note on opportunities to practice.](docs/ironies-notes.png)

**34a** makes a simple observation. When alarms go off frequently, operators get practice on the job. When a system rarely calls for human intervention, those opportunities dwindle. Now the suggestion in **34b** makes sense. The most successful automated systems may require the greatest investment in training.

That raises a question about this reader, too. If we always let AI work through the argument for us, when do we get to practice?

</details>

## Interactive demo

[Read *What Counts as Reading?* from passage 01 ↗](https://libenxier-beep.github.io/bilingual-paper-reader/demo.html#u01)

1. Open **Aa 阅读设置** (Reading settings). Turn off **显示旁注** (Notes) and **显示高亮** (Highlights). Read **01** and **02** in order.
2. Click the English text in **01** to reveal the translation. In **02**, what does *a different choice* refer to?
3. Turn notes back on. Look at the example about reading in the morning or evening. Switch to **导读** (Guide) and select **02** under **重点原文** (Key passages) to return to the sentence.

[![Close reading view with the translation of passage 01 open and notes on comparison groups in both margins](docs/preview.png)](https://libenxier-beep.github.io/bilingual-paper-reader/demo.html#u01)

The interactive demo uses two original sample passages, separate from the Bainbridge excerpt. The morning and evening example appears only in the notes. The demo omits page images. The table below comes from another teaching example with fictional data.

<details>
<summary><strong>Guide</strong> · Navigate by question, section or key passage</summary>

![The guide introduces the background, question and main claims, with links to sections and passages](skills/bilingual-paper-reader/assets/overview.png)

</details>

<details>
<summary><strong>Tables</strong> · Follow a reference and compare the table with the original</summary>

![Timeline table showing the original table control, bilingual caption and translated labels](skills/bilingual-paper-reader/assets/table.png)

The two and five minutes in this table measure time remaining before a deadline. A label like “response time” could easily suggest elapsed time instead. Search or copy simple tables. When a source image is available, click **查看原表** (View original table) to check the column headings. Complex tables and equations can retain their original layout as images.

</details>

## How to use it

**To create a reader**, attach an English PDF you have permission to process and use the prompt above. Download the resulting HTML file and open it in a browser. Reading requires no skill installation, Python environment or browser extension.

| Goal | Prompt to send your agent |
| --- | --- |
| Use an installed copy | Use `$bilingual-paper-reader` to make an offline English–Chinese reader from this PDF. List anything I should still verify. |
| Prepare the environment only | Check and prepare the environment for `$bilingual-paper-reader`. Stop after verifying that the browser launches. |
| Resume an interrupted build | Continue from the previous job directory. Check progress and accepted batches first. Keep the translations already submitted. |

**Reading and building have separate progress records.** Keep the HTML file to read. To resume a build, also keep the job directory and tell the next session where to find it.

**When you first open the HTML**, click **开始精读** (Start reading). Switch to **导读** (Guide) to find a section or a key passage. You can save the AI-written overview for later.

In **精读** (Close reading), notes alternate between the left and right margins. On narrower screens or at larger text sizes, expand them beneath their passages. Translations and notes have separate controls.

| What you want to do | Where to click |
| --- | --- |
| Check a few sentences | Click the English or **译** next to a passage number. Several translations can stay open. Click again to close one. |
| Find all translations of a term | In **Aa 阅读设置**, turn on **展开全部译文** (Show all translations), then use Ctrl+F or ⌘F. Turn it off to restore your previous selections. |
| Read only the original | Turn off **展开全部译文**, **显示旁注** and **显示高亮**. Close any translations you opened individually. |
| Check a source | Click a page number to see the original page. Click a figure and choose **原尺寸** (Original size) to pan across a wide image. |
| Return to your place | Enable **记住阅读位置** (Remember position) and reopen the same file in the same browser with local storage enabled. |

## FAQ

### Which languages does it support?

The skill takes English-language PDFs. The original text stays in English. Translations, the guide, explanatory notes and reader controls are in Simplified Chinese. This English guide pairs the Chinese control labels with their meanings.

### Can I use it offline?

**Reading works offline.** The file includes translations, notes, fonts and original page images. Revealing a translation makes no model request. Long papers produce larger files. Building the reader may require downloads and may send paper content to the model. Check how your agent and model handle unpublished material and confirm redistribution rights before sharing.

### What about scanned or two-column papers?

The agent checks reading order, footnotes and equations against page images. If the text layer is unusable, the agent needs to read the scans and flag illegible passages. Check transcriptions and translations against the PDF. See [source reconstruction](skills/bilingual-paper-reader/references/source.md).

### Why does clicking the English do nothing?

Save the file locally and open it in a browser with JavaScript enabled. Chat and cloud storage previews may block scripts. The public reader includes notes written during production. It has no personal notebook sync.

## Architecture

The agent reconstructs the document, translates it and reviews the result. Python scripts record intermediate work, check inputs and build the page. Once the file is delivered, the browser displays the text already in the HTML.

```mermaid
flowchart LR
    PDF["English PDF"] -->|Check each page| Source["English source"]
    Source -->|Batch and context| Agent["Agent translation"]
    Source -->|Text and page numbers| Review["Assembly and review"]
    Agent -->|Translations and notes| Review
    Review -->|Affected passages| Agent
    Review -->|Reviewed text| Build["Render and test offline"]
    PDF -->|Page images and crops| Build
    Build -->|Retest delivered copy| Output["Single HTML file"]
```

| Stage | Agent judgment | What the scripts record |
| --- | --- | --- |
| [Reconstruct the source](skills/bilingual-paper-reader/references/source.md) | Column order, footnote placement and which equations need images | [Extraction and planning](skills/bilingual-paper-reader/scripts/reader.py) produce a page inventory and candidate text. After review, `layout.json` holds the source, page numbers and crop coordinates. |
| [Translate in batches](skills/bilingual-paper-reader/references/translation.md) | The intended meaning of a term and the scope of a qualification | `plan.json` fixes the batches and source version. The [submission script](skills/bilingual-paper-reader/scripts/reader.py) checks batch and passage IDs and writes accepted work to `laneN.jsonl`. |
| [Assemble and review](skills/bilingual-paper-reader/references/checks.md) | Whether the Chinese reads naturally and preserves the claim | [Assembly](skills/bilingual-paper-reader/scripts/assemble.py) creates `book.json` and a passage-by-passage comparison. [Review checks](skills/bilingual-paper-reader/scripts/check_review.py) track coverage and unresolved issues. |
| [Build and deliver](skills/bilingual-paper-reader/scripts/pipeline.py) | Whether the layout works and which evidence still needs checking | The [renderer](skills/bilingual-paper-reader/scripts/render.py) fills the [reader template](skills/bilingual-paper-reader/assets/reader.html). Browser tests run on the candidate and again on the delivered copy. |

Translations convey the author’s words. Notes hold additional examples and explanations. The page keeps them separate.

The source transcription, batches, review comments and test reports stay in the job directory. The reader receives an HTML file and a short account of what was checked and what still needs verification.

## Engineering decisions

### How does the reader preserve the original English?

To make a long paragraph clickable in parts, the translator submits the Chinese and identifies each split with the opening words of the next English sentence. The script finds those words in the source, splits it, then checks that joining the pieces in order reproduces the source. An ambiguous split or a mismatch stops the process.

That catches a sentence lost during splitting. It cannot detect a column missing from the initial transcription. A separate [page-by-page check](skills/bilingual-paper-reader/scripts/source_check.py) helps the agent look for omissions, duplication and reading-order mistakes before translation.

### How does a long paper keep its context?

A batch that opens with *this effect* needs the preceding argument. Each task distinguishes the passages to translate from the surrounding text supplied for context. The agent can read the latter but submits answers only for the assigned IDs.

- **Across the paper.** The agent reads the abstract, section structure and conclusion, then records the main claim, qualifications and likely pitfalls in `translation_focus`. Each batch receives this guidance. Repeated terms go in `glossary.json`. Ambiguous terms need a check against the author’s definition.
- **Across sections.** One agent normally works through the batches. If work is divided, choose sections that can be understood independently and [pass along](skills/bilingual-paper-reader/references/workflow.md) the source evidence for definitions and assumptions needed later.
- **Across sessions.** A `ticket` identifies each batch. Missing passages, a mismatched batch or a conflicting resubmission block acceptance. Resume from the unfinished batch. Keep the old directory and start a new job if the PDF, transcription or glossary changes.

### How is a translation reviewed?

Read the Chinese on its own to find awkward syntax and unclear references. Bring back the English to check who did what, negation, conditions and the direction of comparisons. After an edit, the [comparison tool](skills/bilingual-paper-reader/scripts/evidence.py) shows both versions so the reviewer can spot changes in meaning.

> The alert may delay rather than speed up the response.

“警报延误了响应，没能加快响应” says the delay happened. “发出警报后，响应速度可能不升反降” preserves both the uncertainty of *may* and the contrast in *rather than*. The reviewer needs the original sentence to judge the difference.

| Example | What happens |
| --- | --- |
| 30% becomes 3% | A [numeric check](skills/bilingual-paper-reader/scripts/spotcheck.py) flags it for review. Equivalent quantities can have different written forms. |
| Figure 2 becomes Table 2 | An explicit reference conflict requires a correction and recheck or an explanation supported by evidence. |
| An edit leaves an old definition nearby | Review covers the changed block, nearby prose and recorded dependencies. Reviewers still need to look for unrecorded links to distant passages. |
| The HTML changes after review or the delivered file fails | A version mismatch blocks delivery. If the copy fails its retest, the pipeline withdraws the newly created copy and keeps the candidate and failure report. |

### What do the browser tests cover?

[Browser tests](skills/bilingual-paper-reader/scripts/browser.py) open the file offline at widths from 320 to 1360 pixels. They exercise navigation, translation toggles, reading settings and position recovery. When page images are present, the tests also check that the browser can decode them. Simulated viewports cover a subset of device behavior. Translation accuracy still needs judgment.

<details>
<summary><strong>Authoring tools</strong> · Inspect page layouts and crop bounds or resume a job</summary>

Run these POSIX shell commands in the job directory. <code>PY</code> is the interpreter path returned by setup. <code>SK</code> is the absolute path to the skill directory.

```sh
"$PY" -B "$SK/scripts/layout_hints.py" --pages 2,5-8 --preview
"$PY" -B "$SK/scripts/pipeline.py" status
```

The first command saves page images under `previews/`. Red rectangles show existing crop coordinates so you can spot a missing axis or an unwanted caption. Omit `--preview` for candidate reading order and crop hints. The second command reports the next unfinished step.

</details>

## Installation

You can build readers on Windows, macOS and Linux. Opening a finished HTML file only requires a browser.

The agent checks for a usable Python environment and browser. It installs missing Python packages in the skill’s `.venv` and looks for Chrome, Edge or Chromium. If necessary, it downloads Playwright’s headless Chromium. No separate Node.js, npm or Bash installation is required.

Initial downloads require network access. The agent needs a model for translation and notes, access to the working directory and permission to run local commands. If installation is blocked or Linux system libraries are missing, the agent reports what failed and keeps existing progress. Check long papers, scanned pages, equations and footnotes against the PDF.

If a skill with the same name already exists, check its origin and version before replacing local changes.

### Agent directories

Place the entire `bilingual-paper-reader` folder in the relevant directory. Installation has been tested in Codex. End-to-end use in Claude Code and Cursor has yet to be verified.

| Host | Skill directory |
| --- | --- |
| Codex | `~/.codex/skills/` or `$CODEX_HOME/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` |
| [Cursor](https://cursor.com/docs/context/skills) | `~/.cursor/skills/` |

## Manual setup and troubleshooting

<details>
<summary>Commands, interpreter selection and browser configuration</summary>

In the skill directory, run **one** of these commands using an available Python 3.10+ interpreter or uv. The older `bash setup.sh` entry point also works on macOS and Linux.

```sh
python scripts/setup.py
python3 scripts/setup.py
py -3 scripts/setup.py
uv run --no-project --python 3.12 python scripts/setup.py
```

[Setup](skills/bilingual-paper-reader/scripts/setup.py) returns JSON. When `ok` is true, a browser has successfully launched. Use the absolute interpreter path in `python` for subsequent commands. A ready environment skips package installation. Delivery runs separate offline checks on the candidate and final copy. To select a browser explicitly, set `CHROME_BIN` to its absolute executable path. An invalid path stops setup.

If Python is missing, the agent can use [uv](https://docs.astral.sh/uv/getting-started/installation/) in a user-owned directory. Missing Linux libraries, browser restrictions and installation policies may require intervention. See the [installation notes](skills/bilingual-paper-reader/references/installation.md).

</details>

## Development and testing

[CI](.github/workflows/ci.yml) runs on Windows, macOS and Linux. After installation, it disables package indexes and reruns setup to check reuse. A synthetic paper goes through the full delivery pipeline. CI also rebuilds the [demo](docs/demo.html) from [sample data](docs/demo-data.json) and compares the files byte for byte.

In the skill directory, run `python scripts/setup.py --test`. Use the interpreter it returns for these commands. The integration test uses a synthetic PDF generated with ReportLab and predefined translations. It makes no model calls.

```sh
python -B evals/bad_cases.py -v
python -B evals/smoke.py
```

More detail in Chinese · [Reading controls](skills/bilingual-paper-reader/README.md) · [Typography](skills/bilingual-paper-reader/references/design.md) · [Source reconstruction](skills/bilingual-paper-reader/references/source.md) · [Translation](skills/bilingual-paper-reader/references/translation.md) · [Delivery checks](skills/bilingual-paper-reader/references/checks.md) · [Regression cases](skills/bilingual-paper-reader/evals/BAD_CASES.md)

Originally part of [Codex Custom Skills](https://github.com/libenxier-beep/codex-custom-skills/tree/b63b5e789b9040b65ea6a03d2229c33357d2e190/skills/bilingual-paper-reader). The code uses the [MIT license](LICENSE). Embedded fonts retain their own licenses. Rights to the paper excerpt remain with the original rights holder.
