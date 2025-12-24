# G32R501 Web MCU 下载工具

基于 pyOCD 的专业 Web 固件烧录工具,使用官方 G32R501 target 配置。

## ⚠️ 重要说明

本工具**需要先安装 G32R501 target pack**,否则无法工作。请先按照 [INSTALL_TARGET.md](INSTALL_TARGET.md) 安装 target 支持。

## ✨ 特性

- 🌐 **友好的 Web 界面** - 浏览器操作
- 🎯 **官方 Target** - 使用 Geehy 官方 target 配置
- 🔐 **DCS 自动解密** - 自动配置设备安全密钥
- 📊 **实时进度** - 可视化烧录进度
- 🚀 **双核支持** - 支持 G32R501 双核调试
- 💾 **多格式支持** - HEX、BIN、ELF

## 📋 系统要求

### 硬件
- G32R501 Micro-EVB 开发板
- CMSIS-DAP 调试器 (Geehy CMSIS-DAP)

### 软件
- Python 3.8+
- pyOCD 0.36.0
- **G32R501 target pack (必需!)**

## 🚀 快速开始

### 步骤 1: 安装 G32R501 Target Pack

**这是最关键的步骤!**

参考 [INSTALL_TARGET.md](INSTALL_TARGET.md) 完成以下操作:

1. 从 G32R501 SDK 获取 `target_G32R501xx.py`
2. 复制到 pyOCD 的 `target/builtin/` 目录
3. 修改 `__init__.py` 注册 target
4. 修改 `component_ids.py` 和 `core_ids.py` 支持 STAR-MC2

验证安装:
```bash
pyocd list --targets | grep g32r501
```

应该看到:
```
g32r501dxx
g32r501xx
```

### 步骤 2: 安装 Python 依赖

```bash
# Windows
start.bat

# Linux/macOS  
chmod +x start.sh
./start.sh

# 或手动安装
pip install -r requirements.txt
```

### 步骤 3: 连接硬件

```
[PC] <--USB--> [CMSIS-DAP] <--SWD--> [G32R501]

SWD 连接:
- SWDIO
- SWCLK
- GND
- NRST (推荐)
```

### 步骤 4: 测试连接

**首次使用必须运行测试!**

```bash
# 基本测试
python test_g32r501.py

# 测试烧录
python test_g32r501.py firmware.hex
```

**期望输出:**
```
✅ 找到 1 个调试器
✅ 调试器连接成功
   Target: g32r501dxx
   Cores: 2
   Flash: 0x08000000 - 0x080A0000
   Flash Size: 640KB
   Flash Instance: ✅ 已初始化
```

### 步骤 5: 启动 Web 工具

```bash
python app.py
```

浏览器打开: `http://localhost:5000`

## 📖 使用说明

### Web 界面操作

1. **检测设备** - 自动扫描 CMSIS-DAP
2. **查看信息** - 显示芯片信息 (640KB Flash, 双核)
3. **上传固件** - 支持 HEX/BIN/ELF
4. **配置选项** - 选择擦除模式
5. **开始下载** - 一键烧录

### 命令行操作

```bash
# 使用 pyOCD 命令行
pyocd flash -t g32r501dxx firmware.hex

# 擦除芯片
pyocd erase -t g32r501dxx --chip

# 复位
pyocd reset -t g32r501dxx
```

## 🔧 技术细节

### 官方 Target 配置

使用 Geehy 官方提供的:
- `target_G32R501xx.py` - Target 定义和 Flash 算法
- `pyocd_user.py` - 用户脚本 (DCS 配置)

### G32R501 规格

```
芯片型号:    GD32R501xx
内核:        ARM China STAR-MC2 (双核)
Flash:       640KB (0x08000000 - 0x080A0000)
ITCM RAM:    48KB (0x00000000)
DTCM RAM:    16KB (0x20000000)
Shared RAM:  16KB (多个区域)
```

### DCS 解密

G32R501 使用 DCS (Device Code Security) 功能，需要配置解密密钥。

官方默认密钥在 `target_G32R501xx.py` 中定义，如需修改:

```python
# 在 pyocd_user.py 中
NEW_DECRYPT_KEYS = [
    (0x50024020, YOUR_KEY_1),
    (0x50024024, YOUR_KEY_2),
    # ...
]
```

## ❓ 常见问题

### Q1: "Target 'g32r501dxx' not found"

**原因**: Target pack 未安装

