# Safe Share

<div align="center">

🛡️ **发布前安全门控**

*一个安全优先的内容净化系统，在公开分享前扫描、分类和打码敏感信息。*

[English](README.md) | [简体中文](README_CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

</div>

## ✨ 功能特性

- 🔍 **智能检测** - 基于规则的引擎，40+ 种敏感信息模式
- 🎯 **风险分类** - 三级系统（P0/P1/P2）实现分级响应
- 🎨 **马赛克打码** - 有效的马赛克风格打码
- 📊 **详细报告** - Markdown 和 JSON 输出便于审计追踪
- 🚀 **快速处理** - 文本扫描约 1000 行/秒
- 🛡️ **隐私优先** - 所有处理在本地完成，无外部请求

## 🎯 适用场景

完美适用于：
- 📸 **截图** - 代码、终端、聊天日志分享前
- 📄 **文档** - 日志、配置、文档发布前
- 💬 **消息** - 论坛帖子、电子邮件、聊天消息
- 🔐 **安全审查** - 发布前安全审计

## 🚀 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/ijerrywong/safe-share.git
cd safe-share

# 安装依赖
pip install -r requirements.txt

# 安装 tesseract OCR（图片扫描需要）
# macOS
brew install tesseract

# Ubuntu/Debian
sudo apt-get install tesseract-ocr

# Windows
# 从 https://github.com/UB-Mannheim/tesseract/wiki 下载
```

### 使用方式

#### 方式 1：命令行工具

```bash

```bash
# 扫描文本文件
python3 main.py --file config.txt

# 扫描图片
python3 main.py --file screenshot.png

# 详细模式
python3 main.py --file screenshot.png --verbose

# 不同安全模式
python3 main.py --file screenshot.png --mode strict     # 最大保护
python3 main.py --file screenshot.png --mode balanced   # 平衡
python3 main.py --file screenshot.png --mode relaxed    # 最小
```

#### 方式 2：作为 OpenClaw Skill

要作为 OpenClaw 技能使用，将技能文件复制到您的技能目录：

```bash
# 找到您的 OpenClaw 技能目录（通常在 ~/.openclaw/skills/）
# 如果目录不存在则创建
mkdir -p ~/.openclaw/skills/

# 复制技能文件
cp SKILL.md ~/.openclaw/skills/safe-share.md

# 或使用中文版本
cp SKILL_CN.md ~/.openclaw/skills/safe-share-cn.md
```

然后可以在 OpenClaw 中直接使用：
```
分享前扫描这个文件是否有敏感信息
```

或者：
```
用 safe-share 检查这张截图
```

### 输出文件

扫描后，Safe Share 生成：
```
outputs/
├── redacted_<filename>      # 打码内容（图片或文本）
├── risk_report.md            # 人类可读的审计报告
└── findings.json             # 机器可读的检测数据
```

## 📋 检测内容

### 🚨 P0 - 关键（始终打码）
- API 密钥和令牌
- 数据库密码
- 个人数据（电话、邮箱、身份证）
- 私钥和证书

### ⚠️ P1 - 高风险（默认打码）
- 文件路径（.env、.ssh、secrets/）
- 本地服务（127.0.0.1:5000）
- 数据库用户名
- 基础设施 URL

### ℹ️ P2 - 中等风险（仅警告）
- 项目名称
- 设备信息
- 业务上下文

完整模式列表参见 [RULES.md](docs/RULES.md)。

## 🎨 打码样式

| 样式 | 描述 | 使用场景 |
|-------|-------------|----------|
| `pixelate` | 马赛克/模糊块 | 默认，推荐 |
| `black` | 纯黑条 | 需要高对比度 |
| `red` | 纯红条 | 警告强调 |
| `blur` | 高斯模糊 | 柔和打码 |

## 📖 文档

- [安装指南](docs/INSTALLATION_CN.md)
- [配置说明](docs/CONFIGURATION_CN.md)
- [模式规则](docs/RULES_CN.md)
- [API 参考](docs/API_CN.md)
- [贡献指南](CONTRIBUTING_CN.md)

## 🔧 开发

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装开发依赖
pip install -r requirements-dev.txt

# 运行测试
pytest tests/

# 运行代码检查
black utils/ main.py
```

## 🤝 贡献

欢迎贡献！请参阅 [CONTRIBUTING_CN.md](CONTRIBUTING_CN.md) 了解详情。

## 📊 性能

| 输入类型 | 速度 | 内存 |
|-------------|-------|--------|
| 文本（1000 行） | ~1s | <50MB |
| 图片（1920x1080） | ~6s | <100MB |

## ⚠️ 免责声明

Safe Share 使用自动模式匹配。虽然它能捕获许多常见模式，但可能会出现：
- 误报（安全内容被标记为敏感）
- 漏报（敏感内容未被检测到）

**分享内容前请务必手动检查输出。**

## 📜 许可证

MIT 许可证 - 详见 [LICENSE](LICENSE)。

## 🙏 致谢

- 使用 [Pillow](https://python-pillow.org/) 进行图像处理
- 使用 [tesseract-ocr](https://github.com/tesseract-ocr/tesseract) 进行 OCR
- 模式匹配由 [PyYAML](https://pyyaml.org/) 驱动

## 📮 联系方式

- 问题反馈：[GitHub Issues](https://github.com/ijerrywong/safe-share/issues)
- 讨论交流：[GitHub Discussions](https://github.com/ijerrywong/safe-share/discussions)
- 电子邮件：[ijerrywong@gmail.com](mailto:ijerrywong@gmail.com)

---

<div align="center">

**⭐ 在 GitHub 上给我们星标！**

由 [JerryWong](https://github.com/ijerrywong) 用 ❤️ 制作

</div>
