#!/bin/bash

echo "========================================="
echo "   📷 授予摄像头权限"
echo "========================================="
echo ""
echo "macOS需要授予终端或Python访问摄像头的权限"
echo ""
echo "请按照以下步骤操作："
echo ""
echo "1. 打开系统偏好设置"
echo "2. 选择 '安全性与隐私' 或 '隐私与安全性'"
echo "3. 选择 '隐私' 标签"
echo "4. 在左侧选择 '摄像头'"
echo "5. 勾选 '终端' 或 'Terminal'"
echo "6. 如果有 'Python' 也请勾选"
echo ""
echo "完成后按回车键继续..."
read

# 尝试使用tccutil重置权限
echo "尝试重置摄像头权限..."
tccutil reset Camera 2>/dev/null || echo "需要手动在系统设置中授予权限"

echo ""
echo "现在启动Web控制系统..."
echo ""

# 设置环境变量并启动
export OPENCV_AVFOUNDATION_SKIP_AUTH=1
source venv/bin/activate
python3 web_control.py