# 论文精读反例集

维护脚本时读。正常制稿不必加载本页。复现用合成材料，无需论文、联网或模型调用。

| 编号 | 不能接受的做法 | 期望行为 | 验证入口 |
|---|---|---|---|
| B01 | 底稿漏一句或重复一段，靠“译文条数等于底稿条数”证明完整 | 从 PDF 抽出的页文本反查，给出疑点与原页。裁图里的字在图上确认，不抄成正文 | bad_cases / missing_or_duplicate、single_missing_qualifier |
| B02 | 把正文里的 [PAGE 02] 识别成分页，把扫描页当作空白 | 按页指纹拆分，扫描页转人工核图，跨页段落和文献计入各自页 | bad_cases / literal_page、scan、crosspage |
| B03 | 用一处找不到的引文证明导言正确，或只核正文 | 每行至少有一个来源，可关联多段。片段必须唯一命中。首屏单独计入校对并比对实际页面 | bad_cases / intro_basis，smoke / review-gap |
| B04 | 改稿后照搬旧回执，或因改了一句重审全书 | 版本及报告内容可核验。只复核变化、直接相邻块和已登记依赖。单改导言只复核导言 | bad_cases / delta，smoke / review-front |
| B05 | 把 30% 译成 3%，把 5 ms 译成 5 秒，把相关说成因果 | 只提示，结合上下文裁决。30 percent 与百分之30、5 ms 与 5 毫秒应视为可接受对应 | bad_cases / semantic_triage |
| B06 | 遇无题注图就停止查找交接正文，或按文本排序把 b1000 放到 b101 之前 | 保留切口两侧的实际译文、夹图和空图注确认，沿用底稿顺序 | bad_cases / unlabelled_figures |
| B07 | 脚注跨两处点译或与高亮、图表链接冲突 | 组装时定位并停止。相邻且不重叠允许通过 | bad_cases / footnote_intervals |
| B08 | 无效层级、类型、表格既无裁图又无合格数据行或非文字旁注标题混入正文 | 在输入处说明具体块号 | bad_cases / bad_fields |
| B09 | 交付文件已写出，浏览器检查失败却留下正式副本 | 只撤回本次创建的文件，允许重试，已有文件不能覆盖 | bad_cases / delivery_rollback，smoke / delivery |
| B10 | 同页互换两个正文段后字数仍相符 | 用唯一开头提示倒序，查看原页裁决 | bad_cases / reversed_prose |
| B11 | 切分后把第二处词标在第一处，或因扩展字符错位 | 核对整段次数、单元位置及浏览器实际标记 | bad_cases / repeated_mark 与 smoke |
| B12 | 表格漏列或把 0.020 改成 0.02 | 仅接受等宽字符串表，核对每一格与页面，复杂表保留图 | bad_cases / native_table 与 smoke |
| B13 | 旧提示词和生产协议并存，照着过时示例填导言导致组装中断 | 查入口、失效引用和母版内嵌提示词，用现有校验器跑文档中的导言、表格与高亮示例 | bad_cases / document_routes、document_examples、invalid_intro_basis |
| B14 | 无影印的演示页点击隐藏按钮超时，或有影印的页面漏图却跳过验收 | 从输入判断应有页数，再核对控件、实际图像和解码数。无影印时仍核正文、标题和交互 | CI / demo 与 smoke |
| B15 | “当前、人才、可靠性、可观”掩盖漏译，直接禁用单字又误报“才能、可能、可以” | 固定英文，分别给出保留和丢失限定的中文。两边一起测 | bad_cases / scope_and_certainty_pairs |
| B16 | 审校意见未处置或误填已改 | 逐条核对处置、原字段与复核版本，全量重核也保留已登记意见 | bad_cases / disposition 与 smoke |
| B17 | 只复核下游标题，遗漏实际引用前提的段落 | 包含同段范围首个正文及显式使用处，排除其他范围 | bad_cases / dependency 与 smoke |
| B18 | 编号相同却把图写成表，或把子图 b 写成 a | 明确冲突须复核，中文数字、合写与区间避免强拦 | bad_cases / reference_pairs 与 smoke |
| B19 | 页面能操作，纸色、字号或分栏已偏离设计 | 在默认桌面和手机宽度检查计算样式 | browser / design |
| B20 | 演示页面与当前母版或样例不一致 | 用同一生成器重建并逐字节比较 | CI / demo |
| B21 | 并发提交同一批导致覆盖，或跨系统续写损坏旧回执 | 两份不同答卷各提交两次，仅一次生效。能区分重放与冲突，续写不改变原字节 | bad_cases / concurrent_submit_and_resume |
| B22 | 机器已有浏览器仍反复下载，或无法启动却继续交付 | 复用已验环境，缺失才补，显式路径错误需报错 | bad_cases / setup 与 CI 二次运行 |
| B23 | 页图预览误画推测框、错页或覆盖底稿 | 只导出所选页，按正式 crop 标框，无底稿时输出原页 | smoke / preview_page |
| B24 | 另写译文被误拦，或拼错修订字段却通过 | 允许唯一的新片段，拒绝未知字段、未改原句和其他位置残留的旧文 | bad_cases / alternative_revision_is_exact_and_scoped，smoke / delta3 |
| B25 | 换目录交付同名文件破坏候选验收报告 | 拒绝 candidate.html 及大小写变体，保留原报告 | bad_cases / reserved_name_protects_build_report |
| B26 | 同步或替换失败后留下临时稿 | 保留旧文件，清掉本次临时文件 | bad_cases / save_cleans_up_after_failure |
| B27 | 跨页锚点缺失或重复时无法定位 | 指出 breakAt 所在的块号和 PDF 页码 | bad_cases / break_at_identifies_block |

