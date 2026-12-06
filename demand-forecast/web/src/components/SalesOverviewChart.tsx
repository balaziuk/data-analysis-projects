import { LineChart } from "@mui/x-charts/LineChart";
import { useMemo } from "react";
import { dateShort, parseDate, unitsCompact, weekday } from "../format";
import { t } from "../strings";
import { palette } from "../theme";
import type { Summary } from "../types";
import { useReducedMotion } from "./useReducedMotion";

interface SalesOverviewChartProps {
  summary: Summary;
  height?: number;
}

export default function SalesOverviewChart({ summary, height = 320 }: SalesOverviewChartProps) {
  const reducedMotion = useReducedMotion();
  const rows = useMemo(
    () => [
      ...summary.daily.map((d) => ({ date: parseDate(d.date), actual: d.sales, yhat: null })),
      ...summary.forecast_daily.map((d) => ({ date: parseDate(d.date), actual: null, yhat: d.yhat })),
    ],
    [summary],
  );

  return (
    <LineChart
      skipAnimation={reducedMotion}
      height={height}
      dataset={rows as unknown as Record<string, Date | number | null>[]}
      xAxis={[
        {
          dataKey: "date",
          scaleType: "time",
          valueFormatter: (d: Date, ctx) => (ctx.location === "tooltip" ? `${weekday(d)}, ${dateShort(d)}` : dateShort(d)),
        },
      ]}
      yAxis={[{ valueFormatter: (v: number) => unitsCompact(v), min: 0 }]}
      series={[
        { dataKey: "actual", label: t.dashboard.chartActual, color: palette.ink, showMark: false,
          valueFormatter: (v) => (v === null ? null : unitsCompact(v)) },
        { dataKey: "yhat", label: t.dashboard.chartForecast, color: palette.forecast, showMark: false,
          valueFormatter: (v) => (v === null ? null : unitsCompact(v)) },
      ]}
      grid={{ horizontal: true }}
      margin={{ left: 56, right: 16, top: 48, bottom: 32 }}
      slotProps={{ legend: { position: { vertical: "top", horizontal: "left" }, padding: 0, labelStyle: { fontSize: 13, fill: palette.muted } } }}
      sx={{ "& .MuiChartsAxis-tickLabel": { fill: `${palette.muted} !important` }, "& .MuiChartsGrid-line": { stroke: palette.line } }}
    />
  );
}
