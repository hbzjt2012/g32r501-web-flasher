#!/bin/bash

echo "======================================"
echo "G32R501 Web MCU 下载工具"
echo "======================================"
echo ""

# 检查Python版本
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "检测到 Python 版本: $python_version"

# 检查是否安装了依赖
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
    source venv/bin/activate
    echo "安装依赖包..."
    pip install -r requirements.txt
else
    echo "激活虚拟环境..."
    source venv/bin/activate
fi

# 检查pyOCD是否正确安装
echo ""
echo "检查 pyOCD 安装..."
pyocd --version

# 列出连接的调试器
echo ""
echo "扫描连接的调试器..."
pyocd list

# 创建uploads目录
if [ ! -d "uploads" ]; then
    mkdir uploads
    echo "创建 uploads 目录"
fi

echo ""
echo "======================================"
echo "启动 Web 服务器..."
echo "======================================"
echo ""

# 启动Flask应用
python3 app.py