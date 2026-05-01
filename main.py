#!/usr/bin/env python3
"""
📄 智能文档分析 Agent — CLI 入口

用法:
    # 直接分析文档
    python main.py examples/Project_Requirements.md

    # 使用 DeepSeek（推荐，价格极低）
    set LLM_API_KEY=sk-xxx
    set LLM_BASE_URL=https://api.deepseek.com/v1
    set LLM_MODEL=deepseek-chat
    python main.py examples/Project_Requirements.md

    # 使用 OpenAI
    set OPENAI_API_KEY=sk-xxx
    python main.py examples/Project_Requirements.md

    # 启用详细日志
    python main.py --verbose examples/Meeting_Notes.txt

支持的文件格式: .txt, .md, .json, .csv
"""

import os
import sys
import argparse

from agent.llm import LLMClient
from agent.orchestrator import DocumentAnalysisAgent


def main():
    parser = argparse.ArgumentParser(
        description="📄 智能文档分析 Agent — 多步推理 + 报告生成"
    )
    parser.add_argument("filepath", help="要分析的文档路径")
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=True,
        help="输出详细运行日志（默认开启）",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="静默模式，仅输出最终结果",
    )
    parser.add_argument(
        "--model",
        help="指定模型名称（覆盖环境变量 LLM_MODEL）",
    )
    args = parser.parse_args()

    # 检查文件是否存在
    filepath = os.path.abspath(args.filepath)
    if not os.path.exists(filepath):
        print(f"❌ 文件不存在: {filepath}")
        sys.exit(1)

    verbose = not args.quiet if args.quiet else args.verbose

    # 初始化 LLM 客户端
    api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
    base_url = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = args.model or os.getenv("LLM_MODEL", "gpt-4o-mini")

    if not api_key:
        print("⚠️  未设置 API Key！")
        print("   请设置环境变量 LLM_API_KEY 或 OPENAI_API_KEY")
        print("   推荐免费/低成本方案：")
        print("     - DeepSeek: https://platform.deepseek.com (约 ¥0.5/百万token)")
        print("     - 或使用已配置的 API Key\n")
        print("   示例: set LLM_API_KEY=sk-your-key-here")
        print("          set LLM_BASE_URL=https://api.deepseek.com/v1")
        print("          set LLM_MODEL=deepseek-chat")
        sys.exit(1)

    llm = LLMClient(api_key=api_key, base_url=base_url, model=model)

    # 创建 Agent 并运行
    agent = DocumentAnalysisAgent(llm=llm, verbose=verbose)

    if verbose:
        print(f"\n{'='*60}")
        print(f"  📄 智能文档分析 Agent")
        print(f"  📁 文件: {os.path.basename(filepath)}")
        print(f"  🤖 模型: {model}")
        print(f"{'='*60}\n")

    try:
        report_path = agent.run(filepath)
        print(f"\n{'='*60}")
        print(f"  ✅ 分析完成！")
        print(f"  📄 报告已保存: {report_path}")
        print(f"{'='*60}")
    except Exception as e:
        print(f"\n❌ 分析失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
