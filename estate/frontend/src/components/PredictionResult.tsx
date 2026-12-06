import { Box, Button, Paper, Skeleton, Stack, Typography } from "@mui/material";
import { useEffect, useRef, useState } from "react";
import { Link as RouterLink } from "react-router-dom";
import { useModelInfo } from "../api/hooks";
import { usd, usdCompact } from "../format";
import type { PredictionResponse } from "../types";

interface PredictionResultProps {
  result: PredictionResponse;
  updating?: boolean;
}

/** Rough band around the point estimate (±10%), shown as compact dollars. */
function priceBand(price: number) {
  return `${usdCompact(price * 0.9)} to ${usdCompact(price * 1.1)}`;
}

function useAnimatedNumber(target: number, duration = 350) {
  const [value, setValue] = useState(target);
  const valueRef = useRef(target);

  useEffect(() => {
    const from = valueRef.current;
    if (from === target) return;
    const start = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - (1 - t) ** 2;
      const next = from + (target - from) * eased;
      valueRef.current = next;
      setValue(next);
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);

  return value;
}

export default function PredictionResult({ result, updating = false }: PredictionResultProps) {
  const { data: info, isLoading } = useModelInfo();
  const animated = useAnimatedNumber(result.predicted_price);

  return (
    <Paper
      variant="outlined"
      sx={{
        overflow: "hidden",
        borderColor: "rgba(236,232,223,.28)",
        bgcolor: "rgba(5,6,10,.55)",
        backdropFilter: "blur(22px)",
        WebkitBackdropFilter: "blur(22px)",
      }}
      aria-live="polite"
    >
      <Box
        sx={{
          bgcolor: "rgba(236,232,223,.06)",
          color: "text.primary",
          px: 3,
          py: 3,
          borderBottom: "1px solid",
          borderColor: "divider",
          opacity: updating ? 0.72 : 1,
          transition: "opacity 0.2s",
        }}
      >
        <Typography variant="body2" color="text.secondary">
          Estimated sale price
        </Typography>
        <Typography
          variant="h2"
          component="p"
          sx={{ fontSize: { xs: "2.6rem", md: "3.2rem" }, lineHeight: 1.1, mt: 0.5, letterSpacing: "-0.04em" }}
        >
          {usd(animated)}
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          {priceBand(result.predicted_price)}
        </Typography>
      </Box>

      <Stack spacing={2} sx={{ p: 3 }}>
        <Box>
          {isLoading && <Skeleton variant="text" width="90%" height={40} />}
          {info && (
            <Typography variant="body2" color="text.secondary">
              On held-out homes, estimates missed by about {usd(info.metrics.mae)} on average (
              {info.metrics.mape.toFixed(1)}%).
            </Typography>
          )}
          {!isLoading && !info && (
            <Typography variant="body2" color="text.secondary">
              Accuracy figures are unavailable right now.
            </Typography>
          )}
        </Box>

        <Button component={RouterLink} to="/performance" variant="outlined" size="small" sx={{ alignSelf: "flex-start" }}>
          See model performance
        </Button>
      </Stack>
    </Paper>
  );
}
