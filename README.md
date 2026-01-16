# App Info Spider (应用元数据采集器)

这是一个多国 App Store (iOS) 和 Google Play (Android) 元数据采集工具。它可以自动抓取指定国家/地区的榜单应用信息，包括**本地化名称**和**应用图标(Icon)**，并进行去重存储。

## 功能特性

*   **多平台支持**：支持 iOS (iTunes RSS) 和 Android (Google Play)。
*   **多国家/语言**：支持批量采集多个国家（如 US, JP, KR, CN 等），保留当地市场的应用名称。
*   **图标去重**：自动计算下载图片的 SHA256 Hash，避免重复存储，节省空间。
*   **数据导出**：自动生成 JSON 和 CSV 格式的元数据报表。
*   **安全性优化**：
    *   **随机 User-Agent**：模拟真实浏览器行为。
    *   **智能限速**：随机延迟请求，降低 IP 被封风险。
    *   **浏览器模拟**：Android 端使用 Playwright 绕过静态反爬。

## 目录结构

```text
app_info_spider/
├── data/
│   └── app_spider.db      # SQLite 数据库（存储所有历史抓取记录）
├── output/
│   ├── metadata/          # 导出的 CSV/JSON 报表
│   └── icons/             # 下载的图标文件 (按 store/app_id 分类)
├── src/                   # 源代码
└── main.py                # 启动脚本
```

## 安装指南

### 1. 环境准备
推荐使用 Conda 管理环境（Python 3.9+）：

```bash
conda create -n app_info_spider python=3.12 -y
conda activate app_info_spider
```

### 2. 安装依赖
安装 Python 库及 Playwright 浏览器内核：

```bash
pip install -r requirements.txt
playwright install chromium
```

## 使用说明

运行 `main.py` 启动采集任务。

### 基本用法
抓取美国(us)和日本(jp)区的 Top 200 应用：

```bash
python main.py --countries us,jp --limit 200
```

### 参数详解
*   `--countries`: 目标国家代码，逗号分隔 (默认: `us,jp`)。例如: `us,cn,kr,de`。
*   `--limit`: 每个国家抓取的应用数量 (默认: `10`)。Android 端受页面加载限制，建议最大 200-500。
*   `--output-dir`: 输出目录路径 (默认: `output`)。
*   `--skip-ios`: 跳过 iOS 抓取。
*   --`skip-android`: 跳过 Android 抓取。

**示例：只抓取 iOS 的韩国区前 50 名**
```bash
python main.py --countries kr --limit 50 --skip-android
```

## 数据产物

运行完成后，请查看 `output` 目录：

1.  **Excel/表格分析**：打开 `output/metadata/apps_metadata.csv`。
    *   包含字段：Store, App ID, Last Seen, Name (US), Name (JP), Icon Hash 等。
2.  **图标文件**：查看 `output/icons/`。
    *   例如：`output/icons/ios/12345678/xxxx_hash.png`。
3.  **开发者查询**：
    *   所有数据均存储在 `data/app_spider.db` (SQLite) 中，可使用 SQL 进行复杂查询。

## 注意事项
*   Android 抓取依赖 Playwright 模拟浏览器滚动，速度会比 iOS 接口慢，且会弹出浏览器窗口（Headless 模式默认开启）。
*   内置了随机延迟（1-3秒），请勿为了速度移除这些延迟，否则可能导致 Google 封禁 IP。

## ⚠️ 免责声明

**本工具仅供学习和研究使用。**

*   使用者需自行遵守各平台的服务条款和相关法律法规。
*   请勿将本工具用于大规模商业爬取或其他违反服务条款的行为。
*   作者不对使用本工具导致的任何问题（包括但不限于 IP 封禁、法律纠纷等）承担责任。
*   使用本工具即表示您已理解并同意上述条款。

## 📄 许可证

本项目采用 [MIT License](LICENSE) 开源协议。
