# AI 自主开发指南 - 让 AI 为 code-clis 添加功能

这个文档是为 **Claude Code、GitHub Codex、Gemini** 等 AI 工具设计的，帮助它们理解并自主为 `code-clis` 项目添加新功能。

## 🎯 项目愿景

`code-clis` 是一个现代化的 AI 驱动的命令行工具集，旨在：
- 提供统一的 CLI 接口管理各种 AI 工具
- 简化文档处理、模型管理等常见任务
- 支持多种 AI 提供商（Ollama、Gemini、Anthropic）
- 为其他 AI 工具提供标准化的接口

## 🏗️ 项目架构

### 目录结构
```
code-clis/
├── src/code_clis/           # 主要源码
│   ├── main.py             # CLI 入口点
│   ├── shared/             # 共享工具和配置
│   │   ├── config.py       # 配置管理
│   │   ├── utils.py        # 通用工具函数
│   │   └── ai_client.py    # AI 客户端抽象
│   ├── commands/           # CLI 命令实现
│   │   ├── ollama.py       # Ollama 管理命令
│   │   ├── claude_code.py  # Claude Code 集成
│   │   └── __init__.py
│   └── tools/              # 专门工具
│       └── doc2md/         # 文档转换工具
├── tests/                  # 测试代码
├── pyproject.toml          # 项目配置
├── code-clis               # 直接运行脚本
└── *.md                   # 文档文件
```

### 技术栈
- **Python 3.11+**: 现代 Python 特性
- **Click**: 命令行界面框架
- **Rich**: 美观的命令行输出
- **uv**: 快速包管理
- **orjson**: 高性能 JSON 处理
- **httpx**: 现代 HTTP 客户端
- **Pydantic**: 数据验证

## 🔧 开发约定

### 命令结构
每个新命令应该：

1. **在 `src/code_clis/commands/` 创建模块**
   ```python
   # src/code_clis/commands/new_tool.py
   import click
   from ..shared.utils import CLIContext

   @click.group(name="new-tool")
   def new_tool() -> None:
       """🔧 新工具描述"""
       pass

   @new_tool.command()
   @click.pass_obj
   def some_action(cli_ctx: CLIContext) -> None:
       """执行某个操作"""
       # 实现逻辑
       pass
   ```

2. **在 `main.py` 中注册命令**
   ```python
   # 在 register_tools() 函数中添加
   try:
       from .commands.new_tool import new_tool
       main.add_command(new_tool)
   except ImportError as e:
       print_error(f"Failed to load new-tool command: {e}")
   ```

3. **支持 JSON 输出**
   ```python
   @click.pass_obj
   def some_action(cli_ctx: CLIContext) -> None:
       # 收集数据
       result_data = {
           "status": "success",
           "message": "操作完成",
           "data": {"key": "value"}
       }

       # 输出
       if cli_ctx.json_output:
           cli_ctx.output_json(result_data)
       else:
           cli_ctx.success("操作完成")
   ```

### 代码风格
- 使用 **类型注解**
- 遵循 **PEP 8** 风格
- 使用 **docstrings** 描述函数
- 错误处理要 **优雅且信息丰富**

## 🚀 建议的新功能

### 高优先级功能

#### 1. Git 管理命令
```python
# src/code_clis/commands/git.py
@click.group(name="git")
def git() -> None:
    """📦 Git 仓库管理工具"""
    pass

@git.command()
@click.argument("message")
@click.pass_obj
def commit(cli_ctx: CLIContext, message: str) -> None:
    """智能提交代码"""
    # 自动 add、检查状态、生成提交
    pass

@git.command()
@click.pass_obj
def status(cli_ctx: CLIContext) -> None:
    """显示仓库状态"""
    # 美化的 git status 输出
    pass
```

#### 2. 系统监控命令
```python
# src/code_clis/commands/system.py
@click.group(name="sys")
def system() -> None:
    """🖥️ 系统监控工具"""
    pass

@system.command()
@click.pass_obj
def info(cli_ctx: CLIContext) -> None:
    """显示系统信息"""
    # CPU、内存、磁盘使用情况
    pass

@system.command()
@click.pass_obj
def processes(cli_ctx: CLIContext) -> None:
    """显示进程信息"""
    # 美化的进程列表
    pass
```

#### 3. 开发环境管理
```python
# src/code_clis/commands/dev.py
@click.group(name="dev")
def dev() -> None:
    """👨‍💻 开发环境管理"""
    pass

@dev.command()
@click.argument("env_name")
@click.pass_obj
def setup(cli_ctx: CLIContext, env_name: str) -> None:
    """设置开发环境"""
    # 自动安装依赖、配置环境
    pass
```

### 中等优先级功能

#### 4. 网络工具
```python
# src/code_clis/commands/net.py
@click.group(name="net")
def net() -> None:
    """🌐 网络工具"""
    pass

@net.command()
@click.argument("url")
@click.pass_obj
def check(cli_ctx: CLIContext, url: str) -> None:
    """检查网络连接"""
    pass

@net.command()
@click.pass_obj
def speed(cli_ctx: CLIContext) -> None:
    """网络速度测试"""
    pass
```

