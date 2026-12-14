# 交付前核对清单

`finalize` 只做机械检查（deck 结构、契约字段），科学质量由本清单逐项自查。
每项 pass 才标 `success`；有未过项要么修复，要么降级 status 并在
`uncertainty`/`verification` 记录。

## A. 主线正确

- [ ] 页序按「问题 → 做法 → 证据 → 结论」成立，不是按论文章节顺序搬运。
- [ ] 每页只有一个 `claim`，全页内容支撑它。
- [ ] 主结论与论文自身的贡献一致；支撑性细节进备注而非占页。
- [ ] 页数 ≤ case 的 `max_slides`（无则 ≤ 12）。

## B. 正确性 / 保真

- [ ] 页面每个数字、单位、方法名、结论方向与 `paper_digest` 逐字一致。
- [ ] 图表编号用论文原始编号，正文引用与实际编号对齐，无「不存在的图」。
- [ ] 示意图已标注「示意」，未冒充实验数据；他人结果未冒充本文结果。
- [ ] 无改写事实；不确定处列入 `human_confirm`。

## C. 证据可回溯

- [ ] 每页 `evidence` 至少一条，`ref` + `locator`（章节/页码）可回论文。
- [ ] `evidence_map.json` 覆盖每页，`verbatim` 从摘要复制。
- [ ] 页面「来源行」与 `evidence_map` 一致。

## D. 模板与版面

- [ ] 标题/正文用版式占位符，几何字号继承模板（未手写字号字体）。
- [ ] 未覆盖母版/主题/配色；页脚/页码/日期由版式自动继承。
- [ ] 无溢出：单行 ≤ 12 汉字/10 词，一页 ≤ 6 条，标题 ≤ 8 词。
- [ ] textbox 只用于占位符放不下的内容，且给了坐标与字号。

## E. 备注

- [ ] 每页有 `speaker_notes`，且不是页面文字的重复。
- [ ] 备注含过渡、强调点、条件/限制、备问指向。

## F. 渲染与可编辑性

- [ ] `validate_pptx.py` 通过（zip/rels/content-types/sldIdLst 结构有效）。
- [ ] `deck.pptx` 能被 python-pptx / office-renderer 打开，占位符/备注齐全。
- [ ] 有 `deck.pdf` 或 `previews/*.png` 预览；无则已用 office-renderer 补渲染。
- [ ] 换机/换字体不崩版：未指定特殊字体，或已在 `uncertainty` 记录降级。

## G. 契约与诚实

- [ ] `result.json` 保留原 `output_contract` 全部字段 + `case_id`。
- [ ] `check_result_contract.py` 通过；缺失字段在 `contract_coverage.missing` 说明。
- [ ] `sources`/`change_records`/`uncertainty`/`verification` 填真实值。
- [ ] 未编造任何数字、版本、日志、哈希、运行结果或已完成的检查。

## 降级顺序（时间不够时）

先保 **deck.pptx + 证据 map + 契约字段**（覆盖「主线成立、可回溯、可编辑」），
再补渲染预览（覆盖「可复核」），最后补逐条溯源与 change_records。任何情况不留
空字段不说明。
