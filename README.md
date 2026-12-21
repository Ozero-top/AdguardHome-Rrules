# adguardhome-rules

给 [AdGuard Home 管理中心（luci-app-adguardhome-lite）](https://github.com/Ozero-top/luci-app-adguardhome-lite) 用的规则构建仓库：定时自动抓取上游规则，归一化、去重、分类，按设备内存分档生成静态规则文件，发布到 `dist` 分支。

## 订阅地址

产物发布在 `dist` 分支，**按设备内存只选一档订阅**，同一档内的文件要全部添加。

可用前缀（国内优先 jsDelivr，不稳定时换 raw）：

```
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/
https://raw.githubusercontent.com/Ozero-top/AdguardHome-Rrules/dist/
```

### 512MB 内存

```
# 安全防护：恶意软件、病毒下载站、钓鱼与诈骗域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/512/security.txt

# 中文站点：中文网站与国内 App 的广告、统计域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/512/chinese.txt

# 跟踪统计：埋点、统计、邮件跟踪、跨站跟踪
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/512/tracking.txt

# 通用广告：通用广告与推广域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/512/ads.txt
```

### 1GB 内存

```
# 安全防护：恶意软件、病毒下载站、钓鱼与诈骗域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/1024/security.txt

# 中文站点：中文网站与国内 App 的广告、统计域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/1024/chinese.txt

# 跟踪统计：埋点、统计、邮件跟踪、跨站跟踪
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/1024/tracking.txt

# 通用广告：通用广告与推广域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/1024/ads.txt

# 干扰元素：弹窗、Cookie 提示、移动横幅、应用推荐
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/1024/annoyances.txt
```

### 2GB 及以上内存

**这是唯一完整、无截断的档位**：收录全部 6 个分类（security、chinese、tracking、ads、annoyances、intl），并且**没有任何预算截断**——512/1GB 档受内存预算限制，security、chinese、tracking 三类会被砍掉大量规则（见下方 `meta.json` 的截断记录），本档一条不丢，归一化、去重后的结果全量保留。因此覆盖面最广、拦截最彻底，代价是条数最多、内存占用最高。

```
# 安全防护：恶意软件、病毒下载站、钓鱼与诈骗域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/2048/security.txt

# 中文站点：中文网站与国内 App 的广告、统计域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/2048/chinese.txt

# 跟踪统计：埋点、统计、邮件跟踪、跨站跟踪
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/2048/tracking.txt

# 通用广告：通用广告与推广域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/2048/ads.txt

# 干扰元素：弹窗、Cookie 提示、移动横幅、应用推荐
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/2048/annoyances.txt

# 外语地区：非中文地区的语言分区广告与统计域名
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/2048/intl.txt
```

### 可选

```
# 白名单，三档通用，建议一起添加
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/allowlist.txt

# 成人内容，默认不启用，需要时手动添加
https://cdn.jsdelivr.net/gh/Ozero-top/AdguardHome-Rrules@dist/manual/nsfw.txt
```

## 档位与分类

| 档位 | 分类文件 | 实测条数 |
|---|---|---|
| 512（512MB 内存） | security 15000、chinese 60000、tracking 1746、ads 60000 | 136,746 |
| 1024（1GB 内存） | security 15000、chinese 120000、tracking 1746、ads 120000、annoyances 412 | 257,158 |
| 2048（2GB 及以上） | security 135703、chinese 248326、tracking 1746、ads 199062、annoyances 412、intl 3692 | 588,941 |

> 数据更新于 2026-12-21 10:29（北京时间），每次构建自动同步；历史增减见 [Releases](https://github.com/Ozero-top/AdguardHome-Rrules/releases)。

- `intl`（外语/地区专项）只进 2048 档：来自 AdGuard for Android 预置的语言分区清单，只收录实测能抽出新增域名的 30 条，512MB/1GB 设备内存占用不受影响。
- `tracking` 三档全有，`annoyances` 从 1GB 档起收录：这两类全量分别只有约 1700 条和 400 条，占比小但能补掉埋点与弹窗、Cookie 提示的漏网域名，对内存预算影响很小。
- 同一档位内各分类文件互不重复：一条域名只归属档内优先级最高的分类。
- 分类归属延续：构建前先取 `dist` 上一版全量档（2048）的分类文件作对照，域名沿用上一版所属分类；只有本版已没有任何该类源收录它时才按顺序重新判定。这样上游标签偶发变化（某天多挂一个 `tracking` 标签）不会让域名在两个文件之间来回搬移，客户端也不会忽多忽少。
- 超出单类预算时，按「源可信度（`[source_priority]`）→ 被更多上游同时收录 → Tranco 热度 → 域名」排序截断；截断数量写入 `meta.json`。用 Tranco 热度替代纯字典序，是为了让预算切在低热度域名上：高热度域名出现在广告清单里，说明它是主流的广告/监测设施，漏拦影响面最大。
- 父域剪枝：同一分类文件内若某域名的父域已被拦截（如 `westpac.com.au.ssl.d2.sc.omtrdc.net` 之于 `omtrdc.net`），该子域规则不再生效，构建时剪掉并把预算让给未被覆盖的域名。512/1GB 档的 security 因此能换进约 2,300 条新域名，2048 档则减少约 2.3 万条冗余。
- 白名单单独发布为 `allowlist.txt`，三档共用，优先级高于所有拦截规则；构建时白名单域名及其子域会从所有分类文件剔除，只订分类文件也不会误杀。
- 上游误标的域名写进 `tools/protected-domains.txt`：构建时从所有分类文件剔除（含子域），并并入 `allowlist.txt`。例如 `gw.alicdn.com`（阿里系 App 静态资源 CDN，拦掉会导致闲鱼图片空白）。
- 主站根域被误拦写进 `tools/protected-roots.txt`：只剔除根域条目本身，其广告/遥测子域照常拦截。典型来源是 `||facebook.com^$third-party` 这类「仅第三方引用时拦截」的规则——DNS 层没有第三方概念，降级成整域拦截后主站也打不开。这类域名不能并入 `allowlist.txt`，因为 AGH 白名单对整棵域树生效，放行根域等于放行全部子域。
- 上游黑名单源里的 `@@` 例外会被提取成全局白名单，个别广告/遥测域名因此被整体放行。需要强制拦截的域名写进 `tools/force-block.txt`：构建时从白名单移除并强制归入 `ads`，例如 `ads.pinterest.com`、`metrics.icloud.com`。
- 上游通用列表通常只收 `ad.xxx`、`track.xxx` 这类通用子域，国内平台自有的广告与埋点子域长期缺失。`tools/cn-platform-ads.txt` 补充这部分（如 `ad.bilibili.com`、`cm.bilibili.com`），归入 `chinese` 并在预算截断时优先保留。
- 成人内容单独发布为 `manual/nsfw.txt`，不进入任何档位，需手动订阅。
- 公共后缀（`com.cn`、`github.io` 等，按 Public Suffix List 判定）不会被写成拦截规则，避免整片站点被误杀。
- 子域聚合每次构建输出 `build/agg-candidates.txt`：同一根域下 ≥10 个广告子域、且每个至少被 3 个源收录的根域。自动并入默认关闭，实测候选中会出现 americanexpress.co.uk、ricoh.ch 这类有真实主站的域名；确认无误后把根域写进 `tools/ad-roots.txt` 即可并入 `ads`。

预算在 `sources.toml` 的 `[budgets]` 中，按设备内存调整即可。

## 目录结构

```
sources.toml           # 唯一输入：上游清单、分类、档位定义、聚合开关
tools/build.py         # 抓取 → 归一化（含 PSL 校验）→ 分类 → 去重 → 分档产物
tools/verify.py        # 门禁：语法、条数、档内重复、波动、源失败率
tools/release_notes.py # 对比上版 meta.json，生成 Release 说明
tools/protected-domains.txt  # 免拦清单：上游误标的基础服务域，构建时剔除并写入 allowlist
tools/protected-roots.txt    # 免拦根域清单：只剔除根域条目，子域照常拦截
tools/force-block.txt        # 强制拦截清单：覆盖上游 @@ 例外，构建时从白名单移除并归入 ads
tools/ad-roots.txt           # 手工确认的广告根域（整域兜底，覆盖动态子域）
tools/cn-platform-ads.txt    # 国内平台自有广告/埋点子域，归入 chinese 且优先保留
.github/workflows/build.yml
```

## 本地构建

```bash
python tools/build.py --out build
python tools/verify.py --out build
```

需要对比上一版做波动检查时，加上 `--previous`：

```bash
python tools/verify.py --out build --previous ../old-build/meta.json
```

构建时也可以把上一版产物目录传给 `build.py`，让分类归属延续上一版：

```bash
python tools/build.py --out build --previous ../old-build
```

产物结构：

```
build/
├── 512/{security,chinese,ads}.txt
├── 1024/{security,chinese,tracking,ads}.txt
├── 2048/{security,chinese,tracking,ads,annoyances,intl}.txt
├── allowlist.txt
├── manual/nsfw.txt
├── agg-candidates.txt
├── LICENSES.md
└── meta.json
```

## 规则格式

产物为 AdGuard Home 可用的 Adblock 语法，每条一行 `||domain^`，文件头注释包含标题、版本、更新时间、条数、来源与许可链接。

## 调度

- 目标每 8 小时重建一次。GitHub 的 `schedule` 只是「尽力而为」：高峰期排队延迟、负载高时整轮丢弃，直接用 8 小时 cron 实测每天只跑 1 次。因此改为**每小时触发 + 8 小时门控**：`interval` 任务比对缓存时间戳与 `dist` 上 `meta.json` 的 `generated_at`，取较新者，距上次构建不足 7.5 小时就退出，被丢弃的计划点由后面的整点补上。`push` 与手动触发不走这道门。
- 构建前先拉取 `dist` 上一版产物：用于分类归属延续，也用作条数波动门禁的对比基线。
- 支持 `workflow_dispatch` 手动触发。
- 每次构建自动在 [Releases](https://github.com/Ozero-top/AdguardHome-Rrules/releases) 发布一条说明：各档位分类的条数与增减、**每条增减的成因（定位到具体上游源）**、最大档位的域名新增/移除明细（跨类迁移单独扣除）、白名单/免拦/强制拦截清单变更、源抓取结果。
- 本轮上游没有更新、规则内容与上版完全一致时，跳过推送 `dist`、发布 Release 和 purge 缓存，避免刷出空更新记录（比较时忽略文件头的版本与时间戳）。
- 门禁不通过时不发布，`dist` 分支保留上一版产物，并自动开一条 Issue 附失败原因；同一问题未关闭时只追加评论，不会重复刷屏。
- 波动阈值：单个分类文件相对上版变化超过 30% **且** 绝对变化 ≥1000 条才判异常，避免 `annoyances`、`intl` 这类小文件的自然波动误报。主动重构时在提交信息里写 `[allow-drift]` 或手动触发时勾选「允许条数波动」即可放行。

## 许可

各上游规则集的著作权与许可归其作者所有，逐源说明见构建产物中的 `LICENSES.md`。使用与再分发前请核对对应上游许可。