#### 5. 文件工具
```python
# src/code_clis/commands/files.py
@click.group(name="files")
def files() -> None:
    """📁 文件管理工具"""
    pass

@files.command()
@click.argument("pattern")
@click.pass_obj
def search(cli_ctx: CLIContext, pattern: str) -> None:
    """智能文件搜索"""
    pass

@files.command()
@click.argument("directory")
@click.pass_obj
def analyze(cli_ctx: CLIContext, directory: str) -> None:
    """分析目录结构"""
    pass
```

## 📝 开发任务示例

### 任务 1: 添加 Docker 管理命令

**目标**: 为 `code-clis` 添加 Docker 容器管理功能

**要求**:
1. 创建 `src/code_clis/commands/docker.py`
2. 实现以下子命令：
   - `docker ps` - 列出容器
   - `docker start <container>` - 启动容器
   - `docker stop <container>` - 停止容器
   - `docker logs <container>` - 查看日志
3. 支持 JSON 输出格式
4. 添加美观的表格显示
5. 在 `main.py` 中注册命令

**实现提示**:
```python
import subprocess
from rich.table import Table

class DockerManager:
    def list_containers(self) -> List[Dict[str, str]]:
        result = subprocess.run(
            ["docker", "ps", "--format", "json"],
            capture_output=True, text=True
        )
        # 解析并返回容器列表

    def start_container(self, name: str) -> bool:
        # 启动容器逻辑
```

### 任务 2: 增强 Ollama 集成

**目标**: 为 Ollama 命令添加更多功能

**要求**:
1. 添加 `ollama chat <model>` - 交互式聊天
2. 添加 `ollama benchmark <model>` - 性能测试
3. 添加 `ollama update` - 更新模型
4. 改善错误处理和用户反馈

### 任务 3: 创建插件系统

**目标**: 允许用户自定义插件

**要求**:
1. 设计插件接口 `src/code_clis/shared/plugin.py`
2. 实现插件发现和加载机制
3. 添加 `plugins` 命令管理插件
4. 创建示例插件

## 🧪 测试指南

为每个新功能添加测试：

```python
# tests/commands/test_new_tool.py
import pytest
from click.testing import CliRunner
from code_clis.commands.new_tool import new_tool

def test_new_tool_basic():
    runner = CliRunner()
    result = runner.invoke(new_tool, ['some-action'])
    assert result.exit_code == 0
    assert "预期输出" in result.output

def test_new_tool_json_output():
    runner = CliRunner()
    result = runner.invoke(new_tool, ['--json', 'some-action'])
    assert result.exit_code == 0
    # 验证 JSON 格式
```

## 🔄 CI/CD 集成

确保新代码通过：
```bash
# 代码格式化
black src/ tests/
ruff check src/ tests/

# 类型检查
mypy src/

# 运行测试
pytest tests/ --cov=code_clis

# 构建检查
uv run python -m build
```

## 📋 提交规范

使用标准化的提交信息：
```bash
git commit -m "feat(docker): add Docker container management commands

- Add docker ps, start, stop, logs subcommands
- Support JSON output format for docker commands
- Add Docker container status table display
- Register docker command group in main CLI

🤖 Generated with [Claude Code](https://claude.ai/code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

## 🎯 AI 开发最佳实践

### 1. **理解现有模式**
- 先阅读现有的 `ollama.py` 和 `claude_code.py`
- 遵循相同的结构和错误处理模式
- 保持 API 一致性

### 2. **考虑用户体验**
- 提供清晰的帮助信息
- 使用合适的图标和颜色
- 支持 `--verbose` 和 `--quiet` 模式

### 3. **性能和健壮性**
- 使用异步操作处理耗时任务
- 优雅处理网络错误和超时
- 提供进度指示器

### 4. **文档和示例**
- 在命令 docstring 中提供使用示例
- 更新相关 README 部分
- 添加配置说明

## 🤝 协作开发

当 AI 为项目添加功能时：

1. **创建功能分支**
   ```bash
   git checkout -b feat/docker-management
   ```

2. **增量开发**
   - 一次实现一个子命令
   - 每个功能提交一次
   - 确保每次提交都能运行

3. **测试验证**
   ```bash
   # 测试新功能
   ./code-clis docker ps
   ./code-clis --json docker ps
   ```

4. **文档更新**
   - 更新 README.md 的工具列表
   - 添加使用示例
   - 更新 AI_TOOLS_INTEGRATION.md

## 🎉 贡献指南

欢迎 AI 工具为项目贡献代码！请确保：

- ✅ 代码符合项目风格
- ✅ 包含适当的错误处理
- ✅ 支持 JSON 输出模式
- ✅ 添加了测试用例
- ✅ 更新了相关文档
- ✅ 遵循提交信息规范

---

**开始开发吧！让 AI 和人类一起让 `code-clis` 变得更强大！** 🚀

> 💡 **提示**: AI 在开发时可以使用 `code-clis` 本身来协助开发，比如用 `ollama` 命令测试 Ollama 集成，用 `config` 命令验证配置管理等。