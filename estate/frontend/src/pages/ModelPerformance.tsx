import {
  Alert,
  Box,
  Button,
  Chip,
  Container,
  Paper,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ApiError } from "../api/client";
import { useModelInfo } from "../api/hooks";
import { int, usd } from "../format";
import { palette } from "../theme";
import type { MetricSet } from "../types";

type MetricKey = keyof MetricSet;

const METRICS: Record<MetricKey, { label: string; hint: string; format: (v: number) => string }> = {
  mae: { label: "MAE", hint: "Average miss in dollars. Lower is better.", format: (v) => usd(v) },
  rmse: { label: "RMSE", hint: "Like MAE but punishes large misses more. Lower is better.", format: (v) => usd(v) },
  r2: { label: "R²", hint: "Share of price variation explained. Closer to 1 is better.", format: (v) => v.toFixed(3) },
  mape: { label: "MAPE", hint: "Average miss as a percent of the sale price. Lower is better.", format: (v) => `${v.toFixed(2)}%` },
};

const SHORT_NAMES: Record<string, string> = {
  RandomForestRegressor: "Random Forest",
  XGBoostRegressor: "XGBoost",
  LGBMRegressor: "LightGBM",
};
const shortName = (name: string) => SHORT_NAMES[name] ?? name;

export default function ModelPerformance() {
  const { data, isLoading, error, refetch, isFetching } = useModelInfo();
  const [metric, setMetric] = useState<MetricKey>("mae");

  const comparisonData = useMemo(
    () => data?.comparison.map((m) => ({ name: shortName(m.model), value: m[metric], selected: m.is_selected })) ?? [],
    [data, metric],
  );
  const importanceData = useMemo(
    () => data?.feature_importances.map((f) => ({ label: f.label, pct: +(f.importance * 100).toFixed(2) })) ?? [],
    [data],
  );

  if (error) {
    const message = error instanceof ApiError ? error.message : "Couldn't load model details.";
    return (
      <Container maxWidth="md" disableGutters sx={{ py: 6, px: "5vw" }}>
        <Alert severity="error" action={<Button color="inherit" size="small" onClick={() => refetch()} disabled={isFetching}>Retry</Button>}>
          {message}
        </Alert>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg" disableGutters sx={{ py: { xs: 4, md: 6 }, px: "5vw", maxWidth: "1100px !important" }}>
      <Typography variant="h3" component="h1" gutterBottom sx={{ maxWidth: 880, textAlign: "left" }}>
        Model{" "}
        <Box component="b" sx={{ fontWeight: 800 }}>
          performance
        </Box>
      </Typography>
      <Typography color="text.secondary" sx={{ maxWidth: 720, mb: 4, textAlign: "left" }}>
        Three models were trained on the same data and scored on homes held out from training. Every number on this page comes
        from that run.
      </Typography>

      {isLoading || !data ? (
        <Stack spacing={3}>
          <Skeleton variant="rounded" height={120} />
          <Skeleton variant="rounded" height={360} />
          <Skeleton variant="rounded" height={420} />
        </Stack>
      ) : (
        <Stack spacing={4}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 2 }}>
              <Typography variant="h6">Active model: {shortName(data.model_name)}</Typography>
              <Chip size="small" variant="outlined" label="In use" />
            </Stack>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={{ xs: 2, sm: 5 }}>
              {(Object.keys(METRICS) as MetricKey[]).map((k) => (
                <Box key={k}>
                  <Typography variant="body2" color="text.secondary">
                    {METRICS[k].label} on held-out homes
                  </Typography>
                  <Typography variant="h5">{METRICS[k].format(data.metrics[k])}</Typography>
                </Box>
              ))}
            </Stack>
            <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 2 }}>
              Trained on {int(data.n_train)} homes, tested on {int(data.n_test)}. Prices were modeled on a log scale and converted
              back to dollars. Chosen by {data.selection_criterion} ({data.cv_folds}-fold). Trained {new Date(data.trained_at).toLocaleDateString()}.
            </Typography>
          </Paper>

          <Paper variant="outlined" sx={{ p: 3 }}>
            <Stack direction={{ xs: "column", md: "row" }} justifyContent="space-between" spacing={2} sx={{ mb: 2 }}>
              <Box>
                <Typography variant="h6">Model comparison</Typography>
                <Typography variant="body2" color="text.secondary">{METRICS[metric].hint}</Typography>
              </Box>
              <ToggleButtonGroup
                exclusive
                size="small"
                value={metric}
                onChange={(_, v: MetricKey | null) => v && setMetric(v)}
                aria-label="Metric to chart"
              >
                {(Object.keys(METRICS) as MetricKey[]).map((k) => (
                  <ToggleButton key={k} value={k}>{METRICS[k].label}</ToggleButton>
                ))}
              </ToggleButtonGroup>
            </Stack>
            <Box sx={{ height: 300 }} role="img" aria-label={`Bar chart comparing ${METRICS[metric].label} across the three models`}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonData} margin={{ top: 24, right: 16, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={palette.line} />
                  <XAxis dataKey="name" tick={{ fill: palette.text }} stroke={palette.line} />
                  <YAxis
                    tick={{ fill: palette.muted }}
                    stroke={palette.line}
                    tickFormatter={(v: number) => (metric === "r2" ? v.toFixed(2) : metric === "mape" ? `${v}%` : `$${Math.round(v / 1000)}k`)}
                    domain={metric === "r2" ? [0.5, 1] : [0, "auto"]}
                  />
                  <Tooltip
                    cursor={{ fill: "rgba(236,232,223,.06)" }}
                    contentStyle={{ background: "rgba(5,6,10,.92)", border: `1px solid ${palette.line}`, borderRadius: 8 }}
                    labelStyle={{ color: palette.text }}
                    itemStyle={{ color: palette.text }}
                    formatter={(v: number) => [METRICS[metric].format(v), METRICS[metric].label]}
                  />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={96} activeBar={false}>
                    {comparisonData.map((d) => (
                      <Cell key={d.name} fill={d.selected ? palette.ink : "rgba(236,232,223,.28)"} />
                    ))}
                    <LabelList dataKey="value" position="top" formatter={(v: number) => METRICS[metric].format(v)} style={{ fill: palette.text, fontSize: 12 }} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Box>
            <Typography variant="caption" color="text.secondary">Dark bar = model in use. Held-out test split.</Typography>

            <TableContainer sx={{ mt: 3 }}>
              <Table size="small" aria-label="All metrics by model">
                <TableHead>
                  <TableRow>
                    <TableCell>Model</TableCell>
                    <TableCell align="right">MAE</TableCell>
                    <TableCell align="right">RMSE</TableCell>
                    <TableCell align="right">R²</TableCell>
                    <TableCell align="right">MAPE</TableCell>
                    <TableCell align="right">CV RMSE</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.comparison.map((m) => (
                    <TableRow key={m.model} selected={m.is_selected}>
                      <TableCell sx={{ fontWeight: m.is_selected ? 700 : 400 }}>{shortName(m.model)}</TableCell>
                      <TableCell align="right">{METRICS.mae.format(m.mae)}</TableCell>
                      <TableCell align="right">{METRICS.rmse.format(m.rmse)}</TableCell>
                      <TableCell align="right">{METRICS.r2.format(m.r2)}</TableCell>
                      <TableCell align="right">{METRICS.mape.format(m.mape)}</TableCell>
                      <TableCell align="right">{usd(m.cv.rmse)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
            <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 1 }}>
              MAE, RMSE, R² and MAPE are from the test split. CV RMSE is the {data.cv_folds}-fold average on training data and decided which
              model is used. With about {int(data.n_test)} test homes, small gaps between models are within noise.
            </Typography>
          </Paper>

          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6">What drives the price</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Top 10 features by share of the model&apos;s total importance. These show what the model relies on, not cause and effect.
            </Typography>
            <Box sx={{ height: 420 }} role="img" aria-label="Horizontal bar chart of the ten most important features">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={importanceData} layout="vertical" margin={{ top: 4, right: 48, left: 8, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke={palette.line} />
                  <XAxis type="number" tickFormatter={(v: number) => `${v}%`} tick={{ fill: palette.muted }} stroke={palette.line} />
                  <YAxis type="category" dataKey="label" width={210} tick={{ fill: palette.text, fontSize: 12 }} stroke={palette.line} interval={0} />
                  <Tooltip
                    cursor={{ fill: "rgba(236,232,223,.06)" }}
                    contentStyle={{ background: "rgba(5,6,10,.92)", border: `1px solid ${palette.line}`, borderRadius: 8 }}
                    labelStyle={{ color: palette.text }}
                    itemStyle={{ color: palette.text }}
                    formatter={(v: number) => [`${v}%`, "Importance"]}
                  />
                  <Bar dataKey="pct" fill={palette.ink} radius={[0, 4, 4, 0]} activeBar={false}>
                    <LabelList dataKey="pct" position="right" formatter={(v: number) => `${v}%`} style={{ fill: palette.text, fontSize: 12 }} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Box>
          </Paper>
        </Stack>
      )}
    </Container>
  );
}
