"""
Agent 可调用的工具集 — 每个 Tool 是一个可被 LLM 调用的函数
"""

import os
import json
import hashlib
from datetime import datetime
from collections import Counter
from typing import Any


# ── 工具描述（供 LLM 的 tools 参数使用） ──────────────────────

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "read_document",
            "description": "读取文档内容。支持 .txt / .md / .json / .csv 格式。",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "文档文件路径（绝对路径或相对路径）",
                    }
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_structure",
            "description": "分析文档结构：章节划分、标题层级、段落统计",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "文档全文内容",
                    }
                },
                "required": ["content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_entities",
            "description": "从文档中提取关键实体：人名、日期、项目名、数字指标等",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "文档全文内容",
                    }
                },
                "required": ["content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_report",
            "description": "将最终分析报告保存到 output 目录",
            "parameters": {
                "type": "object",
                "properties": {
                    "report": {
                        "type": "string",
                        "description": "完整的分析报告 Markdown 内容",
                    },
                    "filename": {
                        "type": "string",
                        "description": "输出文件名（不含路径，例如 report.md）",
                    },
                },
                "required": ["report", "filename"],
            },
        },
    },
]

TOOL_NAME_MAP = {t["function"]["name"]: t for t in TOOL_DEFINITIONS}


# ── 工具实现 ──────────────────────────────────────────────


def read_document(filepath: str) -> str:
    """读取文档内容"""
    path = os.path.abspath(filepath)
    if not os.path.exists(path):
        return f"[错误] 文件不存在: {path}"
    
    _, ext = os.path.splitext(path)
    ext = ext.lower()

    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except UnicodeDecodeError:
        with open(path, "r", encoding="gbk") as f:
            content = f.read()

    info = {
        "filename": os.path.basename(path),
        "size_bytes": os.path.getsize(path),
        "extension": ext,
        "line_count": content.count("\n") + 1,
        "char_count": len(content),
        "preview": content[:200] + ("..." if len(content) > 200 else ""),
        "full_content": content,
    }
    return json.dumps(info, ensure_ascii=False, indent=2)


def analyze_structure(content: str) -> str:
    """分析文档结构"""
    lines = content.split("\n")
    headings = []
    word_count = 0
    para_count = 0

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            level = len(stripped.split()[0])
            headings.append({"level": level, "text": stripped.lstrip("#").strip()})
        elif stripped == "":
            pass
        else:
            word_count += len(stripped.replace(" ", ""))
            if stripped:
                para_count += 1

    result = {
        "total_lines": len(lines),
        "total_chars": len(content),
        "word_count_approx": word_count,
        "paragraph_count": para_count,
        "heading_count": len(headings),
        "headings": headings,
        "structure_type": (
            "结构化文档" if len(headings) > 0 else "非结构化文本"
        ),
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


def extract_entities(content: str) -> str:
    """基于规则的实体提取（实际生产环境应使用 NER 模型）"""
    import re

    text = content

    # 日期提取
    date_patterns = [
        r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?",
        r"\d{1,2}月\d{1,2}日",
        r"\d{4}[-/]\d{1,2}",
    ]
    dates = []
    for p in date_patterns:
        dates.extend(re.findall(p, text))

    # 金额/数字指标
    number_patterns = [
        (r"\d+\.?\d*%", "百分比"),
        (r"[¥￥]\s*\d+\.?\d*[万亿]?", "金额"),
        (r"\d+\.?\d*\s*(万|亿)\s*[元美元]", "金额"),
    ]
    metrics = []
    for pattern, label in number_patterns:
        matches = re.findall(pattern, text)
        for m in matches:
            metrics.append({"type": label, "value": m})

    # Markdown / 标题
    headings = re.findall(r"^#{1,6}\s+(.+)$", text, re.MULTILINE)

    # 项目编号（1. 2. 3. 或 (1) (2) (3)）
    items = re.findall(r"(?:^|\n)\s*(?:\d+[.、）\)]|[-*])\s+(.+)$", text, re.MULTILINE)
    items = [i.strip() for i in items if len(i.strip()) > 3]

    result = {
        "dates_found": sorted(set(dates))[:20],
        "key_metrics": metrics[:20],
        "section_headings": headings[:20],
        "action_items_or_list_items": items[:30],
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


def save_report(report: str, filename: str) -> str:
    """保存报告到 output 目录"""
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)
    return json.dumps({"status": "ok", "path": filepath, "size": len(report)}, ensure_ascii=False)


# ── 运行时派发表 ──────────────────────────────────────────

TOOL_FUNCTIONS = {
    "read_document": read_document,
    "analyze_structure": analyze_structure,
    "extract_entities": extract_entities,
    "save_report": save_report,
}
