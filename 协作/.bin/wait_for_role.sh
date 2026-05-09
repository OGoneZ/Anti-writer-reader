#!/usr/bin/env bash
# 双 Claude 协作 · 阻塞等待脚本
#
# 用法：wait_for_role.sh <W|R> [max_wait_sec=1800] [interval_sec=5]
#
# 行为：静默轮询 协作/队列.md 的【下一步】字段，命中本角色即 echo READY 退出。
#       超时 echo TIMEOUT 退出。仅输出 1 行，配合 Monitor 工具使用。
#
# 退出码：0=READY, 1=TIMEOUT, 2=参数/文件错误

set -u

ROLE="${1:-}"
MAX_WAIT="${2:-1800}"
INTERVAL="${3:-5}"

if [ -z "$ROLE" ] || ! [[ "$ROLE" =~ ^[WR]$ ]]; then
  echo "ERROR: role must be W or R, got: $ROLE"
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
QUEUE_FILE="$SCRIPT_DIR/../队列.md"

if [ ! -f "$QUEUE_FILE" ]; then
  echo "ERROR: queue file not found: $QUEUE_FILE"
  exit 2
fi

ELAPSED=0
while [ "$ELAPSED" -lt "$MAX_WAIT" ]; do
  # 提取【下一步】行，匹配 [W:xxx] 或 [R:xxx]
  NEXT_LINE=$(grep -E '^- \*\*下一步\*\*' "$QUEUE_FILE" 2>/dev/null | head -1 || true)
  if echo "$NEXT_LINE" | grep -qE "\[$ROLE:"; then
    # 同时检查是否进入 FORCE_PASS / APPROVED 终态（避免无限循环写下一章时误唤醒）
    STATE_LINE=$(grep -E '^- \*\*状态\*\*' "$QUEUE_FILE" 2>/dev/null | head -1 || true)
    echo "READY | $NEXT_LINE | $STATE_LINE"
    exit 0
  fi
  sleep "$INTERVAL"
  ELAPSED=$((ELAPSED + INTERVAL))
done

echo "TIMEOUT after ${MAX_WAIT}s waiting for role=$ROLE"
exit 1
