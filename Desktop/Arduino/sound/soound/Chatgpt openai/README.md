# GPT-OSS 20B 微调项目

针对 Apple M4 Pro + 48GB 内存优化的 GPT-OSS 20B 微调项目，使用 QLoRA 技术进行高效微调。

## 🚀 特性

- ✅ **QLoRA 微调**: 使用 4-bit 量化和 LoRA 技术，大幅降低内存需求
- ✅ **M4 Pro 优化**: 针对 Apple M4 Pro 芯片和 48GB 内存优化
- ✅ **内存管理**: 智能内存监控和优化
- ✅ **完整流程**: 从模型下载到微调的完整工作流程
- ✅ **示例数据**: 包含示例训练数据格式

## 📋 系统要求

- **硬件**: Apple M4 Pro + 48GB 内存
- **系统**: macOS 14.0+
- **Python**: 3.9+
- **存储**: 至少 50GB 可用空间

## 🛠️ 安装

### 1. 克隆项目
```bash
git clone <your-repo-url>
cd gpt-oss-20b-finetune
```

### 2. 安装依赖
```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 安装 Ollama（可选）
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

## 📥 模型下载

### 方式1: 完整模型下载（用于微调）
```bash
python download_model.py
# 选择选项 1
```

### 方式2: Ollama 下载（用于推理）
```bash
python download_model.py
# 选择选项 2
```

或者直接使用：
```bash
ollama pull gpt-oss-20b
```

## 🔧 系统优化

### 运行优化脚本
```bash
python optimize_m4.py
```

### 手动优化
```bash
# 设置环境变量
export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.8
export PYTORCH_MPS_LOW_WATERMARK_RATIO=0.6
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8

# 清理系统缓存
sudo purge
```

## 🎯 微调

### 1. 准备数据
将你的训练数据放在 `./data/training_data.json` 文件中，格式如下：

```json
[
  {
    "instruction": "你的指令",
    "response": "期望的回答"
  },
  {
    "instruction": "另一个指令",
    "response": "另一个回答"
  }
]
```

### 2. 开始微调
```bash
python finetune_qlora.py
```

### 3. 监控训练
- 训练日志会显示在控制台
- 如果配置了 Wandb，可以在网页查看详细指标
- 模型会自动保存在 `./outputs/final_model/`

## 📊 性能优化

### 内存优化策略

1. **4-bit 量化**: 将模型压缩到原始大小的 25%
2. **LoRA 微调**: 只训练少量参数，大幅降低内存需求
3. **梯度检查点**: 用计算换内存
4. **小批次 + 梯度累积**: 平衡内存和训练效果

### 针对 M4 Pro 的优化

- **MPS 加速**: 使用 Apple Metal Performance Shaders
- **内存管理**: 智能内存分配和清理
- **线程优化**: 根据 CPU 核心数优化线程使用

## 📈 训练配置

### 默认配置（针对 48GB 内存）
```python
{
    "per_device_train_batch_size": 1,
    "gradient_accumulation_steps": 4,
    "max_seq_length": 2048,
    "learning_rate": 2e-4,
    "num_train_epochs": 3,
    "fp16": True,
    "gradient_checkpointing": True
}
```

### 自定义配置
你可以修改 `finetune_qlora.py` 中的参数来适应你的需求：

- **增加批次大小**: 如果内存充足，可以增加 `per_device_train_batch_size`
- **调整学习率**: 根据数据特点调整 `learning_rate`
- **修改训练轮数**: 调整 `num_train_epochs`

## 🔍 监控和调试

### 内存监控
```bash
# 实时监控内存使用
python -c "
import psutil
print(f'内存使用: {psutil.virtual_memory().percent}%')
"
```

### 训练监控
- 使用 `wandb` 进行实验跟踪
- 查看训练日志中的损失变化
- 监控 GPU/MPS 内存使用

## 🚨 常见问题

### Q: 内存不足怎么办？
A: 
1. 减少 `per_device_train_batch_size`
2. 增加 `gradient_accumulation_steps`
3. 减少 `max_seq_length`
4. 运行 `python optimize_m4.py` 进行优化

### Q: 训练速度慢怎么办？
A:
1. 确保使用 MPS 加速
2. 减少数据预处理开销
3. 使用更小的模型进行测试

### Q: 模型效果不好怎么办？
A:
1. 检查训练数据质量
2. 调整学习率
3. 增加训练轮数
4. 尝试不同的 LoRA 配置

## 📁 项目结构

```
gpt-oss-20b-finetune/
├── requirements.txt          # 项目依赖
├── download_model.py         # 模型下载脚本
├── finetune_qlora.py        # QLoRA 微调脚本
├── optimize_m4.py           # M4 Pro 优化脚本
├── README.md                # 项目说明
├── data/                    # 训练数据目录
│   └── training_data.json   # 训练数据
├── models/                  # 模型目录
│   └── gpt-oss-20b/        # 下载的模型
└── outputs/                 # 输出目录
    └── final_model/         # 微调后的模型
```

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 🙏 致谢

- [Hugging Face](https://huggingface.co/) - 提供模型和工具
- [PEFT](https://github.com/huggingface/peft) - LoRA 实现
- [TRL](https://github.com/huggingface/trl) - 强化学习工具
- [Apple](https://www.apple.com/) - M4 Pro 芯片和 MPS 框架 