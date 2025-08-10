#!/usr/bin/env python3
"""
Apple M4 Pro 优化脚本
针对 GPT-OSS 20B 微调的内存和性能优化
"""

import os
import torch
import psutil
import gc
from typing import Dict, Any

class M4ProOptimizer:
    def __init__(self):
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.total_memory = psutil.virtual_memory().total / (1024**3)  # GB
        
    def get_system_info(self) -> Dict[str, Any]:
        """获取系统信息"""
        info = {
            "device": self.device,
            "total_memory_gb": self.total_memory,
            "available_memory_gb": psutil.virtual_memory().available / (1024**3),
            "cpu_count": psutil.cpu_count(),
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent
        }
        
        if self.device == "mps":
            info["mps_available"] = torch.backends.mps.is_available()
            info["mps_built"] = torch.backends.mps.is_built()
        
        return info
    
    def optimize_torch_settings(self):
        """优化PyTorch设置"""
        print("🔧 优化PyTorch设置...")
        
        # 设置线程数
        torch.set_num_threads(min(8, psutil.cpu_count()))
        
        # MPS优化
        if self.device == "mps":
            # 启用MPS内存缓存
            os.environ['PYTORCH_MPS_HIGH_WATERMARK_RATIO'] = '0.8'
            os.environ['PYTORCH_MPS_LOW_WATERMARK_RATIO'] = '0.6'
        
        # 内存优化
        torch.backends.cudnn.benchmark = True
        torch.backends.cudnn.deterministic = False
        
        print("✅ PyTorch设置优化完成")
    
    def get_optimal_batch_size(self, model_size_gb: float = 20.0) -> Dict[str, int]:
        """根据模型大小和可用内存计算最优批次大小"""
        available_memory = self.total_memory * 0.7  # 保留30%给系统
        
        # 估算不同配置的内存使用
        configs = {
            "batch_size_1": {"batch_size": 1, "grad_accum": 4, "seq_len": 2048},
            "batch_size_2": {"batch_size": 2, "grad_accum": 2, "seq_len": 1024},
            "batch_size_4": {"batch_size": 4, "grad_accum": 1, "seq_len": 512},
        }
        
        # 简化的内存估算（实际使用中需要更精确的计算）
        estimated_memory = {}
        for name, config in configs.items():
            # 基础模型内存 + 批次内存 + 梯度内存
            base_memory = model_size_gb * 0.25  # 4-bit量化
            batch_memory = config["batch_size"] * config["seq_len"] * 0.0001  # 估算
            grad_memory = model_size_gb * 0.1  # LoRA参数
            
            estimated_memory[name] = base_memory + batch_memory + grad_memory
        
        # 选择最适合的配置
        optimal_config = None
        for name, memory in estimated_memory.items():
            if memory <= available_memory:
                optimal_config = configs[name]
                break
        
        if optimal_config is None:
            # 如果都不适合，使用最保守的配置
            optimal_config = configs["batch_size_1"]
        
        return optimal_config
    
    def optimize_training_config(self) -> Dict[str, Any]:
        """生成优化的训练配置"""
        print("🔧 生成优化训练配置...")
        
        optimal_batch = self.get_optimal_batch_size()
        
        config = {
            # 批次设置
            "per_device_train_batch_size": optimal_batch["batch_size"],
            "gradient_accumulation_steps": optimal_batch["grad_accum"],
            "max_seq_length": optimal_batch["seq_len"],
            
            # 学习率设置
            "learning_rate": 2e-4,
            "warmup_steps": 100,
            "lr_scheduler_type": "cosine",
            
            # 内存优化
            "fp16": True,
            "gradient_checkpointing": True,
            "dataloader_pin_memory": False,
            "remove_unused_columns": False,
            
            # 保存设置
            "save_steps": 100,
            "eval_steps": 100,
            "save_total_limit": 3,
            
            # 其他优化
            "logging_steps": 10,
            "weight_decay": 0.01,
            "num_train_epochs": 3,
        }
        
        print(f"✅ 优化配置生成完成:")
        print(f"   批次大小: {config['per_device_train_batch_size']}")
        print(f"   梯度累积: {config['gradient_accumulation_steps']}")
        print(f"   序列长度: {config['max_seq_length']}")
        
        return config
    
    def monitor_memory(self):
        """监控内存使用"""
        memory = psutil.virtual_memory()
        print(f"📊 内存使用情况:")
        print(f"   总内存: {memory.total / (1024**3):.1f} GB")
        print(f"   已使用: {memory.used / (1024**3):.1f} GB ({memory.percent}%)")
        print(f"   可用: {memory.available / (1024**3):.1f} GB")
        
        if self.device == "mps":
            try:
                # 尝试获取MPS内存信息
                mps_memory = torch.mps.get_per_process_memory_fraction()
                print(f"   MPS内存使用: {mps_memory:.2%}")
            except:
                pass
    
    def cleanup_memory(self):
        """清理内存"""
        print("🧹 清理内存...")
        gc.collect()
        torch.cuda.empty_cache() if torch.cuda.is_available() else None
        
        if self.device == "mps":
            try:
                torch.mps.empty_cache()
            except:
                pass
        
        print("✅ 内存清理完成")
    
    def create_optimization_script(self):
        """创建优化脚本"""
        script_content = '''#!/bin/bash
# M4 Pro 优化脚本

echo "🚀 启动 M4 Pro 优化..."

# 设置环境变量
export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.8
export PYTORCH_MPS_LOW_WATERMARK_RATIO=0.6
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8

# 清理系统缓存
sudo purge

# 检查可用内存
echo "📊 系统内存状态:"
vm_stat | perl -ne '/page size of (\\d+)/ and $size=$1; /Pages free: (\\d+)/ and printf "可用内存: %.1f MB\\n", $1 * $size / 1048576'

echo "✅ 优化完成！"
'''
        
        with open("optimize_m4.sh", "w") as f:
            f.write(script_content)
        
        os.chmod("optimize_m4.sh", 0o755)
        print("✅ 创建优化脚本: optimize_m4.sh")

def main():
    """主函数"""
    print("=== Apple M4 Pro 优化工具 ===")
    
    optimizer = M4ProOptimizer()
    
    # 显示系统信息
    info = optimizer.get_system_info()
    print(f"设备: {info['device']}")
    print(f"总内存: {info['total_memory_gb']:.1f} GB")
    print(f"可用内存: {info['available_memory_gb']:.1f} GB")
    
    # 优化设置
    optimizer.optimize_torch_settings()
    
    # 生成训练配置
    config = optimizer.optimize_training_config()
    
    # 监控内存
    optimizer.monitor_memory()
    
    # 创建优化脚本
    optimizer.create_optimization_script()
    
    print("\n🎉 优化完成！")
    print("建议在训练前运行: ./optimize_m4.sh")

if __name__ == "__main__":
    main() 