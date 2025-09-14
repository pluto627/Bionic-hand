#!/bin/bash
# 安装系统服务脚本

SERVICE_NAME="bioarm-tracker"
SERVICE_FILE="${SERVICE_NAME}.service"
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# 检查是否以root权限运行
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "此脚本需要root权限运行"
        print_info "请使用: sudo ./install_service.sh"
        exit 1
    fi
}

# 安装服务
install_service() {
    print_info "安装 ${SERVICE_NAME} 服务..."
    
    # 复制服务文件
    cp "${SCRIPT_DIR}/${SERVICE_FILE}" /etc/systemd/system/
    if [ $? -eq 0 ]; then
        print_info "服务文件已复制到 /etc/systemd/system/"
    else
        print_error "复制服务文件失败"
        exit 1
    fi
    
    # 重新加载systemd
    systemctl daemon-reload
    print_info "Systemd配置已重新加载"
    
    # 启用服务
    systemctl enable ${SERVICE_NAME}
    print_info "服务已设置为开机自启动"
    
    print_info "服务安装完成！"
    echo ""
    print_info "可用命令:"
    echo "  sudo systemctl start ${SERVICE_NAME}    # 启动服务"
    echo "  sudo systemctl stop ${SERVICE_NAME}     # 停止服务"
    echo "  sudo systemctl restart ${SERVICE_NAME}  # 重启服务"
    echo "  sudo systemctl status ${SERVICE_NAME}   # 查看状态"
    echo "  sudo journalctl -u ${SERVICE_NAME} -f   # 查看日志"
}

# 卸载服务
uninstall_service() {
    print_info "卸载 ${SERVICE_NAME} 服务..."
    
    # 停止服务
    systemctl stop ${SERVICE_NAME} 2>/dev/null
    
    # 禁用服务
    systemctl disable ${SERVICE_NAME} 2>/dev/null
    
    # 删除服务文件
    rm -f /etc/systemd/system/${SERVICE_FILE}
    
    # 重新加载systemd
    systemctl daemon-reload
    
    print_info "服务已卸载"
}

# 更新服务
update_service() {
    print_info "更新 ${SERVICE_NAME} 服务..."
    
    # 停止服务
    systemctl stop ${SERVICE_NAME} 2>/dev/null
    
    # 复制新的服务文件
    cp "${SCRIPT_DIR}/${SERVICE_FILE}" /etc/systemd/system/
    
    # 重新加载systemd
    systemctl daemon-reload
    
    print_info "服务已更新"
    print_info "使用 'sudo systemctl restart ${SERVICE_NAME}' 重启服务"
}

# 显示帮助
show_help() {
    cat << EOF
BioArm人脸追踪服务安装脚本

使用方法:
    sudo ./install_service.sh [命令]

命令:
    install     安装服务
    uninstall   卸载服务
    update      更新服务
    help        显示帮助

示例:
    sudo ./install_service.sh install
    sudo ./install_service.sh uninstall

EOF
}

# 主函数
main() {
    case "$1" in
        install)
            check_root
            install_service
            ;;
        uninstall)
            check_root
            uninstall_service
            ;;
        update)
            check_root
            update_service
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            print_error "未知命令: $1"
            show_help
            exit 1
            ;;
    esac
}

# 运行主函数
main "$@"









