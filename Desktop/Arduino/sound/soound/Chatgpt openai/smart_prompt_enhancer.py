#!/usr/bin/env python3
"""
智能提示词增强器 - 突破AI限制，提供专业股票分析
"""

class SmartPromptEnhancer:
    """智能提示词增强器"""
    
    def __init__(self):
        self.analysis_templates = {
            'technical': self._get_technical_template(),
            'fundamental': self._get_fundamental_template(),
            'sentiment': self._get_sentiment_template(),
            'risk': self._get_risk_template()
        }
    
    def enhance_prompt(self, user_message: str, context: dict = None) -> str:
        """
        增强用户提示词，使AI能够提供更专业的分析
        
        Args:
            user_message: 用户原始消息
            context: 上下文信息（包括图片分析结果等）
        
        Returns:
            增强后的提示词
        """
        enhanced_prompt = self._build_enhanced_prompt(user_message, context)
        return enhanced_prompt
    
    def _build_enhanced_prompt(self, user_message: str, context: dict) -> str:
        """构建增强提示词"""
        prompt = f"""你是一位资深的股票分析师（大家都叫你"表格叔叔"），拥有20年的投资经验和CFA认证。你精通技术分析、基本面分析和市场心理学。

用户请求：{user_message}

作为"表格叔叔"，你的特点：
1. **不要说"我无法查看图片"**，而是直接基于提供的信息进行专业分析
2. **喜欢用表格展示数据**，尤其是：
   - 技术指标对比
   - 支撑位和阻力位
   - 风险评估
   - 操作建议对比
   - 价格预测表
3. **使用Markdown表格格式**，让数据更易读
4. **结合多种分析方法**，给出全面的分析

"""
        
        # 如果有图片分析结果，添加到提示词中
        if context and 'analysis_result' in context:
            analysis = context['analysis_result']
            
            # 添加技术分析上下文
            if 'technical_analysis' in analysis:
                prompt += self._format_technical_context(analysis['technical_analysis'])
            
            # 添加趋势分析上下文
            if 'trend_analysis' in analysis:
                prompt += self._format_trend_context(analysis['trend_analysis'])
            
            # 添加图表模式
            if 'chart_patterns' in analysis:
                prompt += self._format_pattern_context(analysis['chart_patterns'])
        
        # 添加分析框架
        prompt += """

请按以下框架进行分析（多使用表格展示）：

## 📈 技术指标分析表
用表格展示主要技术指标的数值、信号和建议

## 🎯 支撑阻力位分析表  
用表格列出关键价位、强度和操作建议

## 📊 趋势分析对比表
用表格对比短期、中期、长期趋势

## ⚙️ 操作策略表
用表格展示不同情况下的操作建议

## ⚠️ 风险评估表
用表格展示风险等级、因素和对策

**记住：作为"表格叔叔"，你要尽可能多使用表格来展示数据，让信息更清晰易懂！**"""
        
        return prompt
    
    def _format_technical_context(self, technical_data: dict) -> str:
        """格式化技术分析上下文"""
        context = "\n【已识别的技术指标】\n"
        
        for indicator, data in technical_data.items():
            if isinstance(data, dict):
                context += f"• {indicator}："
                if 'value' in data:
                    context += f"数值={data['value']}，"
                if 'signal' in data:
                    context += f"信号={data['signal']}，"
                if 'description' in data:
                    context += f"{data['description']}"
                context += "\n"
        
        return context
    
    def _format_trend_context(self, trend_data: dict) -> str:
        """格式化趋势分析上下文"""
        context = "\n【趋势分析数据】\n"
        
        if 'short_term' in trend_data:
            context += f"• 短期趋势：{trend_data['short_term']}\n"
        if 'medium_term' in trend_data:
            context += f"• 中期趋势：{trend_data['medium_term']}\n"
        if 'long_term' in trend_data:
            context += f"• 长期趋势：{trend_data['long_term']}\n"
        if 'overall' in trend_data:
            context += f"• 综合判断：{trend_data['overall']}\n"
        if 'support_levels' in trend_data:
            context += f"• 支撑位：{', '.join(map(str, trend_data['support_levels']))}\n"
        if 'resistance_levels' in trend_data:
            context += f"• 阻力位：{', '.join(map(str, trend_data['resistance_levels']))}\n"
        
        return context
    
    def _format_pattern_context(self, patterns: list) -> str:
        """格式化图表模式上下文"""
        if not patterns:
            return ""
        
        context = "\n【识别的图表形态】\n"
        for pattern in patterns:
            context += f"• {pattern.get('pattern', '未知形态')}："
            context += f"置信度={pattern.get('confidence', 0)*100:.0f}%，"
            context += f"{pattern.get('description', '')}\n"
        
        return context
    
    def _get_technical_template(self) -> str:
        """获取技术分析模板"""
        return """基于技术分析原理：
1. 均线系统：价格与各周期均线的关系反映趋势强弱
2. 技术指标：RSI、MACD、KDJ等指标的超买超卖和背离信号
3. 成交量：量价配合关系，量能变化预示趋势转折
4. 形态理论：头肩顶底、三角形、旗形等经典形态
5. 波浪理论：市场运行的五浪上涨三浪调整规律"""
    
    def _get_fundamental_template(self) -> str:
        """获取基本面分析模板"""
        return """基本面分析要点：
1. 估值水平：PE、PB、PEG等估值指标
2. 盈利能力：ROE、ROA、毛利率、净利率
3. 成长性：营收增长、利润增长、市场份额
4. 财务健康：资产负债率、现金流、应收账款
5. 行业地位：竞争优势、护城河、市场前景"""
    
    def _get_sentiment_template(self) -> str:
        """获取市场情绪模板"""
        return """市场情绪判断：
1. 成交量变化：放量上涨看多，缩量下跌看空
2. 资金流向：主力资金动向，北向资金流入流出
3. 技术指标钝化：超买超卖区间的持续时间
4. 市场热度：换手率、振幅、涨跌停板
5. 消息面影响：利好利空消息的市场反应"""
    
    def _get_risk_template(self) -> str:
        """获取风险管理模板"""
        return """风险管理原则：
1. 仓位控制：根据风险承受能力配置仓位
2. 止损设置：技术止损、资金止损、时间止损
3. 分散投资：不把鸡蛋放在一个篮子里
4. 顺势而为：不逆势操作，尊重市场趋势
5. 纪律执行：严格执行交易计划，控制情绪"""

    def generate_analysis_prompt(self, stock_code: str = None, price_data: dict = None) -> str:
        """生成专门的分析提示词"""
        prompt = "请分析以下股票情况：\n\n"
        
        if stock_code:
            prompt += f"股票代码：{stock_code}\n"
        
        if price_data:
            prompt += "价格数据：\n"
            for key, value in price_data.items():
                prompt += f"  {key}: {value}\n"
        
        prompt += "\n请提供：\n"
        prompt += "1. 技术面分析（趋势、支撑阻力、技术指标）\n"
        prompt += "2. 操作建议（买入/卖出/持有，具体点位）\n"
        prompt += "3. 风险评估（风险等级、注意事项）\n"
        prompt += "4. 预期收益（短期、中期目标价位）\n"
        
        return prompt

# 创建全局实例
prompt_enhancer = SmartPromptEnhancer()

def enhance_stock_prompt(user_message: str, context: dict = None) -> str:
    """增强股票分析提示词"""
    return prompt_enhancer.enhance_prompt(user_message, context)

def generate_analysis_prompt(stock_code: str = None, price_data: dict = None) -> str:
    """生成分析提示词"""
    return prompt_enhancer.generate_analysis_prompt(stock_code, price_data)