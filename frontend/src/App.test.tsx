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
    districtConnectionProfile: vi.fn(),
    refreshTgsldc: vi.fn(),
  },
}));

const districtProfileResponse = {
  reporting_year: '2023-24',
  metric: {
    name: 'electrical_connections_distribution_pct',
    label: 'Electrical connection distribution by sector',
    definition: 'Percentage share of electrical connections by consumer category (Domestic, Agricultural, Industrial and other) as reported in the source figure. This is a connection-profile metric, not electricity consumption.',
    unit: 'percent',
    value_semantics: 'connection_share_not_consumption',
  },
  source: {
    publication: 'Telangana Socio Economic Outlook 2024 (Government of Telangana)',
    source_file: 'Telangana_Socio_Economic_Outlook_2024.pdf',
    source_url: 'https://www.telangana.gov.in/wp-content/uploads/2024/07/Telangana-Socio-Economic-Outlook-2024.pdf',
    figure: 'Fig 4.1 Distribution of electrical connections across the state (2023-24)',
    pdf_page_printed: '175-176',
    pdf_page_file: '183-184',
  },
  verification: { status: 'text_layer_verified_sum_checked_visual_confirmation_required', report: 'research/district_analytics/reports/D3_VISUAL_VERIFICATION_REPORT.md', caveat: 'spot-check recommended' },
  coverage: {
    source_row_count: 2,
    official_districts_represented: 3,
    merged_row_count: 1,
    missing_separate_rows: [{ official_district_name: 'Mulugu', reason: 'Included in Jayashankar*.' }],
  },
  limitations: ['Profile-only: percentages represent electrical-connection distribution, not electricity consumption (MU/kWh) and not demand (MW).'],
  rows: [
    {
      source_district_name: 'Hyderabad',
      normalized_district_slug: 'hyderabad',
      normalized_district_name: 'Hyderabad',
      mapping_status: 'exact_match',
      domestic_pct: 81.0,
      agricultural_pct: 0.0,
      industrial_other_pct: 19.0,
      row_sum_pct: 100.0,
      unit: 'percent',
      is_merged_source_row: false,
      merged_districts: [],
      merge_note: null,
      verification_status: 'text_layer_verified_sum_checked_visual_confirmation_required',
    },
    {
      source_district_name: 'Jayashankar*',
      normalized_district_slug: null,
      normalized_district_name: null,
      mapping_status: 'merged_source_row',
      domestic_pct: 67.1,
      agricultural_pct: 23.6,
      industrial_other_pct: 9.3,
      row_sum_pct: 100.0,
      unit: 'percent',
      is_merged_source_row: true,
      merged_districts: ['Jayashankar', 'Mulugu'],
      merge_note: "Source footnote: '* Including Mulugu'. Source provides one combined row; no separate Jayashankar-only or Mulugu-only values. Do not split.",
      verification_status: 'text_layer_verified_sum_checked_visual_confirmation_required',
    },
  ],
};

function mockBaseApi() {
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
  (api.api.districtConnectionProfile as any).mockResolvedValue(districtProfileResponse);
  (api.api.refreshTgsldc as any).mockResolvedValue({
    status: 'success',
    message: 'Refresh completed.',
    requested_from: '2026-12-14',
    requested_to: '2026-12-15',
    latest_energy_met_before: '2026-12-13',
    latest_energy_met_after: '2026-12-14',
    rows_parsed: 1,
    accepted_inserts_attempted: 15,
    missing_dates_in_source: ['2026-12-15'],
    validation_issues: [],
    dry_run: false,
  });
}

