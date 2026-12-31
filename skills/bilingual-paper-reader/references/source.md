# 从原页到可核对的英文底稿

原件为 source.pdf。primary.txt 是按 PDF 页序抽出的候选文字，inventory.json 的 flags 只辅助取样。双栏逐栏恢复，有公式、歧义断词、连字、扫描页时对照渲染图。记录每页每一块去向，特别注意图表浮动、跨页断句、上标、作者信息、脚注重复符号和末页附录。核对文章第一句、各节首尾和最后一条文献。以可复查的页序、坐标或行区间记录在 audit 字段，说明清理及限制。PDF 不能辨认时退回对应页，标记范围，勿自动补出字句。

## 按需辅助还原

在 JOB 内用 `"$PY" -B "$SK/scripts/layout_hints.py" --pages 2,5-8` 选疑难页。去掉页码参数才分析全文。只刷新 `layout-hints.json`，不写正式底稿。按页用脚本取需要的字段，别把全文件转交下一步。

- `pages[].blocks` 给出候选顺序、pg、kind、en、box 和片段号。`lines` 记录每个抽取片段及位置。以左上角为原点，单位是 PDF 点。分栏、表格和通栏标题容易互相干扰，先对照原页核顺序，再挑选文字、合并断行、补标题和跨页关系。
- 题注附近的 `crop` 和 `crop_options` 只供试裁。先核上下方向、边界和编号。公式须回看图，`inside_object` 是可能已含在图表中的片段。旋转或无文本页直接看原图。未出现候选不能证明无图或无漏段。
- 文献从含 References 的那页连续选到末页。`refs` 是按位置分出的片段，须查跨页、缩进和附录边界。`reader.py coverage` 的 `order_hint` 提醒核对相邻自然段的原页先后次序。PDF 抽字也可能乱序，不自动改稿。

## 规划前写齐三份 UTF-8 JSON

以下示例只示意格式。编号按 blocks 顺序从 b001 开始，包括标题、段落、图表和无字公式。pg 为从 1 开始的 PDF 页序。不要用印刷页码索引原页。

```json
{
  "title":"Original title","authors":"A. Author B. Author",
  "blocks":[
    {"h":1,"no":"","en":"Abstract","pg":1},
    {"kind":"p","pg":1,"en":"One sentence. Another sentence.","breakAt":"Another sentence."},
    {"h":2,"no":"1.1","pg":2,"en":"Setup"},
    {"kind":"figure","id":"fig1","pg":2,"crop":[60,93,520,331],"alt":"Depiction of the two groups.","en":"Figure 1. Both groups."},
    {"kind":"footnote","pg":2,"en":"† Each item counts once."}
  ],
  "audit":{}
}
```

- **layout.json** 使用上面的结构。原题、署名照录，多作者间以单空格区分。h 取 1、2、3，no 始终用原有编号字符串。kind 可用 p、footnote、info、figure、table、equation。作者单位、通讯和致谢要有去处。相邻且不可拆的推导、条件与例证可设同一个 lock 字符串。单块支持一个精确 breakAt，取下一页首段唯一的开头。跨三页以上的段落按完整句分成连续块，记下原段关系，保留原句。
- 独立图、影像表、公式的 crop 是左上角为原点的 PDF 点数 [左,上,右,下]。同一原图只出现一次，裁到图边并保留适度白边。不要将题注也裁入。编号用 fig1、tab1、eq1 等，正文中唯一且不与高亮重合的 Figure 1、Table 1 自动链接。en 是原题注，无题注填空串并提供精确 alt。用图保存无法忠实转写的公式，保留变量、下标和单位。
- 简单表格可用 `{"kind":"table","id":"tab1","pg":2,"alt":"Latency by run","en":"Table 1. Latency","rows":[["Run","Time (s)"],["A","0.020"]]}`。首行列名，后续各行等宽。单元格用原文字符串，保留单位、前导零、空值和注号。可同时给 crop 以便点「查看原表」，只有 rows 时可以回到原页。逐格查原页，不确定的合并表头、复杂公式表只用图。objects.json 仍须覆盖所有裁图，只有 rows 的表可选填说明。
- **bib.json** 写 `{"refs":[{"text":"…","pg":7}],"pg":7}`。同题、近似题、重复条目照录，别从网络补条目。若文献后有附录，另填 insert_after 指明置于第几个块后。无参考文献时 refs 为空数组。保留引文原语种、作者年份后缀和链接。
- **glossary.json** 是全篇共享的英中词表。每个值填标准译名或可接受译名数组。可在字符串译名后用全角括号写语境说明，脚本只比对括号前的译名。用户提供的术语约定优先。未经允许不要带入个人语料。

先在任务目录执行 reader.py coverage。它按页对比抽取文本和底稿，提示疑似缺文、多文或无可用文本的页。check_with 列出同页裁图，一起查，避免把图内文字再抄进正文。每页仅给定位线索，短句、位置和公式仍以原页为准。核完版面与文献分界再 plan。按原顺序冻结 6 个基础输入文件与可选的 workflow.json、段落编号和每批任务。禁止把整篇发给每路译者。

## 组装前填写

- front.json 必填 zh 中文标题、intro 三条中文字符串，依次为研究背景、待解问题、核心观点与条件，合计约 150–220 字。另填 intro_sources，三组各列一个或多个支撑块，例如
  `{"zh":"中文标题","intro":["背景…","问题…","结论与限制…"],"intro_sources":[["b002"],["b003","b007"],[{"id":"b018","quote":"only when"},"b020"]]}`
  一般填块号就够，涉及限定或争议可给块内唯一英文片段。原句定位不证明推断成立。逐行核对作者主张、条件和解释性例子，别把例子写成实验事实。依据只供校对，不占阅读页。可选 journal、issue、meta、url、italic，末项只能是英文原题里自然的短词。标明版本，勿把预印本版本日期当发表时间。
- byline.json 可选，填完整姓名数组；用空格拼接必须等于 authors。手机优先在作者间换行。
- 有裁图就填 objects.json。每个带 crop 的 ID 都要有对应条目，值为中文字符串数组。保留图中的条件、方向、坐标单位、表注、方法名和动作主体。纯符号图核完后显式填 []。脚注可用 anchors.json 将段内唯一符号绑定到实际脚注，例如 `{"b033":[["†","b041"]]}`。同页有多条脚注时禁止只凭符号全局匹配。
- 独立勘误写在 corrections.json。以 b 编号为键，每项填 `{"before":"初稿 review.jsonl 的 before","why":"原文证据与理由","after":"修订后完整回答或对象"}`。有 cuts、marks 或 note 时保留整套对象，勿误删。对图内文字使用 legend_fixes.json，以图 ID 为键，before 用 reader.fp(原数组)，after 为完整修订数组。多条修改合并为一个最终补丁，始终以原始回执为基准。最终 review.jsonl 会被再生成，先存独立初校稿。
