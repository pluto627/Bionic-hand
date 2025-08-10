#!/bin/bash

# 语音控制机械手系统 - 安装脚本
echo "======================================"
echo "语音控制机械手系统 - 自动安装脚本"
echo "======================================"

# 检查Python3
echo -e "\n检查Python3..."
if command -v python3 &> /dev/null; then
    echo "✓ Python3 已安装: $(python3 --version)"
else
    echo "✗ 未找到Python3，请先安装Python3"
    exit 1
fi

# 检查pip3
echo -e "\n检查pip3..."
if command -v pip3 &> /dev/null; then
    echo "✓ pip3 已安装"
else
    echo "✗ 未找到pip3，正在安装..."
    curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py
    python3 get-pip.py
    rm get-pip.py
fi

# 检查Homebrew
echo -e "\n检查Homebrew..."
if command -v brew &> /dev/null; then
    echo "✓ Homebrew 已安装"
else
    echo "✗ Homebrew 未安装，是否安装？(y/n)"
    read -r response
    if [[ "$response" == "y" ]]; then
        /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    else
        echo "跳过Homebrew安装，可能会影响pyaudio安装"
    fi
fi

# 安装PortAudio
echo -e "\n安装PortAudio（语音识别依赖）..."
if command -v brew &> /dev/null; then
    brew install portaudio
    echo "✓ PortAudio 安装完成"
else
    echo "⚠ 无法安装PortAudio，请手动安装"
fi

# 创建虚拟环境（可选）
echo -e "\n是否创建Python虚拟环境？(推荐) (y/n)"
read -r response
if [[ "$response" == "y" ]]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
    source venv/bin/activate
    echo "✓ 虚拟环境已创建并激活"
fi

# 安装Python依赖
echo -e "\n安装Python依赖包..."
pip3 install --upgrade pip

# 尝试安装pyaudio
echo "安装pyaudio..."
if [[ $(uname -m) == 'arm64' ]]; then
    # M1/M2 Mac
    echo "检测到Apple Silicon Mac，使用特殊安装方式..."
    pip3 install --global-option='build_ext' \
                 --global-option='-I/opt/homebrew/include' \
                 --global-option='-L/opt/homebrew/lib' \
                 pyaudio
else
    # Intel Mac
    pip3 install pyaudio
fi

# 安装其他依赖
echo "安装其他依赖..."
pip3 install SpeechRecognition pyserial

echo -e "\n======================================"
echo "✓ 安装完成！"
echo "======================================"
echo ""
echo "下一步："
echo "1. 使用Arduino IDE打开 sound.ino 并上传到Arduino"
echo "2. 运行: python3 voice_control.py"
echo ""
echo "如果使用了虚拟环境，下次运行前请先激活："
echo "source venv/bin/activate"