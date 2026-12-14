# 示例（合成，非正式案例）

本目录是**最小调用示例**的合成输入，用于说明接口与完整流程，**不代表任何正式
案例，也不是预制答案**。

- `paper.txt`：一段虚构论文文本（明确虚构），演示 `pdf_extract.py --text-file`。
- `case.json`：虚构输入契约示例，演示 `case_id` 与 `output_contract` 的形状。
- `slideplan.example.json`：虚构页级大纲示例，演示 `build_pptx.py` 的输入 schema。

正式测评时，平台提供真实的 `/input/case.json`、`/input/task.md`、论文 PDF 与模板
PPTX，Skill 按 `SKILL.md` 流程实际运行，不用本目录的内容。
