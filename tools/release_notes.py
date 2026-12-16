#!/usr/bin/env python3
"""对比本版与上一版 meta.json，生成 GitHub Release 说明。

用法：python tools/release_notes.py [本版 meta] [上版 meta] [输出文件]
上版缺失时（首次发布）只输出本版条数。
"""

import json
import sys
from pathlib import Path

TIER_LABEL = {"512": "512MB", "1024": "1GB", "2048": "2GB+"}
CATEGORY_LABEL = {
    "security": "安全防护",
    "chinese": "中文站点",
    "tracking": "跟踪统计",
    "ads": "通用广告",
    "annoyances": "干扰元素",
    "intl": "外语地区",
    "adult": "成人内容",
}


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def fmt(number):
    return "{:,}".format(number)


def delta(cur, prev):
    """返回「+123」「-45」「持平」「新增」。"""
    if prev is None:
        return "新增"
    diff = cur - prev
    return "持平" if diff == 0 else "%+d" % diff


def prev_file_count(prev, tier, name):
    if not prev:
        return None
    return prev.get("tiers", {}).get(tier, {}).get("files", {}).get(name)


def load_tier_domains(directory, tier, name):
    """读取某档某分类产物的域名集合，用于判断「换文件」而不是「被删除」。"""
    path = Path(directory) / str(tier) / ("%s.txt" % name)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    return {line.strip()[2:-1] for line in text.splitlines() if line.startswith("||")}


def render_moves(cur_path, prev_path):
    """统计上一版在某分类、本版被归到别的分类的条数。

    分类只看票数/顺序，同一域名换了文件不代表被删掉；没有这段说明时，
    只能看到「通用广告少了一万条」，误以为是漏拦。
    """
    cur_dir, prev_dir = Path(cur_path).parent, Path(prev_path).parent
    cur = load(cur_path)
    if not cur or not prev_dir.is_dir():
        return []
    tiers = cur.get("tiers", {})
    if not tiers:
        return []
    tier = max(tiers, key=int)
    names = list(tiers[tier].get("files", {}))
    old = {name: load_tier_domains(prev_dir, tier, name) for name in names}
    new = {name: load_tier_domains(cur_dir, tier, name) for name in names}
    if any(value is None for value in old.values()) or any(value is None for value in new.values()):
        return []

    moves = {}
    for src_name, domains in old.items():
        lost = domains - new[src_name]
        if not lost:
            continue
        for dst_name, now_domains in new.items():
            if dst_name == src_name:
                continue
            hit = len(lost & now_domains)
            if hit:
                moves[(src_name, dst_name)] = hit

    shown = [(pair, count) for pair, count in
             sorted(moves.items(), key=lambda item: -item[1]) if count >= 200][:4]
    if not shown:
        return []
    lines = ["### 跨类迁移", "",
             "下列域名只是换了分类文件，仍在拦截范围内（%s 档）：" % TIER_LABEL.get(tier, tier), ""]
    for (src_name, dst_name), count in shown:
        lines.append("- %s → %s：%s 条" % (
            CATEGORY_LABEL.get(src_name, src_name),
            CATEGORY_LABEL.get(dst_name, dst_name),
            fmt(count)))
    return lines


def diff_domains(cur_path, prev_path):
    """逐档逐分类算出真实新增/移除的域名集合。

    只报净增减不够用：用户看到「安全防护 -959」无法判断是上游下架、
    预算截断变化还是跨类迁移，必须把实际域名差集摆出来。
    """
    cur_dir, prev_dir = Path(cur_path).parent, Path(prev_path).parent
    cur = load(cur_path)
    if not cur or not prev_dir.is_dir():
        return {}
    result = {}
    for tier, info in cur.get("tiers", {}).items():
        result[tier] = {}
        for name in info.get("files", {}):
            new = load_tier_domains(cur_dir, tier, name)
            old = load_tier_domains(prev_dir, tier, name)
            if new is None or old is None:
                continue
            result[tier][name] = {"added": new - old, "removed": old - new}
    return result


def source_deltas(cur, prev):
    """各上游源本版与上版的域名数差值，附带所属分类。"""
    prev_sources = (prev or {}).get("sources", {})
    deltas = {}
    for sid, info in cur.get("sources", {}).items():
        before = prev_sources.get(sid, {}).get("domains")
        if before is None:
            continue
        diff = info.get("domains", 0) - before
        if diff:
            deltas[sid] = {"diff": diff, "categories": info.get("categories") or []}
    return deltas


