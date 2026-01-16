
## 目标数据

### 1) App 主表（跨国家的“同一应用”主键）

* `store`: `ios` / `android`
* `app_id`: iOS `trackId` / Android `packageName`
* `pulled_at`: 最近一次刷新时间（或 `first_seen_at` + `last_seen_at`）

> 可选但强烈建议：`developer`、`bundle_or_package`、`store_url`、`version` 等，便于后续分析与去重。

### 2) 本地化名称表（多语言核心）

* `store`
* `app_id`
* `country`（商店区）
* `name_localized`（该国家商店返回的名称）
* `pulled_at`

> 这样同一 `app_id` 在不同 `country` 形成多语言 name 集合。

### 3) Icon 表（URL + 去重/变更检测）

* `store`
* `app_id`
* `country`（可选：因为同一 App 在不同区 icon 可能不同；你想“按区保留”就留，不想就去掉）
* `icon_url`（原始 URL）
* `icon_hash`（下载后算 hash）
* `icon_mime` / `icon_size`（可选）
* `pulled_at`

> `icon_hash` 用于：

* 去重（同图多 URL）
* 监控换图（hash 变了就记录一次变更）

---

## “头部 App”怎么定义（不存 chart/rank 也能做）

你只需要在采集阶段定义“种子集合”的规则，例如：

* 每个国家：抓 **Top N（如 200）** 的应用作为“头部候选”
* 如需更稳定：按 **多类目 Top N** 合并去重（游戏/工具/财务等）
* 每日刷新：按 `app_id` merge，更新本地化 name 与 icon

**注意**：你不保存 rank，不影响“头部集合”持续维护；只要你每天按同样口径重新抓种子即可。

---

## 数据源与抓取策略（两端最省维护的组合）

### iOS（强烈建议优先完成）

* 用 Apple 的各国家/地区榜单 JSON 作为“头部种子”
* 以 `trackId` 为主键
* 对每个 `trackId`：写入 `name_localized`（来自该国家榜单/详情）与 `icon_url`
* 如果榜单返回的字段不全，用 Lookup 补 icon/元数据（作为兜底）

结果：天然获得“多国家=多语言”的 name 集合。

### Android（两条路：取决于你是否接受维护成本/合规风险）

* **稳定优先**：用第三方数据服务（省维护，成本更高）
* **成本优先**：抓取库/抓页面（便宜但易变，需应对结构变更）

不管哪条路，主键都是 `packageName`，同样按 `country` 聚合 `name_localized` 和 `icon_url`。

---

## Icon 下载与 hash 的工程化做法（关键）

1. **只要看到新 `icon_url` 或 `pulled_at` 到期** → 触发下载
2. 下载后生成：

   * `sha256(bytes)`（推荐）
   * 再按需要生成标准化尺寸（256/512）
3. **对象存储落盘**：以 `store/app_id/icon_hash.png` 命名，避免重复存储
4. 数据库保存：`icon_url`、`icon_hash`、`pulled_at`

> 这样你的系统不会被 URL 变化拖累：URL 变了但 hash 相同，就视作同图。

---

## 表结构建议（最小 3 表 + 可选 1 表）

**必须：**

* `apps(store, app_id, last_seen_at, ...)`
* `app_localizations(store, app_id, country, name_localized, pulled_at)`
* `app_icons(store, app_id, country?, icon_url, icon_hash, pulled_at)`

**可选（强烈建议用于追溯与调试，但不暴露给“产物”）：**

* `seed_runs(run_id, store, country, seed_type, pulled_at, raw_json_path, ...)`

`seed_runs` 里你可以记“这次用的榜单口径”，但你不需要保存 rank、也不需要把 chart/rank 暴露到最终导出。

---

## 执行流程（可直接照这个落地）

1. **国家列表**：维护 `countries = [us, jp, kr, fr, de, ...]`
2. **每日批处理**（或 6/12 小时一次）：

   * 拉每个国家“头部种子 app_id 列表”
   * upsert `apps`
   * upsert `app_localizations`（country + name_localized）
   * upsert `app_icons`（icon_url → 下载 → hash）
3. 导出（给你要的成品）：

   * 按 `store + app_id` 聚合
   * 展开多国家 `name_localized`
   * 展开或选择一个“主 icon”（例如优先 US，其次 JP；或按 hash 去重后取任意）

