# 有声小说剧本转MP3

将 RunningHub AI 文本转语音工作流封装为 OpenClaw Skill，支持批量转换 JSON 格式的有声小说剧本为 MP3 音频文件。

## 功能

- ✅ 支持单文件或批量转换
- ✅ 自动识别 JSON 剧本格式（支持 `juben`、`role_list`、`text`、`content` 字段）
- ✅ 使用 RunningHub 专业 TTS 工作流（3人对话模型）
- ✅ 自动下载生成的 MP3 文件
- ✅ 支持断点续传（跳过已存在的 MP3）

## 依赖

- Python 3.8+
- `PyYAML`（可选，如果使用配置文件）
- `RunningHub API Key`（需提前申请并充值）

## 快速开始

```bash
# 1. 设置 API Key
export RUNNINGHUB_API_KEY=your_api_key_here

# 2. 转换单个文件
python scripts/main.py "县府大院回忆录·第01章.json"

# 3. 批量转换目录
python scripts/main.py --batch "G:\AI\有声小说\县府大院回忆录"
```

## 输入 JSON 格式

支持以下格式（包含任意一种即可）：

```json
{
  "juben": "完整剧本文本..."
}
```

```json
{
  "role_list": [
    {"text": "角色A的台词..."},
    {"text": "角色B的台词..."}
  ]
}
```

```json
{
  "text": "纯文本内容..."
}
```

## 配置

可通过命令行参数或 `config.yaml` 文件配置：

```yaml
workflow:
  workflow_id: "2035271597854035970"  # RunningHub 工作流 ID
  api_key: "your_api_key"  # 可选，建议使用环境变量

paths:
  input_dir: "./input"
  output_dir: "./output"

processing:
  task_timeout: 1800  # 任务超时时间（秒）
  retry_attempts: 3   # 失败重试次数
```

## 命令行选项

```
usage: main.py [-h] [-o OUTPUT_DIR] [--api-key API_KEY]
               [--workflow-id WORKFLOW_ID] [--batch] [--dry-run]
               [--skip-existing]
               input

positional arguments:
  input                输入的 JSON 文件或目录

optional arguments:
  -h, --help           show this help message and exit
  -o OUTPUT_DIR, --output-dir OUTPUT_DIR
                        输出目录（默认：与输入同目录）
  --api-key API_KEY    RunningHub API Key（默认：RUNNINGHUB_API_KEY 环境变量）
  --workflow-id WORKFLOW_ID
                        工作流 ID（默认：内置值）
  --batch              如果输入是目录，批量处理所有 JSON 文件
  --dry-run            仅显示将要处理的文件，不执行
  --skip-existing      跳过已存在的 MP3 文件
```

## 工作流说明

本 Skill 调用 RunningHub 工作流：
- **ID**: `2035271597854035970`
- **链接**: https://www.runninghub.cn/ai-detail/2035271597854035970
- **类型**: ComfyUI TTS（3人对话）
- **输入节点**: nodeId=78, fieldName=text
- **输出**: MP3 音频文件

## 费用

- 每次任务消耗约 **191 金币**（约 0.2~0.5 元，具体取决于文本长度）
- 建议充值后使用，避免中途余额不足

## 故障处理

### 任务提交失败
- 检查 API Key 是否正确
- 检查网络连接
- 检查工作流是否存在且可访问

### 轮询超时
- 如果长时间处于 RUNNING 状态，可能队列拥堵，可稍后重试
- 可增加 `task_timeout` 配置

### 下载失败
- 检查网络连接
- 输出目录是否可写

## 集成到 OpenClaw

将此技能目录复制到 OpenClaw 的 `skills/` 目录：

```bash
cp -r audio-novel-skill ~/.openclaw/skills/
```

然后在配置文件中启用：

```yaml
skills:
  entries:
    audio-novel-tts:
      path: "skills/audio-novel-skill"
      enabled: true
```

**调用方式：**

```
/run audio-novel-tts input="path/to/file.json"
```

或使用完整参数：

```
/run audio-novel-tts input="G:\\AI\\剧本.json" output_dir="G:\\MP3" batch=true
```

**环境变量：**
- `RUNNINGHUB_API_KEY` - RunningHub API Key（必须）

## 技术实现

- **入口点**: `scripts/main.py`
- **配置文件**: `config.yaml`
- **依赖**: RunningHub OpenAPI v2 客户端（如可用）
- **运行时**: Python 3.8+

Skill 会自动检测 `OpenClaw_RH_Skills` 模块，如果存在则使用其完整的 RunningHub 客户端，否则降级使用内置简化客户端。

## 注意事项

- 任务提交后通常需要 **10-20 分钟** 处理（队列等待 + 音频生成）
- 请勿在任务进行中反复提交，避免队列拥堵
- 大文件（>5000 字符）可能消耗更多金币和时间

## License

MIT (或根据项目需要指定)