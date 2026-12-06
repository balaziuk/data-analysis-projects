import { Box, Button, Paper, Skeleton, Stack, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { useMetrics, useSummary } from "../api/hooks";
import ErrorState from "../components/ErrorState";
import KpiCard from "../components/KpiCard";
import PageHeader from "../components/PageHeader";
import ProbabilityHistogram from "../components/ProbabilityHistogram";
import { share, units } from "../format";
import { t } from "../strings";

export default function Dashboard() {
  const summary = useSummary();
  const metrics = useMetrics();
  const data = summary.data;
  const highRisk = metrics.data?.high_risk;
  const error = summary.error ?? metrics.error;
  const loading = summary.isLoading || metrics.isLoading;

  if (error) {
    return (
      <ErrorState
        error={error}
        onRetry={() => {
          summary.refetch();
          metrics.refetch();
        }}
        retrying={summary.isFetching || metrics.isFetching}
      />
    );
  }

  return (
    <>
      <PageHeader
        title={t.dashboard.title}
        accent={t.dashboard.accent}
        subtitle={data ? t.dashboard.subtitle(data.customers) : <Skeleton width={420} />}
      />

      <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))", lg: "repeat(4, minmax(0, 1fr))" }, mb: 3 }}>
        <KpiCard
          label={t.dashboard.churnRate}
          loading={loading}
          value={data && share(data.churn_rate)}
          caption={t.dashboard.churnRateCaption}
        />
        <KpiCard
          label={t.dashboard.avgTenure}
          loading={loading}
          value={data && t.dashboard.avgTenureValue(data.avg_tenure)}
          caption={t.dashboard.avgTenureCaption}
        />
        <KpiCard
          label={t.dashboard.highRisk}
          loading={loading}
          value={data && units(data.risk_levels.high)}
          caption={data && highRisk !== undefined && t.dashboard.highRiskCaption(data.risk_levels.high / data.customers, highRisk)}
        />
        <KpiCard
          label={t.dashboard.loss}
          loading={loading}
          value={data && t.dashboard.lossValue(data.potential_monthly_loss)}
          caption={t.dashboard.lossCaption}
        />
      </Box>

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          {t.dashboard.chartTitle}
        </Typography>
        {data && highRisk !== undefined ? (
          <>
            <ProbabilityHistogram summary={data} highRisk={highRisk} />
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
              {t.dashboard.chartNote(data.threshold, highRisk)}
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              {t.dashboard.lossNote(data.high_risk_monthly_revenue)}
            </Typography>
          </>
        ) : (
          <Skeleton variant="rounded" height={320} />
        )}
      </Paper>

      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <Button component={RouterLink} to="/predict" variant="contained" size="large">
          {t.dashboard.openPredict}
        </Button>
        <Button component={RouterLink} to="/batch" variant="outlined" size="large">
          {t.dashboard.openBatch}
        </Button>
      </Stack>
    </>
  );
}
