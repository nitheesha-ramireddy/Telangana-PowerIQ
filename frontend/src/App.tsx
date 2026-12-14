import { useEffect, useMemo, useState, type ReactNode } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  api,
  type AvailabilityResponse,
  type DailyResponse,
  type LatestForecastResponse,
  type ModelInfoResponse,
  type MonthlyForecastResponse,
  type MonthlyResponse,
  type YearlyResponse,
} from './lib/api';
import './styles.css';

function formatNum(n: number | null | undefined, digits = 2): string {
  if (n === null || n === undefined || Number.isNaN(n)) return '—';
  return n.toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    chart: <><path d="M3 3v18h18" /><path d="M7 16l4-4 3 2 5-7" /></>,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></>,
    forecast: <><path d="M4 19V9M10 19V5M16 19v-7M22 19V3" /><path d="M3 19h20" /></>,
    cpu: <><rect x="7" y="7" width="10" height="10" rx="2" /><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 15h3M1 9h3M1 15h3" /></>,
    database: <><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7" /></>,
    refresh: <><path d="M20 11a8 8 0 10-2.34 5.66" /><path d="M20 4v7h-7" /></>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16" /></>,
    close: <><path d="M6 6l12 12M18 6L6 18" /></>,
    bolt: <path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" />,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    check: <path d="M5 12l4 4L19 6" />,
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {paths[name]}
    </svg>
  );
}

type NavItem = { id: string; label: string; icon: string };

const navItems: NavItem[] = [
  { id: 'overview', label: 'Overview', icon: 'grid' },
  { id: 'daily-analytics', label: 'Daily Analytics', icon: 'chart' },
  { id: 'monthly-analytics', label: 'Monthly Analytics', icon: 'calendar' },
  { id: 'forecasting', label: 'Forecasting', icon: 'forecast' },
  { id: 'model-insights', label: 'Model Insights', icon: 'cpu' },
  { id: 'data-quality', label: 'Data Quality', icon: 'database' },
];

function PageTitle({ id, title, subtitle }: { id: string; title: string; subtitle: string }) {
  return (
    <header className="page-header" id={id}>
      <div>
        <p className="eyebrow">Energy operations</p>
        <h1>{title}</h1>
        <p className="page-subtitle">{subtitle}</p>
      </div>
    </header>
  );
}

function ChartTooltip({ active, payload, label, unit = 'MU' }: {
  active?: boolean;
  payload?: Array<{ value?: number; name?: string }>;
  label?: string;
  unit?: string;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tooltip">
      <span>{label}</span>
      <strong>{formatNum(payload[0].value)} {unit}</strong>
    </div>
  );
}

function KpiCard({ label, value, unit, meta, icon, accent }: {
  label: string;
  value: string;
  unit?: string;
  meta: string;
  icon: string;
  accent?: boolean;
}) {
  return (
    <article className={`kpi-card${accent ? ' kpi-card-accent' : ''}`}>
      <div className="kpi-top">
        <span className="kpi-icon"><Icon name={icon} /></span>
        <span className="kpi-label">{label}</span>
      </div>
      <div className="kpi-value">{value}{unit && <span>{unit}</span>}</div>
      <p className="kpi-meta">{meta}</p>
    </article>
  );
}

function PanelHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <div className="panel-header">
      <div>
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export default function App() {
  const [availability, setAvailability] = useState<AvailabilityResponse | null>(null);
  const [latestForecast, setLatestForecast] = useState<LatestForecastResponse | null>(null);
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);
  const [monthlyForecast, setMonthlyForecast] = useState<MonthlyForecastResponse | null>(null);
  const [daily, setDaily] = useState<DailyResponse | null>(null);
  const [monthly, setMonthly] = useState<MonthlyResponse | null>(null);
  const [yearly, setYearly] = useState<YearlyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeNav, setActiveNav] = useState('overview');
  const [dailyStart, setDailyStart] = useState('');
  const [dailyEnd, setDailyEnd] = useState('');

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [avail, fc, mi, mon, yr, mfc] = await Promise.all([
          api.availability(), api.latestForecast(), api.modelInfo(),
          api.monthly(), api.yearly(), api.monthlyForecast(),
        ]);
        if (cancelled) return;
        setAvailability(avail);
        setLatestForecast(fc);
        setModelInfo(mi);
        setMonthly(mon);
        setYearly(yr);
        setMonthlyForecast(mfc);
        const end = avail.last_available_date || fc?.latest_actual_observation_date || '';
        const start = end ? (() => { const d = new Date(end); d.setDate(d.getDate() - 89); return d.toISOString().slice(0, 10); })() : '';
        setDailyStart(start);
        setDailyEnd(end);
        if (start && end) {
          const d = await api.daily(start, end);
          if (!cancelled) setDaily(d);
        }
      } catch (e: unknown) {
        if (!cancelled) setError(e instanceof Error ? e.message : 'Failed to load data');
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, []);

  async function reloadDaily() {
    if (!dailyStart || !dailyEnd) return;
    try {
      setError(null);
      const d = await api.daily(dailyStart, dailyEnd);
      setDaily(d);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load daily data');
    }
  }

  async function refreshAll() {
    setRefreshing(true);
    setError(null);
    try {
      const [avail, fc, mon, yr, mfc] = await Promise.all([
        api.availability(), api.latestForecast(), api.monthly(), api.yearly(), api.monthlyForecast(),
      ]);
      setAvailability(avail);
      setLatestForecast(fc);
      setMonthly(mon);
      setYearly(yr);
      setMonthlyForecast(mfc);
      const end = avail.last_available_date || fc?.latest_actual_observation_date || dailyEnd;
      const start = dailyStart || (end ? (() => { const d = new Date(end); d.setDate(d.getDate() - 89); return d.toISOString().slice(0, 10); })() : '');
      if (start && end) {
        setDailyStart(start);
        setDailyEnd(end);
        const d = await api.daily(start, end);
        setDaily(d);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to refresh data');
    } finally {
      setRefreshing(false);
    }
  }

  function navigate(id: string) {
    setActiveNav(id);
    setMobileOpen(false);
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  const latestActual = useMemo(() => {
    if (!daily || daily.observations.length === 0) return null;
    return daily.observations[daily.observations.length - 1];
  }, [daily]);

  const dailyChartData = useMemo(() => daily?.observations.map(o => ({ date: o.date, energy_met: o.energy_met })) ?? [], [daily]);
  const monthlyChartData = useMemo(() => monthly?.months.slice(-24) ?? [], [monthly]);
  const partialMonth = monthlyForecast?.partial_current_month_info as {
    observed_days?: number;
    expected_days?: number;
    is_complete?: boolean;
    note?: string;
  } | undefined;

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="loading-mark"><Icon name="bolt" size={22} /></div>
        <p className="status-msg">Loading dashboard data…</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-loading">
        <div className="loading-mark"><Icon name="bolt" size={22} /></div>
        <p className="status-msg error">Error: {error}</p>
        <button className="button secondary" onClick={refreshAll}>Try again</button>
      </div>
    );
  }

  return (
    <div className="dashboard-shell">
      {mobileOpen && <button className="drawer-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar${mobileOpen ? ' sidebar-open' : ''}`}>
        <div className="brand">
          <span className="sr-only">Telangana PowerIQ</span>
          <div className="brand-mark"><Icon name="bolt" size={20} /></div>
          <div>
            <strong>Telangana <span>PowerIQ</span></strong>
            <small>Electricity Intelligence Platform</small>
          </div>
          <button className="mobile-close" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><Icon name="close" /></button>
        </div>
        <nav aria-label="Primary navigation">
          <p className="nav-caption">Workspace</p>
          {navItems.map(item => (
            <button key={item.id} className={`nav-item${activeNav === item.id ? ' active' : ''}`} onClick={() => navigate(item.id)}>
              <Icon name={item.icon} />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-source">
          <span className="source-dot" />
          <div><small>Primary source</small><strong>TGSLDC</strong></div>
        </div>
      </aside>

      <main className="main-content">
        <div className="topbar">
          <button className="mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Icon name="menu" /></button>
          <div className="topbar-title">
            <span>Analytics workspace</span>
          </div>
          <div className="topbar-actions">
            <div className="freshness">
              <span className="source-dot" />
              <div><small>Data source</small><strong>TGSLDC</strong></div>
            </div>
            <button className="button refresh-button" onClick={refreshAll} disabled={refreshing}>
              <Icon name="refresh" />
              {refreshing ? 'Refreshing' : 'Refresh'}
            </button>
          </div>
        </div>

        <div className="content-wrap">
          <section id="overview" className="section-block">
            <PageTitle id="overview-title" title="Overview" subtitle="State-level electricity consumption and forecast summary" />
            <div className="availability-strip">
              <div><span className="source-dot" /><strong>Latest data available</strong></div>
              <span>{availability?.last_available_date ?? latestForecast?.latest_actual_observation_date ?? 'Unavailable'}</span>
            </div>
            <div className="kpi-grid">
              <KpiCard label="Latest actual consumption" value={latestActual ? formatNum(latestActual.energy_met) : '—'} unit="MU" meta={latestActual ? `Observed ${latestActual.date}` : 'No recent daily data'} icon="bolt" />
              <KpiCard label="Next-day forecast" value={latestForecast ? formatNum(latestForecast.predicted_energy_consumption_mu) : '—'} unit="MU" meta={latestForecast ? `Target ${latestForecast.forecast_date}` : 'Unavailable'} icon="forecast" accent />
              <KpiCard label="Monthly forecast" value={monthlyForecast ? formatNum(monthlyForecast.predicted_monthly_energy_consumption_mu, 0) : '—'} unit="MU" meta={monthlyForecast ? `Forecast month ${monthlyForecast.forecast_month}` : 'Unavailable'} icon="calendar" />
              <KpiCard label="Historical observations" value={formatNum(availability?.total_observation_count ?? null, 0)} meta={availability ? `${availability.first_available_date} – ${availability.last_available_date}` : 'Unavailable'} icon="database" />
              <KpiCard label="Missing observations" value={formatNum(availability?.missing_calendar_dates_in_range.length ?? null, 0)} meta="Calendar dates not imputed" icon="clock" />
            </div>
          </section>

          <section id="daily-analytics" className="section-block">
            <div className="panel">
              <PanelHeader
                title="Daily consumption"
                subtitle="Historical state-level electricity consumption"
                action={
                  <div className="controls-row">
                    <label>From<input type="date" value={dailyStart} onChange={e => setDailyStart(e.target.value)} /></label>
                    <label>To<input type="date" value={dailyEnd} onChange={e => setDailyEnd(e.target.value)} /></label>
                    <button className="button primary" onClick={reloadDaily}>Apply</button>
                  </div>
                }
              />
              {daily && daily.observations.length === 0 ? (
                <div className="empty-state">No observations in the selected range.</div>
              ) : (
                <div className="chart-container">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={dailyChartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8eef3" />
                      <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#718096' }} tickLine={false} axisLine={false} minTickGap={38} />
                      <YAxis tick={{ fontSize: 11, fill: '#718096' }} tickLine={false} axisLine={false} unit=" MU" />
                      <Tooltip content={<ChartTooltip />} cursor={{ stroke: '#a7b8c4', strokeDasharray: '4 4' }} />
                      <Line type="monotone" dataKey="energy_met" stroke="#16867a" strokeWidth={2.2} dot={false} activeDot={{ r: 4, fill: '#16867a', stroke: '#fff', strokeWidth: 2 }} name="Energy (MU)" connectNulls={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
              {daily && daily.missing_dates_in_range.length > 0 && (
                <p className="range-note">Missing dates in range: {daily.missing_dates_in_range.slice(0, 10).join(', ')}{daily.missing_dates_in_range.length > 10 ? ` … (+${daily.missing_dates_in_range.length - 10} more)` : ''}</p>
              )}
            </div>
          </section>

          <section id="monthly-analytics" className="section-block">
            <div className="two-chart-grid">
              <div className="panel chart-panel">
                <PanelHeader title="Historical monthly consumption" subtitle="Sums of available daily observations · Actuals" />
                {monthlyChartData.length > 0 ? (
                  <div className="chart-container small">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={monthlyChartData} margin={{ top: 8, right: 4, left: -16, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8eef3" />
                        <XAxis dataKey="month" tick={{ fontSize: 10, fill: '#718096' }} tickLine={false} axisLine={false} minTickGap={18} />
                        <YAxis tick={{ fontSize: 10, fill: '#718096' }} tickLine={false} axisLine={false} unit=" MU" />
                        <Tooltip content={<ChartTooltip />} cursor={{ fill: '#f1f5f7' }} />
                        <Bar dataKey="total_energy_met" fill="#4f7e9b" radius={[3, 3, 0, 0]} name="Historical actual" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : <div className="empty-state">No monthly data.</div>}
              </div>
              <div className="panel chart-panel">
                <PanelHeader title="Historical yearly consumption" subtitle="Sums of available daily observations · Actuals" />
                {yearly && yearly.years.length > 0 ? (
                  <div className="chart-container small">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={yearly.years} margin={{ top: 8, right: 4, left: -16, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8eef3" />
                        <XAxis dataKey="year" tick={{ fontSize: 11, fill: '#718096' }} tickLine={false} axisLine={false} />
                        <YAxis tick={{ fontSize: 10, fill: '#718096' }} tickLine={false} axisLine={false} unit=" MU" />
                        <Tooltip content={<ChartTooltip />} cursor={{ fill: '#f1f5f7' }} />
                        <Bar dataKey="total_energy_met" fill="#16867a" radius={[3, 3, 0, 0]} name="Historical actual" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : <div className="empty-state">No yearly data.</div>}
              </div>
            </div>
          </section>

          <section id="forecasting" className="section-block">
            <PanelHeader title="Forecasting" subtitle="Model estimates separate from observed measurements" />
            <div className="forecast-grid">
              <article className="forecast-panel daily-forecast">
                <div className="forecast-heading">
                  <div><span className="forecast-kicker">Next-day forecasting</span><h2>{latestForecast ? formatNum(latestForecast.predicted_energy_consumption_mu) : '—'} <small>MU</small></h2></div>
                  <span className={`status-badge ${latestForecast?.data_freshness_status === 'fresh' ? 'status-fresh' : ''}`}>{latestForecast?.data_freshness_status || 'unavailable'}</span>
                </div>
                {latestForecast ? (
                  <>
                    <div className="forecast-target"><Icon name="calendar" /><div><small>Forecast target</small><strong>{latestForecast.forecast_date}</strong></div></div>
                    <dl className="detail-list">
                      <div><dt>Forecast origin</dt><dd>{latestForecast.forecast_origin_date}</dd></div>
                      <div><dt>Latest actual</dt><dd>{latestForecast.latest_actual_observation_date}</dd></div>
                      <div><dt>Model</dt><dd>{latestForecast.model_name}</dd></div>
                      <div><dt>Configuration</dt><dd>{latestForecast.model_version_or_config}</dd></div>
                      <div><dt>Generated</dt><dd>{latestForecast.forecast_generated_at_ist}</dd></div>
                    </dl>
                    <p className="forecast-note">{latestForecast.data_freshness_detail || latestForecast.data_availability_note}</p>
                  </>
                ) : <div className="empty-state">No forecast available.</div>}
              </article>

              <article className="forecast-panel monthly-forecast">
                <div className="forecast-heading">
                  <div><span className="forecast-kicker">Monthly complete-month estimate</span><h2>{monthlyForecast ? formatNum(monthlyForecast.predicted_monthly_energy_consumption_mu) : '—'} <small>MU</small></h2></div>
                  <span className="status-badge">Prediction</span>
                </div>
                {monthlyForecast ? (
                  <>
                    <div className="forecast-target"><Icon name="calendar" /><div><small>Forecast month</small><strong>{monthlyForecast.forecast_month}</strong></div></div>
                    <dl className="detail-list">
                      <div><dt>Latest complete month</dt><dd>{monthlyForecast.latest_complete_historical_month}</dd></div>
                      <div><dt>Latest actual observation</dt><dd>{monthlyForecast.latest_actual_daily_observation_date || 'Unavailable'}</dd></div>
                      <div><dt>Model</dt><dd>{monthlyForecast.model_name}</dd></div>
                      <div><dt>Configuration</dt><dd>{monthlyForecast.model_configuration}</dd></div>
                      <div><dt>Generated</dt><dd>{monthlyForecast.forecast_generated_at_ist}</dd></div>
                    </dl>
                    {partialMonth && (
                      <div className="coverage-callout">
                        <strong>Partial current-month coverage</strong>
                        <span>{partialMonth.observed_days ?? '—'} of {partialMonth.expected_days ?? '—'} days observed</span>
                        <p>{partialMonth.note || monthlyForecast.data_coverage_note}</p>
                      </div>
                    )}
                    <p className="forecast-note emphasis">This December 2026 value is a complete-month estimate based on December 2025 (lag 12), not a prediction of only the remaining days after December 13.</p>
                    {monthlyForecast.limitations.length > 0 && (
                      <ul className="limitation-list">{monthlyForecast.limitations.map((lim, i) => <li key={i}>{lim}</li>)}</ul>
                    )}
                  </>
                ) : <div className="empty-state">No monthly forecast available.</div>}
              </article>
            </div>
          </section>

          <section id="model-insights" className="section-block">
            <div className="panel">
              <PanelHeader title="Model insights" subtitle="Documented evaluation setup and model configuration" />
              {modelInfo && (
                <div className="model-summary">
                  <div><small>Model family</small><strong>{modelInfo.model_family}</strong></div>
                  <div><small>Algorithm</small><strong>{modelInfo.algorithm}</strong></div>
                  <div><small>Selected alpha</small><strong>{modelInfo.selected_alpha ?? '—'}</strong></div>
                  <div><small>Feature count</small><strong>{modelInfo.feature_count}</strong></div>
                  <div><small>Training range</small><strong>{modelInfo.training_date_range && Object.values(modelInfo.training_date_range).length ? JSON.stringify(modelInfo.training_date_range) : '—'}</strong></div>
                  <div><small>Horizon</small><strong>{modelInfo.forecast_horizon}</strong></div>
                </div>
              )}
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>Model</th><th>Val MAE (MU)</th><th>Test MAE (MU)</th><th>Test RMSE (MU)</th><th>Test WAPE (%)</th></tr></thead>
                  <tbody>
                    <tr><td>Naive</td><td>~7.330</td><td>~7.870</td><td>~12.141</td><td>~3.424</td></tr>
                    <tr><td>SARIMA</td><td>~6.860</td><td>~7.624</td><td>~10.726</td><td>~2.768</td></tr>
                    <tr className="selected-row"><td><span className="model-dot" />Lasso (selected)</td><td>~5.970</td><td>~6.744</td><td>~9.819</td><td>~2.448</td></tr>
                  </tbody>
                </table>
              </div>
              <div className="model-note">
                <Icon name="check" />
                <p><strong>{modelInfo?.evaluation_metrics_note || 'Documented evaluation metrics'}</strong><br />Lasso was the leading evaluated model under the documented chronological experiment setup. This does not imply universal superiority.</p>
              </div>
            </div>
          </section>

          <section id="data-quality" className="section-block">
            <div className="panel">
              <PanelHeader title="Data quality & source" subtitle="Coverage and freshness information from the live API" />
              {availability && (
                <div className="quality-layout">
                  <div className="quality-status">
                    <span className="quality-icon"><Icon name="database" size={22} /></span>
                    <div><small>Source status</small><strong>Available</strong></div>
                  </div>
                  <div className="quality-grid">
                    <div><small>Source</small><strong>{availability.data_source_identifier}</strong></div>
                    <div><small>Metric</small><strong>{availability.metric_name} ({availability.unit})</strong></div>
                    <div><small>Available range</small><strong>{availability.first_available_date} – {availability.last_available_date}</strong></div>
                    <div><small>Observations</small><strong>{availability.total_observation_count}</strong></div>
                    <div><small>Missing dates</small><strong>{availability.missing_calendar_dates_in_range.length}</strong></div>
                    <div><small>Coverage</small><strong>{availability.missing_calendar_dates_in_range.length === 0 ? 'Complete' : 'Gaps recorded'}</strong></div>
                  </div>
                </div>
              )}
              {availability && availability.missing_calendar_dates_in_range.length > 0 && (
                <p className="missing-list">Missing observations are not imputed: {availability.missing_calendar_dates_in_range.slice(0, 12).join(', ')}{availability.missing_calendar_dates_in_range.length > 12 ? ` … (+${availability.missing_calendar_dates_in_range.length - 12} more)` : ''}</p>
              )}
            </div>
          </section>

          <footer className="footer-note">
            Telangana PowerIQ · Research prototype · TGSLDC state-level daily energy_met (MU) · One-day-ahead Lasso and monthly Seasonal Naive forecasts
          </footer>
        </div>
      </main>
    </div>
  );
}
