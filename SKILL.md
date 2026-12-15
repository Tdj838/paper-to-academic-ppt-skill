---
name: paper-to-academic-ppt
description: >-
  把一篇科研论文或研究材料转成可讲、可核验、可编辑的学术 PPT：提取研究问题/方法/
  结果/限制形成页级叙事主线，一页一个主张，每页挂论文的图/表/公式/章节/页码作为证据，
  按给定模板的占位符与版式生成可编辑演示文件并写讲解备注，输出渲染预览与 result.json
  （含 sources/uncertainty/change_records/verification）。触发：论文转PPT、学术汇报、
  组会/会议/答辩幻灯片、paper to slides、academic presentation、slide deck、
  keynote、把论文做成演示、PPT 排版、演示文稿、讲稿备注、证据映射。不触发：纯数据
  分析/清洗、纯写作润色、无论文输入的图片生成、以及已有 PPT 的纯美化。
---

# 论文转学术 PPT

把论文组织成**结构清楚、证据可追溯、可编辑并符合模板**的学术汇报产物。论文是连续
叙述，PPT 是离散页：一页一个主张，主张背后挂论文里某张图、某张表或某段结论，还要
在给定模板里排得下、讲得通、打开就能放映。这**不是把段落切成行，而是一次结构重写**。

先完整阅读本文件，再按需读 `references/` 下的
`narrative-mapping.md`、`evidence-rules.md`、`template-rules.md`、
`speaker-notes.md`、`slide-plan-schema.md`、`result-contract.md`、
`ppt-checklist.md`。

## 目标与纪律（先读，再动手）

交付**真实可打开、可编辑、可复核**的 deck，而不是「看起来像 PPT 的段落搬运」。核心纪律：

1. **逐条读输入与输出契约。** 读 `/input/case.json`、`/input/task.md`（路径以运行环境
   为准）、`environment/resources.yaml`（提供时）以及实际的论文 PDF 与模板 PPTX。提取
   `case_id`、`output_contract`、`audience/time/max_slides` 等约束、论文路径与模板路径。
   实际文件是唯一事实依据；不依据错误的领域标签补造内容。
2. **尽早落盘。** 原输入只读；工作放 `/app/work`，最终产物放 `/app/output`。第一步
   `run_all.py start` 写诚实的 `result.json` 骨架（`status=partial`），之后每形成可用
   产物就更新。
3. **脚本做机械事，判断留给模型。** 脚本负责 PDF 抽取、模板解析、deck 生成、渲染、契约
   检查；模型负责叙事主线、页级主张、证据映射、备注、契约回填与科学核验。
4. **继承模板而非重造。** 写占位符只写 `<p:ph type/idx>`，几何与字号继承版式；复制模板
   zip 逐字节保留母版/版式/主题，不覆盖配色与页脚。
5. **保真与诚实。** 数字、单位、方法名、结论方向逐字保真；图/表编号用论文原始编号；每页
   能回溯到论文图/表/章节/页码；异常分别说明，不编造。

## 快速流程（900 秒 / 64 次模型请求）

> `SKILL_DIR` 为本技能目录（平台通常为 `/skills/weekly-skill`）。命令用绝对路径。
> 用 `python3`；本技能脚本**只用 Python 标准库**，不依赖 python-pptx/pip。

```bash
SKILL_DIR=/skills/weekly-skill
python3 "$SKILL_DIR/scripts/run_all.py" start \
    --root /input --work /app/work --out /app/output
```

`start` 做机械事并立即写出 `result.json`（partial）：扫描 `/input`，定位 case.json /
task.md / 论文 PDF / 模板 PPTX，写 `work/brief.md` 与 `work/sources.json`。

随后按顺序执行：

| 步 | 动作 | 命令/位置 |
|---|---|---|
| 2 | 抽取论文文本（页面锚定）：`run_all.py extract`；若脚本报 `needs_pdf_text_tool`，改用 `pdf-text-tool` 工具抽文本到 `/app/work/paper.txt`，再 `pdf_extract.py --text-file ...`；扫描/图片公式页用 `pdf-render-tool` + `ocr-tool` | 见下 |
| 3 | 解析模板：`run_all.py inspect-template` → `work/template.json` | 见下 |
| 4 | 读 `work/paper_digest.md` + `work/template.json` + `work/brief.md`，按 `narrative-mapping.md` 设计页级主张与页序，写 `work/slideplan.json`（schema 见 `slide-plan-schema.md`） | 直接读文件后写 |
| 5 | 生成 deck：`run_all.py build`（缺图时 `--images-dir /app/work/figures`） | 见下 |
| 6 | 渲染预览：`run_all.py render`；脚本报 `needs_office_renderer` 时用 `office-renderer` 工具转 PDF 并把 PNG 放 `/app/output/previews/` | 见下 |
| 7 | 写 `output/evidence_map.json`，并**回填契约字段**：把每个 `output_contract` 字段的值写入 `result.json` 顶层或 `contract_answers`（如 `deck` 写路径、`slides` 写页级大纲文本、`evidence_map` 写映射文本） | 直接读文件后编辑 |
| 8 | 按 `ppt-checklist.md` 自查；`run_all.py finalize` 跑结构校验 + 契约检查 | 见下 |

