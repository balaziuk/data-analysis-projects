import { parseDate } from "../format";
import type { ForecastPoint, HistoryPoint } from "../types";

export interface ForecastChartRow {
  date: Date;
  actual: number | null;
  yhat: number | null;
  lower: number | null;
  /** upper - lower, stacked on top of ``lower`` to draw the interval band. */
  band: number | null;
}

/** Last ``historyDays`` of actuals followed by the forecast, on one shared daily axis. */
export function buildForecastRows(
  history: HistoryPoint[],
  forecast: ForecastPoint[],
  historyDays: number,
): ForecastChartRow[] {
  const past = history.slice(-historyDays).map((p) => ({
    date: parseDate(p.date),
    // Closed days and recording gaps are not demand: leave a gap instead of a fake zero.
    actual: p.is_closed || p.is_missing ? null : p.sales,
    yhat: null,
    lower: null,
    band: null,
  }));
  const ahead = forecast.map((p) => ({
    date: parseDate(p.date),
    actual: null,
    yhat: p.yhat,
    lower: p.lower,
    band: p.upper - p.lower,
  }));
  return [...past, ...ahead];
}

export interface ForecastTotals {
  total: number;
  perDay: number;
  lower: number;
  upper: number;
  /** Actual sales over the same number of days right before the forecast. */
  lastActual: number;
  plannedPromoDays: number;
}

export function forecastTotals(history: HistoryPoint[], forecast: ForecastPoint[]): ForecastTotals {
  const total = forecast.reduce((s, p) => s + p.yhat, 0);
  const recent = history.slice(-forecast.length);
  return {
    total,
    perDay: forecast.length ? total / forecast.length : 0,
    lower: forecast.reduce((s, p) => s + p.lower, 0),
    upper: forecast.reduce((s, p) => s + p.upper, 0),
    lastActual: recent.reduce((s, p) => s + (p.is_closed ? 0 : p.sales), 0),
    plannedPromoDays: forecast.filter((p) => p.promo_source === "plan").length,
  };
}
