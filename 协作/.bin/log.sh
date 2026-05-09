#!/usr/bin/env bash
# 双 Claude 协作 · 事件日志追加脚本
#
# 用法：log.sh <W|R> <START|END|TIMEOUT|NOTE> "<one-line summary>"
#
# 行为：
#   - 自动从 队列.md 读取当前章节
#   - 若 日志.md 不存在 → 创建带 header
#   - 若当前章节段未存在 → 追加 "## 第XX章" 标题
#   - 追加单行日志：YYYY-MM-DD HH:MM:SS [W|R] EVENT | message
#
# 输出：成功时 echo 写入的那一行；失败时 stderr 报错+退出码 2

set -u

ROLE="${1:-}"
EVENT="${2:-}"
MSG="${3:-}"

if [ -z "$ROLE" ] || ! [[ "$ROLE" =~ ^[WR]$ ]]; then
  echo "ERROR: role must be W or R" >&2
  exit 2
fi
if [ -z "$EVENT" ] || ! [[ "$EVENT" =~ ^(START|END|TIMEOUT|NOTE)$ ]]; then
  echo "ERROR: event must be START|END|TIMEOUT|NOTE" >&2
  exit 2
fi
if [ -z "$MSG" ]; then
  echo "ERROR: message is required (one-line summary)" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
QUEUE="$SCRIPT_DIR/../队列.md"
LOG="$SCRIPT_DIR/../日志.md"

if [ ! -f "$QUEUE" ]; then
  echo "ERROR: queue file not found: $QUEUE" >&2
  exit 2
fi

# 提取当前章节（队列.md 中 "- **章节**：第XX章" 行）
CHAPTER=$(grep -E '^- \*\*章节\*\*' "$QUEUE" | head -1 | sed -E 's/.*：[[:space:]]*//' | tr -d ' \r')

if [ -z "$CHAPTER" ]; then
  echo "ERROR: cannot parse current chapter from $QUEUE" >&2
  exit 2
fi

# 若日志文件不存在 → 创建
if [ ! -f "$LOG" ]; then
  cat > "$LOG" <<HEADER
# 协作日志

> 双 Claude 自动循环的事件流水。每轮 START/END 各一行。
> 时间戳格式：YYYY-MM-DD HH:MM:SS（24h·本地时区）
> 事件类型：START（本轮开始）/ END（本轮结束）/ TIMEOUT（30min 超时停环）/ NOTE（人工备注）

---
HEADER
fi

# 若当前章节段未存在 → 追加章节标题
if ! grep -qE "^## $CHAPTER$" "$LOG"; then
  printf '\n## %s\n\n' "$CHAPTER" >> "$LOG"
fi

# 追加日志行
TS=$(date '+%Y-%m-%d %H:%M:%S')
LINE=$(printf '%s [%s] %-7s | %s' "$TS" "$ROLE" "$EVENT" "$MSG")
echo "$LINE" >> "$LOG"
echo "$LINE"
