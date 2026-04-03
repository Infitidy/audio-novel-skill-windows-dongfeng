# 有声小说剧本转MP3 - OpenClaw Skill

基于 RunningHub AI 文本转语音工作流的 OpenClaw Skill，用于批量将有声小说剧本（JSON 格式）转换为 MP3 音频文件。

## 安装

将整个 `audio-novel-skill` 目录复制到 OpenClaw 的 `skills/` 目录：

```bash
cp -r audio-novel-skill ~/.openclaw/skills/
```

## 配置

### 1. 设置 RunningHub API Key

```bash
# Linux/macOS
export RUNNINGHUB_API_KEY="your_api_key"

# Windows PowerShell
$env:RUNNINGHUB_API_KEY="your_api_key"
```

或编辑 `config.yaml` 直接在 `workflow.api_key` 字段中设置（不推荐，安全风险）。

### 2. 验证技能加载

```bash
openclaw skills list
```

应该看到 `audio-novel-tts` 列在已加载的技能中。

## 使用方法

### 命令行直接运行

```bash
# 转换单个文件
python scripts/main.py "path/to/script.json"

# 批量转换目录
python scripts/main.py --batch "path/to/scripts_dir"

# 使用自定义输出目录
python scripts/main.py -o "path/to/output" input.json
```

### 在 OpenClaw 聊天中使用

```
/run audio-novel-tts input="G:\AI\有声小说\剧本.json"
```

### 在配置文件中调用

```yaml
skills:
  entries:
    audio-novel-tts:
      path: "skills/audio-novel-skill"
      enabled: true
```

## 输入格式

支持以下 JSON 格式：

### 格式一：完整剧本
```json
{
  "juben": "这是一个完整的剧本文本，包含多个角色的对话和旁白..."
}
```

### 格式二：角色列表
```json
{
  "role_list": [
    {"role": "旁白", "text": "七几年，县府大院..."},
    {"role": "主角", "text": "爹，我想学武术！"}
  ]
}
```

### 格式三：纯文本
```json
{
  "text": "这里直接是台词内容..."
}
```

## 费用说明

- 每转换一个文件约消耗 **191 金币**
- 费用根据工作流配置和文本长度可能略有浮动
- 请确保 RunningHub 账户有足够余额

## 故障排查

### 任务长时间处于 RUNNING 状态
- RunningHub 队列拥堵（常见于高峰时段）
- 等待几分钟后重试
- 或调整 `processing.task_timeout` 增加超时时间

### API Key 错误
```
ValueError: 请设置 RUNNINGHUB_API_KEY 环境变量
```
确保已正确设置 API Key。

### 导入错误
```
ImportError: 无法导入 RunningHub 模块
```
说明 OpenClaw_RH_Skills 未安装或路径不正确。Skill 会自动降级使用内置简化客户端，但功能可能受限。

## Skill 结构

```
audio-novel-skill/
├── SKILL.md              # Skill 说明文档（本文件）
├── config.yaml           # 配置文件
├── scripts/
│   ├── __init__.py       # 模块初始化
│   └── main.py           # 主程序入口
├── icons/                # 图标资源（可选）
│   └── icon.png
└── README.md             # 说明文档
```

## 版本历史

- **v1.0.0** - 首次发布
  - 支持 JSON 转 MP3
  - 集成 RunningHub TTS 工作流 (2035271597854035970)
  - 批量处理和断点续传

## License

MIT