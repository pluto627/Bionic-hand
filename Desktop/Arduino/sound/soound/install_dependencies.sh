#!/bin/bash

# MediaPipe手势识别系统依赖安装脚本

echo "🤖 开始安装MediaPipe手势识别系统依赖..."
echo "=================================="

# 检查Python版本
python_version=$(python3 --version 2>&1)
echo "检测到Python版本: $python_version"

# 检查pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ 未找到pip3，请先安装Python和pip"
    exit 1
fi

echo "📦 安装基础依赖包..."

# 升级pip
pip3 install --upgrade pip

# 安装OpenCV
echo "安装OpenCV..."
pip3 install opencv-python>=4.5.0

# 安装NumPy
echo "安装NumPy..."
pip3 install numpy>=1.21.0

# 安装MediaPipe
echo "安装MediaPipe..."
pip3 install mediapipe>=0.10.0

# 安装串口通信
echo "安装PySerial..."
pip3 install pyserial>=3.4

# 安装语音识别
echo "安装语音识别..."
pip3 install SpeechRecognition>=3.8.0

# 安装音频处理
echo "安装PyAudio..."
pip3 install pyaudio>=0.2.11

# 安装图像处理
echo "安装Pillow..."
pip3 install Pillow>=8.0.0

echo ""
echo "✅ 依赖安装完成！"
echo ""
echo "🔧 如果遇到PyAudio安装问题，请尝试："
echo "   macOS: brew install portaudio"
echo "   Ubuntu/Debian: sudo apt-get install portaudio19-dev"
echo "   Windows: 下载预编译的wheel文件"
echo ""
echo "🚀 现在可以运行以下命令来测试系统："
echo "   python3 test_mediapipe.py  # 测试MediaPipe手势识别"
echo "   python3 main_control.py    # 运行主控制系统"
echo ""
echo "📚 更多信息请参考："
echo "   https://blog.csdn.net/qq_42589613/article/details/131652619"
