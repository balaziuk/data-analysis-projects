import { Box, Typography } from "@mui/material";
import { LineChart } from "@mui/x-charts/LineChart";
import { pct } from "../format";
import { modelName } from "../strings";
import { palette } from "../theme";
import type { ModelMetrics } from "../types";
import { useReducedMotion } from "./useReducedMotion";

const BUCKETS = ["1-7", "8-14", "15-21", "22-28"];

interface HorizonChartProps {
  /** At most 8 models; colours follow the fixed categorical order. */
  models: ModelMetrics[];
  height?: number;
}

export default function HorizonChart({ models, height = 280 }: HorizonChartProps) {
  const reducedMotion = useReducedMotion();
  return (
    <Box>
      {/* HTML legend: the in-chart one wraps over the lines when names are long. */}
      <Box sx={{ display: "flex", flexWrap: "wrap", columnGap: 2, rowGap: 0.75, mb: 1.5 }}>
        {models.map((m, i) => (
          <Box key={m.model} sx={{ display: "flex", alignItems: "center", gap: 0.75, minWidth: 0 }}>
            <Box
              sx={{
                width: 10,
                height: 10,
                borderRadius: "50%",
                bgcolor: palette.series[i % palette.series.length],
                flex: "0 0 auto",
              }}
            />
            <Typography variant="body2" color="text.secondary">
              {modelName(m.model)}
            </Typography>
          </Box>
        ))}
      </Box>
      <LineChart
        skipAnimation={reducedMotion}
        height={height}
        xAxis={[{ scaleType: "point", data: BUCKETS.map((b) => `${b} дн.`) }]}
        yAxis={[{ valueFormatter: (v: number) => pct(v, 0) }]}
        series={models.map((m, i) => ({
          data: BUCKETS.map((b) => m.by_horizon[b]),
          label: modelName(m.model),
          color: palette.series[i % palette.series.length],
          showMark: false,
          valueFormatter: (v: number | null) => (v === null ? "" : pct(v)),
        }))}
        grid={{ horizontal: true }}
        margin={{ left: 56, right: 28, top: 8, bottom: 28 }}
        slotProps={{ legend: { hidden: true } }}
        sx={{ "& .MuiChartsAxis-tickLabel": { fill: `${palette.muted} !important` }, "& .MuiChartsGrid-line": { stroke: palette.line } }}
      />
    </Box>
  );
}
