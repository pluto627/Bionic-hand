#!/bin/bash

echo "🚀 启动GPT-OSS 20B Web界面..."

# 激活虚拟环境
source venv/bin/activate

# 检查Ollama服务状态
echo "📋 检查Ollama服务状态..."
if ! curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "⚠️  Ollama服务未运行，正在启动..."
    ollama serve &
    sleep 3
fi

# 检查GPT-OSS模型是否可用
echo "🔍 检查GPT-OSS 20B模型..."
if ! ollama list | grep -q "gpt-oss:20b"; then
    echo "⚠️  GPT-OSS 20B模型未找到，正在下载..."
    ollama pull gpt-oss:20b
fi

# 启动Web服务器
echo "🌐 启动Web服务器..."
echo "📱 访问地址: http://localhost:8080"
echo "🔧 API状态: http://localhost:8080/api/status"
echo ""
echo "按 Ctrl+C 停止服务器"
echo ""

python server.py 