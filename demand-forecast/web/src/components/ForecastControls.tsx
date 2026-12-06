import { Box, MenuItem, Slider, TextField, ToggleButton, ToggleButtonGroup, Typography } from "@mui/material";
import { pct } from "../format";
import { familyName, modelName, t } from "../strings";
import type { ModelMetrics, Store } from "../types";

export const HISTORY_WINDOWS = [56, 120, 365];
const HORIZON_MARKS = [1, 7, 14, 21, 28].map((value) => ({ value, label: String(value) }));

export interface ForecastSelection {
  store: number;
  family: string;
  horizon: number;
  model: string;
  historyDays: number;
}

interface ForecastControlsProps {
  value: ForecastSelection;
  onChange: (next: ForecastSelection) => void;
  stores: Store[];
  families: string[];
  models: ModelMetrics[];
  best: string;
}

export default function ForecastControls({ value, onChange, stores, families, models, best }: ForecastControlsProps) {
  const set = <K extends keyof ForecastSelection>(key: K, v: ForecastSelection[K]) => onChange({ ...value, [key]: v });

  return (
    <Box
      sx={{
        display: "grid",
        gap: 2.5,
        gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))", lg: "minmax(0, 1.1fr) minmax(0, 1fr) minmax(0, 1.3fr)" },
        alignItems: "start",
      }}
    >
      <TextField select label={t.forecast.store} value={value.store} onChange={(e) => set("store", Number(e.target.value))} fullWidth>
        {stores.map((s) => (
          <MenuItem key={s.store_nbr} value={s.store_nbr}>
            {t.storeLabel(s.store_nbr, s.city, s.type)}
          </MenuItem>
        ))}
      </TextField>

      <TextField select label={t.forecast.family} value={value.family} onChange={(e) => set("family", e.target.value)} fullWidth>
        {families.map((f) => (
          <MenuItem key={f} value={f}>
            {familyName(f)}{" "}
            <Typography component="span" variant="body2" color="text.secondary" sx={{ ml: 1 }}>
              {f}
            </Typography>
          </MenuItem>
        ))}
      </TextField>

      <TextField
        select
        label={t.forecast.model}
        value={value.model}
        onChange={(e) => set("model", e.target.value)}
        fullWidth
        sx={{ gridColumn: { sm: "1 / -1", lg: "auto" } }}
      >
        {models.map((m) => (
          <MenuItem key={m.model} value={m.model}>
            {modelName(m.model)}
            <Typography component="span" variant="body2" color="text.secondary" sx={{ ml: 1 }}>
              WAPE {pct(m.wape)}
              {m.model === best ? ` · ${t.forecast.best}` : ""}
            </Typography>
          </MenuItem>
        ))}
      </TextField>

      <Box sx={{ px: 1 }}>
        <Typography variant="body2" color="text.secondary" id="horizon-label">
          {t.forecast.horizon}: <b>{t.forecast.horizonDays(value.horizon)}</b>
        </Typography>
        <Slider
          aria-labelledby="horizon-label"
          value={value.horizon}
          min={1}
          max={28}
          step={1}
          marks={HORIZON_MARKS}
          valueLabelDisplay="auto"
          onChange={(_e, v) => set("horizon", v as number)}
        />
      </Box>

      <Box>
        <Typography variant="body2" color="text.secondary" gutterBottom>
          {t.forecast.historyWindow}
        </Typography>
        <ToggleButtonGroup
          exclusive
          size="small"
          value={value.historyDays}
          onChange={(_e, v: number | null) => v && set("historyDays", v)}
        >
          {HISTORY_WINDOWS.map((d) => (
            <ToggleButton key={d} value={d} sx={{ px: 2 }}>
              {t.forecast.days(d)}
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
      </Box>
    </Box>
  );
}
