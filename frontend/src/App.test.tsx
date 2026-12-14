import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import App from './App';
import * as api from './lib/api';

vi.mock('./lib/api', () => ({
  api: {
    availability: vi.fn(),
    latestForecast: vi.fn(),
    modelInfo: vi.fn(),
    daily: vi.fn(),
    monthly: vi.fn(),
    yearly: vi.fn(),
    monthlyForecast: vi.fn(),
  },
}));

describe('App', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders loading then content', async () => {
    (api.api.availability as any).mockResolvedValue({
      metric_name: 'energy_met', unit: 'MU',
      first_available_date: '2020-01-01', last_available_date: '2026-12-10',
      total_observation_count: 2534, distinct_observation_dates: 2534,
      missing_calendar_dates_in_range: ['2022-02-14'],
      data_source_identifier: 'tgslcc_psp',
    });
    (api.api.latestForecast as any).mockResolvedValue({
      latest_actual_observation_date: '2026-12-10',
      forecast_origin_date: '2026-12-10',
      forecast_date: '2026-12-11',
      forecast_generated_at_ist: '2026-12-14T10:00:00+05:30',
      predicted_energy_consumption_mu: 254.38,
      unit: 'MU',
      model_name: 'Lasso',
      model_version_or_config: 'alpha=0.001',
      forecast_horizon: '1 day',
      data_availability_note: 'note',
      data_freshness_status: 'fresh',
      data_freshness_detail: 'Latest actual observation is recent.',
    });
    (api.api.modelInfo as any).mockResolvedValue({
      model_family: 'ML', algorithm: 'Lasso', selected_alpha: 0.001,
      target_metric: 'energy_met', target_unit: 'MU', training_date_range: {},
      feature_count: 27, forecast_horizon: '1 day', evaluation_metrics_note: 'see docs',
    });
    (api.api.daily as any).mockResolvedValue({
      observations: [{ date: '2026-12-10', energy_met: 250.0, unit: 'MU' }],
      requested_start: '2026-09-12', requested_end: '2026-12-10',
      first_available_date: '2020-01-01', last_available_date: '2026-12-10',
      count: 1, missing_dates_in_range: [],
    });
    (api.api.monthly as any).mockResolvedValue({ months: [], note: '' });
    (api.api.yearly as any).mockResolvedValue({ years: [], note: '' });
    (api.api.monthlyForecast as any).mockResolvedValue({
      forecast_month: '2026-12',
      forecast_year: 2026,
      forecast_month_num: 12,
      forecast_origin_date: '2026-11-01',
      latest_complete_historical_month: '2026-11',
      latest_actual_daily_observation_date: '2026-12-13',
      predicted_monthly_energy_consumption_mu: 6991.33,
      unit: 'MU',
      model_name: 'Seasonal Naive (lag 12)',
      model_configuration: 'test',
      forecast_horizon: '1 calendar month ahead',
      forecast_generated_at_ist: '2026-12-14T10:00:00+05:30',
      data_coverage_note: 'note',
      partial_current_month_info: {},
      limitations: ['lim'],
    });

    render(<App />);
    expect(screen.getByText(/Loading/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText('Telangana PowerIQ')).toBeInTheDocument();
    });
    expect(screen.getByRole('heading', { name: 'Telangana Energy Overview' })).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Daily Analytics' }).length).toBeGreaterThan(0);
    fireEvent.click(screen.getAllByRole('button', { name: 'Daily Analytics' })[0]);
    expect(screen.getByRole('heading', { name: 'Daily Electricity Analytics' })).toBeInTheDocument();
  });

  it('shows error state when API fails', async () => {
    (api.api.availability as any).mockRejectedValue(new Error('Network down'));
    (api.api.latestForecast as any).mockResolvedValue({});
    (api.api.modelInfo as any).mockResolvedValue({});
    (api.api.daily as any).mockResolvedValue({ observations: [], requested_start: '', requested_end: '', first_available_date: null, last_available_date: null, count: 0, missing_dates_in_range: [] });
    (api.api.monthly as any).mockResolvedValue({ months: [], note: '' });
    (api.api.yearly as any).mockResolvedValue({ years: [], note: '' });
    (api.api.monthlyForecast as any).mockResolvedValue({
      forecast_month: '2026-12',
      forecast_year: 2026,
      forecast_month_num: 12,
      forecast_origin_date: '2026-11-01',
      latest_complete_historical_month: '2026-11',
      latest_actual_daily_observation_date: '2026-12-13',
      predicted_monthly_energy_consumption_mu: 6991.33,
      unit: 'MU',
      model_name: 'Seasonal Naive (lag 12)',
      model_configuration: 'test',
      forecast_horizon: '1 calendar month ahead',
      forecast_generated_at_ist: '2026-12-14T10:00:00+05:30',
      data_coverage_note: 'note',
      partial_current_month_info: {},
      limitations: ['lim'],
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Error:/i)).toBeInTheDocument();
    });
  });
});
