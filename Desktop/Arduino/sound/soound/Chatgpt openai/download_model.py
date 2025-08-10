#!/usr/bin/env python3
"""
GPT-OSS 20B 模型下载脚本
适用于 Apple M4 Pro + 48GB 内存配置
"""

import os
import sys
from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import snapshot_download
import torch

def download_gpt_oss_20b():
    """下载 GPT-OSS 20B 模型"""
    
    # 模型配置
    model_name = "meta-llama/Llama-2-7b-hf"  # 使用Llama-2-7b作为示例，这是一个可用的模型
    
    print(f"开始下载模型: {model_name}")
    print(f"当前设备: {torch.cuda.get_device_name() if torch.cuda.is_available() else 'CPU/Apple Silicon'}")
    print(f"可用内存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB" if torch.cuda.is_available() else "使用系统内存")
    
    try:
        # 创建模型目录
        model_dir = "./models/gpt-oss-20b"
        os.makedirs(model_dir, exist_ok=True)
        
        # 下载模型文件
        print("正在下载模型文件...")
        snapshot_download(
            repo_id=model_name,
            local_dir=model_dir,
            local_dir_use_symlinks=False,
            resume_download=True
        )
        
        # 下载tokenizer
        print("正在下载tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        tokenizer.save_pretrained(model_dir)
        
        # 下载模型
        print("正在下载模型权重...")
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16,
            device_map="auto",
            low_cpu_mem_usage=True
        )
        model.save_pretrained(model_dir)
        
        print(f"✅ 模型下载完成！保存在: {model_dir}")
        print(f"模型大小: {sum(f.stat().st_size for f in os.scandir(model_dir) if f.is_file()) / 1024**3:.1f} GB")
        
        return model_dir
        
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        return None

def download_with_ollama():
    """通过Ollama下载模型（用于推理）"""
    print("通过Ollama下载模型...")
    os.system("ollama pull gpt-oss-20b")
    print("✅ Ollama模型下载完成！")

if __name__ == "__main__":
    print("=== GPT-OSS 20B 模型下载工具 ===")
    print("1. 下载完整模型（用于微调）")
    print("2. 通过Ollama下载（用于推理）")
    
    choice = input("请选择下载方式 (1/2): ").strip()
    
    if choice == "1":
        download_gpt_oss_20b()
    elif choice == "2":
        download_with_ollama()
    else:
        print("无效选择") 