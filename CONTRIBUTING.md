# Contributing to Safe Share

感谢您对 Safe Share 的关注！我们欢迎任何形式的贡献。

## 如何贡献

### 报告问题

如果您发现了 bug 或有功能建议，请在 GitHub 上创建 issue。

### 提交代码

1. Fork 本仓库
2. 创建您的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 开发指南

#### 环境设置

```bash
# 克隆仓库
git clone https://github.com/your-username/safe-share.git
cd safe-share

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

#### 代码风格

- 使用 PEP 8 代码风格
- 添加适当的文档字符串
- 为新功能添加测试用例

#### 测试

```bash
# 运行测试
pytest tests/

# 运行测试并查看覆盖率
pytest --cov=utils tests/
```

### 添加新的检测规则

在 `rules/sensitive_patterns.yaml` 中添加新的模式：

```yaml
patterns:
  - name: "your_pattern_name"
    pattern: "your_regex_pattern"
    level: "P0"  # 或 P1, P2
    category: "credential"
    description: "描述这个模式"
    why: "解释为什么需要检测"
```

### 提交 PR 前的检查清单

- [ ] 代码通过所有测试
- [ ] 新增功能有相应的测试
- [ ] 文档已更新
- [ ] 代码符合项目风格指南

## 行为准则

参与本项目即表示您同意遵守我们的行为准则：
- 尊重所有贡献者
- 使用包容性语言
- 建设性地讨论问题

有任何问题，请联系维护者。