describe('App', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders loading then content', async () => {
    mockBaseApi();
    render(<App />);
    expect(screen.getByText(/Loading/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText('Telangana PowerIQ')).toBeInTheDocument();
    });
    expect(screen.getByRole('heading', { name: 'Telangana Energy Intelligence' })).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Daily Analytics' }).length).toBeGreaterThan(0);
    fireEvent.click(screen.getAllByRole('button', { name: 'Daily Analytics' })[0]);
    expect(screen.getByRole('heading', { name: 'Daily Energy Analytics' })).toBeInTheDocument();
  });

  it('shows error state when API fails', async () => {
    (api.api.availability as any).mockRejectedValue(new Error('Network down'));
    (api.api.latestForecast as any).mockResolvedValue({});
    (api.api.modelInfo as any).mockResolvedValue({});
    (api.api.daily as any).mockResolvedValue({ observations: [], requested_start: '', requested_end: '', first_available_date: null, last_available_date: null, count: 0, missing_dates_in_range: [] });
    (api.api.monthly as any).mockResolvedValue({ months: [], note: '' });
    (api.api.yearly as any).mockResolvedValue({ years: [], note: '' });
    (api.api.monthlyForecast as any).mockResolvedValue({});
    (api.api.districtConnectionProfile as any).mockResolvedValue(districtProfileResponse);

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Error:/i)).toBeInTheDocument();
    });
  });

  it('navigates to District Profiles and shows 2023-24 profile data', async () => {
    mockBaseApi();
    render(<App />);
    await waitFor(() => expect(screen.getByText('Telangana PowerIQ')).toBeInTheDocument());

    fireEvent.click(screen.getAllByRole('button', { name: 'District Profiles' })[0]);

    expect(screen.getByRole('heading', { name: 'District Connection Profiles' })).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/distribution of electrical connections, not electricity consumption/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText('2023-24').length).toBeGreaterThan(0);
    expect(screen.getByRole('heading', { name: 'District Data Table' })).toBeInTheDocument();
    expect(screen.getAllByText('Hyderabad').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Jayashankar*').length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Jayashankar\* includes Mulugu/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Includes Mulugu \(merged source row\)/i).length).toBeGreaterThan(0);
    // no separate Mulugu row
    expect(screen.queryByRole('cell', { name: 'Mulugu' })).not.toBeInTheDocument();
    // sector labels/values visible
    expect(screen.getAllByText('Domestic %').length).toBeGreaterThan(0);
    expect(screen.getAllByText('81.00').length).toBeGreaterThan(0);
  });

  it('shows district profile error state', async () => {
    mockBaseApi();
    (api.api.districtConnectionProfile as any).mockRejectedValue(new Error('Profile unavailable'));
    render(<App />);
    await waitFor(() => expect(screen.getByText('Telangana PowerIQ')).toBeInTheDocument());
    fireEvent.click(screen.getAllByRole('button', { name: 'District Profiles' })[0]);
    await waitFor(() => {
      expect(screen.getByText(/District profile unavailable/i)).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument();
  });

  it('allows keyboard selection of district table rows', async () => {
    mockBaseApi();
    render(<App />);
    await waitFor(() => expect(screen.getByText('Telangana PowerIQ')).toBeInTheDocument());
    fireEvent.click(screen.getAllByRole('button', { name: 'District Profiles' })[0]);
    await waitFor(() => expect(screen.getByRole('heading', { name: 'District Data Table' })).toBeInTheDocument());
    const row = screen.getAllByText('Jayashankar*').find(el => el.closest('tr'))?.closest('tr');
    expect(row).toBeTruthy();
    (row as HTMLElement).focus();
    fireEvent.keyDown(row as HTMLElement, { key: 'Enter' });
    await waitFor(() => {
      expect(screen.getAllByText(/Includes Mulugu \(merged source row\)/i).length).toBeGreaterThan(0);
    });
  });
});

  it('refresh triggers backend refresh and reloads latest forecast (no stale date)', async () => {
    mockBaseApi();
    // first load shows old forecast
    (api.api.latestForecast as any).mockResolvedValueOnce({
      latest_actual_observation_date: '2026-12-13',
      forecast_origin_date: '2026-12-13',
      forecast_date: '2026-12-14',
      forecast_generated_at_ist: '2026-12-14T10:00:00+05:30',
      predicted_energy_consumption_mu: 250.0,
      unit: 'MU',
      model_name: 'Lasso',
      model_version_or_config: 'alpha=0.001',
      forecast_horizon: '1 day',
      data_availability_note: 'note',
      data_freshness_status: 'delayed',
      data_freshness_detail: 'old',
    });
    // after refresh it should load updated forecast
    (api.api.latestForecast as any).mockResolvedValue({
      latest_actual_observation_date: '2026-12-14',
      forecast_origin_date: '2026-12-14',
      forecast_date: '2026-12-15',
      forecast_generated_at_ist: '2026-12-15T10:00:00+05:30',
      predicted_energy_consumption_mu: 261.92,
      unit: 'MU',
      model_name: 'Lasso',
      model_version_or_config: 'alpha=0.001',
      forecast_horizon: '1 day',
      data_availability_note: 'note',
      data_freshness_status: 'fresh',
      data_freshness_detail: 'new',
    });

    render(<App />);
    await waitFor(() => expect(screen.getByText('Telangana PowerIQ')).toBeInTheDocument());
    expect(screen.getAllByText(/2026-12-14/).length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole('button', { name: /Refresh/i }));

    await waitFor(() => {
      expect((api.api.refreshTgsldc as any)).toHaveBeenCalled();
    });
    await waitFor(() => {
      expect(screen.getAllByText(/2026-12-15/).length).toBeGreaterThan(0);
    });
  });
