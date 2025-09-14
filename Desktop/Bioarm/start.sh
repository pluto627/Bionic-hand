#!/bin/bash
# 树莓派机械臂人脸追踪系统启动脚本

# 设置脚本目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# 检查Python环境
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python3 未安装"
        exit 1
    fi
    print_info "Python3 已安装: $(python3 --version)"
}

# 检查依赖包
check_dependencies() {
    print_info "检查依赖包..."
    
    # 检查必要的Python包
    python3 -c "import cv2" 2>/dev/null
    if [ $? -ne 0 ]; then
        print_warning "OpenCV未安装，正在安装..."
        pip3 install opencv-python
    fi
    
    python3 -c "import serial" 2>/dev/null
    if [ $? -ne 0 ]; then
        print_warning "PySerial未安装，正在安装..."
        pip3 install pyserial
    fi
    
    python3 -c "import RPi.GPIO" 2>/dev/null
    if [ $? -ne 0 ]; then
        print_warning "RPi.GPIO未安装，正在安装..."
        pip3 install RPi.GPIO
    fi
    
    print_info "依赖检查完成"
}

# 检查摄像头
check_camera() {
    print_info "检查摄像头..."
    
    # 检查/dev/video0是否存在
    if [ -e /dev/video0 ]; then
        print_info "摄像头设备已检测到: /dev/video0"
    else
        print_warning "未检测到摄像头设备"
        print_info "请确保摄像头已正确连接"
    fi
    
    # 检查摄像头权限
    if [ -r /dev/video0 ] && [ -w /dev/video0 ]; then
        print_info "摄像头权限正常"
    else
        print_warning "摄像头权限不足，尝试添加用户到video组..."
        sudo usermod -a -G video $USER
        print_info "请重新登录以使权限生效"
    fi
}

# 检查串口
check_serial() {
    print_info "检查串口..."
    
    # 检查串口设备
    if [ -e /dev/ttyS0 ]; then
        print_info "串口设备已检测到: /dev/ttyS0"
    elif [ -e /dev/ttyAMA0 ]; then
        print_info "串口设备已检测到: /dev/ttyAMA0"
        print_warning "注意：使用/dev/ttyAMA0，可能需要修改配置"
    else
        print_warning "未检测到串口设备"
    fi
    
    # 检查串口权限
    if [ -r /dev/ttyS0 ] && [ -w /dev/ttyS0 ]; then
        print_info "串口权限正常"
    else
        print_warning "串口权限不足，尝试添加用户到dialout组..."
        sudo usermod -a -G dialout $USER
        print_info "请重新登录以使权限生效"
    fi
}

# 启动程序
start_program() {
    print_info "启动机械臂人脸追踪系统..."
    
    # 解析命令行参数
    MODE="track"
    CAMERA=0
    PORT="/dev/ttyS0"
    NO_PREVIEW=""
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --mode)
                MODE="$2"
                shift 2
                ;;
            --camera)
                CAMERA="$2"
                shift 2
                ;;
            --port)
                PORT="$2"
                shift 2
                ;;
            --no-preview)
                NO_PREVIEW="--no-preview"
                shift
                ;;
            --help)
                show_help
                exit 0
                ;;
            *)
                print_error "未知参数: $1"
                show_help
                exit 1
                ;;
        esac
    done
    
    # 构建命令
    CMD="python3 main.py --mode $MODE --camera $CAMERA --port $PORT $NO_PREVIEW"
    
    print_info "运行命令: $CMD"
    echo "----------------------------------------"
    
    # 运行程序
    $CMD
}

# 显示帮助信息
show_help() {
    cat << EOF
树莓派机械臂人脸追踪系统启动脚本

使用方法:
    ./start.sh [选项]

选项:
    --mode MODE        运行模式 (track/demo/calibrate)，默认: track
    --camera INDEX     摄像头索引，默认: 0
    --port PORT        串口设备，默认: /dev/ttyS0
    --no-preview       禁用预览窗口
    --help             显示此帮助信息

示例:
    ./start.sh                          # 默认追踪模式
    ./start.sh --mode demo              # 演示模式
    ./start.sh --mode calibrate         # 校准模式
    ./start.sh --no-preview             # 无预览追踪
    ./start.sh --port /dev/ttyAMA0      # 使用不同串口

EOF
}

# 主函数
main() {
    print_info "=== 树莓派机械臂人脸追踪系统 ==="
    
    # 执行检查
    check_python
    check_dependencies
    check_camera
    check_serial
    
    echo "----------------------------------------"
    
    # 启动程序
    start_program "$@"
}

# 运行主函数
main "$@"









