import { Box, Typography } from "@mui/material";

interface ChartLegendProps {
  items: { label: string; color: string }[];
}

/** HTML legend: the in-chart one wraps over the marks when names are long. */
export default function ChartLegend({ items }: ChartLegendProps) {
  return (
    <Box sx={{ display: "flex", flexWrap: "wrap", columnGap: 2, rowGap: 0.75, mb: 1.5 }}>
      {items.map((item) => (
        <Box key={item.label} sx={{ display: "flex", alignItems: "center", gap: 0.75, minWidth: 0 }}>
          <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: item.color, flex: "0 0 auto" }} />
          <Typography variant="body2" color="text.secondary">
            {item.label}
          </Typography>
        </Box>
      ))}
    </Box>
  );
}
