# paper-to-academic-ppt Skill

把一篇科研论文组织成**可讲、可核验、可编辑、符合模板**的学术 PPT：提取研究问题/
方法/结果/限制形成页级叙事主线，一页一个主张，每页挂论文的图/表/公式/章节/页码作为
证据，按给定模板生成可编辑演示文件与讲解备注，并输出渲染预览与可回溯的 `result.json`。

## 目录

```
SKILL.md                       技能主文档（工作流、验证、异常处理、预算）
README.md                      本文件
SUBMISSION.md                  提交说明（好任务/好作品/好效果）
GITHUB_URL.txt                 作品公开链接
scripts/pptx_lib.py            纯标准库 OOXML 读写器（复制模板 zip，占位符继承版式）
scripts/build_pptx.py          slideplan.json + 模板 -> deck.pptx
scripts/pdf_extract.py         论文 PDF -> 页面锚定文本摘要（图/表/公式编号检测）
scripts/validate_pptx.py       deck 结构自检（zip/rels/content-types/sldIdLst）
scripts/render.py               deck -> PDF/PNG 预览（soffice 优先）
scripts/check_result_contract.py  result.json 与 output_contract 核对
scripts/run_all.py              编排：start/extract/inspect-template/build/render/finalize
references/result-contract.md  result.json 字段与状态语义
references/slide-plan-schema.md slideplan.json 契约
references/narrative-mapping.md 论文主线提取与页结构设计
references/evidence-rules.md    图表定位与数字/单位保真规则
references/template-rules.md    模板占位符/字号/配色/溢出规则
references/speaker-notes.md     讲解备注写法
references/ppt-checklist.md     交付前核对清单
assets/demo/                    合成最小示例（明确标注虚构）
```

## 依赖与版本

- Python 3.10+（仅标准库：`zipfile`、`xml.etree.ElementTree`、`json`、`os`、`re`、`subprocess`）。
- **不依赖** python-pptx、pip 安装、LibreOffice。这些在评测沙箱不可用时，Skill 仍能生成
  可编辑 deck；渲染预览由平台 `office-renderer` 工具兜底。
- PDF 抽取优先复用已装的 PyMuPDF/pdfplumber/pypdf，无则提示用 `pdf-text-tool`。

## 适用条件与范围

- 输入：一篇论文 PDF（或已抽取的文本）、一个 PPTX 模板/起始 deck、`case.json`（含
  `case_id`、`output_contract`、可选 `audience/time/max_slides`）。
- 输出：可编辑 `deck.pptx`（占位符继承版式 + 讲解备注）、`deck.pdf`/PNG 预览、
  `evidence_map.json`、`slideplan.json`、`paper_digest.md`、`result.json`。
- 只负责「论文内容如何变成可讲、可核验、可编辑的学术 PPT」；不负责论文精读结论的生成、
  科研绘图本身的设计美化、学术写作润色。

## 完整调用步骤

```bash
SKILL_DIR=/skills/weekly-skill

# 1. 扫描输入，写 brief + 部分 result.json
python3 "$SKILL_DIR/scripts/run_all.py" start --root /input --work /app/work --out /app/output

# 2. 抽取论文（页面锚定文本 + 图/表/公式编号）
python3 "$SKILL_DIR/scripts/run_all.py" extract --root /input --work /app/work
#    无 Python PDF 库时：用 pdf-text-tool 抽到 /app/work/paper.txt 后
#    python3 "$SKILL_DIR/scripts/pdf_extract.py" --text-file /app/work/paper.txt --out-dir /app/work

# 3. 解析模板版式与占位符
python3 "$SKILL_DIR/scripts/run_all.py" inspect-template --root /input --work /app/work

# 4. （模型）读 paper_digest.md + template.json，写 work/slideplan.json

# 5. 生成 deck
python3 "$SKILL_DIR/scripts/run_all.py" build --root /input --work /app/work --out /app/output

# 6. 渲染预览
python3 "$SKILL_DIR/scripts/run_all.py" render --out /app/output

# 7. （模型）写 evidence_map.json 并回填 result.json 契约字段

# 8. 结构自检 + 契约检查
python3 "$SKILL_DIR/scripts/validate_pptx.py" /app/output/deck.pptx
python3 "$SKILL_DIR/scripts/check_result_contract.py" --case /input/case.json --result /app/output/result.json --check-files
```

## 关键设计（为什么这样做）

1. **纯标准库 OOXML 写入**：评测沙箱无 python-pptx/pip。`pptx_lib.py` 复制模板 zip
   逐字节保留母版/版式/主题，slide 占位符只写 `<p:ph type/idx>` 让几何与字号继承版式，
   自动注册 `[Content_Types].xml`、`_rels`、`sldIdLst`、notesSlides、media。
2. **叙事重写而非段落搬运**：`references/narrative-mapping.md` 规定「问题→做法→证据→结论」
   的页序与一页一主张，区分主结论与支撑细节。
3. **页级证据映射**：每页 `evidence` 回指论文图/表/公式/章节/页码，数字单位逐字保真，
   防张冠李戴（`references/evidence-rules.md`）。
4. **模板继承 + 渲染复核**：占位符继承、不覆盖母版配色页脚；`validate_pptx.py` 结构自检、
   `render.py` 出预览，换机不崩版。

## 限制与失败处理

- 见 `SKILL.md` 的「异常处理」表：PDF 加密/扫描件、公式为图片、模板损坏、字体缺失、
  页数超限等各有明确处置，均写入 `result.json` 的 `status`/`uncertainty`/`human_confirm`。
- 渲染依赖 soffice 或平台 `office-renderer`；两者皆无时 deck 仍交付但预览缺失，状态降级。

## 最小调用示例

`assets/demo/` 是合成输入（虚构论文 + 示例 case + 示例 slideplan），演示接口：

```bash
python3 scripts/pdf_extract.py --text-file assets/demo/paper.txt --out-dir /tmp/demo
python3 scripts/build_pptx.py --template /path/to/template.pptx \
    --plan assets/demo/slideplan.example.json --out /tmp/demo/demo.pptx
python3 scripts/validate_pptx.py /tmp/demo/demo.pptx
```

示意输出标明为示例，不冒充正式案例结果。