def explain_change(tier, name, delta, cur, prev, deltas):
    """给出一条分类增减的成因判断。

    优先用「同分类上游源的域名差」归因：sources 里带 categories，
    能定位到具体是哪个源增减；预算截断会让分类条数不随上游变化，
    因此两条线索都要给出。
    """
    bits = []
    info = cur["tiers"][tier]
    prev_info = (prev or {}).get("tiers", {}).get(tier, {})
    now_dropped = info.get("dropped", {}).get(name, 0)
    prev_dropped = prev_info.get("dropped", {}).get(name, 0)
    truncated = now_dropped > 0
    if now_dropped != prev_dropped:
        # 截断量本身是「超出预算没收录」的条数，直接写「截断 -437」
        # 会被读成「少拦了 437 条」，方向正好相反，改成描述收录量的口径。
        shift = prev_dropped - now_dropped
        if shift > 0:
            bits.append("预算多收 %d 条（截断量减少）" % shift)
        else:
            bits.append("预算少收 %d 条（截断量增加）" % -shift)
    elif truncated:
        bits.append("已触及预算上限，超出部分未收录")

    # 只认同分类的源，避免拿无关源的波动来解释
    cand = [(abs(v["diff"] - delta), sid, v["diff"]) for sid, v in deltas.items()
            if name in v["categories"]]
    # 增减方向必须一致：分类减了却归因到某个增加的源，读者无法理解
    same_dir = [x for x in cand if (x[2] < 0) == (delta < 0)] or cand
    same_dir.sort()
    picked = [x for x in same_dir if x[0] <= max(3, abs(delta) * 0.1)][:3] or same_dir[:2]
    for _gap, sid, value in picked:
        bits.append("`%s` %+d" % (sid, value))

    if not bits:
        bits.append("上游规则增删" if delta else "跨类迁移或排序变化")
    return "；".join(bits)


def render_change_table(diffs, cur, prev):
    """逐分类列出新增、移除条数与成因。"""
    if not diffs:
        return []
    deltas = source_deltas(cur, prev)
    lines = ["### 变更原因", "",
             "| 档位 | 分类 | 本版 | 增减 | 新增 | 移除 | 原因 |",
             "|---|---|---|---|---|---|---|"]
    for tier in sorted(cur.get("tiers", {}), key=int):
        info = cur["tiers"][tier]
        prev_files = (prev or {}).get("tiers", {}).get(tier, {}).get("files", {})
        for name, count in info.get("files", {}).items():
            before = prev_files.get(name)
            if before is None:
                continue
            delta = count - before
            item = diffs.get(tier, {}).get(name) or {}
            added = len(item.get("added") or ())
            removed = len(item.get("removed") or ())
            if delta == 0 and added == 0 and removed == 0:
                continue
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                TIER_LABEL.get(tier, tier), CATEGORY_LABEL.get(name, name),
                fmt(count), delta, fmt(added), fmt(removed),
                explain_change(tier, name, delta, cur, prev, deltas)))
    return lines if len(lines) > 3 else []


def render_domain_samples(diffs, cur):
    """最大档位的域名增减示例，便于核对具体是哪批域名。"""
    tiers = cur.get("tiers", {})
    if not tiers or not diffs:
        return []
    tier = max(tiers, key=int)
    if tier not in diffs:
        return []
    added, removed = set(), set()
    for item in diffs[tier].values():
        added |= item.get("added") or set()
        removed |= item.get("removed") or set()
    # 同一域名在 A 类移除、B 类新增属于跨类迁移，两边都出现，
    # 直接取并集会把它同时算成「新增」和「移除」，先扣掉。
    moved = added & removed
    added -= moved
    removed -= moved
    lines = ["### 域名增减明细（%s 档）" % TIER_LABEL.get(tier, tier), ""]
    if added:
        sample = sorted(added)[:12]
        lines.append("- 新增 %s 个，示例：%s" % (
            fmt(len(added)), "、".join("`%s`" % s for s in sample)))
    if removed:
        sample = sorted(removed)[:12]
        lines.append("- 移除 %s 个，示例：%s" % (
            fmt(len(removed)), "、".join("`%s`" % s for s in sample)))
    if moved:
        lines.append("- 另有 %s 个域名只是换了分类文件，仍在拦截范围内。" % fmt(len(moved)))
    if not added and not removed and not moved:
        lines.append("- 无域名级增减。")
    return lines


def render_maintenance_diff(cur, prev):
    """维护清单的显式变更：这些改动直接影响拦不拦，必须单独说明。"""
    if not prev:
        return []
    lines = []
    for key, label in (("protected_roots", "免拦根域"),
                       ("protected_domains", "免拦域名"),
                       ("force_block_domains", "强制拦截")):
        old = set(prev.get(key) or [])
        new = set(cur.get(key) or [])
        add, remove = new - old, old - new
        if not add and not remove:
            continue
        parts = []
        if add:
            parts.append("新增 %s" % "、".join("`%s`" % s for s in sorted(add)))
        if remove:
            parts.append("移除 %s" % "、".join("`%s`" % s for s in sorted(remove)))
        lines.append("- %s：%s。" % (label, "；".join(parts)))
    if not lines:
        return []
    return ["### 维护清单变更", ""] + lines


