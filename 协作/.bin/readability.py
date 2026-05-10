#!/usr/bin/env python3
"""
协作/.bin/readability.py · 番茄可读性数据脚本

只摆事实，不做裁决。R 在阅读报告里必须正面回应这些数据。

用法：readability.py <chapter.md>
输出：markdown 数据块（贴进读者报告"番茄可读性"段）

退出码：0=成功  2=参数/文件错误
"""

import re
import sys
from pathlib import Path


def extract_body(text: str) -> str:
    """剔除 md 标题/引用/代码块/分隔线/章末标记/字数说明。"""
    out = []
    in_code = False
    for line in text.split("\n"):
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if re.match(r"^#{1,6}\s", line):
            continue
        if line.startswith(">"):
            continue
        if line.strip() == "---":
            continue
        if re.match(r"^【.*·完】$", line.strip()):
            continue
        out.append(line)
    return "\n".join(out)


def count_effective(s: str) -> int:
    """有效字符 = 汉字 + 西文字母 + 数字（不含标点和空白）。"""
    return len(re.findall(r"[一-鿿㐀-䶿A-Za-z0-9]", s))


def split_paragraphs(body: str) -> list[str]:
    """连续非空行算 1 段。"""
    paras, cur = [], []
    for line in body.split("\n"):
        if line.strip():
            cur.append(line)
        elif cur:
            paras.append("\n".join(cur))
            cur = []
    if cur:
        paras.append("\n".join(cur))
    return paras


def split_sentences(body: str) -> list[str]:
    """按 。！？!? 切句，去掉空句。"""
    sents = re.split(r"(?<=[。！？!?])", body)
    return [s.strip() for s in sents if s.strip()]


def stat_tuple(lst: list[int]) -> tuple[float, float, int, int]:
    """返回 (平均, 中位, 最小, 最大)；空列表返回全 0。"""
    if not lst:
        return (0.0, 0.0, 0, 0)
    s = sorted(lst)
    n = len(s)
    med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    return (sum(s) / n, med, s[0], s[-1])


def pct(a: int, b: int) -> float:
    return (a / b * 100) if b else 0.0


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: readability.py <chapter.md>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"ERROR: file not found: {path}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8")
    body = extract_body(text)

    # 段
    paras = split_paragraphs(body)
    para_chars = [count_effective(p) for p in paras]
    p_avg, p_med, p_min, p_max = stat_tuple(para_chars)

    # 句
    sents = split_sentences(body)
    sent_chars = [count_effective(s) for s in sents]
    s_avg, s_med, s_min, s_max = stat_tuple(sent_chars)
    short_sent_rate = (
        sum(1 for n in sent_chars if 0 < n <= 5) / len(sent_chars) * 100
        if sent_chars
        else 0.0
    )

    # 行
    nonempty = [l for l in body.split("\n") if l.strip()]
    total_lines = len(nonempty)
    dash_only = sum(1 for l in nonempty if re.fullmatch(r"\s*[—-]+\s*", l))
    ellipsis_only = sum(
        1 for l in nonempty if re.fullmatch(r"\s*[…\.]+\s*", l)
    )
    single_char = sum(
        1 for l in nonempty if len(re.sub(r"\s", "", l)) == 1
    )
    placeholder = dash_only + ellipsis_only + single_char

    # 标点污染
    repeat_dash = len(re.findall(r"—{3,}", text))
    repeat_ellipsis = len(re.findall(r"…{2,}", text))
    repeat_comma = len(re.findall(r"[，,]{2,}", text))
    repeat_period = len(re.findall(r"[。.]{2,}", text))
    # 标点占比（标点字符 / 行内非空白字符）
    nonblank = re.sub(r"\s", "", body)
    punct_set = set("，。！？、；：…—·「」『』《》〈〉\"'（）【】!?,.;:-")
    punct_chars = sum(1 for c in nonblank if c in punct_set)
    punct_ratio = (punct_chars / len(nonblank) * 100) if nonblank else 0.0

    # 句子被切成几行（意群切碎度）
    # 算法：把 body 按 。！？!? 切句，每句包含的换行数 = 该句行数；统计平均
    # 修剪：去除 body 内的 markdown 痕迹再切
    sent_lines = []
    for sent in re.split(r"(?<=[。！？!?])", body):
        if not sent.strip():
            continue
        # 该句的有效行数 = 非空行数
        line_count = sum(1 for l in sent.split("\n") if l.strip())
        if line_count > 0:
            sent_lines.append(line_count)
    sl_avg, sl_med, sl_min, sl_max = stat_tuple(sent_lines)
    # 切碎句率 = 一句被切成 ≥3 行的句子占比
    fragmented_rate = (
        sum(1 for n in sent_lines if n >= 3) / len(sent_lines) * 100
        if sent_lines
        else 0.0
    )

    # 多空行堆叠（≥3 个连续 \n 出现次数）
    multi_blank = len(re.findall(r"\n[\s]*\n[\s]*\n[\s]*\n", body))

    # 单字 / 双字独占段（段总有效字符 ≤2 的段数）
    short_para = sum(1 for n in para_chars if 0 < n <= 2)
    short_para_rate = (short_para / len(paras) * 100) if paras else 0.0

    total_eff = sum(para_chars)

    # 输出
    out = f"""## 形式数据（自动·readability.py·只摆事实·R 必须人工读+判断）

### A 段·句·字密度
| 指标 | 值 |
|------|----|
| 正文有效字符 | {total_eff} |
| 段数 | {len(paras)} |
| 句数（按 。！？!? 切） | {len(sents)} |
| 段平均字数 / 中位 / 最短 / 最长 | {p_avg:.1f} / {p_med:.1f} / {p_min} / {p_max} |
| 句平均字数 / 中位 / 最短 / 最长 | {s_avg:.1f} / {s_med:.1f} / {s_min} / {s_max} |
| 短句率（≤5 字句占比） | {short_sent_rate:.1f}% |
| 单字/双字独占段数 | {short_para}（{short_para_rate:.1f}%） |

### B 意群切碎度（句子被换行打断成几行）
| 指标 | 值 |
|------|----|
| 句平均行数 / 中位 / 最少 / 最多 | {sl_avg:.1f} / {sl_med:.1f} / {sl_min} / {sl_max} |
| 切碎句率（一句被切 ≥3 行占比） | {fragmented_rate:.1f}% |

### C 占位符·重复标点污染（防 W 换符号继续切）
| 指标 | 值 |
|------|----|
| 非空行数 | {total_lines} |
| 独占破折号行 | {dash_only}（{pct(dash_only, total_lines):.1f}%） |
| 独占省略号行 | {ellipsis_only}（{pct(ellipsis_only, total_lines):.1f}%） |
| 单字符行 | {single_char}（{pct(single_char, total_lines):.1f}%） |
| 占位符行总占比 | {pct(placeholder, total_lines):.1f}% |
| 重复破折号串（≥3 连续 —） | {repeat_dash} |
| 重复省略号串（≥2 连续 …） | {repeat_ellipsis} |
| 重复逗号串（≥2 连续 ，） | {repeat_comma} |
| 重复句号串（≥2 连续 。） | {repeat_period} |
| 多空行堆叠（≥3 连续空行） | {multi_blank} |
| 标点字符占比（占非空白字符） | {punct_ratio:.1f}% |

> ⚠️ 这是辅助数据。R 不能仅看数字下结论。R 必须**自己朗读**章节正文，
> 在「番茄可读性」段填「连贯朗读检查」+「番茄路人模拟」，凭路人视角下二元判断。
"""
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
