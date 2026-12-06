import { Paper, Skeleton, Stack, Typography } from "@mui/material";
import type { ReactNode } from "react";
import { signedPct } from "../format";
import { palette } from "../theme";

interface KpiDelta {
  value: number;
  label: string;
  /** For error metrics a decrease is good. */
  lowerIsBetter?: boolean;
}

interface KpiCardProps {
  label: string;
  value: ReactNode;
  caption?: ReactNode;
  deltas?: KpiDelta[];
  loading?: boolean;
}

export default function KpiCard({ label, value, caption, deltas = [], loading = false }: KpiCardProps) {
  return (
    <Paper sx={{ p: { xs: 2, md: 2.5 }, height: "100%" }}>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        {label}
      </Typography>
      {loading ? (
        <Skeleton variant="text" width="70%" sx={{ fontSize: 34 }} />
      ) : (
        <Typography sx={{ fontSize: { xs: 28, md: 32 }, fontWeight: 600, letterSpacing: "-0.02em", lineHeight: 1.15 }}>
          {value}
        </Typography>
      )}
      <Stack spacing={0.25} sx={{ mt: 1 }}>
        {deltas.map((d) => {
          const good = d.lowerIsBetter ? d.value < 0 : d.value > 0;
          return (
            <Typography key={d.label} variant="body2" color="text.secondary">
              <Typography component="span" variant="body2" sx={{ color: good ? palette.good : palette.bad, fontWeight: 600 }}>
                {loading ? "…" : signedPct(d.value)}
              </Typography>{" "}
              {d.label}
            </Typography>
          );
        })}
        {caption && (
          <Typography variant="body2" color="text.secondary">
            {caption}
          </Typography>
        )}
      </Stack>
    </Paper>
  );
}
