import { Box } from "@mui/material";
import { BarChart } from "@mui/x-charts/BarChart";
import { num, units } from "../format";
import { t } from "../strings";
import { palette } from "../theme";
import type { RiskLevel, Summary } from "../types";
import ChartLegend from "./ChartLegend";
import { useReducedMotion } from "./useReducedMotion";

interface ProbabilityHistogramProps {
  summary: Summary;
  highRisk: number;
}

/** A bin takes the level of its middle, so the one holding the threshold gets a single colour. */
function binLevel(from: number, to: number, threshold: number, highRisk: number): RiskLevel {
  const middle = (from + to) / 2;
  if (middle >= highRisk) return "high";
  return middle >= threshold ? "medium" : "low";
}

const LEGEND = (["low", "medium", "high"] as RiskLevel[]).map((level) => ({ label: t.risk[level], color: palette.risk[level] }));

export default function ProbabilityHistogram({ summary, highRisk }: ProbabilityHistogramProps) {
  const reducedMotion = useReducedMotion();
  const bins = summary.probability_histogram;
  const labels = bins.map((b) => `${num(100 * b.from)}–${num(100 * b.to)} %`);
  const colors = bins.map((b) => palette.risk[binLevel(b.from, b.to, summary.threshold, highRisk)]);

  return (
    <Box>
      <ChartLegend items={LEGEND} />
      <BarChart
        skipAnimation={reducedMotion}
        height={320}
        xAxis={[
          {
            scaleType: "band",
            data: labels,
            colorMap: { type: "ordinal", values: labels, colors },
            tickLabelInterval: (_value, index) => index % 4 === 0,
          },
        ]}
        yAxis={[{ valueFormatter: (v: number) => units(v) }]}
        series={[{ data: bins.map((b) => b.customers), valueFormatter: (v) => (v === null ? "" : units(v)) }]}
        borderRadius={4}
        grid={{ horizontal: true }}
        margin={{ left: 56, right: 12, top: 8, bottom: 32 }}
        slotProps={{ legend: { hidden: true } }}
        sx={{
          "& .MuiChartsAxis-tickLabel": { fill: `${palette.muted} !important` },
          "& .MuiChartsGrid-line": { stroke: palette.line },
        }}
      />
    </Box>
  );
}
