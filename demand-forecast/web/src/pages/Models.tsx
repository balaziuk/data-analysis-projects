import { Box, Paper, Skeleton, ToggleButton, ToggleButtonGroup, Typography } from "@mui/material";
import { useMemo, useState } from "react";
import { useMetrics } from "../api/hooks";
import ErrorState from "../components/ErrorState";
import FamilyWapeTable from "../components/FamilyWapeTable";
import HorizonChart from "../components/HorizonChart";
import MetricsGrid from "../components/MetricsGrid";
import ModelComparisonChart, { type MetricKey } from "../components/ModelComparisonChart";
import PageHeader from "../components/PageHeader";
import { date } from "../format";
import { t } from "../strings";

const METRIC_KEYS: MetricKey[] = ["wape", "mae", "rmse"];

export default function Models() {
  const { data, error, refetch, isFetching } = useMetrics();
  const [metric, setMetric] = useState<MetricKey>("wape");

  const served = useMemo(() => (data?.models ?? []).filter((m) => m.served).sort((a, b) => a.wape - b.wape), [data]);

  if (error) return <ErrorState error={error} onRetry={() => refetch()} retrying={isFetching} />;

  const p = data?.protocol;
  return (
    <>
      <PageHeader
        title={t.models.title}
        accent={t.models.accent}
        subtitle={p ? t.models.subtitle(p.n_folds, p.horizon_days, date(p.test_start), date(p.test_end), p.n_series) : <Skeleton width={480} />}
      />

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3 }}>
        <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 2, mb: 1 }}>
          <Typography variant="h6">{t.models.chartTitle}</Typography>
          <ToggleButtonGroup exclusive size="small" value={metric} onChange={(_e, v: MetricKey | null) => v && setMetric(v)}>
            {METRIC_KEYS.map((k) => (
              <ToggleButton key={k} value={k} sx={{ px: 2 }}>
                {k.toUpperCase()}
              </ToggleButton>
            ))}
          </ToggleButtonGroup>
        </Box>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          {t.models.metricHints[metric]}
        </Typography>
        {data ? <ModelComparisonChart models={data.models} metric={metric} best={data.best_model} /> : <Skeleton variant="rounded" height={380} />}
        <Typography variant="body2" color="text.secondary">
          {t.models.note}
        </Typography>
      </Paper>

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          {t.models.gridTitle}
        </Typography>
        <Box sx={{ width: "100%", overflowX: "auto" }}>
          {data ? <MetricsGrid models={data.models} best={data.best_model} /> : <Skeleton variant="rounded" height={360} />}
        </Box>
      </Paper>

      <Box sx={{ display: "grid", gap: 3, gridTemplateColumns: { xs: "minmax(0, 1fr)", lg: "repeat(2, minmax(0, 1fr))" } }}>
        <Paper sx={{ p: { xs: 2, md: 3 }, minWidth: 0 }}>
          <Typography variant="h6" gutterBottom>
            {t.models.horizonTitle}
          </Typography>
          {data ? <HorizonChart models={served} /> : <Skeleton variant="rounded" height={300} />}
        </Paper>
        <Paper sx={{ p: { xs: 2, md: 3 }, minWidth: 0 }}>
          <Typography variant="h6" gutterBottom>
            {t.models.familyTitle}
          </Typography>
          {data ? <FamilyWapeTable models={served.slice(0, 4)} families={data.protocol.families} /> : <Skeleton variant="rounded" height={300} />}
        </Paper>
      </Box>
    </>
  );
}