def render_tiers(cur, prev):
    lines = ["### 档位明细", "", "| 档位 | 分类 | 本版 | 较上版 |", "|---|---|---|---|"]
    prev_tiers = (prev or {}).get("tiers", {})
    for tier in sorted(cur.get("tiers", {}), key=int):
        files = cur["tiers"][tier].get("files", {})
        for name, count in files.items():
            lines.append("| %s | %s | %s | %s |" % (
                TIER_LABEL.get(tier, tier),
                CATEGORY_LABEL.get(name, name),
                fmt(count),
                delta(count, prev_file_count(prev, tier, name)),
            ))
        total = cur["tiers"][tier].get("total", 0)
        prev_total = prev_tiers.get(tier, {}).get("total")
        lines.append("| **%s 合计** | — | **%s** | **%s** |" % (
            TIER_LABEL.get(tier, tier), fmt(total), delta(total, prev_total)))

    dropped = []
    for tier in sorted(cur.get("tiers", {}), key=int):
        for name, count in cur["tiers"][tier].get("dropped", {}).items():
            dropped.append("%s/%s 截断 %s 条" % (
                TIER_LABEL.get(tier, tier), CATEGORY_LABEL.get(name, name), fmt(count)))
    if dropped:
        lines += ["", "预算截断：" + "；".join(dropped) + "。"]
    return lines


def render_sources(cur, prev):
    sources = cur.get("sources", {})
    ok = [sid for sid, info in sources.items() if info.get("status") == "ok"]
    failures = cur.get("failures") or []
    lines = ["### 上游源", ""]
    lines.append("- 抓取 %d 个源，成功 %d，失败 %d%s。" % (
        len(sources), len(ok), len(failures),
        "（%s）" % "、".join("`%s`" % f for f in failures) if failures else ""))

    prev_sources = (prev or {}).get("sources", {})
    changes = []
    for sid in ok:
        now_count = sources[sid].get("domains", 0)
        before = prev_sources.get(sid, {}).get("domains")
        if before is None:
            continue
        diff = now_count - before
        if diff:
            changes.append((abs(diff), sid, diff))
    if changes:
        changes.sort(reverse=True)
        lines.append("- 域名数变化最大：%s。" % "、".join(
            "`%s` %+d" % (sid, diff) for _size, sid, diff in changes[:6]))
    elif prev:
        lines.append("- 各源域名数与上版一致。")

    fresh = [sid for sid in ok if sid not in prev_sources]
    if fresh and prev:
        lines.append("- 新增源：%s。" % "、".join("`%s`" % s for s in fresh))
    return lines


def render_lists(cur):
    lines = ["### 维护清单", ""]
    lines.append("- 白名单 %s 条；构建时从分类文件剔除 %s 条。" % (
        fmt(cur.get("allow_total", 0)), fmt(cur.get("allow_removed", 0))))
    lines.append("- 免拦清单 %d 条（剔除 %s 条）；强制拦截 %d 条（覆盖白名单 %s 条）。" % (
        len(cur.get("protected_domains") or []), fmt(cur.get("protected_removed", 0)),
        len(cur.get("force_block_domains") or []), fmt(cur.get("force_block_overrode", 0))))
    if cur.get("agg_roots_added"):
        lines.append("- 手工广告根域并入 %d 个；聚合候选 %s 个（未自动并入）。" % (
            cur["agg_roots_added"], fmt(cur.get("agg_candidates_total", 0))))
    else:
        lines.append("- 聚合候选 %s 个（未自动并入）。" % fmt(cur.get("agg_candidates_total", 0)))
    return lines


def main():
    cur_path = sys.argv[1] if len(sys.argv) > 1 else "build/meta.json"
    prev_path = sys.argv[2] if len(sys.argv) > 2 else "previous/meta.json"
    out_path = sys.argv[3] if len(sys.argv) > 3 else "release-notes.md"

    cur = load(cur_path)
    if cur is None:
        print("缺少本版 meta：%s" % cur_path, file=sys.stderr)
        return 1
    prev = load(prev_path)

    lines = ["## 规则更新 %s" % cur.get("version", ""), ""]
    if prev:
        lines.append("对比上一版（%s），生成于 %s。" % (
            prev.get("version", "未知"), cur.get("generated_at", "")))
    else:
        lines.append("首次发布，生成于 %s。" % cur.get("generated_at", ""))
    lines += [""]
    lines += render_tiers(cur, prev)
    lines += [""]
    moves = render_moves(cur_path, prev_path)
    if moves:
        lines += moves
        lines += [""]
    diffs = diff_domains(cur_path, prev_path)
    change_table = render_change_table(diffs, cur, prev)
    if change_table:
        lines += change_table
        lines += [""]
    samples = render_domain_samples(diffs, cur)
    if samples:
        lines += samples
        lines += [""]
    maint = render_maintenance_diff(cur, prev)
    if maint:
        lines += maint
        lines += [""]
    lines += render_sources(cur, prev)
    lines += [""]
    lines += render_lists(cur)
    lines += ["", "订阅地址见仓库 README，按设备内存只选一档。", ""]

    Path(out_path).write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("写入 %s（%d 行）" % (out_path, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
