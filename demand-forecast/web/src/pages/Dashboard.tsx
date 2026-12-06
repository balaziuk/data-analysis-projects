import { Box, Button, Paper, Skeleton, Stack, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { useSummary } from "../api/hooks";
import ErrorState from "../components/ErrorState";
import KpiCard from "../components/KpiCard";
import PageHeader from "../components/PageHeader";
import SalesOverviewChart from "../components/SalesOverviewChart";
import { date, pct, unitsCompact } from "../format";
import { modelName, t } from "../strings";

export default function Dashboard() {
  const { data, isLoading, error, refetch, isFetching } = useSummary();

  if (error) return <ErrorState error={error} onRetry={() => refetch()} retrying={isFetching} />;

  const forecastVsLast = data ? 100 * (data.forecast_next_28 / data.sales_last_28 - 1) : 0;

  return (
    <>
      <PageHeader
        title={t.dashboard.title}
        accent={t.dashboard.accent}
        subtitle={data ? t.dashboard.subtitle(date(data.data_start), date(data.data_end), data.n_series) : <Skeleton width={420} />}
      />

      <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))", lg: "repeat(4, minmax(0, 1fr))" }, mb: 3 }}>
        <KpiCard
          label={t.dashboard.salesLast}
          loading={isLoading}
          value={data && unitsCompact(data.sales_last_28)}
          deltas={
            data
              ? [
                  { value: data.change_vs_prev_28, label: t.dashboard.vsPrev },
                  { value: data.change_vs_year_ago, label: t.dashboard.vsYear },
                ]
              : []
          }
        />
        <KpiCard
          label={t.dashboard.forecastNext}
          loading={isLoading}
          value={data && unitsCompact(data.forecast_next_28)}
          deltas={data ? [{ value: forecastVsLast, label: t.dashboard.forecastVsLast }] : []}
          caption={data && modelName(data.best_model)}
        />
        <KpiCard
          label={t.dashboard.accuracy}
          loading={isLoading}
          value={data && `WAPE ${pct(data.best_wape)}`}
          caption={data && t.dashboard.accuracyCaption(modelName(data.best_model), data.baseline_wape ? pct(data.baseline_wape) : "—")}
        />
        <KpiCard
          label={t.dashboard.series}
          loading={isLoading}
          value={data?.n_series}
          caption={data && t.dashboard.seriesCaption(data.n_stores, data.n_families)}
        />
      </Box>

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          {t.dashboard.chartTitle}
        </Typography>
        {data ? <SalesOverviewChart summary={data} /> : <Skeleton variant="rounded" height={320} />}
        {data && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            {t.dashboard.chartNote(modelName(data.best_model))}
          </Typography>
        )}
      </Paper>

      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <Button component={RouterLink} to="/forecast" variant="contained" size="large">
          {t.dashboard.openForecast}
        </Button>
        <Button component={RouterLink} to="/models" variant="outlined" size="large">
          {t.dashboard.openModels}
        </Button>
      </Stack>
    </>
  );
}
