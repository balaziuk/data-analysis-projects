import { useMediaQuery, useTheme } from "@mui/material";
import { BarChart } from "@mui/x-charts/BarChart";
import { useMemo } from "react";
import { num } from "../format";
import { chartFieldName } from "../strings";
import { palette } from "../theme";
import type { FeatureImportance } from "../types";
import { useReducedMotion } from "./useReducedMotion";

export type ImportanceKey = "shap" | "gain" | "permutation";

interface ImportanceChartProps {
  items: FeatureImportance[];
  metric: ImportanceKey;
}

export default function ImportanceChart({ items, metric }: ImportanceChartProps) {
  const reducedMotion = useReducedMotion();
  const narrow = useMediaQuery(useTheme().breakpoints.down("sm"));
  const sorted = useMemo(() => [...items].sort((a, b) => b[metric] - a[metric]), [items, metric]);

  return (
    <BarChart
      skipAnimation={reducedMotion}
      layout="horizontal"
      height={sorted.length * 28 + 44}
      yAxis={[{ scaleType: "band", data: sorted.map((item) => chartFieldName(item.feature)) }]}
      xAxis={[{ valueFormatter: (value: number) => num(value, 2) }]}
      series={[{ data: sorted.map((item) => item[metric]), color: palette.accent, valueFormatter: (value) => (value === null ? "" : num(value, 3)) }]}
      borderRadius={4}
      grid={{ vertical: true }}
      margin={{ left: narrow ? 150 : 190, right: 16, top: 8, bottom: 32 }}
      sx={{
        "& .MuiChartsAxis-tickLabel": { fill: `${palette.muted} !important` },
        "& .MuiChartsGrid-line": { stroke: palette.line },
      }}
    />
  );
}
