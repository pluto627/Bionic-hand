#!/usr/bin/env python3
"""
GPT-OSS 20B 快速对话脚本
适用于 MacBook M4 Pro
"""

import subprocess
import sys
import os

def run_ollama_chat(prompt):
    """运行Ollama对话"""
    try:
        result = subprocess.run(
            ['ollama', 'run', 'gpt-oss:20b', prompt],
            capture_output=True,
            text=True,
            timeout=300  # 5分钟超时
        )
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return "❌ 响应超时，请稍后重试"
    except Exception as e:
        return f"❌ 错误: {e}"

def interactive_chat():
    """交互式对话"""
    print("🤖 GPT-OSS 20B 对话助手")
    print("输入 'quit' 或 'exit' 退出")
    print("输入 'help' 查看帮助")
    print("-" * 50)
    
    while True:
        try:
            user_input = input("\n💬 你: ").strip()
            
            if not user_input:
                continue
                
            if user_input.lower() in ['quit', 'exit', '退出']:
                print("👋 再见！")
                break
                
            if user_input.lower() == 'help':
                show_help()
                continue
                
            print("\n🤖 AI: 正在思考...")
            response = run_ollama_chat(user_input)
            print(f"\n{response}")
            
        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except Exception as e:
            print(f"❌ 发生错误: {e}")

def show_help():
    """显示帮助信息"""
    help_text = """
📚 使用帮助:

1. 基本对话: 直接输入你的问题
2. 代码生成: "请用Python写一个..."
3. 创意写作: "请写一个关于...的故事"
4. 学习辅导: "请解释一下..."
5. 翻译: "请把这句话翻译成英文"

💡 提示:
- 模型响应时间约20-30秒
- 支持中英文对话
- 可以处理复杂问题
- 支持多轮对话

🔧 性能优化:
- 你的M4 Pro + 48GB内存配置完美
- 建议在对话前清理内存: sudo purge
"""
    print(help_text)

def quick_question():
    """快速提问模式"""
    if len(sys.argv) < 2:
        print("❌ 请提供问题")
        print("用法: python quick_chat.py '你的问题'")
        return
        
    question = ' '.join(sys.argv[1:])
    print(f"💬 问题: {question}")
    print("\n🤖 AI: 正在思考...")
    
    response = run_ollama_chat(question)
    print(f"\n{response}")

def main():
    """主函数"""
    if len(sys.argv) > 1:
        # 命令行模式
        quick_question()
    else:
        # 交互模式
        interactive_chat()

if __name__ == "__main__":
    main() 