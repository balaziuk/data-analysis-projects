import { Box, Typography } from "@mui/material";
import { LineChart } from "@mui/x-charts/LineChart";
import { num } from "../format";
import { modelName, t } from "../strings";
import { palette } from "../theme";
import type { MetricsResponse } from "../types";
import ChartLegend from "./ChartLegend";
import { useReducedMotion } from "./useReducedMotion";

export type CurveKind = "roc" | "pr";

interface CurvesChartProps {
  metrics: MetricsResponse;
  kind: CurveKind;
}

// Fixed order, so a model keeps its colour on both curves.
const MODELS = ["logistic_regression", "random_forest", "xgboost", "lightgbm"];

export default function CurvesChart({ metrics, kind }: CurvesChartProps) {
  const reducedMotion = useReducedMotion();
  const first = metrics.curves[MODELS[0]];
  const x = kind === "roc" ? first.roc.fpr : first.pr.recall;
  const format = (value: number | null) => (value === null ? "" : num(value, 3));

  const lines = MODELS.map((model, i) => ({
    data: kind === "roc" ? metrics.curves[model].roc.tpr : metrics.curves[model].pr.precision,
    label: modelName(model),
    color: palette.series[i],
    showMark: false,
    curve: "linear" as const,
    valueFormatter: format,
  }));
  // The level of pure chance: the diagonal for ROC, the share of churners for PR.
  const reference = {
    data: kind === "roc" ? x : x.map(() => metrics.data.test_churn_rate),
    label: kind === "roc" ? t.models.random : t.models.baseRate,
    color: palette.faint,
    showMark: false,
    curve: "linear" as const,
    valueFormatter: format,
  };
  const series = [...lines, reference];

  return (
    <Box>
      <ChartLegend items={series.map((s) => ({ label: s.label, color: s.color }))} />
      {/* Named above the plot: a rotated axis label runs into the tick numbers. */}
      <Typography variant="caption" color="text.secondary" component="p" sx={{ mb: 0.5 }}>
        {kind === "roc" ? t.models.yRoc : t.models.yPr}
      </Typography>
      <LineChart
        skipAnimation={reducedMotion}
        height={340}
        xAxis={[
          {
            data: x,
            min: 0,
            max: 1,
            label: kind === "roc" ? t.models.xFpr : t.models.xRecall,
            valueFormatter: (value: number) => num(value, 2),
          },
        ]}
        yAxis={[{ min: 0, max: 1, valueFormatter: (value: number) => num(value, 1) }]}
        series={series}
        grid={{ horizontal: true, vertical: true }}
        margin={{ left: 40, right: 16, top: 8, bottom: 56 }}
        slotProps={{ legend: { hidden: true } }}
        sx={{
          "& .MuiChartsAxis-tickLabel": { fill: `${palette.muted} !important` },
          "& .MuiChartsAxis-label": { fill: `${palette.muted} !important` },
          "& .MuiChartsGrid-line": { stroke: palette.line },
        }}
      />
    </Box>
  );
}
