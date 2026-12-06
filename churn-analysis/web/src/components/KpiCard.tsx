import { Paper, Skeleton, Typography } from "@mui/material";
import type { ReactNode } from "react";

interface KpiCardProps {
  label: string;
  value: ReactNode;
  caption?: ReactNode;
  loading?: boolean;
}

export default function KpiCard({ label, value, caption, loading = false }: KpiCardProps) {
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
      {caption && (
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          {caption}
        </Typography>
      )}
    </Paper>
  );
}
