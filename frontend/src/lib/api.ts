export interface HealthResponse {
  status: string;
  model_loaded: boolean;
  model_name: string | null;
  target_metric: string;
  target_unit: string;
}

export interface LatestForecastResponse {
  latest_actual_observation_date: string;
  forecast_origin_date: string;
  forecast_date: string;
  forecast_generated_at_ist: string;
  predicted_energy_consumption_mu: number;
  unit: string;
  model_name: string;
  model_version_or_config: string;
  forecast_horizon: string;
  data_availability_note: string;
  data_freshness_status: 'fresh' | 'delayed' | 'unavailable' | string;
  data_freshness_detail: string;
}

export interface ModelInfoResponse {
  model_family: string;
  algorithm: string;
  selected_alpha: number | null;
  target_metric: string;
  target_unit: string;
  training_date_range: Record<string, unknown>;
  feature_count: number;
  forecast_horizon: string;
  evaluation_metrics_note: string;
}

export interface DailyObs {
  date: string;
  energy_met: number;
  unit: string;
}

export interface DailyResponse {
  observations: DailyObs[];
  requested_start: string;
  requested_end: string;
  first_available_date: string | null;
  last_available_date: string | null;
  count: number;
  missing_dates_in_range: string[];
}

export interface MonthlyItem {
  month: string;
  total_energy_met: number | null;
  unit: string;
  observed_days: number;
  expected_days: number;
  coverage_percentage: number | null;
  is_complete: boolean;
}

export interface MonthlyResponse {
  months: MonthlyItem[];
  note: string;
}

export interface YearlyItem {
  year: number;
  total_energy_met: number | null;
  unit: string;
  observed_days: number;
  expected_days: number;
  coverage_percentage: number | null;
  is_complete: boolean;
}

export interface YearlyResponse {
  years: YearlyItem[];
  note: string;
}

export interface AvailabilityResponse {
  metric_name: string;
  unit: string;
  first_available_date: string | null;
  last_available_date: string | null;
  total_observation_count: number;
  distinct_observation_dates: number;
  missing_calendar_dates_in_range: string[];
  data_source_identifier: string;
}

export interface MonthlyForecastResponse {
  forecast_month: string;
  forecast_year: number;
  forecast_month_num: number;
  forecast_origin_date: string;
  latest_complete_historical_month: string;
  latest_actual_daily_observation_date: string | null;
  predicted_monthly_energy_consumption_mu: number;
  unit: string;
  model_name: string;
  model_configuration: string;
  forecast_horizon: string;
  forecast_generated_at_ist: string;
  data_coverage_note: string;
  partial_current_month_info: Record<string, unknown>;
  limitations: string[];
}

export interface DistrictConnectionProfileRow {
  source_district_name: string;
  normalized_district_slug: string | null;
  normalized_district_name: string | null;
  mapping_status: string;
  domestic_pct: number;
  agricultural_pct: number;
  industrial_other_pct: number;
  row_sum_pct: number;
  unit: string;
  is_merged_source_row: boolean;
  merged_districts: string[];
  merge_note: string | null;
  verification_status: string;
  verification_notes?: string;
}

export interface DistrictConnectionProfileResponse {
  reporting_year: string;
  metric: {
    name: string;
    label: string;
    definition: string;
    unit: string;
    value_semantics: string;
  };
  source: {
    publication: string;
    source_file: string;
    source_url: string;
    figure: string;
    pdf_page_printed: string;
    pdf_page_file: string;
  };
  verification: {
    status: string;
    report: string;
    caveat: string;
  };
  coverage: {
    source_row_count: number;
    official_districts_represented: number;
    merged_row_count: number;
    missing_separate_rows: { official_district_name: string; reason: string }[];
  };
  limitations: string[];
  rows: DistrictConnectionProfileRow[];
}

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text.slice(0, 200)}`);
  }
  return res.json() as Promise<T>;
}

export interface RefreshResponse {
  status: string;
  message: string;
  requested_from: string;
  requested_to: string;
  latest_energy_met_before: string | null;
  latest_energy_met_after: string | null;
  rows_parsed: number;
  accepted_inserts_attempted: number;
  missing_dates_in_source: string[];
  validation_issues?: unknown[];
  dry_run: boolean;
}

async function postJson<T>(url: string): Promise<T> {
  const res = await fetch(url, { method: 'POST' });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text.slice(0, 200)}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => fetchJson<HealthResponse>('/api/v1/forecast/health'),
  latestForecast: () => fetchJson<LatestForecastResponse>('/api/v1/forecast/latest'),
  modelInfo: () => fetchJson<ModelInfoResponse>('/api/v1/forecast/model'),
  refreshTgsldc: () => postJson<RefreshResponse>('/api/v1/forecast/refresh'),
  daily: (start?: string, end?: string) => {
    const params = new URLSearchParams();
    if (start) params.set('start_date', start);
    if (end) params.set('end_date', end);
    const qs = params.toString();
    return fetchJson<DailyResponse>(`/api/v1/analytics/energy/daily${qs ? `?${qs}` : ''}`);
  },
  monthly: (start?: string, end?: string) => {
    const params = new URLSearchParams();
    if (start) params.set('start_date', start);
    if (end) params.set('end_date', end);
    const qs = params.toString();
    return fetchJson<MonthlyResponse>(`/api/v1/analytics/energy/monthly${qs ? `?${qs}` : ''}`);
  },
  yearly: (start?: string, end?: string) => {
    const params = new URLSearchParams();
    if (start) params.set('start_date', start);
    if (end) params.set('end_date', end);
    const qs = params.toString();
    return fetchJson<YearlyResponse>(`/api/v1/analytics/energy/yearly${qs ? `?${qs}` : ''}`);
  },
  availability: () => fetchJson<AvailabilityResponse>('/api/v1/analytics/energy/availability'),
  monthlyForecast: () => fetchJson<MonthlyForecastResponse>('/api/v1/forecast/monthly'),
  districtConnectionProfile: (year = '2023-24') =>
    fetchJson<DistrictConnectionProfileResponse>(`/api/v1/analytics/districts/connection-profile?reporting_year=${encodeURIComponent(year)}`),
};
