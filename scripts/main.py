#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
有声小说剧本转MP3 - OpenClaw Skill
工作流: https://www.runninghub.cn/ai-detail/2035271597854035970
"""

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 导入 RunningHub 客户端 (使用 OpenClaw_RH_Skills 中的模块)
# ---------------------------------------------------------------------------
try:
    # 尝试从 OpenClaw_RH_Skills 导入
    from runninghub_app import (
        get_node_info,
        upload_file,
        submit_task as rh_submit_task,
        poll_task,
        download_file as rh_download_file,
        require_api_key,
    )
    from runninghub import RunningHubClient, RunningHubConfig
    USE_OPENCLAW_RH = True
except ImportError as e:
    logger.warning(f"无法导入 OpenClaw_RH_Skills: {e}")
    logger.warning("将使用内置简化客户端（功能受限）")
    USE_OPENCLAW_RH = False

# RunningHub 配置
DEFAULT_WORKFLOW_ID = "2035271597854035970"
API_HOST = "https://www.runninghub.cn"

# ---------------------------------------------------------------------------
# 简化的 HTTP 客户端（当无法导入 OpenClaw_RH_Skills 时使用）
# ---------------------------------------------------------------------------
def simple_get_node_info(api_key: str, webapp_id: str):
    """简化的节点信息获取（直接从 apiCallDemo 端点）"""
    import urllib.request
    import ssl
    import json

    url = f"{API_HOST}/api/webapp/apiCallDemo?webappId={webapp_id}"
    ctx = ssl.create_default_context()
    try:
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            if data.get("code") == 0:
                return data["data"].get("nodeInfoList", [])
            else:
                raise RuntimeError(f"API error: {data.get('msg')}")
    except Exception as e:
        raise RuntimeError(f"获取节点信息失败: {e}")

def simple_submit_task(api_key: str, webapp_id: str, node_info_list: list):
    """简化的任务提交"""
    import urllib.request
    import ssl
    import json

    url = f"{API_HOST}/task/openapi/ai-app/run"
    payload = {
        "apiKey": api_key,
        "webappId": webapp_id,
        "nodeInfoList": node_info_list,
        "version": "default"
    }
    data = json.dumps(payload).encode('utf-8')
    headers = {'Content-Type': 'application/json'}
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
        result = json.loads(resp.read().decode('utf-8'))
        if result.get("code") != 0:
            raise RuntimeError(f"提交失败: {result.get('msg')}")
        return result["data"]

def simple_poll_task(api_key: str, task_id: str, timeout: int = 600):
    """简化的轮询"""
    import urllib.request
    import ssl
    import json
    import time

    url = f"{API_HOST}/openapi/v2/query"
    start = time.time()
    while time.time() - start < timeout:
        payload = {"taskId": task_id}
        data = json.dumps(payload).encode('utf-8')
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}'
        }
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, data=data, headers=headers, method='POST')
        with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
            result = json.loads(resp.read().decode('utf-8'))

        status = result.get("status")
        if status == "SUCCESS":
            return result
        elif status in ["FAILED", "ERROR"]:
            error = result.get("errorMessage") or result.get("failedReason") or "Unknown"
            raise RuntimeError(f"任务失败: {error}")
        else:
            time.sleep(5)
    raise RuntimeError(f"轮询超时 ({timeout}s)")

# ---------------------------------------------------------------------------
# 核心转换函数
# ---------------------------------------------------------------------------

def load_json_file(json_path: Path) -> dict:
    """加载 JSON 剧本文件"""
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def extract_script_content(data: dict) -> str:
    """
    从 JSON 数据中提取文本内容用于 TTS
    支持格式：
    - {"juben": "..."}  # 完整剧本
    - {"role_list": [{"text": "..."}, ...]}  # 角色列表
    - {"text": "..."} / {"content": "..."}  # 纯文本
    """
    if 'juben' in data and data['juben']:
        return data['juben']
    if 'role_list' in data and isinstance(data['role_list'], list):
        lines = [item.get('text', '') for item in data['role_list'] if item.get('text')]
        return '\n'.join(lines)
    if 'text' in data:
        return data['text']
    if 'content' in data:
        return data['content']
    raise ValueError("JSON 格式不支持：缺少 juben/role_list/text/content 字段")

def convert_json_to_mp3(
    json_path: Path,
    output_dir: Optional[Path] = None,
    api_key: Optional[str] = None,
    workflow_id: str = DEFAULT_WORKFLOW_ID
) -> Path:
    """
    将单个 JSON 剧本文件转换为 MP3

    Args:
        json_path: JSON 文件路径
        output_dir: 输出目录（默认与输入同目录）
        api_key: RunningHub API Key（默认从环境变量读取）
        workflow_id: 工作流 ID

    Returns:
        生成的 MP3 文件路径
    """
    # 确定输出路径
    if output_dir is None:
        output_dir = json_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{json_path.stem}.mp3"

    # 如果已存在，跳过
    if output_path.exists():
        logger.info(f"文件已存在，跳过: {output_path.name}")
        return output_path

    logger.info(f"开始转换: {json_path.name} -> {output_path.name}")

    # 1. 获取 API Key
    if api_key is None:
        api_key = os.environ.get("RUNNINGHUB_API_KEY", "")
        if not api_key:
            raise ValueError("请设置 RUNNINGHUB_API_KEY 环境变量或在参数中提供 api_key")

    # 2. 读取并准备文本
    data = load_json_file(json_path)
    script_text = extract_script_content(data)

    if not script_text.strip():
        raise ValueError(f"JSON 文件中未提取到有效文本: {json_path}")

    logger.info(f"提取剧本 {len(script_text)} 字符")

    # 3. 获取节点信息
    if USE_OPENCLAW_RH:
        nodes = get_node_info(api_key, workflow_id)
    else:
        nodes = simple_get_node_info(api_key, workflow_id)

    # 4. 找到文本输入节点（nodeId=78）
    text_node = None
    for node in nodes:
        if node.get("nodeId") == "78":
            text_node = node
            break

    if not text_node:
        # 尝试自动查找包含文本字段的节点
        for node in nodes:
            if node.get("fieldName", "").lower() in ["text", "prompt", "input"]:
                text_node = node
                logger.info(f"自动选择节点: nodeId={node.get('nodeId')}, fieldName={node.get('fieldName')}")
                break

    if not text_node:
        raise RuntimeError("未找到文本输入节点，请检查工作流配置")

    # 5. 构建提交参数
    modified_nodes = []
    for node in nodes:
        new_node = node.copy()
        if node.get("nodeId") == text_node.get("nodeId"):
            new_node["fieldValue"] = script_text
        modified_nodes.append(new_node)

    # 6. 提交任务
    logger.info("提交任务到 RunningHub...")
    if USE_OPENCLAW_RH:
        task_data = rh_submit_task(api_key, workflow_id, modified_nodes)
    else:
        task_data = simple_submit_task(api_key, workflow_id, modified_nodes)

    task_id = task_data["taskId"]
    logger.info(f"任务 ID: {task_id}")

    # 7. 轮询等待完成
    logger.info("等待任务完成...")
    if USE_OPENCLAW_RH:
        result = poll_task(api_key, task_id, timeout=1800)  # 最长 30 分钟
    else:
        result = simple_poll_task(api_key, task_id, timeout=1800)

    # 8. 下载结果
    results = result.get("results", [])
    if not results or not results[0].get("url"):
        raise RuntimeError("任务成功但无输出结果")

    output_url = results[0]["url"]
    logger.info(f"开始下载: {output_url}")

    # 确保输出目录存在
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if USE_OPENCLAW_RH:
        rh_download_file(output_url, str(output_path), timeout=300)
    else:
        import urllib.request
        import ssl
        ctx = ssl.create_default_context()
        req = urllib.request.Request(output_url, method='GET')
        with urllib.request.urlopen(req, timeout=300, context=ctx) as resp:
            with open(output_path, 'wb') as f:
                f.write(resp.read())

    file_size = output_path.stat().st_size
    logger.info(f"[✓] 转换成功: {output_path.name} ({file_size/1024/1024:.1f} MB)")

    return output_path

# ---------------------------------------------------------------------------
# CLI 主函数
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="有声小说剧本转MP3 - 基于 RunningHub AI 工作流"
    )
    parser.add_argument(
        "input",
        help="输入的 JSON 剧本文件或包含 JSON 文件的目录"
    )
    parser.add_argument(
        "-o", "--output-dir",
        help="输出目录（默认：与输入文件同目录）"
    )
    parser.add_argument(
        "--api-key",
        help="RunningHub API Key（默认从 RUNNINGHUB_API_KEY 环境变量读取）"
    )
    parser.add_argument(
        "--workflow-id",
        default=DEFAULT_WORKFLOW_ID,
        help=f"RunningHub 工作流 ID（默认：{DEFAULT_WORKFLOW_ID}）"
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        help="如果输入是目录，批量处理所有 JSON 文件（一次一个，排队处理）"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅显示将要处理的文件，不执行转换"
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="跳过已存在的 MP3 文件"
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"输入路径不存在: {input_path}")
        sys.exit(1)

    output_dir = Path(args.output_dir) if args.output_dir else None

    # 收集需要处理的文件
    files_to_process = []
    if input_path.is_file():
        if input_path.suffix.lower() == '.json':
            files_to_process.append(input_path)
        else:
            logger.error(f"输入文件必须是 JSON 格式: {input_path}")
            sys.exit(1)
    elif input_path.is_dir():
        json_files = sorted(input_path.glob("*.json"))
        if not json_files:
            logger.error(f"目录中没有找到 JSON 文件: {input_path}")
            sys.exit(1)
        files_to_process.extend(json_files)
    else:
        logger.error(f"无效的输入路径: {input_path}")
        sys.exit(1)

    logger.info(f"找到 {len(files_to_process)} 个 JSON 文件")

    # 如果是批量模式且输入是目录，打印待处理列表
    if args.dry_run:
        for f in files_to_process:
            print(f"  {f.name}")
        print(f"总计: {len(files_to_process)} 个文件")
        sys.exit(0)

    # 顺序处理每个文件
    success_count = 0
    failed_files = []

    for i, json_file in enumerate(files_to_process, 1):
        logger.info(f"[{i}/{len(files_to_process)}] 处理: {json_file.name}")

        try:
            output_path = convert_json_to_mp3(
                json_path=json_file,
                output_dir=output_dir,
                api_key=args.api_key,
                workflow_id=args.workflow_id
            )
            success_count += 1
        except KeyboardInterrupt:
            logger.warning("用户中断")
            sys.exit(130)
        except Exception as e:
            logger.error(f"处理失败 {json_file.name}: {e}")
            failed_files.append(json_file.name)
            # 继续处理下一个
            continue

    # 总结
    logger.info("=" * 50)
    logger.info(f"转换完成！")
    logger.info(f"  成功: {success_count}")
    logger.info(f"  失败: {len(failed_files)}")
    if failed_files:
        logger.warning(f"失败文件: {', '.join(failed_files)}")

    sys.exit(0 if not failed_files else 1)

if __name__ == "__main__":
    main()