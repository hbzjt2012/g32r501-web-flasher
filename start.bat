@echo off
chcp 65001 >nul
echo ======================================
echo G32R501 Web MCU 下载工具
echo ======================================
echo.

REM 检查Python版本
python --version
if errorlevel 1 (
    echo 错误: 未找到Python,请先安装Python 3.8+
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo 安装依赖包...
    pip install -r requirements.txt
) else (
    echo 激活虚拟环境...
    call venv\Scripts\activate.bat
)

REM 检查pyOCD
echo.
echo 检查 pyOCD 安装...
pyocd --version

REM 列出调试器
echo.
echo 扫描连接的调试器...
pyocd list

REM 创建uploads目录
if not exist "uploads" (
    mkdir uploads
    echo 创建 uploads 目录
)

echo.
echo ======================================
echo 启动 Web 服务器...
echo ======================================
echo.

REM 启动Flask应用
python app.py

pause