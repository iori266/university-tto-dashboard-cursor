# 高校 TTO 成果转化 Dashboard

抓取各高校技术转移/成果转化中心公开信息，汇总展示于可视化 Dashboard。

## 功能

- **多校配置**：`config/universities.yaml` 维护高校 TTO 站点与栏目 URL
- **智能解析**：通用列表解析器适配多数高校 CMS；各校可扩展专用解析器
- **数据存储**：SQLite（`data/tto.db`）
- **API**：FastAPI 提供统计与列表接口
- **Dashboard**：React 图表、筛选、明细表

## 快速开始

```bash
# 1. Python 爬虫与 API
cd /Users/williamsun/projects/university-tto-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 抓取（可加 --demo 使用示例数据）
python -m scraper.main --all
# 或仅抓取指定学校
python -m scraper.main --university tsinghua qdu

# 2. 启动 API（默认端口 8765，避开 Codex 常用的 8000）
./scripts/start-api.sh
# 或自定义端口：TTO_API_PORT=9000 ./scripts/start-api.sh

# 3. 前端 Dashboard（新终端，需与 API 使用相同 TTO_API_PORT）
cd dashboard
npm install
npm run dev
```

浏览器打开 http://localhost:5173（前端代理 `/api` 到 `127.0.0.1:8765`）。

若 8765 也被占用，前后端统一改端口即可：

```bash
export TTO_API_PORT=9000
./scripts/start-api.sh
# 另一终端
cd dashboard && TTO_API_PORT=9000 npm run dev
```

## 扩展高校

在 `config/universities.yaml` 增加条目，指定 `base_url` 与 `feeds`（栏目路径与类型）。若页面结构特殊，在 `scraper/parsers/` 添加解析器并在配置中设置 `parser`。

## 数据字段

| 字段 | 说明 |
|------|------|
| university_id | 学校标识 |
| university_name | 学校名称 |
| category | news / notice / achievement / patent / case |
| title | 标题 |
| url | 原文链接 |
| published_at | 发布日期 |
| summary | 摘要（若有） |

## 合规说明

仅抓取各站点**公开页面**，请遵守 robots.txt 与校方使用条款；控制抓取频率，勿对目标站造成压力。
