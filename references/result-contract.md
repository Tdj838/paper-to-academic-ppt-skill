# 运行时结果契约（result.json）

每个案例返回一份结构化结果 `/app/output/result.json`。必须逐字保留原
`output_contract` 的全部字段及 `case_id`；未覆盖字段在 `contract_answers` 中给值，
仍缺的列入 `contract_coverage.missing` 并说明，不得留空装作完成。

## 1. 解析 output_contract

`/input/case.json` 的 `output_contract` 可能是三种形状（脚本与人工检查都兼容）：

- **dict**：`{"deck": ..., "slides": ..., "evidence_map": ...}` → 字段名即键；
- **list**：`["deck", "evidence_map", ...]` → 每个元素是字段名；
- **{"fields": [...]}**：`{"fields": [{"name": "deck"}, ...]}` → 取每个元素的 `name`。

## 2. 固定字段（写满真实值）

```json
{
  "case_id": "原 case_id",
  "status": "success | success_with_warnings | partial | failed | unable",
  "status_reason": "一句话说明为何是这个状态",
  "presentation": {
    "narrative": ["问题", "方法", "结果", "限制"],
    "slides": [{"no": 1, "purpose": "problem", "claim": "...",
                "evidence_refs": ["Fig.3"], "source_loc": "§3.2 / p.7"}],
    "deck_file": "/app/output/deck.pptx",
    "previews": ["/app/output/previews/page-1.png"]
  },
  "evidence_map": [
    {"slide_no": 1, "claim": "...",
     "sources": [{"ref": "Fig. 3", "type": "figure",
                  "locator": "§3.2 / p.7", "verbatim": "...",
                  "confidence": "exact"}]}
  ],
  "artifacts": {
    "deck": "/app/output/deck.pptx",
    "slideplan": "/app/output/slideplan.json",
    "evidence_map": "/app/output/evidence_map.json",
    "paper_digest": "/app/output/paper_digest.md",
    "preview_pdf": "/app/output/deck.pdf",
    "previews": ["/app/output/previews/*.png"]
  },
  "sources": [{"claim": "...", "source": "paper Fig.3 / p.7",
               "value": "...", "confidence": "exact"}],
  "uncertainty": ["材料缺口/冲突/未验证/降级项"],
  "change_records": [{"anchor": "slide N / paper loc", "before": "...",
                      "after": "...", "reason": "..."}],
  "human_confirm": ["需人工确认的项"],
  "contract_answers": {"任意未覆盖契约字段": "真实值"},
  "contract_coverage": {"present": [], "missing": [], "check": {}},
  "verification": [{"check": "deck_structural", "result": "pass|fail",
                    "detail": "..."}],
  "run_meta": {"skill": "paper-to-academic-ppt", "python": "...",
               "build": "...", "render": "...", "template": "..."}
}
```

## 3. status 语义

| status | 何时使用 |
|---|---|
| `success` | 全部页完成，deck 结构校验通过，契约字段齐备，渲染有预览，证据可回溯 |
| `success_with_warnings` | 结果可用，但有非阻断警告（如个别图未提取、字体降级） |
| `partial` | 有可交付部分（如 deck 已生成但渲染/证据未完成）；写明限制 |
| `failed` | 论文/模板不可读，或 deck 无法生成 |
| `unable` | 输入或工具缺失，无法开始 |

只有全部核验后才标 `success`；部分产物必须明确限制。不得编造数字、版本、日志、
哈希、运行结果或已完成的检查。

## 4. 交付物（/app/output/）

- 可编辑演示 `deck.pptx`（页级结构 + 备注 + 模板版式）；
- 渲染预览 `deck.pdf` 与 `previews/*.png`（用于复核，无本地渲染器时用 office-renderer 工具）；
- 页级证据映射 `evidence_map.json`；
- 页级大纲 `slideplan.json`（可复跑）；
- 论文摘要 `paper_digest.md`（页面锚定文本）；
- 溯源 `result.json`（sources/uncertainty/change_records/verification）。

可编辑 Office 产物（deck.pptx）必须有真实渲染的 PDF/PNG 预览；渲染不出来的
deck 视为未复核，状态降级并在 `uncertainty` 说明。
