#!/bin/bash
# M4 Pro 优化脚本

echo "🚀 启动 M4 Pro 优化..."

# 设置环境变量
export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.8
export PYTORCH_MPS_LOW_WATERMARK_RATIO=0.6
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8

# 清理系统缓存
sudo purge

# 检查可用内存
echo "📊 系统内存状态:"
vm_stat | perl -ne '/page size of (\d+)/ and $size=$1; /Pages free: (\d+)/ and printf "可用内存: %.1f MB\n", $1 * $size / 1048576'

echo "✅ 优化完成！"
