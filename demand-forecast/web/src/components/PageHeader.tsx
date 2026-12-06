import { Box, Typography } from "@mui/material";
import type { ReactNode } from "react";

interface PageHeaderProps {
  title: string;
  accent: string;
  subtitle?: ReactNode;
}

export default function PageHeader({ title, accent, subtitle }: PageHeaderProps) {
  return (
    <Box sx={{ mb: { xs: 3, md: 4 } }}>
      <Typography variant="h3" component="h1" gutterBottom>
        {title}{" "}
        <Box component="b" sx={{ fontWeight: 800 }}>
          {accent}
        </Box>
      </Typography>
      {subtitle && (
        <Typography color="text.secondary" sx={{ maxWidth: 760 }}>
          {subtitle}
        </Typography>
      )}
    </Box>
  );
}
