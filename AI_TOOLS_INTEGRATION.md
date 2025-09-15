# AI 工具集成指南

这个指南说明如何让各种 AI 工具（Claude Code、Codex、Gemini 等）调用 `code-clis` 功能。

## 🎯 支持的集成方式

### 1. Claude Code 集成（推荐）

Claude Code 是 Anthropic 官方的 CLI 工具，支持自定义命令。

#### 安装和注册

```bash
# 1. 确保 code-clis 已安装并在 PATH 中
uv pip install -e .
# 或使用 pipx: pipx install .

# 2. 注册所有 code-clis 命令到 Claude Code
code-clis claude-code register

# 3. 查看注册状态
code-clis claude-code status

# 4. 列出已注册命令
code-clis claude-code list
```

#### 在 Claude Code 中使用

注册后，你可以在 Claude Code 会话中使用这些斜杠命令：

**📄 文档处理:**
```
/code-clis-doc2md document.pdf
/code-clis-doc2md-batch /path/to/documents/
```

**🦙 Ollama 管理:**
```
/code-clis-ollama-start
/code-clis-ollama-status
/code-clis-ollama-models
/code-clis-ollama-pull llama3.2
/code-clis-ollama-run llama3.2 --prompt "Hello, how are you?"
/code-clis-ollama-stop
```

**⚙️ 配置管理:**
```
/code-clis-config show
/code-clis-config set ai.provider ollama
/code-clis-help
```

### 2. 通用命令行集成

对于其他 AI 工具（如 GitHub Copilot CLI、OpenAI Codex 等），可以直接调用命令：

#### 基本语法

```bash
# 直接运行
./code-clis <command> [options]

# 使用 uv run（推荐）
uv run ./code-clis <command> [options]

# 系统安装版本
code-clis <command> [options]
```

#### 常用命令示例

```bash
# Ollama 服务器管理
code-clis ollama start
code-clis ollama status
code-clis ollama models

# 文档转换
code-clis doc2md convert document.pdf -o output.md
code-clis doc2md batch /documents/ --output-dir /markdown/

# 配置管理
code-clis config show
code-clis config set ai.provider gemini
```

### 3. API 集成（高级）

如果你需要在其他应用中集成 `code-clis`，可以通过 subprocess 调用：

#### Python 示例

```python
import subprocess
import json

def call_code_clis(command: list[str]) -> dict:
    """调用 code-clis 命令"""
    try:
        result = subprocess.run(
            ['code-clis'] + command,
            capture_output=True,
            text=True,
            check=True
        )
        return {"success": True, "output": result.stdout}
    except subprocess.CalledProcessError as e:
        return {"success": False, "error": e.stderr}

# 使用示例
result = call_code_clis(['ollama', 'status'])
print(result)
```

#### Node.js 示例

```javascript
const { spawn } = require('child_process');

function callCodeClis(command) {
    return new Promise((resolve, reject) => {
        const process = spawn('code-clis', command);

        let output = '';
        let error = '';

        process.stdout.on('data', (data) => {
            output += data.toString();
        });

        process.stderr.on('data', (data) => {
            error += data.toString();
        });

        process.on('close', (code) => {
            if (code === 0) {
                resolve({ success: true, output });
            } else {
                reject({ success: false, error });
            }
        });
    });
}

// 使用示例
callCodeClis(['ollama', 'models'])
    .then(result => console.log(result))
    .catch(error => console.error(error));
```

## 🛠️ 配置和自定义

### 环境变量

设置这些环境变量来自定义 `code-clis` 行为：

```bash
# 配置文件位置
export CODE_CLIS_CONFIG_DIR="$HOME/.config/code-clis"

# API 密钥（如果不想写入配置文件）
export GEMINI_API_KEY="your-key-here"
export ANTHROPIC_API_KEY="your-key-here"

# Ollama 服务器地址
export OLLAMA_HOST="http://localhost:11434"
```

### 配置文件

`~/.code-clis/config.yaml`:

```yaml
ai:
  provider: "ollama"  # gemini, anthropic, ollama

  gemini:
    api_key: "your-gemini-key"
    model: "gemini-pro"

  anthropic:
    api_key: "your-anthropic-key"
    model: "claude-3-sonnet"

  ollama:
    host: "http://localhost:11434"
    model: "llama3.2"

doc2md:
  output_format: "markdown"
  style: "clean"
  preserve_images: true
```

## 🚀 使用场景

### 场景 1: Claude Code 中的文档处理工作流

```
用户: 我有一堆PDF需要转换成Markdown

Claude: 我来帮你批量转换。首先检查一下你的文档：

/code-clis-doc2md-batch /path/to/pdfs --output-dir ./markdown

转换完成！现在让我检查配置：

/code-clis-config show
```

### 场景 2: Ollama 模型管理

```
用户: 帮我启动 Ollama 并运行 llama3.2

Claude: 好的，让我帮你启动 Ollama 服务器：

/code-clis-ollama-start

检查状态：
/code-clis-ollama-status

如果没有 llama3.2 模型，我们先拉取：
/code-clis-ollama-pull llama3.2

现在可以开始对话了：
/code-clis-ollama-run llama3.2 --prompt "你好，介绍一下自己"
```

### 场景 3: 配置管理

```
用户: 帮我切换到 Gemini API

Claude: 我帮你配置 Gemini：

/code-clis-config set ai.provider gemini
/code-clis-config set ai.gemini.api_key YOUR_API_KEY

配置完成，查看当前配置：
/code-clis-config show
```

## 🔧 故障排除

### 常见问题

1. **命令找不到**
   ```bash
   # 检查安装
   which code-clis

   # 重新安装
   uv pip install -e .
   ```

2. **权限问题**
   ```bash
   # 确保脚本可执行
   chmod +x ./code-clis
   ```

3. **依赖问题**
   ```bash
   # 安装依赖
   ./install-deps.py
   ```

4. **Claude Code 集成失败**
   ```bash
   # 检查 Claude Code 安装
   code-clis claude-code status

   # 重新注册
   code-clis claude-code register --force
   ```

### 调试模式

```bash
# 启用详细输出
code-clis -v ollama status

# 仅显示错误
code-clis -q doc2md convert file.pdf
```

## 📚 更多资源

- [项目文档](README.md)
- [配置指南](config.example.yaml)
- [API 参考](src/code_clis/)
- [问题反馈](https://github.com/username/code-clis/issues)

## 🎯 最佳实践

1. **使用 Claude Code 集成**：最便捷的方式，支持上下文感知
2. **配置环境变量**：避免在配置文件中存储敏感信息
3. **定期更新**：保持工具和模型的最新版本
4. **监控资源**：注意 Ollama 服务器的资源使用
5. **备份配置**：定期备份你的配置文件

---

> **提示**: 如果你在使用过程中遇到问题，请查看 `code-clis --help` 或提交 issue。