# 证据定位与保真规则

评分判「结果正确性」与「可核验性」：每页数字、单位、方法名、结论与论文一致，
图表编号与正文引用对得上，且每页能回溯到论文的图/表/章节/页码。本文件是硬规则。

## 1. 证据类型与定位格式

| type | 含义 | locator 示例 |
|---|---|---|
| `figure` | 论文图 | `Fig. 3 / p.7` |
| `table` | 论文表 | `Table 2 / p.8` |
| `equation` | 公式 | `Eq. (4) / §3.2` |
| `section` | 章节/段落结论 | `§4.2 / p.10` |
| `data` | 数值/单位 | `p.9, "92.3% ± 1.1"` |

`ref` 用论文里的**原始编号**（Fig. 3、Table 2、Eq. (4)），不要自己重新编号。
`locator` 写论文内定位（章节 + 页码，页码以 `paper_digest.json` 的 page 为准）。

## 2. 数字与单位保真

- 搬运数字必须逐字：`92.3%` 不写成 `92%` 或 `92.30%`；`± 1.1` 保留。
- 单位保留原样与换算说明：论文写 `kJ·mol⁻¹` 就写 `kJ·mol⁻¹`，不改成 `kJ/mol`
  （除非在备注说明等价）。禁止「搬运中被改写」。
- 方向性结论保真：`A 优于 B` 不写成 `B 劣于 A 且无差异`；显著性水平（p 值、
  置信区间）照抄。
- 不确定的数值：照引原文并在 `human_confirm` 标注，不自行推断。

## 3. 图表类型甄别（防张冠李戴）

| 情形 | 处理 |
|---|---|
| 示意图（流程图/架构图） | 可放页面讲方法，但 `evidence.type` 写 `figure` 且 `caption` 注明「示意，非实验数据」 |
| 实验数据图（带误差棒/坐标轴/数值） | 是主证据，claim 必须与其一致 |
| 他人结果 / 引用文献的图 | 不得当本文结果展示；若要对比，页面与备注都注明「引自 [作者]」 |
| 公式为图片（无文本层） | 用 `pdf-render-tool`/`ocr-tool` 识别；识别不出则标 `uncertainty`，不编造 |
| 图注与正文编号错位 | 以 `paper_digest` 实际检测到的编号为准，正文引用按实际编号对齐 |

## 4. 页级证据映射（evidence_map.json）

最终交付 `output/evidence_map.json`，每页至少一条：

```json
{
  "slide_no": 3,
  "claim": "本方法在高噪声下仍保持高准确率",
  "sources": [
    {"ref": "Fig. 4", "type": "figure", "locator": "§4.2 / p.9",
     "verbatim": "… 20% noise: 92.3% …", "confidence": "exact"}
  ]
}
```

- `confidence`：`exact`（逐字引用）/ `paraphrased`（改写为短语但未改事实）/
  `inferred`（合理推断）/ `unverified`（未能核对）。
- `verbatim` 从 `paper_digest` 复制，不要凭记忆写。
- 页面「来源行」（source_loc）与 `evidence_map` 必须一致。

## 5. 无法核验时的处置

- 图无法提取、公式为图片且 OCR 失败、PDF 加密 → 在 `uncertainty` 写明，
  `status` 降为 `partial` 或 `success_with_warnings`，不装作完成。
- 论文没有的内容 → 不写成结论，列入 `human_confirm`。
- 材料与领域标签冲突 → 以实际文件为准，并在 `uncertainty` 记录。
