# G32R501 Target Pack 安装指南

## 📋 前提条件

- Python 3.8+
- pyOCD 0.36.0
- G32R501 SDK (包含 target 文件)

## 🎯 方法 1: 复制官方 Target 文件 (推荐)

### 1. 获取官方文件

从 G32R501 SDK 中找到以下文件:
- `target_G32R501xx.py`
- `pyocd_user.py`

路径: `SDK/device_support/g32r501/common/pyOCD/`

### 2. 找到 pyOCD 安装目录

```bash
# Windows
python -c "import pyocd; print(pyocd.__path__)"
# 输出示例: D:\Python\Python312\Lib\site-packages\pyocd

# Linux/macOS
python3 -c "import pyocd; print(pyocd.__path__)"
```

### 3. 复制 target_G32R501xx.py

```bash
# 复制到 pyocd/target/builtin/ 目录
# Windows 示例:
copy target_G32R501xx.py D:\Python\Python312\Lib\site-packages\pyocd\target\builtin\

# Linux/macOS 示例:
cp target_G32R501xx.py /usr/local/lib/python3.x/site-packages/pyocd/target/builtin/
```

### 4. 修改 __init__.py

编辑 `pyocd/target/builtin/__init__.py`，添加:

```python
from . import target_G32R501xx

BUILTIN_TARGETS = {
    # ... 其他 targets ...
    'g32r501dxx': target_G32R501xx.G32R501Dxx,
    'g32r501xx': target_G32R501xx.G32R501xx,
}
```

### 5. 验证安装

```bash
pyocd list --targets
```

应该看到:
```
g32r501dxx
g32r501xx
```

## 🎯 方法 2: 使用 pyocd_user.py (简单)

如果不想修改 pyOCD 源码，可以使用用户脚本:

### 1. 将 pyocd_user.py 放到项目目录

```bash
cp pyocd_user.py ./g32r501-web-flasher/
```

### 2. 在 pyocd.yaml 中引用

```yaml
user_script: pyocd_user.py
```

### 3. 或在命令行使用

```bash
pyocd flash --script=pyocd_user.py firmware.hex
```

## 📝 修改 pyOCD 源码支持 STAR-MC2 内核

### 1. 修改 component_ids.py

文件: `pyocd/coresight/component_ids.py`

在 `COMPONENT_DATA` 字典中添加:

```python
# ARM China STAR-MC2 内核
(ARM_CHINA_ID, CORESIGHT_CLASS, 0xD24, 0x31, 0x0a31): CmpInfo('MTB', 'StarMC2', None),
(ARM_CHINA_ID, CORESIGHT_CLASS, 0xD24, 0x43, 0x1a01): CmpInfo('ITM', 'StarMC2', ITM.factory),
(ARM_CHINA_ID, CORESIGHT_CLASS, 0xD24, 0x00, 0x1a02): CmpInfo('DWT', 'StarMC2', DWTv2.factory),
(ARM_CHINA_ID, CORESIGHT_CLASS, 0xD24, 0x00, 0x1a03): CmpInfo('BPU', 'StarMC2', FPB.factory),
(ARM_CHINA_ID, CORESIGHT_CLASS, 0xD24, 0x14, 0x1a14): CmpInfo('CTI', 'StarMC2', None),
(ARM_CHINA_ID, CORESIGHT_CLASS, 0xD24, 0x00, 0x2a04): CmpInfo('SCS', 'StarMC2', CortexM_v8M.factory),
(ARM_CHINA_ID, CORESIGHT_CLASS, 0xD24, 0x13, 0x4a13): CmpInfo('ETM', 'StarMC2', None),
(ARM_CHINA_ID, CORESIGHT_CLASS, 0x132, 0x11, 0): CmpInfo('TPIU', 'StarMC2', TPIU.factory),
```

### 2. 修改 core_ids.py

文件: `pyocd/coresight/core_ids.py`

