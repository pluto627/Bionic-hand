#!/usr/bin/env python3
"""
GPT-OSS 20B QLoRA 微调脚本
针对 Apple M4 Pro + 48GB 内存优化
"""

import os
import torch
import json
from datasets import Dataset
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling
    get_peft_model,
    prepare_model_for_kbit_training,
    TaskType
)
from trl import SFTTrainer
import wandb

class GPTOSS20BFinetuner:
    def __init__(self, model_path="./models/gpt-oss-20b"):
        self.model_path = model_path
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        
        # M4 Pro 优化配置
        self.lora_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            inference_mode=False,
            r=16,  # LoRA rank
            lora_alpha=32,  # LoRA alpha
            lora_dropout=0.1,
            target_modules=["q_proj", "v_proj", "k_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
        )
        
        print(f"使用设备: {self.device}")
        print(f"模型路径: {model_path}")
    
    def load_model_and_tokenizer(self):
        """加载模型和tokenizer"""
        print("正在加载模型和tokenizer...")
        
        # 加载tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        # 加载模型（4-bit量化以节省内存）
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_path,
            torch_dtype=torch.float16,
            device_map="auto",
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4",
            low_cpu_mem_usage=True
        )
        
        # 准备模型进行训练
        self.model = prepare_model_for_kbit_training(self.model)
        
        # 应用LoRA
        self.model = get_peft_model(self.model, self.lora_config)
        self.model.print_trainable_parameters()
        
        print("✅ 模型加载完成")
    
    def prepare_dataset(self, data_path="./data/training_data.json"):
        """准备训练数据集"""
        print("正在准备数据集...")
        
        # 示例数据格式
        if not os.path.exists(data_path):
            self._create_sample_data(data_path)
        
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 格式化数据
        formatted_data = []
        for item in data:
            text = f"### 指令: {item['instruction']}\n### 回答: {item['response']}\n"
            formatted_data.append({"text": text})
        
        dataset = Dataset.from_list(formatted_data)
        print(f"✅ 数据集准备完成，共 {len(dataset)} 条数据")
        return dataset
    
    def _create_sample_data(self, data_path):
        """创建示例训练数据"""
        os.makedirs(os.path.dirname(data_path), exist_ok=True)
        
        sample_data = [
            {
                "instruction": "请介绍一下人工智能的发展历史",
                "response": "人工智能的发展可以追溯到1950年代。1950年，艾伦·图灵提出了著名的图灵测试。1956年，达特茅斯会议正式确立了人工智能这一学科。经过几十年的发展，AI经历了符号主义、连接主义等不同阶段，直到2010年代深度学习技术的突破，AI进入了快速发展期。"
            },
            {
                "instruction": "如何学习Python编程？",
                "response": "学习Python编程可以从以下几个方面入手：1. 掌握基础语法，包括变量、数据类型、控制结构等；2. 学习面向对象编程概念；3. 熟悉常用库如numpy、pandas等；4. 通过项目实践巩固知识；5. 参与开源项目，阅读优秀代码。建议从简单的项目开始，逐步提高难度。"
            }
        ]
        
        with open(data_path, 'w', encoding='utf-8') as f:
            json.dump(sample_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 创建示例数据: {data_path}")
    
    def train(self, dataset, output_dir="./outputs"):
        """开始训练"""
        print("开始训练...")
        
        # 训练参数（针对M4 Pro优化）
        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=3,
            per_device_train_batch_size=1,  # 小批次以适应内存
            gradient_accumulation_steps=4,  # 梯度累积
            learning_rate=2e-4,
            fp16=True,  # 使用混合精度
            logging_steps=10,
            save_steps=100,
            eval_steps=100,
            evaluation_strategy="steps",
            save_total_limit=3,
            load_best_model_at_end=True,
            report_to="wandb" if wandb.run else None,
            dataloader_pin_memory=False,  # MPS优化
            remove_unused_columns=False,
            warmup_steps=100,
            weight_decay=0.01,
            lr_scheduler_type="cosine",
            gradient_checkpointing=True,  # 节省内存
        )
        
        # 数据整理器
        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False
        )
        
        # 创建训练器
        trainer = SFTTrainer(
            model=self.model,
            train_dataset=dataset,
            tokenizer=self.tokenizer,
            args=training_args,
            data_collator=data_collator,
            max_seq_length=2048,
            packing=True,
        )
        
        # 开始训练
        trainer.train()
        
        # 保存模型
        trainer.save_model(f"{output_dir}/final_model")
        self.tokenizer.save_pretrained(f"{output_dir}/final_model")
        
        print(f"✅ 训练完成！模型保存在: {output_dir}/final_model")
    
    def run(self):
        """运行完整的微调流程"""
        print("=== GPT-OSS 20B QLoRA 微调 ===")
        
        # 1. 加载模型
        self.load_model_and_tokenizer()
        
        # 2. 准备数据
        dataset = self.prepare_dataset()
        
        # 3. 开始训练
        self.train(dataset)
        
        print("🎉 微调完成！")

if __name__ == "__main__":
    # 初始化wandb（可选）
    try:
        wandb.init(project="gpt-oss-20b-finetune")
    except:
        print("Wandb未配置，跳过日志记录")
    
    # 开始微调
    finetuner = GPTOSS20BFinetuner()
    finetuner.run() 