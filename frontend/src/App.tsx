import { useEffect, useMemo, useState } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, Legend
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

  const [dailyStart, setDailyStart] = useState<string>('');
  const [dailyEnd, setDailyEnd] = useState<string>('');

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [avail, fc, mi, mon, yr, mfc] = await Promise.all([
          api.availability(),
          api.latestForecast(),
          api.modelInfo(),
          api.monthly(),
          api.yearly(),
          api.monthlyForecast(),
        ]);
        if (cancelled) return;
        setAvailability(avail);
        setLatestForecast(fc);
        setModelInfo(mi);
        setMonthly(mon);
        setYearly(yr);
        setMonthlyForecast(mfc);
        const end = avail.last_available_date || fc?.latest_actual_observation_date || '';
        const start = end ? (() => { const d = new Date(end); d.setDate(d.getDate() - 89); return d.toISOString().slice(0,10); })() : '';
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
        api.availability(),
        api.latestForecast(),
        api.monthly(),
        api.yearly(),
        api.monthlyForecast(),
      ]);
      setAvailability(avail);
      setLatestForecast(fc);
      setMonthly(mon);
      setYearly(yr);
      setMonthlyForecast(mfc);
      const end = avail.last_available_date || fc?.latest_actual_observation_date || dailyEnd;
      const start = dailyStart || (end ? (() => { const d = new Date(end); d.setDate(d.getDate() - 89); return d.toISOString().slice(0,10); })() : '');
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

  const latestActual = useMemo(() => {
    if (!daily || daily.observations.length === 0) return null;
    return daily.observations[daily.observations.length - 1];
  }, [daily]);

  const dailyChartData = useMemo(() => {
    if (!daily) return [];
    return daily.observations.map(o => ({ date: o.date, energy_met: o.energy_met }));
  }, [daily]);

  if (loading) {
    return <div className="app-shell"><p className="status-msg">Loading dashboard data…</p></div>;
  }
  if (error) {
    return <div className="app-shell"><p className="status-msg error">Error: {error}</p></div>;
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <h1>Telangana PowerIQ</h1>
        <p className="subtitle">Electricity Analytics & Next-Day Forecasting</p>
        <p className="attribution">Data source: TGSLDC state-level energy_met (MU). Read-only analytics and research forecasting dashboard.</p>
        <div style={{ marginTop: 12 }}>
          <button onClick={refreshAll} disabled={refreshing} style={{ padding: '6px 14px', cursor: refreshing ? 'wait' : 'pointer' }}>
            {refreshing ? 'Refreshing…' : 'Refresh data & forecast'}
          </button>
        </div>
      </header>

      <section className="section" aria-label="Overview">
        <h2 className="section-title">Overview</h2>
        <div className="card-grid">
          <div className="card">
            <div className="card-label">Latest recorded (MU)</div>
            <div className="card-value mu">{latestActual ? formatNum(latestActual.energy_met) : '—'}</div>
            <div className="card-meta">{latestActual ? `Observed: ${latestActual.date}` : 'No recent daily data in selected range'}</div>
          </div>
          <div className="card forecast-highlight">
            <div className="card-label">Next-day forecast (MU)</div>
            <div className="card-value mu">{latestForecast ? formatNum(latestForecast.predicted_energy_consumption_mu) : '—'}</div>
            <div className="card-meta">{latestForecast ? `Target: ${latestForecast.forecast_date} (origin ${latestForecast.forecast_origin_date})` : ''}</div>
          </div>
          <div className="card">
            <div className="card-label">Total observations</div>
            <div className="card-value">{availability?.total_observation_count ?? '—'}</div>
            <div className="card-meta">{availability ? `${availability.first_available_date} to ${availability.last_available_date}` : ''}</div>
          </div>
          <div className="card">
            <div className="card-label">Data coverage (calendar)</div>
            <div className="card-value">{availability ? availability.missing_calendar_dates_in_range.length : '—'}</div>
            <div className="card-meta">Missing dates in full range (not imputed)</div>
          </div>
        </div>
      </section>

      <section className="section" aria-label="Historical analytics">
        <h2 className="section-title">Historical energy analytics</h2>
        <div className="panel">
          <div className="panel-header">
            <h3>Daily energy (MU)</h3>
            <div className="controls-row">
              <label>From <input type="date" value={dailyStart} onChange={e => setDailyStart(e.target.value)} /></label>
              <label>To <input type="date" value={dailyEnd} onChange={e => setDailyEnd(e.target.value)} /></label>
              <button onClick={reloadDaily} style={{padding:'6px 12px', cursor:'pointer'}}>Apply</button>
            </div>
          </div>
          {daily && daily.observations.length === 0 ? (
            <p className="status-msg">No observations in the selected range.</p>
          ) : (
            <div className="chart-container">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={dailyChartData} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="energy_met" stroke="#0d6b6b" dot={false} name="Energy (MU)" connectNulls={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
          {daily && daily.missing_dates_in_range.length > 0 && (
            <p className="card-meta" style={{marginTop:12}}>Missing dates in range (not shown/fabricated): {daily.missing_dates_in_range.slice(0,10).join(', ')}{daily.missing_dates_in_range.length > 10 ? ` … (+${daily.missing_dates_in_range.length - 10} more)` : ''}</p>
          )}
        </div>

        <div className="panel">
          <h3 style={{marginBottom:16}}>Monthly totals (MU)</h3>
          <p className="card-meta" style={{marginBottom:12}}>Totals are sums of available daily observations only; missing days are not imputed.</p>
          {monthly && monthly.months.length > 0 ? (
            <div className="chart-container">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={monthly.months.slice(-24)} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="total_energy_met" fill="#2a8a6b" name="Total MU (available days)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <p className="status-msg">No monthly data.</p>}
        </div>

        <div className="panel">
          <h3 style={{marginBottom:16}}>Yearly totals (MU)</h3>
          {yearly && yearly.years.length > 0 ? (
            <div className="chart-container">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={yearly.years} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="year" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="total_energy_met" fill="#0d6b6b" name="Total MU (available days)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <p className="status-msg">No yearly data.</p>}
        </div>
      </section>

      <section className="section" aria-label="Next-day forecast">
        <h2 className="section-title">Next-day forecasting</h2>
        <div className="panel forecast-highlight">
          {latestForecast ? (
            <>
              <p><strong>Latest actual data date:</strong> {latestForecast.latest_actual_observation_date || 'Unavailable'}</p>
              <p><strong>Forecast origin date:</strong> {latestForecast.forecast_origin_date || 'Unavailable'}</p>
              <p><strong>Forecast target date:</strong> {latestForecast.forecast_date || 'Unavailable'}</p>
              <p><strong>Forecast generated (IST):</strong> {latestForecast.forecast_generated_at_ist || 'Unavailable'}</p>
              <p><strong>Data freshness:</strong> <span className={latestForecast.data_freshness_status === 'fresh' ? '' : 'error'}>{latestForecast.data_freshness_status || 'Unavailable'}</span>
                {latestForecast.data_freshness_detail ? <span style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: 4 }}>{latestForecast.data_freshness_detail}</span> : null}
              </p>
              <p style={{ marginTop: 8 }}><strong>Predicted energy (MU):</strong> {formatNum(latestForecast.predicted_energy_consumption_mu)}</p>
              <p><strong>Model:</strong> {latestForecast.model_name} ({latestForecast.model_version_or_config})</p>
              <p><strong>Horizon:</strong> {latestForecast.forecast_horizon || 'Unavailable'}</p>
              <p style={{marginTop:12, fontSize:'0.85rem', color:'var(--text-muted)'}}>{latestForecast.data_availability_note || ''}</p>
              <p style={{marginTop:8, fontSize:'0.85rem', color:'var(--warning)'}}>This is a model estimate, not an observed measurement. A forecast generated today targets the day after the latest available actual observation.</p>
            </>
          ) : <p className="status-msg">No forecast available.</p>}
        </div>
      </section>

      <section className="section" aria-label="Monthly energy forecast">
        <h2 className="section-title">Monthly Energy Forecast</h2>
        <div className="panel forecast-highlight">
          {monthlyForecast ? (
            <>
              <p><strong>Forecast month:</strong> {monthlyForecast.forecast_month}</p>
              <p><strong>Predicted total consumption (MU/month):</strong> {formatNum(monthlyForecast.predicted_monthly_energy_consumption_mu)}</p>
              <p><strong>Latest complete historical month:</strong> {monthlyForecast.latest_complete_historical_month}</p>
              <p><strong>Latest actual daily observation date:</strong> {monthlyForecast.latest_actual_daily_observation_date || 'Unavailable'}</p>
              <p><strong>Model:</strong> {monthlyForecast.model_name}</p>
              <p><strong>Configuration:</strong> {monthlyForecast.model_configuration}</p>
              <p><strong>Forecast generated (IST):</strong> {monthlyForecast.forecast_generated_at_ist}</p>
              <p style={{marginTop:12, fontSize:'0.85rem', color:'var(--text-muted)'}}>{monthlyForecast.data_coverage_note}</p>
              {monthlyForecast.limitations && monthlyForecast.limitations.length > 0 && (
                <ul style={{marginTop:8, fontSize:'0.85rem', color:'var(--text-muted)'}}>
                  {monthlyForecast.limitations.map((lim, i) => <li key={i}>{lim}</li>)}
                </ul>
              )}
              <p style={{marginTop:8, fontSize:'0.85rem', color:'var(--warning)'}}>This predicts a monthly total (MU for the month), not daily values. Do not confuse with daily forecasts.</p>
            </>
          ) : <p className="status-msg">No monthly forecast available.</p>}
        </div>
      </section>

      <section className="section" aria-label="Model info">
        <h2 className="section-title">Model information & evaluation (documented)</h2>
        <div className="panel">
          {modelInfo && (
            <>
              <p><strong>Family:</strong> {modelInfo.model_family}</p>
              <p><strong>Algorithm:</strong> {modelInfo.algorithm}</p>
              <p><strong>Selected alpha:</strong> {modelInfo.selected_alpha ?? '—'}</p>
              <p><strong>Training range:</strong> {JSON.stringify(modelInfo.training_date_range)}</p>
              <p><strong>Feature count:</strong> {modelInfo.feature_count}</p>
              <p style={{marginTop:12, fontSize:'0.85rem'}}>{modelInfo.evaluation_metrics_note}</p>
            </>
          )}
          <div className="table-wrap" style={{marginTop:16}}>
            <table className="data-table">
              <thead><tr><th>Model</th><th>Val MAE (MU)</th><th>Test MAE (MU)</th><th>Test RMSE (MU)</th><th>Test WAPE (%)</th></tr></thead>
              <tbody>
                <tr><td>Naive</td><td>~7.330</td><td>~7.870</td><td>~12.141</td><td>~3.424</td></tr>
                <tr><td>SARIMA</td><td>~6.860</td><td>~7.624</td><td>~10.726</td><td>~2.768</td></tr>
                <tr><td>Lasso (selected)</td><td>~5.970</td><td>~6.744</td><td>~9.819</td><td>~2.448</td></tr>
              </tbody>
            </table>
          </div>
          <p style={{marginTop:12, fontSize:'0.85rem', color:'var(--text-muted)'}}>Lasso was the leading evaluated model under the documented chronological experiment setup. This does not imply universal superiority.</p>
        </div>
      </section>

      <section className="section" aria-label="Data quality">
        <h2 className="section-title">Data quality & coverage</h2>
        <div className="panel">
          {availability && (
            <>
              <p><strong>Metric:</strong> {availability.metric_name} ({availability.unit})</p>
              <p><strong>Source:</strong> {availability.data_source_identifier}</p>
              <p><strong>First available:</strong> {availability.first_available_date}</p>
              <p><strong>Latest available:</strong> {availability.last_available_date}</p>
              <p><strong>Total observations:</strong> {availability.total_observation_count}</p>
              <p><strong>Missing calendar dates (full range):</strong> {availability.missing_calendar_dates_in_range.length > 0 ? availability.missing_calendar_dates_in_range.join(', ') : 'None reported'}</p>
              <p style={{marginTop:12, fontSize:'0.85rem', color:'var(--text-muted)'}}>Missing observations are not imputed. Known examples from prior verification include 2022-02-14 and 2022-07-23; current state is fetched from the API.</p>
            </>
          )}
        </div>
      </section>

      <footer className="footer-note">
        <p>Telangana PowerIQ — research prototype. State-level TGSLDC daily energy_met (MU), one-day-ahead Lasso forecast. Validation/test metrics are historical experiment results, not live performance guarantees.</p>
      </footer>
    </div>
  );
}
