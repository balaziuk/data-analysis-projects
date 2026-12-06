import { Chip } from "@mui/material";
import { t } from "../strings";
import { palette } from "../theme";
import type { RiskLevel } from "../types";

interface RiskChipProps {
  level: RiskLevel;
  size?: "small" | "medium";
}

/** Risk is never shown by colour alone: the chip always carries the word. */
export default function RiskChip({ level, size = "small" }: RiskChipProps) {
  return (
    <Chip
      label={t.risk[level]}
      size={size}
      variant="outlined"
      sx={{ borderColor: palette.risk[level], borderWidth: 2, fontWeight: 600 }}
    />
  );
}
