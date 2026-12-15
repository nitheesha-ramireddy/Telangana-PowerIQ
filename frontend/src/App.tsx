import { useEffect, useMemo, useState, type ReactNode } from 'react';
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import {
  api,
  type AvailabilityResponse,
  type DailyResponse,
  type DistrictConnectionProfileResponse,
  type LatestForecastResponse,
  type ModelInfoResponse,
  type MonthlyForecastResponse,
  type MonthlyResponse,
  type RefreshResponse,
  type YearlyResponse,
} from './lib/api';
import './styles.css';

type View = 'overview' | 'daily' | 'monthly' | 'district-profile' | 'forecasting';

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
    bolt: <path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" />,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    database: <><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7" /></>,
    refresh: <><path d="M20 11a8 8 0 10-2.34 5.66" /><path d="M20 4v7h-7" /></>,
    menu: <path d="M4 6h16M4 12h16M4 18h16" />,
    close: <path d="M6 6l12 12M18 6L6 18" />,
    chevron: <path d="M9 18l6-6-6-6" />,
    district: <><path d="M12 2l7 3v5c0 5-3 7.5-7 9-4-1.5-7-4-7-9V5l7-3z" /><path d="M9 12l2 2 4-5" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

const navItems: { id: View; label: string; icon: string }[] = [
  { id: 'overview', label: 'Overview', icon: 'grid' },
  { id: 'daily', label: 'Daily Analytics', icon: 'chart' },
  { id: 'monthly', label: 'Monthly Analytics', icon: 'calendar' },
  { id: 'district-profile', label: 'District Profiles', icon: 'district' },
  { id: 'forecasting', label: 'Forecasting', icon: 'forecast' },
];

