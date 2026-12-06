import { useMediaQuery, useTheme } from "@mui/material";
import { BarChart } from "@mui/x-charts/BarChart";
import { useMemo } from "react";
import { pct, units } from "../format";
import { modelName } from "../strings";
import { palette } from "../theme";
import type { ModelMetrics } from "../types";
import { useReducedMotion } from "./useReducedMotion";

export type MetricKey = "wape" | "mae" | "rmse";

interface ModelComparisonChartProps {
  models: ModelMetrics[];
  metric: MetricKey;
  best: string;
}

const format = (metric: MetricKey, v: number) => (metric === "wape" ? pct(v) : units(v));

export default function ModelComparisonChart({ models, metric, best }: ModelComparisonChartProps) {
  const reducedMotion = useReducedMotion();
  const narrow = useMediaQuery(useTheme().breakpoints.down("sm"));
  const sorted = useMemo(() => [...models].sort((a, b) => a[metric] - b[metric]), [models, metric]);
  // Full names do not fit next to the bars on a phone; the model ids are short enough.
  const labels = sorted.map((m) => (narrow ? m.model : modelName(m.model)));
  // Best model in the accent colour, baselines muted, the rest neutral blue-grey.
  const colors = sorted.map((m) => (m.model === best ? palette.forecast : m.kind === "baseline" ? palette.faint : palette.series[2]));

  return (
    <BarChart
      skipAnimation={reducedMotion}
      layout="horizontal"
      height={Math.max(260, sorted.length * 34 + 40)}
      yAxis={[{ scaleType: "band", data: labels, colorMap: { type: "ordinal", values: labels, colors } }]}
      xAxis={[{ valueFormatter: (v: number) => format(metric, v), min: 0 }]}
      series={[{ data: sorted.map((m) => m[metric]), valueFormatter: (v) => (v === null ? "" : format(metric, v)) }]}
      barLabel={(item) => format(metric, item.value ?? 0)}
      borderRadius={4}
      grid={{ vertical: true }}
      margin={{ left: narrow ? 140 : 250, right: 16, top: 8, bottom: 32 }}
      sx={{
        "& .MuiChartsAxis-tickLabel": { fill: `${palette.muted} !important` },
        "& .MuiChartsGrid-line": { stroke: palette.line },
        "& .MuiBarLabel-root": { fill: `${palette.ink} !important`, fontSize: 12, fontWeight: 600 },
      }}
    />
  );
}