**时间不够时的降级顺序**：先保 `deck.pptx + evidence_map.json + 契约字段`（覆盖
「主线成立、证据可回溯、可编辑」），再补渲染预览（覆盖「可复核」），最后补逐条溯源与
change_records。任何情况都不留空字段而不说明。

## 输入识别与边界

1. **材料**：`case.json` 的字段名不固定（`paper`/`pdf`/`template`/`deck`/`materials`/
   `files`/`audience`/`max_slides`…）。`run_all.py start` 不依赖字段名，直接遍历 `/input`
   找 `.pdf`（论文）、`.pptx/.potx`（模板或起始 deck）、`case.json` 与 `task.md`。找不到
   论文则 `status=unable` 并说明缺什么，不猜内容。
2. **输出契约**：`output_contract` 可能是 dict、list 或 `{"fields": [...]}`，脚本三种都
   解析（见 `result-contract.md`）。契约字段先按别名表回填，未覆盖字段在
   `contract_answers` 里给值；仍缺字段列入 `contract_coverage.missing`，不得留空装作完成。
3. **材料与标签冲突**：以实际文件内容为准，在 `uncertainty` 记录「标签与内容不一致」。
4. **边界**：只负责「论文内容如何变成可讲、可核验、可编辑的学术 PPT」；不负责论文精读
   结论的生成、科研绘图本身的设计美化、学术写作润色。相邻课题产出可作为输入。

## 工程与工具链（脚本命令）

```bash
# 抽取论文（页面锚定文本 + 图/表/公式编号检测）
python3 /skills/weekly-skill/scripts/pdf_extract.py --pdf /input/paper.pdf --out-dir /app/work

# 解析模板版式与占位符
python3 /skills/weekly-skill/scripts/run_all.py inspect-template \
    --root /input --work /app/work

# 生成 deck（slideplan.json -> deck.pptx）
python3 /skills/weekly-skill/scripts/build_pptx.py \
    --template /input/template.pptx --plan /app/work/slideplan.json \
    --out /app/output/deck.pptx --images-dir /app/work/figures

# 渲染预览（soffice -> PDF -> PNG；无 soffice 则返回 needs_office_renderer）
python3 /skills/weekly-skill/scripts/render.py \
    --deck /app/output/deck.pptx --out-dir /app/output/previews

# 结构自检 + 契约检查
python3 /skills/weekly-skill/scripts/validate_pptx.py /app/output/deck.pptx
python3 /skills/weekly-skill/scripts/check_result_contract.py \
    --case /input/case.json --result /app/output/result.json --check-files
```

脚本职责与边界：

- `pdf_extract.py`：优先 PyMuPDF/pdfplumber/pypdf（无则提示用 `pdf-text-tool`）；输出
  `paper_digest.json`（每页 text/headings/figures/tables/equations）与可读 MD。检测到的
  图/表/公式编号用于证据映射，但**以模型核对为准**，脚本不替模型下结论。
- `pptx_lib.py` / `build_pptx.py`：纯标准库读写 OOXML。复制模板 zip 逐字节保留
  `slideMasters/`、`slideLayouts/`、`theme/`；slide 占位符只写 `<p:ph type/idx>` 继承几何
  与字号；自动注册 `[Content_Types].xml`、`_rels`、`sldIdLst`、notesSlides 与 media。
- `validate_pptx.py`：结构校验（zip/XML/rels 目标/content-types/sldIdLst/版式引用），
  不证明科学质量。
- `check_result_contract.py`：核对 `result.json` 是否覆盖 `output_contract` 全部字段。

脚本不能替代科学判断：必须读 `paper_digest.md` 与 `template.json` 核对每页主张是否被
论文证据支持、编号是否对得上、数字是否逐字一致，方法选择依据写进 `sources`。

## 运行时工具（按需调用）

平台通常注入这些工具，脚本失败时用之兜底：

- `pdf-text-tool` / `pdf-render-tool` / `ocr-tool`：PDF 无文本层、公式为图片、扫描件时，
  抽文本/渲染页面/OCR 识别。
- `office-renderer`：无本地 soffice 时，把 `deck.pptx` 渲染成 PDF/PNG 预览。
- `font-discovery`：字体缺失导致崩版时，查可用字体并降级。
- `browser-automation`：需要打开在线演示工具核对渲染时用。
- `latex-compiler`：论文公式重排（仅当需要且授权时），本技能不负责科研绘图设计。