## 需要人或 Agent 判断的反例

| 原句 | 误读 | 可接受的译法 | 检查问题 |
|---|---|---|---|
| Not all models improved. | 所有模型都没有提升。 | 并非所有模型都有提升。 | 否定整个集合还是部分成员？ |
| We found no significant difference. | 两组效果完全相同。 | 未发现显著差异。 | “未发现”是否被说成“已证实”？ |
| The change may help when samples are independent. | 这一改动有效。 | 样本彼此独立时，这一改动可能有帮助。 | 条件与推测语气是否同时保留？ |
| A is associated with B. | A 导致了 B。 | A 与 B 相关。 | 作者有没有给出因果依据？ |

即使自动检查沉默，也要回看影响结论的原句。只在调整规则时挑相关反例对照，勿把所有句子都变成分类任务。

## 对照样本

改验收逻辑时，在独立仓库内用 `"$PY" -B scripts/browser.py ../../docs/demo.html` 验证公开示例（从技能目录执行，报告写入当前目录，可改在临时目录用绝对路径运行）。这份示例有两段双语正文，没有影印页和导言。手动反例可在临时副本中让无影印页的原页按钮可见，或在有影印的副本中移除图像但保留页数据。两者都应失败。

独立仓的演示数据在 `docs/demo-data.json`。设计变更时复核效果，再同步演示页和相应断言。从技能目录核对演示页可执行以下命令。

```sh
demo_dir=$(mktemp -d)
"$PY" -B scripts/render.py assets/reader.html ../../docs/demo-data.json "$demo_dir/demo.html"
cmp "$demo_dir/demo.html" ../../docs/demo.html
```

改语义提示时，先对同一份已核译稿比较新旧提醒的编号和类别，回看新增和消失的原句。提醒数相同也要检查位置。图片压缩、脚本版本和整页文件哈希不作为正文是否改变的判据。

## 修改技能时

改动行为时，同步更新[主入口](../SKILL.md)指向的对应规范。每项规则只在负责该阶段的文档定义一次，其他位置链接过去。改母版时分别打开空白页和生成后的阅读器。下列测试只用于维护。

## 运行

- 快速回归用 `"$PY" -B evals/bad_cases.py`，只用 Python 标准库。
- 集成回归另需 reportlab 和浏览器依赖。执行 `"$PY" -B scripts/doctor.py --smoke` 及 `"$PY" -B evals/smoke.py`，用临时模拟论文。仅在维护时运行。
- 只有更改触发边界时才在新会话按 trigger-prompts.csv 盲测。先发送 prompt，再对照 should_trigger 和 expected_evidence。格式通过不能作为真实触发证据。
- read-08 至 read-13 覆盖离线精读、断点续做，以及只裁图、解释短语或制作摘要网页等相近请求。