function ChartTooltip({ active, payload, label }: {
  active?: boolean;
  payload?: Array<{ value?: number }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;
  return <div className="chart-tooltip"><span>{label}</span><strong>{formatNum(payload[0].value)} MU</strong></div>;
}

function PageHeading({ title, subtitle }: { title: string; subtitle: string }) {
  return <header className="page-heading"><p>Telangana Electricity Analytics</p><h1>{title}</h1><span>{subtitle}</span></header>;
}

function KpiCard({ label, value, unit, meta, icon, accent = false }: {
  label: string; value: string; unit?: string; meta: string; icon: string; accent?: boolean;
}) {
  return (
    <article className={`kpi-card${accent ? ' accent' : ''}`}>
      <div className="kpi-label"><span className="kpi-icon"><Icon name={icon} /></span>{label}</div>
      <div className="kpi-value">{value}{unit && <small>{unit}</small>}</div>
      <p>{meta}</p>
    </article>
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
  const [dailyLoading, setDailyLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [refreshMessage, setRefreshMessage] = useState<string | null>(null);
  const [activeView, setActiveView] = useState<View>('overview');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [dailyStart, setDailyStart] = useState('');
  const [dailyEnd, setDailyEnd] = useState('');
  const [selectedYear, setSelectedYear] = useState('');
  const [districtProfile, setDistrictProfile] = useState<DistrictConnectionProfileResponse | null>(null);
  const [districtLoading, setDistrictLoading] = useState(false);
  const [districtError, setDistrictError] = useState<string | null>(null);
  const [selectedDistrict, setSelectedDistrict] = useState('');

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
        setAvailability(avail); setLatestForecast(fc); setModelInfo(mi);
        setMonthly(mon); setYearly(yr); setMonthlyForecast(mfc);
        const end = avail.last_available_date || fc?.latest_actual_observation_date || '';
        const start = end ? (() => { const d = new Date(end); d.setDate(d.getDate() - 89); return d.toISOString().slice(0, 10); })() : '';
        setDailyStart(start); setDailyEnd(end);
        if (start && end) setDaily(await api.daily(start, end));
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
    if (dailyStart > dailyEnd) {
      setError('Start date must be on or before the end date.');
      return;
    }
    setDailyLoading(true);
    setError(null);
    try {
      setDaily(await api.daily(dailyStart, dailyEnd));
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load daily data');
    } finally {
      setDailyLoading(false);
    }
  }

  async function refreshAll() {
    setRefreshing(true);
    setError(null);
    setRefreshMessage(null);
    try {
      // Trigger backend ingestion/refresh first (safe + idempotent), then reload.
      try {
        const r: RefreshResponse = await api.refreshTgsldc();
        setRefreshMessage(r.message || 'Refresh completed.');
      } catch (e: unknown) {
        // Keep going: reload what the API currently has, but surface refresh failure.
        setRefreshMessage(e instanceof Error ? `Refresh failed: ${e.message}` : 'Refresh failed.');
      }

      const [avail, fc, mon, yr, mfc] = await Promise.all([
        api.availability(), api.latestForecast(), api.monthly(), api.yearly(), api.monthlyForecast(),
      ]);
      setAvailability(avail); setLatestForecast(fc); setMonthly(mon); setYearly(yr); setMonthlyForecast(mfc);
      const end = avail.last_available_date || fc?.latest_actual_observation_date || dailyEnd;
      const start = dailyStart || (end ? (() => { const d = new Date(end); d.setDate(d.getDate() - 89); return d.toISOString().slice(0, 10); })() : '');
      if (start && end) {
        setDailyStart(start); setDailyEnd(end);
        setDaily(await api.daily(start, end));
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to refresh data');
    } finally {
      setRefreshing(false);
    }
  }

  const latestActual = useMemo(() => {
    if (!daily?.observations.length) return null;
    return daily.observations[daily.observations.length - 1];
  }, [daily]);

  const dailyStats = useMemo(() => {
    const values = daily?.observations.map(o => o.energy_met).filter(v => Number.isFinite(v)) ?? [];
    if (!values.length) return null;
    return {
      average: values.reduce((sum, value) => sum + value, 0) / values.length,
      maximum: Math.max(...values),
      minimum: Math.min(...values),
      count: values.length,
    };
  }, [daily]);

  const dailyChartData = useMemo(() => daily?.observations.map(o => ({ date: o.date, energy_met: o.energy_met })) ?? [], [daily]);
  const years = useMemo(() => Array.from(new Set(monthly?.months.map(m => m.month.slice(0, 4)) ?? [])).sort(), [monthly]);
  const comparisonYear = selectedYear || (years.length ? years[years.length - 1] : '');
  const monthlyChartData = useMemo(() => monthly?.months.filter(m => !comparisonYear || m.month.startsWith(comparisonYear)) ?? [], [monthly, comparisonYear]);
  const partialMonth = monthlyForecast?.partial_current_month_info as { observed_days?: number; expected_days?: number; note?: string } | undefined;
  const pageTitle = activeView === 'overview' ? 'Overview'
    : activeView === 'daily' ? 'Daily Energy Analytics'
    : activeView === 'monthly' ? 'Monthly & Yearly Analytics'
    : activeView === 'district-profile' ? 'District Profiles'
    : 'Forecasting';

  async function loadDistrictProfile() {
    setDistrictLoading(true);
    setDistrictError(null);
    try {
      const data = await api.districtConnectionProfile('2023-24');
      setDistrictProfile(data);
      if (!selectedDistrict && data.rows.length) {
        setSelectedDistrict(data.rows[0].source_district_name);
      }
    } catch (e: unknown) {
      setDistrictError(e instanceof Error ? e.message : 'Failed to load district profile');
    } finally {
      setDistrictLoading(false);
    }
  }

  useEffect(() => {
    if (activeView === 'district-profile' && !districtProfile && !districtLoading && !districtError) {
      void loadDistrictProfile();
    }
  }, [activeView, districtProfile, districtLoading, districtError]);

  function navigate(view: View) {
    setActiveView(view);
    setMobileOpen(false);
  }

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="skeleton-brand" />
        <div className="skeleton-grid"><div /><div /><div /><div /></div>
        <p>Loading Telangana PowerIQ…</p>
      </div>
    );
  }

  if (error && !availability) {
    return <div className="dashboard-loading"><div className="error-state"><strong>Unable to load dashboard</strong><p>Error: {error}</p><button className="button primary" onClick={refreshAll}>Try again</button></div></div>;
  }

  return (
    <div className={`dashboard-shell${collapsed ? ' is-collapsed' : ''}`}>
      {mobileOpen && <button className="drawer-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar${mobileOpen ? ' sidebar-open' : ''}`}>
        <div className="brand">
          <span className="sr-only">Telangana PowerIQ</span>
          <div className="brand-mark"><Icon name="bolt" size={20} /></div>
          <div className="brand-copy"><strong><span>Power</span>IQ</strong><small>Telangana Energy Intelligence</small></div>
          <button className="collapse-button" onClick={() => setCollapsed(v => !v)} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}><Icon name="chevron" /></button>
          <button className="mobile-close" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><Icon name="close" /></button>
        </div>
        <nav aria-label="Primary navigation">
          {navItems.map(item => (
            <button key={item.id} className={`nav-item${activeView === item.id ? ' active' : ''}`} onClick={() => navigate(item.id)} title={collapsed ? item.label : undefined}>
              <Icon name={item.icon} /><span>{item.label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-source"><span className="source-dot" /><div><small>Primary source</small><strong>TGSLDC</strong></div></div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Icon name="menu" /></button>
          <div className="breadcrumb"><small>Telangana Electricity Analytics</small><strong>{pageTitle}</strong></div>
          <div className="topbar-actions">
            {latestForecast?.data_freshness_status && (
              <div className="freshness" title={latestForecast.data_freshness_detail || ''}>
                <span className={`source-dot ${latestForecast.data_freshness_status === 'fresh' ? '' : 'warn'}`} />
                <span>Data <strong>{latestForecast.data_freshness_status}</strong></span>
              </div>
            )}
            <button className="button refresh-button" onClick={refreshAll} disabled={refreshing}><Icon name="refresh" />{refreshing ? 'Refreshing…' : 'Refresh'}</button>
          </div>
        </header>

        <div className="content-wrap">
          {error && <div className="inline-error" role="alert"><strong>Data update failed</strong><span>{error}</span></div>}
          {refreshMessage && <div className="inline-error" role="status" style={{ borderLeftColor: '#5aa2ff' }}><strong>Refresh</strong><span>{refreshMessage}</span></div>}

          {activeView === 'overview' && (
            <>
              <PageHeading title="Telangana Energy Intelligence" subtitle="Explore electricity consumption patterns, monitor historical energy trends, and forecast upcoming consumption." />
              <div className="kpi-grid">
                <KpiCard label="Latest Daily Consumption" value={latestActual ? formatNum(latestActual.energy_met) : '—'} unit="MU" meta={latestActual ? `Observed ${latestActual.date}` : 'Unavailable'} icon="bolt" />
                <KpiCard label="Next-Day Forecast" value={latestForecast ? formatNum(latestForecast.predicted_energy_consumption_mu) : '—'} unit="MU" meta={latestForecast ? `Target ${latestForecast.forecast_date}` : 'Unavailable'} icon="forecast" accent />
                <KpiCard label="Historical Observations" value={formatNum(availability?.total_observation_count ?? null, 0)} meta={availability ? `${availability.first_available_date} – ${availability.last_available_date}` : 'Unavailable'} icon="database" />
                <KpiCard label="Forecast Horizon" value={latestForecast?.forecast_horizon || '—'} meta={latestForecast?.model_name || 'Unavailable'} icon="clock" />
              </div>

              <section className="panel overview-trend">
                <div className="panel-heading overview-chart-heading">
                  <div><h2>Electricity Consumption Trend</h2><p>Actual observed daily consumption</p></div>
                  <div className="overview-chart-tools">
                    <span className="legend"><i />Actual consumption</span>
                    <div className="date-controls compact">
                      <label>From<input type="date" value={dailyStart} onChange={e => setDailyStart(e.target.value)} /></label>
                      <label>To<input type="date" value={dailyEnd} onChange={e => setDailyEnd(e.target.value)} /></label>
                      <button className="button primary" onClick={reloadDaily} disabled={dailyLoading}>{dailyLoading ? 'Loading…' : 'Apply'}</button>
                    </div>
                  </div>
                </div>
                {dailyChartData.length ? (
                  <div className="chart-container overview-chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={dailyChartData} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
                        <defs>
                          <linearGradient id="actualArea" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#10b981" stopOpacity={0.28} />
                            <stop offset="100%" stopColor="#10b981" stopOpacity={0.02} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#233747" />
                        <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} minTickGap={42} />
                        <YAxis tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} unit=" MU" />
                        <Tooltip content={<ChartTooltip />} cursor={{ stroke: '#22d3ee', strokeDasharray: '4 4' }} />
                        <Area type="monotone" dataKey="energy_met" stroke="#10b981" strokeWidth={2.4} fill="url(#actualArea)" dot={false} activeDot={{ r: 4, fill: '#10b981', stroke: '#101d2a', strokeWidth: 2 }} connectNulls={false} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                ) : <div className="empty-state">No consumption observations available.</div>}
              </section>

              <div className="overview-lower">
                <div className="analytics-links">
                  <button className="analytics-card" onClick={() => navigate('daily')}><span className="analytics-icon"><Icon name="chart" size={20} /></span><span><strong>Daily Analytics</strong><small>Explore daily consumption, ranges and observed statistics.</small></span><Icon name="chevron" /></button>
                  <button className="analytics-card" onClick={() => navigate('monthly')}><span className="analytics-icon blue"><Icon name="calendar" size={20} /></span><span><strong>Monthly Analytics</strong><small>Review monthly patterns and yearly totals.</small></span><Icon name="chevron" /></button>
                </div>
                <article className="forecast-preview">
                  <div className="preview-label">Next-day forecast <span>Prediction</span></div>
                  <div className="preview-value">{latestForecast ? formatNum(latestForecast.predicted_energy_consumption_mu) : '—'} <small>MU</small></div>
                  <dl><div><dt>Target date</dt><dd>{latestForecast?.forecast_date || 'Unavailable'}</dd></div><div><dt>Latest actual</dt><dd>{latestForecast?.latest_actual_observation_date || 'Unavailable'}</dd></div><div><dt>Model</dt><dd>{latestForecast?.model_name || 'Unavailable'}</dd></div></dl>
                </article>
              </div>
            </>
          )}

          {activeView === 'daily' && (
            <>
              <PageHeading title="Daily Energy Analytics" subtitle="Explore Telangana's daily electricity consumption over time." />
              <section className="panel">
                <div className="panel-heading daily-heading">
                  <div><h2>Daily Consumption</h2><p>Observed electricity consumption in MU</p></div>
                  <div className="date-controls"><label>From<input type="date" value={dailyStart} onChange={e => setDailyStart(e.target.value)} /></label><label>To<input type="date" value={dailyEnd} onChange={e => setDailyEnd(e.target.value)} /></label><button className="button primary" onClick={reloadDaily} disabled={dailyLoading}>{dailyLoading ? 'Loading…' : 'Apply'}</button></div>
                </div>
                {dailyLoading ? <div className="chart-skeleton" /> : dailyChartData.length ? (
                  <div className="chart-container daily-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={dailyChartData} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#233747" /><XAxis dataKey="date" tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} minTickGap={38} /><YAxis tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} unit=" MU" /><Tooltip content={<ChartTooltip />} cursor={{ stroke: '#22d3ee', strokeDasharray: '4 4' }} /><Line type="monotone" dataKey="energy_met" stroke="#10b981" strokeWidth={2.3} dot={false} activeDot={{ r: 4, fill: '#10b981', stroke: '#101d2a', strokeWidth: 2 }} connectNulls={false} /></LineChart></ResponsiveContainer></div>
                ) : <div className="empty-state">No observations in the selected range.</div>}
                {daily?.missing_dates_in_range.length ? <p className="context-note">Missing dates in this range are not shown or imputed: {daily.missing_dates_in_range.slice(0, 8).join(', ')}{daily.missing_dates_in_range.length > 8 ? ` and ${daily.missing_dates_in_range.length - 8} more` : ''}</p> : null}
                {dailyStats && <div className="stats-grid"><div><span>Average</span><strong>{formatNum(dailyStats.average)} <small>MU</small></strong></div><div><span>Maximum</span><strong>{formatNum(dailyStats.maximum)} <small>MU</small></strong></div><div><span>Minimum</span><strong>{formatNum(dailyStats.minimum)} <small>MU</small></strong></div><div><span>Observations</span><strong>{dailyStats.count}</strong></div></div>}
              </section>
            </>
          )}

          {activeView === 'monthly' && (
            <>
              <PageHeading title="Monthly & Yearly Analytics" subtitle="Review historical electricity totals and seasonal consumption patterns." />
              <section className="panel">
                <div className="panel-heading daily-heading"><div><h2>Monthly Consumption</h2><p>Complete and partial month totals in MU</p></div>{years.length > 0 && <label className="year-select">Year<select value={comparisonYear} onChange={e => setSelectedYear(e.target.value)}>{years.map(year => <option key={year} value={year}>{year}</option>)}</select></label>}</div>
                {monthlyChartData.length ? (
                  <div className="chart-container monthly-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={monthlyChartData} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#233747" /><XAxis dataKey="month" tickFormatter={value => value.slice(5)} tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} /><YAxis tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} unit=" MU" /><Tooltip content={<ChartTooltip />} cursor={{ fill: '#142433' }} /><Bar dataKey="total_energy_met" radius={[4, 4, 0, 0]}>{monthlyChartData.map(month => <Cell key={month.month} fill={month.is_complete ? '#10b981' : '#22d3ee'} />)}</Bar></BarChart></ResponsiveContainer></div>
                ) : <div className="empty-state">No monthly data available.</div>}
                {monthlyChartData.some(month => !month.is_complete) && <p className="context-note"><i className="partial-key" /> Lighter bars indicate incomplete months based on available daily observations.</p>}
              </section>
              <section className="panel yearly-panel">
                <div className="panel-heading"><div><h2>Yearly Consumption</h2><p>Annual totals from available daily observations</p></div></div>
                {yearly?.years.length ? (
                  <div className="chart-container monthly-chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={yearly.years} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#233747" />
                        <XAxis dataKey="year" tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} />
                        <YAxis tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} unit=" MU" />
                        <Tooltip content={<ChartTooltip />} cursor={{ fill: '#142433' }} />
                        <Bar dataKey="total_energy_met" fill="#10b981" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : <div className="empty-state">No yearly data available.</div>}
              </section>
            </>
          )}

          {activeView === 'district-profile' && (() => {
            const rows = districtProfile?.rows ?? [];
            const selected = rows.find(r => r.source_district_name === selectedDistrict) ?? rows[0] ?? null;
            const chartData = rows.map(r => ({
              name: r.source_district_name,
              domestic: r.domestic_pct,
              agricultural: r.agricultural_pct,
              industrial_other: r.industrial_other_pct,
              isMerged: r.is_merged_source_row,
            }));
            return (
            <>
              <PageHeading title="District Connection Profiles" subtitle="District-wise share of electrical connections by sector (official profile data, not electricity consumption)." />
              <div className="district-disclaimer" role="note">
                <strong>Profile data only.</strong> These figures represent the distribution of electrical connections, not electricity consumption (MU/kWh) or demand (MW). Source: Telangana Socio-Economic Outlook 2024, Fig 4.1 (2023-24).
              </div>

              {districtLoading && <div className="panel"><div className="chart-skeleton" /><p className="context-note">Loading district profile data…</p></div>}
              {districtError && !districtLoading && (
                <div className="panel"><div className="error-state compact-error"><strong>District profile unavailable</strong><p>{districtError}</p><button className="button primary" onClick={() => { setDistrictError(null); void loadDistrictProfile(); }}>Retry</button></div></div>
              )}
              {!districtLoading && !districtError && !districtProfile && (
                <div className="panel"><div className="empty-state">No district profile data available.</div></div>
              )}

              {districtProfile && !districtLoading && (
                <>
                  <div className="kpi-grid district-kpi-grid">
                    <KpiCard label="Reporting Year" value={districtProfile.reporting_year} meta="Official SEO 2024 figure" icon="calendar" />
                    <KpiCard label="Source Rows" value={String(districtProfile.coverage.source_row_count)} meta={`${districtProfile.coverage.official_districts_represented} districts represented`} icon="database" />
                    <KpiCard label="Merged Rows" value={String(districtProfile.coverage.merged_row_count)} meta="Jayashankar* includes Mulugu" icon="grid" />
                    <KpiCard label="Metric" value="Connections %" meta="Not consumption / not demand" icon="chart" accent />
                  </div>

                  <div className="district-main-grid">
                    <section className="panel district-chart-panel">
                      <div className="panel-heading">
                        <div><h2>Sector Distribution by District</h2><p>Domestic, agricultural, and industrial & other connection shares (%)</p></div>
                        <div className="district-legend"><span><i className="leg-dom" />Domestic</span><span><i className="leg-agri" />Agricultural</span><span><i className="leg-ind" />Industrial & other</span></div>
                      </div>
                      {chartData.length ? (
                        <div className="chart-container district-chart">
                          <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={chartData} layout="vertical" margin={{ top: 8, right: 16, left: 8, bottom: 0 }}>
                              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#233747" />
                              <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: '#91a4b7' }} tickLine={false} axisLine={false} unit="%" />
                              <YAxis type="category" dataKey="name" width={150} tick={{ fontSize: 10, fill: '#91a4b7' }} tickLine={false} axisLine={false} />
                              <Tooltip content={({ active, payload, label }) => {
                                if (!active || !payload?.length) return null;
                                const row = rows.find(r => r.source_district_name === label);
                                return (
                                  <div className="chart-tooltip district-tooltip">
                                    <span>{label}{row?.is_merged_source_row ? ' (merged source row)' : ''}</span>
                                    {payload.map(p => <div key={String(p.name)}><strong>{p.name}: {formatNum(Number(p.value))}%</strong></div>)}
                                    <small>Connection share (not consumption)</small>
                                  </div>
                                );
                              }} cursor={{ fill: '#142433' }} />
                              <Bar dataKey="domestic" stackId="a" fill="#10b981" name="Domestic" />
                              <Bar dataKey="agricultural" stackId="a" fill="#22d3ee" name="Agricultural" />
                              <Bar dataKey="industrial_other" stackId="a" fill="#f59e0b" name="Industrial & other" radius={[0, 3, 3, 0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                      ) : <div className="empty-state">No district profile rows available.</div>}
                    </section>

                    <aside className="panel district-detail-panel">
                      <div className="panel-heading"><div><h2>District Detail</h2><p>Selected source row</p></div></div>
                      <label className="district-select">District
                        <select value={selected?.source_district_name ?? ''} onChange={e => setSelectedDistrict(e.target.value)}>
                          {rows.map(r => <option key={r.source_district_name} value={r.source_district_name}>{r.source_district_name}</option>)}
                        </select>
                      </label>
                      {selected ? (
                        <div className="district-detail">
                          <div className="district-detail-name">
                            <strong>{selected.source_district_name}</strong>
                            {selected.is_merged_source_row && <span className="merged-badge">Merged source row</span>}
                          </div>
                          <dl className="district-metrics">
                            <div><dt>Domestic</dt><dd>{formatNum(selected.domestic_pct)}%</dd></div>
                            <div><dt>Agricultural</dt><dd>{formatNum(selected.agricultural_pct)}%</dd></div>
                            <div><dt>Industrial & other</dt><dd>{formatNum(selected.industrial_other_pct)}%</dd></div>
                            <div><dt>Row sum</dt><dd>{formatNum(selected.row_sum_pct)}%</dd></div>
                          </dl>
                          {selected.is_merged_source_row && (
                            <p className="merged-note"><strong>Jayashankar* includes Mulugu.</strong> {selected.merge_note} No separate Mulugu data row is shown because the source does not provide one.</p>
                          )}
                          {!selected.is_merged_source_row && selected.merge_note && <p className="merged-note">{selected.merge_note}</p>}
                          <p className="context-note">Reporting year: {districtProfile.reporting_year}. Unit: % of electrical connections. Not electricity consumption (MU/kWh) or demand (MW).</p>
                        </div>
                      ) : <div className="empty-state">Select a district.</div>}
                    </aside>
                  </div>

                  <section className="panel">
                    <div className="panel-heading"><div><h2>District Data Table</h2><p>All source rows from the official 2023-24 figure</p></div></div>
                    <div className="table-wrap">
                      <table className="district-table">
                        <thead><tr><th scope="col">Source district</th><th scope="col">Domestic %</th><th scope="col">Agricultural %</th><th scope="col">Industrial & other %</th><th scope="col">Sum %</th><th scope="col">Note</th></tr></thead>
                        <tbody>
                          {rows.map(r => (
                            <tr key={r.source_district_name} className={r.source_district_name === selected?.source_district_name ? 'selected-row' : ''} onClick={() => setSelectedDistrict(r.source_district_name)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setSelectedDistrict(r.source_district_name); } }} tabIndex={0}>
                              <td>{r.source_district_name}</td>
                              <td>{formatNum(r.domestic_pct)}</td>
                              <td>{formatNum(r.agricultural_pct)}</td>
                              <td>{formatNum(r.industrial_other_pct)}</td>
                              <td>{formatNum(r.row_sum_pct)}</td>
                              <td>{r.is_merged_source_row ? 'Includes Mulugu (merged source row)' : '—'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    <p className="context-note">* Jayashankar* includes Mulugu per source footnote. No separate Mulugu record exists in the source figure. Values are electrical-connection distribution percentages, not consumption.</p>
                  </section>

                  <section className="panel source-panel">
                    <div className="panel-heading"><div><h2>Source & Limitations</h2><p>Provenance for the displayed profile data</p></div></div>
                    <dl className="source-meta">
                      <div><dt>Publication</dt><dd>{districtProfile.source.publication}</dd></div>
                      <div><dt>Figure</dt><dd>{districtProfile.source.figure}</dd></div>
                      <div><dt>Reporting year</dt><dd>{districtProfile.reporting_year}</dd></div>
                      <div><dt>Source URL</dt><dd><a href={districtProfile.source.source_url} target="_blank" rel="noreferrer">{districtProfile.source.source_url}</a></dd></div>
                    </dl>
                    <ul className="limitations-list">
                      {districtProfile.limitations.map((l, i) => <li key={i}>{l}</li>)}
                    </ul>
                  </section>
                </>
              )}
            </>
            );
          })()}

          {activeView === 'forecasting' && (
            <>
              <PageHeading title="Energy Forecasting" subtitle="Review next-day and full-month model estimates separately from observed consumption." />
              <div className="forecast-grid">
                <article className="forecast-card daily">
                  <div className="forecast-card-head"><span>Predicted Energy Consumption</span>{latestForecast?.data_freshness_status && <b className={latestForecast.data_freshness_status === 'fresh' ? 'fresh' : ''}>{latestForecast.data_freshness_status}</b>}</div>
                  <div className="forecast-value">{latestForecast ? formatNum(latestForecast.predicted_energy_consumption_mu) : '—'} <small>MU</small></div>
                  {latestForecast ? <dl className="forecast-details"><div><dt>Forecast target</dt><dd>{latestForecast.forecast_date}</dd></div><div><dt>Forecast origin</dt><dd>{latestForecast.forecast_origin_date}</dd></div><div><dt>Latest actual</dt><dd>{latestForecast.latest_actual_observation_date}</dd></div><div><dt>Model</dt><dd>{latestForecast.model_name}</dd></div><div><dt>Configuration</dt><dd>{latestForecast.model_version_or_config}</dd></div><div><dt>Generated</dt><dd>{latestForecast.forecast_generated_at_ist}</dd></div></dl> : <div className="empty-state">No forecast available.</div>}
                </article>
                <article className="forecast-card monthly">
                  <div className="forecast-card-head"><span>Predicted Monthly Consumption</span><b>Full month</b></div>
                  <div className="forecast-value">{monthlyForecast ? formatNum(monthlyForecast.predicted_monthly_energy_consumption_mu) : '—'} <small>MU</small></div>
                  {monthlyForecast ? <dl className="forecast-details"><div><dt>Forecast month</dt><dd>{monthlyForecast.forecast_month}</dd></div><div><dt>Latest complete month</dt><dd>{monthlyForecast.latest_complete_historical_month}</dd></div><div><dt>Latest actual</dt><dd>{monthlyForecast.latest_actual_daily_observation_date || 'Unavailable'}</dd></div><div><dt>Model</dt><dd>{monthlyForecast.model_name}</dd></div><div><dt>Generated</dt><dd>{monthlyForecast.forecast_generated_at_ist}</dd></div></dl> : <div className="empty-state">No monthly forecast available.</div>}
                  {partialMonth && <div className="coverage-note"><strong>Partial current-month coverage</strong><span>{partialMonth.observed_days ?? '—'} of {partialMonth.expected_days ?? '—'} days observed</span><p>{partialMonth.note}</p></div>}
                  <p className="method-note">This is a complete-month estimate based on the same month 12 months earlier using Seasonal Naive (lag 12). It is not a prediction of only the remaining days in the current month.</p>
                  {modelInfo && <p className="model-note">Daily model: {modelInfo.algorithm}; {modelInfo.selected_alpha !== null ? `alpha ${modelInfo.selected_alpha}` : 'alpha unavailable'}.</p>}
                </article>
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