## 讲解备注与证据映射

- 备注写「过渡 + 强调 + 条件/限制 + 备问指向」，**不重复页面文字**（见
  `speaker-notes.md`）。
- 每页 `evidence` 至少一条，`ref` 用论文原始编号，`locator` 写章节/页码，`verbatim`
  从摘要复制，`confidence` 标 `exact/paraphrased/inferred/unverified`（见
  `evidence-rules.md`）。

## 验证与最终交付

`finalize`（或单独 `run_all.py assemble`）会以 `slideplan.json`/`evidence_map.json` 与真实
校验结果为源，自动组装完整 `result.json`：自动回填契约字段、从 slideplan 的 `evidence` 派生
`evidence_map` 与 `sources`、写入真实 `verification`（validate 的退出码）与 `run_meta`、把
`status` 设为可核验的真实状态。因此**务必把每页证据写在 slideplan 的 `evidence` 数组里**
（`ref/locator/type/caption`），模型只需复核并在 `finalize` 后补充 `human_confirm`/`uncertainty`
等科学判断；不要依赖手写整个 result.json。

1. **主线核验**：页序是问题→做法→证据→结论，不是章节搬运；每页一个 claim；页数 ≤ 上限。
2. **保真核验**：数字/单位/方法名/结论方向与摘要逐字一致；编号对齐；示意图已标注、
   未冒充实验数据。
3. **模板核验**：占位符继承版式、未覆盖母版/配色、无溢出。
4. **渲染核验**：`validate_pptx.py` 通过；有真实 PDF/PNG 预览；换机不崩版（未指定特殊字体）。
5. **契约核验**：`check_result_contract.py` 通过；缺失字段在 `contract_coverage.missing`。
6. 最终状态只有全部核验后才标 `success`；部分产物必须明确限制。不得编造数字、版本、
   日志、哈希、运行结果或已完成的检查。

## 异常处理（Failure modes）

| 症状 | 动作 |
|---|---|
| 论文 PDF 找不到 | `status=unable`，写明缺什么；不要猜路径或补造内容 |
| PDF 无文本层 / 加密 / 扫描件 | 用 `pdf-text-tool`/`pdf-render-tool`/`ocr-tool` 抽取；仍失败则 `failed` 并保留原文件 |
| 公式为图片且 OCR 失败 | 标 `uncertainty`，不编造公式；必要时引用原文编号 |
| 图无法提取 | 用 `pdf-render-tool` 裁图；仍失败则页面只放引用，`evidence_map` 标 `unverified` |
| 模板无对应占位符 | 换版式，或用 textbox 补并记录 `uncertainty`；不覆盖母版 |
| 模板损坏/加密 | `status=unable`，写明缺什么，不重造模板 |
| 无 soffice/office-renderer 渲染 | `status=success_with_warnings` 或 `partial`，deck 仍交付但预览缺失，写明 |
| 字体缺失导致崩版 | `font-discovery` 找可用字体；不指定字体，渲染后记录 |
| 页数超限 | 删减支撑细节进备注，不缩小字号硬塞 |
| 时间/预算不足 | 保留已落盘的 partial 产物，写清卡点与下一步 |
| 契约字段缺失 | 在 `contract_answers`/`contract_coverage.missing` 说明，不留空 |

连续两次同一策略失败后停止重复，改读原始文件/日志或请求人工方向。

## 最小示意调用

`assets/demo/` 是合成输入：一段虚构论文文本、一个示例 `case.json` 与一个示例
`slideplan.json`（明确标注为虚构），不是正式案例答案。

```bash
python3 /skills/weekly-skill/scripts/pdf_extract.py \
    --text-file /skills/weekly-skill/assets/demo/paper.txt --out-dir /tmp/demo
python3 /skills/weekly-skill/scripts/build_pptx.py \
    --template /path/to/any/template.pptx \
    --plan /skills/weekly-skill/assets/demo/slideplan.example.json \
    --out /tmp/demo/demo.pptx
```

示意输出须标明为示例，不得冒充正式案例结果。

## 预算与节奏（900 秒 / 64 次模型请求）

- 1 次读契约 + 1 次 `start` + 1 次 `extract` + 1 次 `inspect-template`，1 次读摘要与
  模板、1 次写 slideplan、1 次 `build`、1 次 `render`、1 次写 evidence_map 并回填、
  1 次 `finalize`；其余留给核对与修复。
- 脚本一次性产出 deck 与预览；模型请求主要用于读任务、设计页序、核对证据与回填契约字段。
- 先落盘 partial，再增量完善；不在 900 秒内追求额外装饰。
