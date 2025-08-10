#!/usr/bin/env python3
"""
简化版微调脚本
使用可用的模型进行演示
"""

import os
import torch
import json
from datasets import Dataset
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM,
    TrainingArguments,
    DataCollatorForLanguageModeling
)
from peft import (
    LoraConfig,
    get_peft_model,
    prepare_model_for_kbit_training,
    TaskType
)
from trl import SFTTrainer

def create_sample_data():
    """创建示例训练数据"""
    data = [
        {
            "instruction": "请介绍一下人工智能的发展历史",
            "response": "人工智能的发展可以追溯到1950年代。1950年，艾伦·图灵提出了著名的图灵测试。1956年，达特茅斯会议正式确立了人工智能这一学科。经过几十年的发展，AI经历了符号主义、连接主义等不同阶段，直到2010年代深度学习技术的突破，AI进入了快速发展期。"
        },
        {
            "instruction": "如何学习Python编程？",
            "response": "学习Python编程可以从以下几个方面入手：1. 掌握基础语法，包括变量、数据类型、控制结构等；2. 学习面向对象编程概念；3. 熟悉常用库如numpy、pandas等；4. 通过项目实践巩固知识；5. 参与开源项目，阅读优秀代码。建议从简单的项目开始，逐步提高难度。"
        },
        {
            "instruction": "什么是机器学习？",
            "response": "机器学习是人工智能的一个分支，它使计算机能够在没有明确编程的情况下学习和改进。机器学习算法通过分析数据来识别模式，并使用这些模式来做出预测或决策。主要类型包括监督学习、无监督学习和强化学习。"
        },
        {
            "instruction": "解释一下深度学习",
            "response": "深度学习是机器学习的一个子集，它使用多层神经网络来模拟人脑的学习过程。深度学习能够自动学习数据的层次化表示，在图像识别、自然语言处理、语音识别等领域取得了突破性进展。常见的深度学习框架包括TensorFlow、PyTorch等。"
        }
    ]
    
    # 保存数据
    os.makedirs("./data", exist_ok=True)
    with open("./data/training_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return data

def main():
    """主函数"""
    print("=== 简化版微调演示 ===")
    
    # 检查设备
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"使用设备: {device}")
    
    # 创建示例数据
    print("创建示例训练数据...")
    data = create_sample_data()
    
    # 格式化数据
    formatted_data = []
    for item in data:
        text = f"### 指令: {item['instruction']}\n### 回答: {item['response']}\n"
        formatted_data.append({"text": text})
    
    dataset = Dataset.from_list(formatted_data)
    print(f"数据集大小: {len(dataset)} 条")
    
    # 使用一个较小的模型进行演示
    model_name = "microsoft/DialoGPT-small"  # 使用较小的模型
    
    print(f"加载模型: {model_name}")
    
    try:
        # 加载tokenizer
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        
        # 加载模型
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16,
            device_map="auto",
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4",
            low_cpu_mem_usage=True
        )
        
        # 准备模型进行训练
        model = prepare_model_for_kbit_training(model)
        
        # LoRA配置
        lora_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            inference_mode=False,
            r=8,
            lora_alpha=16,
            lora_dropout=0.1,
            target_modules=["q_proj", "v_proj"]
        )
        
        # 应用LoRA
        model = get_peft_model(model, lora_config)
        model.print_trainable_parameters()
        
        # 训练参数
        training_args = TrainingArguments(
            output_dir="./outputs",
            num_train_epochs=1,  # 只训练1个epoch作为演示
            per_device_train_batch_size=1,
            gradient_accumulation_steps=2,
            learning_rate=2e-4,
            fp16=True,
            logging_steps=1,
            save_steps=10,
            save_total_limit=2,
            remove_unused_columns=False,
            dataloader_pin_memory=False,
        )
        
        # 数据整理器
        data_collator = DataCollatorForLanguageModeling(
            tokenizer=tokenizer,
            mlm=False
        )
        
        # 创建训练器
        trainer = SFTTrainer(
            model=model,
            train_dataset=dataset,
            tokenizer=tokenizer,
            args=training_args,
            data_collator=data_collator,
            max_seq_length=512,
            packing=True,
        )
        
        print("开始训练...")
        trainer.train()
        
        # 保存模型
        trainer.save_model("./outputs/final_model")
        tokenizer.save_pretrained("./outputs/final_model")
        
        print("✅ 训练完成！")
        print("模型保存在: ./outputs/final_model")
        
        # 测试模型
        print("\n=== 测试微调后的模型 ===")
        test_prompt = "### 指令: 请介绍一下机器学习\n### 回答:"
        
        inputs = tokenizer(test_prompt, return_tensors="pt")
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_length=200,
                temperature=0.7,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id
            )
        
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print(f"测试结果:\n{response}")
        
    except Exception as e:
        print(f"❌ 训练失败: {e}")
        print("这可能是因为模型下载失败或内存不足")
        print("建议:")
        print("1. 检查网络连接")
        print("2. 确保有足够的内存")
        print("3. 尝试使用更小的模型")

if __name__ == "__main__":
    main() 