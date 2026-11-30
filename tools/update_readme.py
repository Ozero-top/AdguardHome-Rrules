#!/usr/bin/env python3
"""把本版 meta.json 的档位条数写回 README 的「档位与分类」表格。

用法：python tools/update_readme.py build/meta.json README.md
内容无变化时不写文件，返回码 2，便于调用方判断是否需要提交。
"""

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TIER_LABEL = {"512": "512（512MB 内存）", "1024": "1024（1GB 内存）", "2048": "2048（2GB 及以上）"}
CATEGORY_ORDER = ["security", "chinese", "tracking", "ads", "annoyances", "intl"]
CST = timezone(timedelta(hours=8))


def fmt(number):
    return "{:,}".format(number)


def tier_row(tier, info):
    files = info.get("files", {})
    parts = ["%s %d" % (name, files[name]) for name in CATEGORY_ORDER if name in files]
    return "| %s | %s | %s |" % (TIER_LABEL.get(tier, tier), "、".join(parts), fmt(info.get("total", 0)))


def stamp(meta):
    """把 meta 的 UTC 生成时间转成北京时间。"""
    raw = meta.get("generated_at", "")
    try:
        moment = datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        moment = datetime.now(timezone.utc)
    return moment.astimezone(CST).strftime("%Y-%m-%d %H:%M")


def main():
    meta_path = sys.argv[1] if len(sys.argv) > 1 else "build/meta.json"
    readme_path = sys.argv[2] if len(sys.argv) > 2 else "README.md"

    meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    tiers = meta.get("tiers", {})
    text = Path(readme_path).read_text(encoding="utf-8")
    original = text

    for tier in sorted(tiers, key=int):
        pattern = re.compile(r"^\| %s（.*$" % tier, re.M)
        if not pattern.search(text):
            print("README 缺少 %s 档表格行，跳过更新" % tier, file=sys.stderr)
            return 1
        text = pattern.sub(tier_row(tier, tiers[tier]), text, count=1)

    note = "> 数据更新于 %s（北京时间），每次构建自动同步；历史增减见 [Releases](https://github.com/Ozero-top/AdguardHome-Rrules/releases)。" % stamp(meta)
    text, hit = re.subn(r"^> (条数为|数据更新于).*$", note, text, count=1, flags=re.M)
    if not hit:
        print("README 缺少数据说明行，跳过更新", file=sys.stderr)
        return 1

    if text == original:
        print("README 无需更新")
        return 2
    Path(readme_path).write_text(text, encoding="utf-8", newline="\n")
    print("README 已更新：版本 %s" % meta.get("version", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
