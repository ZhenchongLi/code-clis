# MCP 配置指南 - 让 AI 工具调用 code-clis

这个指南说明如何配置 **Model Context Protocol (MCP)** 让 AI 工具（如 Claude Desktop）可以主动调用 `code-clis` 功能。

## 🎯 目标效果

配置完成后，AI 可以：
- **自动检查 Ollama 状态**：当你问"我的 Ollama 怎么样？"
- **主动转换文档**：当你说"处理这个 PDF"
- **智能选择工具**：AI 会根据需求选择合适的 code-clis 功能

## 方案 1: 使用现有的 MCP Shell 服务器（推荐）

### 1. 安装 MCP Shell 服务器

```bash
npm install -g @modelcontextprotocol/server-shell-command
```

### 2. 配置 Claude Desktop

编辑配置文件：

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
**Linux**: `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "shell-command": {
      "command": "npx",
      "args": [
        "@modelcontextprotocol/server-shell-command"
      ],
      "env": {
        "PATH": "/usr/local/bin:/usr/bin:/bin"
      }
    }
  }
}
```

### 3. 确保 code-clis 可访问

```bash
# 方案 A: 安装到系统路径
uv pip install -e .

# 方案 B: 创建系统别名
echo 'alias code-clis="uv run /path/to/code-clis/code-clis"' >> ~/.bashrc

# 方案 C: 添加到 PATH
export PATH="/path/to/code-clis:$PATH"
```

## 方案 2: 优化的配置（限制命令）

如果你想限制 AI 只能使用特定命令，可以这样配置：

```json
{
  "mcpServers": {
    "code-clis": {
      "command": "npx",
      "args": [
        "@modelcontextprotocol/server-shell-command"
      ],
      "env": {
        "ALLOWED_COMMANDS": "code-clis,ollama,ls,cat,pwd"
      }
    }
  }
}
```

## 🚀 使用效果

配置完成后，你可以这样与 AI 对话：

### 场景 1: Ollama 管理

```
用户: 检查一下我的 Ollama 状态，如果没运行就启动它

Claude: 我来检查你的 Ollama 状态：

[执行] code-clis ollama status --json

看起来 Ollama 没有运行，我来启动它：

[执行] code-clis ollama start --json

Ollama 已经启动！现在检查可用模型：

[执行] code-clis ollama models --json

你有以下模型可用：llama3.2, qwen2.5
```

### 场景 2: 文档处理

```
用户: 把桌面上的 report.pdf 转换成 Markdown

Claude: 我来帮你转换这个 PDF：

[执行] ls ~/Desktop/report.pdf

找到了文件，现在转换：

[执行] code-clis doc2md convert ~/Desktop/report.pdf --json

转换完成！输出文件：~/Desktop/report.md
```

### 场景 3: 智能配置

```
用户: 我想用 Ollama 作为默认的 AI 提供商

Claude: 我来帮你配置：

[执行] code-clis config set ai.provider ollama --json

已设置 Ollama 为默认提供商。让我检查配置：

[执行] code-clis config show --json

配置已更新！现在可以使用 Ollama 进行文档转换了。
```

## 🎨 JSON 输出优化

`code-clis` 支持 `--json` 参数，为 AI 提供结构化输出：

```bash
# AI 友好的结构化输出
code-clis ollama status --json
# 输出:
{
  "status": "success",
  "data": {
    "server": {"running": true, "port": 11434},
    "models": [{"name": "llama3.2"}, {"name": "qwen2.5"}],
    "running_sessions": []
  }
}

# 人类友好的输出（默认）
code-clis ollama status
# 输出: 彩色表格和状态信息
```

## 🔧 高级配置

### 自定义工作目录

```json
{
  "mcpServers": {
    "code-clis": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-shell-command"],
      "cwd": "/path/to/your/workspace",
      "env": {
        "CODE_CLIS_CONFIG_DIR": "/custom/config/path"
      }
    }
  }
}
```

### 设置环境变量

```json
{
  "mcpServers": {
    "code-clis": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-shell-command"],
      "env": {
        "OLLAMA_HOST": "http://localhost:11434",
        "GEMINI_API_KEY": "your-api-key",
        "CODE_CLIS_VERBOSE": "true"
      }
    }
  }
}
```

## 🚨 安全注意事项

1. **命令限制**：Shell 服务器可以执行任意命令，生产环境请谨慎使用
2. **权限控制**：确保 Claude 运行在适当的用户权限下
3. **路径安全**：避免在配置中暴露敏感路径

## 📱 其他 AI 工具集成

### GitHub Copilot CLI

```bash
# 通过 Copilot 使用
gh copilot suggest "check ollama status using code-clis"
```

### OpenAI API

```python
import subprocess

def call_code_clis(command):
    """AI 可以调用这个函数"""
    result = subprocess.run(
        ['code-clis'] + command.split(),
        capture_output=True, text=True
    )
    return result.stdout
```

## 🎉 验证配置

重启 Claude Desktop 后，尝试：

```
用户: 能帮我检查系统上有什么 CLI 工具吗？

Claude: 我来检查一下：
[执行] which code-clis
[执行] code-clis --help
[执行] code-clis list

看起来你已经安装了 code-clis！可以使用以下功能：...
```

---

配置完成后，AI 就可以智能地使用你的 `code-clis` 工具了！🚀