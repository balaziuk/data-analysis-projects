import { Box, Typography } from "@mui/material";
import { LineChart } from "@mui/x-charts/LineChart";
import { useMemo } from "react";
import { dateShort, units, weekday } from "../format";
import { t } from "../strings";
import { palette } from "../theme";
import type { ForecastPoint, HistoryPoint } from "../types";
import { buildForecastRows } from "./forecastChartData";
import { useReducedMotion } from "./useReducedMotion";

interface ForecastChartProps {
  history: HistoryPoint[];
  forecast: ForecastPoint[];
  historyDays: number;
  height?: number;
}

export default function ForecastChart({ history, forecast, historyDays, height = 360 }: ForecastChartProps) {
  const reducedMotion = useReducedMotion();
  const rows = useMemo(() => buildForecastRows(history, forecast, historyDays), [history, forecast, historyDays]);

  return (
    <Box
      sx={{
        width: "100%",
        // The band is two stacked areas: "lower" (invisible, 0..lower) and "band" (lower..upper).
        // Fills are set here because the chart derives its own area colours from the series colour.
        "& .MuiLineElement-series-lower, & .MuiLineElement-series-band": { display: "none" },
        "& .MuiAreaElement-series-lower": { fill: "transparent !important" },
        "& .MuiAreaElement-series-band": { fill: `${palette.band} !important` },
      }}
    >
      <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
        {t.forecast.yAxis}
      </Typography>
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
        yAxis={[{ valueFormatter: (v: number) => `${units(v)} шт`, min: 0, tickLabelStyle: { fontSize: 12 } }]}
        series={[
          {
            id: "lower",
            dataKey: "lower",
            stack: "band",
            area: true,
            showMark: false,
            color: palette.band,
            valueFormatter: () => null,
          },
          {
            id: "band",
            dataKey: "band",
            stack: "band",
            area: true,
            showMark: false,
            color: palette.band,
            label: t.forecast.interval,
            valueFormatter: (_v, { dataIndex }) => {
              const r = rows[dataIndex];
              return r.lower === null || r.band === null ? null : `${units(r.lower)} – ${units(r.lower + r.band)} шт`;
            },
          },
          {
            id: "actual",
            dataKey: "actual",
            label: t.forecast.actual,
            color: palette.ink,
            showMark: false,
            valueFormatter: (v) => (v === null ? null : `${units(v)} шт`),
          },
          {
            id: "yhat",
            dataKey: "yhat",
            label: t.forecast.forecast,
            color: palette.forecast,
            showMark: forecast.length <= 14,
            valueFormatter: (v) => (v === null ? null : `${units(v)} шт`),
          },
        ]}
        grid={{ horizontal: true }}
        margin={{ left: 84, right: 16, top: 36, bottom: 28 }}
        slotProps={{ legend: { position: { vertical: "top", horizontal: "left" }, padding: 0, labelStyle: { fontSize: 13, fill: palette.muted } } }}
        sx={{ "& .MuiChartsAxis-tickLabel": { fill: `${palette.muted} !important` }, "& .MuiChartsGrid-line": { stroke: palette.line } }}
      />
    </Box>
  );
}
