import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchOverview, fetchRecords, fetchUniversities } from "./api";
import type { Overview, RecordItem, UniversityOption } from "./types";

const CHART_COLORS = [
  "#3d8bfd",
  "#34d399",
  "#fbbf24",
  "#a78bfa",
  "#f472b6",
  "#38bdf8",
  "#fb923c",
];

export default function App() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [records, setRecords] = useState<RecordItem[]>([]);
  const [universities, setUniversities] = useState<UniversityOption[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [uniFilter, setUniFilter] = useState("");
  const [catFilter, setCatFilter] = useState("");
  const [regionFilter, setRegionFilter] = useState("");
  const [search, setSearch] = useState("");

  const loadOverview = useCallback(async () => {
    const [ov, uni] = await Promise.all([fetchOverview(), fetchUniversities()]);
    setOverview(ov);
    setUniversities(uni.items);
  }, []);

  const loadRecords = useCallback(async () => {
    const params = new URLSearchParams({ page: String(page), page_size: "15" });
    if (uniFilter) params.set("university_id", uniFilter);
    if (catFilter) params.set("category", catFilter);
    if (regionFilter) params.set("region", regionFilter);
    if (search.trim()) params.set("q", search.trim());
    const res = await fetchRecords(params);
    setRecords(res.items);
    setTotal(res.total);
    setPages(res.pages);
  }, [page, uniFilter, catFilter, regionFilter, search]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        await loadOverview();
        if (!cancelled) setLoading(false);
      } catch (e) {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : "无法连接 API");
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadOverview]);

  useEffect(() => {
    if (error) return;
    loadRecords().catch((e) =>
      setError(e instanceof Error ? e.message : "加载记录失败")
    );
  }, [loadRecords, error]);

  useEffect(() => {
    setPage(1);
  }, [uniFilter, catFilter, regionFilter, search]);

  if (loading) {
    return <div className="loading">加载中…</div>;
  }

  if (error) {
    return (
      <div className="app">
        <div className="error-banner">
          <p>请先启动后端并导入数据</p>
          <code>
            cd university-tto-dashboard && source .venv/bin/activate && python -m
            scraper.main --demo && uvicorn api.main:app --port 8000
          </code>
          <p style={{ marginTop: "1rem" }}>{error}</p>
        </div>
      </div>
    );
  }

  if (!overview || overview.total === 0) {
    return (
      <div className="app">
        <header>
          <h1>高校 TTO 成果转化 Dashboard</h1>
          <p>数据库暂无记录，请先运行爬虫</p>
        </header>
        <div className="empty-banner">
          <code>python -m scraper.main --demo</code>
          <p style={{ marginTop: "0.75rem" }}>或</p>
          <code>python -m scraper.main --all</code>
        </div>
      </div>
    );
  }

  const regions = [...new Set(overview.by_region.map((r) => r.region))];

  return (
    <div className="app">
      <header>
        <h1>高校 TTO 成果转化 Dashboard</h1>
        <p>
          汇总各高校技术转移中心公开的成果、专利、案例与动态 · 共{" "}
          {overview.universities} 所高校 · {overview.total} 条记录
        </p>
      </header>

      <section className="kpi-row">
        <div className="kpi">
          <div className="label">信息总量</div>
          <div className="value">{overview.total}</div>
        </div>
        <div className="kpi">
          <div className="label">覆盖高校</div>
          <div className="value">{overview.universities}</div>
        </div>
        <div className="kpi">
          <div className="label">信息类型</div>
          <div className="value">{overview.by_category.length}</div>
        </div>
        <div className="kpi">
          <div className="label">覆盖省份</div>
          <div className="value">{overview.by_region.length}</div>
        </div>
      </section>

      <section className="charts">
        <div className="chart-card">
          <h2>各高校信息量</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart
              data={overview.by_university.slice(0, 10)}
              layout="vertical"
              margin={{ left: 8, right: 16 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3548" />
              <XAxis type="number" stroke="#8b9bb5" fontSize={12} />
              <YAxis
                type="category"
                dataKey="university_name"
                width={88}
                stroke="#8b9bb5"
                fontSize={11}
                tickFormatter={(v: string) =>
                  v.length > 6 ? v.slice(0, 6) + "…" : v
                }
              />
              <Tooltip
                contentStyle={{
                  background: "#1c2433",
                  border: "1px solid #2a3548",
                  borderRadius: 6,
                }}
              />
              <Bar dataKey="count" fill="#3d8bfd" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <h2>信息类型分布</h2>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={overview.by_category}
                dataKey="count"
                nameKey="label"
                cx="50%"
                cy="50%"
                outerRadius={90}
                label={({ label, percent }) =>
                  `${label} ${(percent * 100).toFixed(0)}%`
                }
                labelLine={false}
              >
                {overview.by_category.map((_, i) => (
                  <Cell
                    key={i}
                    fill={CHART_COLORS[i % CHART_COLORS.length]}
                  />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  background: "#1c2433",
                  border: "1px solid #2a3548",
                  borderRadius: 6,
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section>
        <div className="filters">
          <select
            value={uniFilter}
            onChange={(e) => setUniFilter(e.target.value)}
            aria-label="学校筛选"
          >
            <option value="">全部高校</option>
            {universities.map((u) => (
              <option key={u.id} value={u.id}>
                {u.name} ({u.record_count})
              </option>
            ))}
          </select>
          <select
            value={catFilter}
            onChange={(e) => setCatFilter(e.target.value)}
            aria-label="类型筛选"
          >
            <option value="">全部类型</option>
            {Object.entries(overview.category_labels).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
          <select
            value={regionFilter}
            onChange={(e) => setRegionFilter(e.target.value)}
            aria-label="地区筛选"
          >
            <option value="">全部地区</option>
            {regions.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
          <input
            type="search"
            placeholder="搜索标题…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>高校</th>
                <th>类型</th>
                <th>标题</th>
                <th>栏目</th>
                <th>日期</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.university_name}</td>
                  <td>
                    <span className="badge">{r.category_label}</span>
                  </td>
                  <td>
                    <a href={r.url} target="_blank" rel="noreferrer">
                      {r.title}
                    </a>
                  </td>
                  <td style={{ color: "var(--muted)" }}>
                    {r.feed_label ?? "—"}
                  </td>
                  <td style={{ color: "var(--muted)" }}>
                    {r.published_at ?? "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="pagination">
            <span>
              共 {total} 条 · 第 {page} / {pages || 1} 页
            </span>
            <div>
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                上一页
              </button>{" "}
              <button
                disabled={page >= pages}
                onClick={() => setPage((p) => p + 1)}
              >
                下一页
              </button>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
