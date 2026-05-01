"""
Agent 编排器 — 实现 ReAct (Reasoning + Acting) 多步推理循环
"""

import json
import time
from datetime import datetime

from .llm import LLMClient
from .tools import TOOL_DEFINITIONS, TOOL_FUNCTIONS, TOOL_NAME_MAP
from .prompts import SYSTEM_PROMPT, REPORT_TEMPLATE


class DocumentAnalysisAgent:
    """文档分析 Agent — 多步推理 + 工具调用 + 报告生成"""

    def __init__(self, llm: LLMClient, verbose: bool = True):
        self.llm = llm
        self.verbose = verbose
        self.max_iterations = 10

    def log(self, msg: str):
        if self.verbose:
            print(f"  [{datetime.now().strftime('%H:%M:%S')}] {msg}")

    def run(self, filepath: str) -> str:
        """主入口：对指定文档执行完整分析"""
        
        self.log(f"🚀 开始分析文档: {filepath}")
        
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"请分析以下文档：\n\n文档路径: {filepath}\n\n请按照工作流程逐步分析并生成报告。"},
        ]

        iteration = 0
        tool_results = {}
        final_report = ""

        while iteration < self.max_iterations:
            iteration += 1
            self.log(f"🔄 推理步骤 #{iteration}...")

            try:
                response = self.llm.chat_with_tools(messages, TOOL_DEFINITIONS)
            except Exception as e:
                self.log(f"❌ LLM 调用失败: {e}")
                raise

            # 检查是否有 tool_calls
            if "tool_calls" in response and response["tool_calls"]:
                # 添加助手消息
                messages.append({
                    "role": "assistant",
                    "content": response.get("content") or "",
                    "tool_calls": response["tool_calls"],
                })

                for tc in response["tool_calls"]:
                    func_name = tc["function"]["name"]
                    try:
                        args = json.loads(tc["function"]["arguments"])
                    except json.JSONDecodeError:
                        args = {}

                    self.log(f"  🛠️ 调用工具: {func_name}({json.dumps(args, ensure_ascii=False)[:80]})")

                    # 执行工具
                    func = TOOL_FUNCTIONS.get(func_name)
                    if func:
                        try:
                            result = func(**args)
                        except Exception as e:
                            result = json.dumps({"error": str(e)}, ensure_ascii=False)
                    else:
                        result = json.dumps({"error": f"未知工具: {func_name}"}, ensure_ascii=False)

                    tool_results[func_name] = result

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result,
                    })

                    self.log(f"  ✅ 工具返回 ({len(result)} 字符)")
            else:
                # 没有 tool_calls — LLM 输出最终报告
                content = response.get("content", "")
                if content:
                    final_report = content
                    self.log(f"📄 Agent 输出完成 ({len(content)} 字符)")
                break

        # 后处理：如果没有自动保存，我们强制保存
        if "save_report" not in tool_results:
            self.log("💾 自动保存报告...")
            import os
            base = os.path.splitext(os.path.basename(filepath))[0]
            filename = f"analysis_report_{base}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            
            report = self._ensure_report(final_report, filepath)
            save_func = TOOL_FUNCTIONS["save_report"]
            save_result = save_func(report, filename)
            saved = json.loads(save_result)
            self.log(f"✅ 报告已保存: {saved['path']}")
            return saved["path"]
        else:
            saved = json.loads(tool_results["save_report"])
            return saved["path"]

    def _ensure_report(self, report: str, filepath: str) -> str:
        """确保报告是完整的 Markdown"""
        if report and len(report) > 100:
            return report

        # 读取基础信息
        import os
        from .tools import read_document, analyze_structure, extract_entities

        doc_raw = json.loads(read_document(filepath))
        struct_raw = json.loads(analyze_structure(doc_raw.get("full_content", "")))
        entities_raw = json.loads(extract_entities(doc_raw.get("full_content", "")))

        content = doc_raw.get("full_content", "")
        # 用 LLM 生成深度分析
        try:
            analysis_prompt = f"""
你是一位资深分析师。基于以下文档信息，生成深入分析。

文档内容:
{content[:3000]}

文档结构:
{json.dumps(struct_raw, ensure_ascii=False)[:1000]}

提取的关键信息:
{json.dumps(entities_raw, ensure_ascii=False)[:1000]}

请提供：
1. 对文档核心内容的一句话总结
2. 文档中反映出的关键趋势或重点
3. 如果这是一个项目文档，指出潜在的风险或盲点
4. 如果是会议记录，提取未明确表达的分歧或隐忧
5. 3-5条改进建议

格式：用 Markdown 列表，清晰分点。
"""
            analysis = self.llm.chat([
                {"role": "system", "content": "你是一名资深分析师，输出简洁有力。"},
                {"role": "user", "content": analysis_prompt},
            ])
        except Exception:
            analysis = "*（LLM 深度分析不可用，请配置 API Key 以获取最佳分析效果）*"

        report = REPORT_TEMPLATE.format(
            filename=doc_raw.get("filename", "未知"),
            size=f"{doc_raw.get('size_bytes', 0) / 1024:.1f} KB",
            time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            lines=str(doc_raw.get("line_count", 0)),
            executive_summary=self._gen_exec_summary(content, struct_raw),
            structure_analysis=self._gen_structure_section(struct_raw),
            key_info=self._gen_key_info_section(entities_raw),
            deep_analysis=analysis,
            suggestions=self._gen_suggestions(entities_raw),
        )
        return report

    # ── 以下为报告的各个 section 生成逻辑 ──────────────

    def _gen_exec_summary(self, content: str, struct: dict) -> str:
        lines = content.strip().split("\n")
        first_meaningful = ""
        for line in lines:
            s = line.strip()
            if s and not s.startswith("#"):
                first_meaningful = s[:100]
                break

        heading_texts = [h["text"] for h in struct.get("headings", [])]
        topics = heading_texts[:5] if heading_texts else ["（无明确章节标题）"]

        summary = f"本文档共 {struct.get('total_lines', 0)} 行，"
        summary += f"包含 {struct.get('heading_count', 0)} 个章节标题，"
        summary += f"约 {struct.get('word_count_approx', 0)} 字。\n\n"
        summary += f"涉及主题：{'、'.join(topics)}\n\n"
        if first_meaningful:
            summary += f"> 文档开头：{first_meaningful}..."
        return summary

    def _gen_structure_section(self, struct: dict) -> str:
        headings = struct.get("headings", [])
        if headings:
            lines = []
            for h in headings:
                prefix = "  " * (h["level"] - 1)
                lines.append(f"{prefix}- {'#' * h['level']} {h['text']}")
            return "文档采用以下结构：\n\n" + "\n".join(lines)
        return "本文档为无标题结构的纯文本段落。总体段落数：{}".format(struct.get("paragraph_count", 0))

    def _gen_key_info_section(self, entities: dict) -> str:
        parts = []
        
        if entities.get("dates_found"):
            parts.append("**涉及日期：** " + "、".join(entities["dates_found"][:10]))
        
        if entities.get("key_metrics"):
            metrics_str = "、".join([f"{m['value']}({m['type']})" for m in entities["key_metrics"][:10]])
            parts.append(f"**关键指标：** {metrics_str}")
        
        if entities.get("section_headings"):
            parts.append("**章节标题：** " + "、".join(entities["section_headings"][:10]))

        if entities.get("action_items_or_list_items"):
            items = entities["action_items_or_list_items"][:10]
            parts.append("**列表项/要点：**\n" + "\n".join([f"- {i}" for i in items]))

        return "\n\n".join(parts) if parts else "（未提取到结构化关键信息）"

    def _gen_suggestions(self, entities: dict) -> str:
        suggestions = []
        
        if entities.get("dates_found"):
            suggestions.append("涉及多个日期/时间节点，建议建立时间线或甘特图进行可视化管理。")
        
        if entities.get("key_metrics"):
            suggestions.append("包含量化指标，建议对关键指标设置追踪机制，定期对比实际值与目标值。")

        if entities.get("action_items_or_list_items"):
            suggestions.append("文档包含多个要点/待办项，建议明确责任人（Owner）和截止日期（Deadline）。")

        suggestions.append("建议定期对文档进行版本管理和更新，记录变更历史。")

        return "\n".join([f"{i+1}. {s}" for i, s in enumerate(suggestions)])
