# 页级大纲契约（slideplan.json）

`build_pptx.py` 消费的 `work/slideplan.json` 是「叙事骨架 + 版式指令」的中间层：
由模型从论文摘要提炼，再由脚本机械地落到模板版式上。所有坐标单位是**英寸**，
相对整页（13.333 × 7.5 是 16:9 默认，实际以 `template.json` 的 `slide_size_in` 为准）。

```json
{
  "case_id": "原 case_id",
  "slides": [
    {
      "layout": "Title and Content",
      "purpose": "problem",
      "claim": "一句话页级主张（本页唯一主结论）",
      "items": [
        {"kind": "placeholder", "type": "title", "idx": 0,
         "lines": ["标题"], "levels": [0]},
        {"kind": "placeholder", "idx": 1,
         "lines": ["要点 1", "要点 2", "次级要点"], "levels": [0, 0, 1]},
        {"kind": "textbox", "x": 0.5, "y": 6.6, "w": 9.0, "h": 0.6,
         "lines": ["来源：Fig. 3, §3.2, p.7"], "font_size": 11},
        {"kind": "image", "path": "fig3.png", "x": 5.0, "y": 1.6,
         "w": 4.5, "h": 3.4, "alt": "Fig. 3 结果"}
      ],
      "evidence": [
        {"ref": "Fig. 3", "locator": "§3.2 / p.7", "type": "figure",
         "caption": "原图注要点", "claim_supported": "本页主张由该图支持"}
      ],
      "speaker_notes": "讲解备注（不重复页面文字）",
      "source_loc": "§3.2, Fig. 3, p.7"
    }
  ]
}
```

## 字段说明

| 字段 | 必填 | 说明 |
|---|---|---|
| `layout` | 否 | 版式名或序号，取自 `template.json` 的 `layouts[].name`。缺省自动选含正文占位符的版式 |
| `purpose` | 建议 | 该页在主线中的角色，用受控词：`cover / agenda / background / gap / problem / objective / method / experiment / results / evidence / limitations / discussion / conclusion / thanks` |
| `claim` | 是 | 一句话主张，全页内容都必须支撑它 |
| `items` | 是 | 页面上要放置的内容，见下 |
| `evidence` | 是 | 本页证据定位，见 `evidence-rules.md` |
| `speaker_notes` | 是 | 讲解备注 |
| `source_loc` | 建议 | 本页内容的论文定位摘要（章节/图表/页码） |

## items 三种 kind

1. **placeholder**：填模板占位符。
   - `idx` 优先于 `type`（许多模板正文占位符只有 `<p:ph idx="1"/>` 而无 type）。
   - `type` 与 `template.json` 里的 `kind` 一致：`title / ctrTitle / subTitle / body / obj / dt / ftr / sldNum / pic / chart / tbl`。
   - `lines` 每条一个段落；`levels` 给缩进层级（0 起），正文列表用 0/1 表示层级。
   - 几何与字号**继承版式**，不在此处写死。

2. **textbox**：自定义文本框（版式占位符不够时用，例如大表、图注、来源行）。
   - 必须给 `x, y, w, h`（英寸）与 `lines`；`font_size` 可选（磅）。
   - 只用于占位符放不下的内容，不要用它绕过模板。

3. **image**：把抽取的论文图放进页面。
   - `path` 相对 `--images-dir`（通常 `/app/work/figures/`），或绝对路径。
   - `x, y, w, h` 英寸；`alt` 写图号。
   - 图必须来自论文（或标注来源），不能把示意图当实验数据，见 `evidence-rules.md`。

## 硬约束

- 一页一个 `claim`；要点数 3–6 条；单行尽量 ≤ 10 词/12 汉字，避免溢出。
- 页数不超过 case 给的 `max_slides`（无则默认 ≤ 12）。
- 每个数字/单位/方法名必须与 `paper_digest` 原文一致，禁止改写，见 `evidence-rules.md`。
- `speaker_notes` 不得只是 `items` 的拼接。