添加内核 ID:

```python
# CPUID PARTNO values
ARM_China_StarMC2 = 0xD24

# CORE_TYPE_NAME 字典中添加
CORE_TYPE_NAME: Dict[Tuple[int, int], str] = {
    # ... 其他内核 ...
    (CPUID_ARM_CHINA, ARM_China_StarMC2): "Star-MC2",
}
```

## ✅ 验证安装

### 1. 检查 target 是否注册

```bash
pyocd list --targets | grep g32r501
```

期望输出:
```
g32r501dxx
g32r501xx
```

### 2. 测试连接

```bash
python test_g32r501.py
```

期望输出:
```
✅ 找到 1 个调试器
✅ 调试器连接成功
   Target: g32r501dxx
   Cores: 2
   Flash: 0x08000000 - 0x080A0000
   Flash Size: 640KB
   Flash Instance: ✅ 已初始化
```

### 3. 测试烧录

```bash
python test_g32r501.py firmware.hex
```

## 🔧 故障排除

### 问题 1: ModuleNotFoundError: target_G32R501xx

**原因**: target 文件未正确安装

**解决**:
1. 确认文件已复制到正确位置
2. 检查 `__init__.py` 是否已修改
3. 重启 Python 环境

### 问题 2: Target 'g32r501dxx' not found

**原因**: Target 未注册

**解决**:
```bash
# 检查是否在 BUILTIN_TARGETS 中
python -c "from pyocd.target.builtin import BUILTIN_TARGETS; print('g32r501dxx' in BUILTIN_TARGETS)"
```

如果输出 `False`，需要重新修改 `__init__.py`

### 问题 3: No cores discovered

**原因**: STAR-MC2 内核未识别

**解决**:
1. 确认已修改 `component_ids.py` 和 `core_ids.py`
2. 检查修改是否正确
3. 重启 Python

### 问题 4: Flash instance not initialized

**原因**: Flash 算法未正确配置

**解决**:
1. 确认 `target_G32R501xx.py` 中的 FLASH_ALGO 配置正确
2. 检查 DCS 密钥是否匹配
3. 验证 Flash 区域配置

## 📁 文件清单

安装完成后，应该有以下文件:

```
pyocd/
├── target/
│   └── builtin/
│       ├── __init__.py (已修改)
│       └── target_G32R501xx.py (新增)
├── coresight/
│   ├── component_ids.py (已修改)
│   └── core_ids.py (已修改)

项目目录/
├── pyocd.yaml
├── pyocd_user.py (可选)
├── app.py
├── test_g32r501.py
└── index.html
```

## 🎯 快速验证脚本

创建 `verify_install.py`:

```python
import pyocd
from pyocd.target.builtin import BUILTIN_TARGETS
from pyocd.core.helpers import ConnectHelper

print("pyOCD 版本:", pyocd.__version__)
print("\nG32R501 Targets:")
print("  g32r501dxx:", "✅" if 'g32r501dxx' in BUILTIN_TARGETS else "❌")
print("  g32r501xx:", "✅" if 'g32r501xx' in BUILTIN_TARGETS else "❌")

print("\n扫描调试器:")
probes = ConnectHelper.get_all_connected_probes()
print(f"  找到 {len(probes)} 个调试器")

if probes:
    print("\n测试连接 g32r501dxx:")
    try:
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probes[0].unique_id,
            options={'target_override': 'g32r501dxx'}
        ) as session:
            print("  ✅ 连接成功")
            print(f"  Target: {session.target.part_number}")
            print(f"  Cores: {len(session.target.cores)}")
    except Exception as e:
        print(f"  ❌ 连接失败: {e}")
```

运行:
```bash
python verify_install.py
```

## 📚 参考资料

- pyOCD 文档: https://pyocd.io/
- G32R501 数据手册
- G32R501 SDK 文档

---

**安装完成后,运行测试脚本验证一切正常!**