**解决**: 
1. 查看 [INSTALL_TARGET.md](INSTALL_TARGET.md)
2. 确认已复制 `target_G32R501xx.py`
3. 确认已修改 `__init__.py`
4. 运行 `pyocd list --targets` 验证

### Q2: "flash memory region has no flash instance"

**原因**: Target 配置问题

**解决**:
1. 确认使用 `target_override: g32r501dxx`
2. 不要手动创建内存映射
3. 让官方 target 自动处理

### Q3: "No cores were discovered"

**原因**: STAR-MC2 内核未识别

**解决**:
1. 修改 `component_ids.py` 添加 STAR-MC2 支持
2. 修改 `core_ids.py` 添加内核定义
3. 参考 [INSTALL_TARGET.md](INSTALL_TARGET.md)

### Q4: DCS 密钥错误

**原因**: DCS 密钥不匹配

**解决**:
1. 确认使用正确的密钥
2. 检查 `target_G32R501xx.py` 中的 DECRYPT_KEYS
3. 或修改 `pyocd_user.py` 中的 NEW_DECRYPT_KEYS

## 📁 项目结构

```
g32r501-web-flasher/
├── app.py              # Flask 后端 (使用官方 target)
├── index.html          # Web 界面
├── pyocd.yaml          # pyOCD 配置
├── test_g32r501.py     # 测试脚本
├── requirements.txt    # Python 依赖
├── start.sh / .bat     # 启动脚本
├── uploads/            # 固件上传目录
├── README.md           # 本文档
├── INSTALL_TARGET.md   # Target 安装指南
```

## 🔍 验证清单

使用前请确认:

- [ ] pyOCD 0.36.0 已安装
- [ ] G32R501 target pack 已安装
- [ ] `pyocd list --targets` 能看到 g32r501dxx
- [ ] CMSIS-DAP 调试器已连接
- [ ] G32R501 开发板供电正常
- [ ] SWD 连接正确
- [ ] 测试脚本运行成功

## 🎯 完整工作流程

```bash
# 1. 安装 target pack (首次)
# 参考 INSTALL_TARGET.md

# 2. 验证安装
pyocd list --targets | grep g32r501

# 3. 安装依赖
pip install -r requirements.txt

# 4. 测试连接
python test_g32r501.py

# 5. 测试烧录
python test_g32r501.py firmware.hex

# 6. 启动 Web 工具
python app.py

# 7. 浏览器访问
# http://localhost:5000
```

## 📊 性能指标

| 参数 | 值 |
|------|-----|
| SWD 频率 | 8MHz |
| Flash 页大小 | 8KB |
| Flash 扇区 | 8KB |
| 烧录速度 | ~20-30KB/s |
| 支持格式 | HEX, BIN, ELF |

## 🛠️ 开发者信息

### API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/devices` | GET | 获取调试器列表 |
| `/api/target-info` | POST | 获取芯片信息 |
| `/api/upload` | POST | 上传固件 |
| `/api/flash` | POST | 开始烧录 |
| `/api/flash-progress` | GET | 查询进度 |
| `/api/reset` | POST | 复位 MCU |
| `/api/erase` | POST | 擦除芯片 |

### 自定义 pyocd.yaml

```yaml
target_override: g32r501dxx
frequency: 8000000

session:
  enable_multicore_debug: true
  persist: true

logging:
  pyocd.flash: DEBUG  # 启用详细日志
```

## 📝 更新日志

### v3.0.0 (2024-12-24)
- ✅ 使用官方 G32R501 target 配置
- ✅ 移除手动内存映射代码
- ✅ 支持双核调试
- ✅ 自动 Flash 实例初始化
- ✅ 完整的 target pack 安装指南

### v2.0.0 (2024-12-24)
- ✅ 添加 DCS 解密密钥支持
- ✅ 修复内核识别问题

### v1.0.0 (2024-12-23)
- ✨ 初始版本

## 🤝 贡献

欢迎提交 Issue 和 Pull Request!

## 📄 许可证

MIT License

## 🙏 致谢

- [pyOCD](https://github.com/pyocd/pyOCD)
- [Flask](https://flask.palletsprojects.com/)
- Geehy - G32R501 芯片和官方 target 支持

## 📞 获取帮助

1. 查看 [INSTALL_TARGET.md](INSTALL_TARGET.md)
3. 运行测试脚本诊断
4. 提交 Issue 并附带完整日志

---

**⚠️ 记住: 必须先安装 G32R501 target pack 才能使用!**

**⭐ 如果这个项目对你有帮助,请给个 Star!**