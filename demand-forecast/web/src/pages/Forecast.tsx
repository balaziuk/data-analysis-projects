import { Box, LinearProgress, Paper, Skeleton, Typography } from "@mui/material";
import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { useFamilies, useForecast, useHistory, useMetrics, useStores } from "../api/hooks";
import ErrorState from "../components/ErrorState";
import ForecastChart from "../components/ForecastChart";
import { forecastTotals } from "../components/forecastChartData";
import ForecastControls, { HISTORY_WINDOWS, type ForecastSelection } from "../components/ForecastControls";
import ForecastTable from "../components/ForecastTable";
import KpiCard from "../components/KpiCard";
import PageHeader from "../components/PageHeader";
import { pct, units } from "../format";
import { familyName, t } from "../strings";

const DEFAULTS = { store: 44, family: "GROCERY I", horizon: 28, historyDays: 120 };

/** Selection lives in the URL so a forecast can be shared or reloaded. */
function useSelection(best: string | undefined): [ForecastSelection, (s: ForecastSelection) => void] {
  const [params, setParams] = useSearchParams();
  const num = (key: string, fallback: number) => {
    const v = Number(params.get(key));
    return Number.isFinite(v) && v > 0 ? v : fallback;
  };
  const days = num("days", DEFAULTS.historyDays);
  const selection: ForecastSelection = {
    store: num("store", DEFAULTS.store),
    family: params.get("family") ?? DEFAULTS.family,
    horizon: Math.min(28, num("h", DEFAULTS.horizon)),
    model: params.get("model") ?? best ?? "",
    historyDays: HISTORY_WINDOWS.includes(days) ? days : DEFAULTS.historyDays,
  };
  const update = (s: ForecastSelection) =>
    setParams(
      { store: String(s.store), family: s.family, h: String(s.horizon), model: s.model, days: String(s.historyDays) },
      { replace: true },
    );
  return [selection, update];
}

export default function Forecast() {
  const stores = useStores();
  const families = useFamilies();
  const metrics = useMetrics();
  const best = metrics.data?.best_model;
  const [selection, setSelection] = useSelection(best);

  const served = useMemo(
    () => (metrics.data?.models ?? []).filter((m) => m.served).sort((a, b) => a.wape - b.wape),
    [metrics.data],
  );
  const history = useHistory(selection.store, selection.family);
  const forecast = useForecast(
    selection.model
      ? { store: selection.store, family: selection.family, horizon: selection.horizon, model: selection.model }
      : null,
  );

  const totals = useMemo(
    () => (history.data && forecast.data ? forecastTotals(history.data.points, forecast.data.points) : null),
    [history.data, forecast.data],
  );
  const modelMetrics = served.find((m) => m.model === selection.model);
  const error = stores.error ?? families.error ?? metrics.error ?? history.error ?? forecast.error;

  return (
    <>
      <PageHeader title={t.forecast.title} accent={t.forecast.accent} subtitle={t.forecast.subtitle} />

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3 }}>
        {stores.data && families.data && best ? (
          <ForecastControls
            value={selection}
            onChange={setSelection}
            stores={stores.data}
            families={families.data}
            models={served}
            best={best}
          />
        ) : (
          <Skeleton variant="rounded" height={120} />
        )}
      </Paper>

      {error && (
        <Box sx={{ mb: 3 }}>
          <ErrorState error={error} onRetry={() => { history.refetch(); forecast.refetch(); }} />
        </Box>
      )}

      <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))", lg: "repeat(4, minmax(0, 1fr))" }, mb: 3 }}>
        <KpiCard
          label={t.forecast.total}
          loading={!totals}
          value={totals && units(totals.total)}
          deltas={totals ? [{ value: 100 * (totals.total / totals.lastActual - 1), label: t.forecast.lastPeriod(selection.horizon) }] : []}
          caption={totals && `${t.forecast.interval}: ${units(totals.lower)} – ${units(totals.upper)}`}
        />
        <KpiCard label={t.forecast.perDay} loading={!totals} value={totals && units(totals.perDay)} caption={familyName(selection.family)} />
        <KpiCard
          label={t.forecast.expectedError}
          loading={!modelMetrics}
          value={modelMetrics && pct(modelMetrics.by_family[selection.family])}
          caption={t.forecast.expectedErrorCaption}
        />
        <KpiCard
          label={t.forecast.promo}
          loading={!totals}
          value={totals && `${totals.plannedPromoDays} / ${forecast.data?.points.length}`}
          caption={totals && forecast.data && t.forecast.promoPlan(totals.plannedPromoDays, forecast.data.points.length)}
        />
      </Box>

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3, position: "relative" }}>
        {(history.isFetching || forecast.isFetching) && (
          <LinearProgress sx={{ position: "absolute", top: 0, left: 0, right: 0, borderRadius: "12px 12px 0 0" }} />
        )}
        {history.data && forecast.data ? (
          <ForecastChart history={history.data.points} forecast={forecast.data.points} historyDays={selection.historyDays} />
        ) : (
          <Skeleton variant="rounded" height={360} />
        )}
      </Paper>

      <Paper sx={{ p: { xs: 2, md: 3 } }}>
        <Typography variant="h6" gutterBottom>
          {t.forecast.tableTitle}
        </Typography>
        {forecast.data ? <ForecastTable points={forecast.data.points} /> : <Skeleton variant="rounded" height={240} />}
      </Paper>
    </>
  );
}
