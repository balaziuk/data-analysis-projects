import { zodResolver } from "@hookform/resolvers/zod";
import {
  Box,
  Button,
  CircularProgress,
  FormControlLabel,
  InputAdornment,
  MenuItem,
  Paper,
  Slider,
  Stack,
  Switch,
  TextField,
  Typography,
} from "@mui/material";
import Grid from "@mui/material/Grid2";
import { useEffect, type ReactNode } from "react";
import { Controller, useForm, type FieldError, type UseFormRegister } from "react-hook-form";
import {
  DEFAULT_VALUES,
  KITCHEN_OPTIONS,
  NEIGHBORHOODS,
  propertySchema,
  ratingCaption,
  type PropertyFormValues,
} from "./propertySchema";

type NumericKey = {
  [K in keyof PropertyFormValues]: PropertyFormValues[K] extends number ? K : never;
}[keyof PropertyFormValues];

const fieldLabelSx = {
  mb: 1.25,
  fontWeight: 500,
  color: "text.secondary",
} as const;

function FieldLabel({ children, htmlFor }: { children: ReactNode; htmlFor?: string }) {
  return (
    <Typography component="label" htmlFor={htmlFor} variant="body2" sx={fieldLabelSx} display="block">
      {children}
    </Typography>
  );
}

interface NumberFieldProps {
  name: NumericKey;
  label: string;
  register: UseFormRegister<PropertyFormValues>;
  error?: FieldError;
  unit?: string;
  helper?: string;
}

function NumberField({ name, label, register, error, unit, helper }: NumberFieldProps) {
  const { ref, ...field } = register(name, { valueAsNumber: true });
  const id = `field-${name}`;
  return (
    <Box>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <TextField
        {...field}
        id={id}
        inputRef={ref}
        type="number"
        fullWidth
        error={!!error}
        helperText={error?.message ?? helper ?? undefined}
        FormHelperTextProps={{ sx: { mx: 0, mt: 0.75 } }}
        slotProps={{
          input: {
            endAdornment: unit ? <InputAdornment position="end">{unit}</InputAdornment> : undefined,
          },
          htmlInput: { inputMode: "numeric" },
        }}
      />
    </Box>
  );
}

function SelectField({
  label,
  value,
  onChange,
  error,
  children,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  error?: string;
  children: ReactNode;
}) {
  return (
    <Box>
      <FieldLabel>{label}</FieldLabel>
      <TextField
        select
        fullWidth
        value={value}
        onChange={(e) => onChange(e.target.value)}
        error={!!error}
        helperText={error}
        FormHelperTextProps={{ sx: { mx: 0, mt: 0.75 } }}
      >
        {children}
      </TextField>
    </Box>
  );
}

const COUNT_OPTIONS = [0, 1, 2, 3] as const;

function CountPicker({
  label,
  value,
  onChange,
  error,
}: {
  label: string;
  value: number;
  onChange: (n: number) => void;
  error?: string;
}) {
  const selected = value >= 3 ? 3 : value;
  return (
    <Box>
      <FieldLabel>{label}</FieldLabel>
      <Box
        role="group"
        aria-label={label}
        sx={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          border: "1px solid rgba(236,232,223,.42)",
          borderRadius: 2,
          overflow: "hidden",
          bgcolor: "rgba(5,6,10,.28)",
        }}
      >
        {COUNT_OPTIONS.map((n, i) => {
          const active = selected === n;
          return (
            <Box
              key={n}
              component="button"
              type="button"
              aria-pressed={active}
              onClick={() => onChange(n)}
              sx={{
                appearance: "none",
                border: 0,
                borderRight: i < COUNT_OPTIONS.length - 1 ? "1px solid rgba(236,232,223,.22)" : 0,
                m: 0,
                py: 1.35,
                px: 0.5,
                cursor: "pointer",
                fontFamily: "inherit",
                fontSize: 15,
                fontWeight: active ? 700 : 500,
                color: active ? "#05060a" : "text.primary",
                bgcolor: active ? "#ece8df" : "transparent",
                transition: "background-color 0.2s, color 0.2s",
                "&:hover": { bgcolor: active ? "#ece8df" : "rgba(236,232,223,.08)" },
                "&:focus-visible": { outline: "2px solid #ece8df", outlineOffset: -2, zIndex: 1 },
              }}
            >
              {n === 3 ? "3+" : n}
            </Box>
          );
        })}
      </Box>
      {error ? (
        <Typography variant="caption" color="error" sx={{ display: "block", mt: 0.75 }}>
          {error}
        </Typography>
      ) : null}
    </Box>
  );
}

function RatingSlider({
  label,
  value,
  min,
  max,
  onChange,
  error,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  onChange: (n: number) => void;
  error?: string;
}) {
  return (
    <Box sx={{ py: 0.25 }}>
      <Stack direction="row" justifyContent="space-between" alignItems="baseline" spacing={2} sx={{ mb: 1.5 }}>
        <Typography variant="body2" sx={{ ...fieldLabelSx, mb: 0, flexShrink: 0 }}>
          {label}
        </Typography>
        <Typography
          variant="body2"
          fontWeight={700}
          sx={{ letterSpacing: "-0.02em", whiteSpace: "nowrap", flexShrink: 0 }}
        >
          {ratingCaption(value)}
        </Typography>
      </Stack>
      <Slider
        value={value}
        min={min}
        max={max}
        step={1}
        marks
        onChange={(_, v) => onChange(v as number)}
        aria-label={label}
      />
      {error ? (
        <Typography variant="caption" color="error" sx={{ display: "block" }}>
          {error}
        </Typography>
      ) : null}
    </Box>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Box
      component="fieldset"
      sx={{
        border: 0,
        p: 0,
        m: 0,
        minWidth: 0,
        pb: 4,
        mb: 1,
        borderBottom: "1px solid rgba(236,232,223,.14)",
        "&:last-of-type": { borderBottom: 0, pb: 0, mb: 0 },
      }}
    >
      <Typography
        component="legend"
        variant="overline"
        sx={{
          mb: 2.5,
          display: "block",
          color: "text.secondary",
          letterSpacing: "0.08em",
          fontWeight: 600,
        }}
      >
        {title}
      </Typography>
      <Grid container spacing={3}>
        {children}
      </Grid>
    </Box>
  );
}

interface PropertyFormProps {
  onSubmit: (values: PropertyFormValues) => void;
  isLoading?: boolean;
  serverErrors?: Record<string, string>;
}

export default function PropertyForm({ onSubmit, isLoading = false, serverErrors }: PropertyFormProps) {
  const {
    register,
    control,
    handleSubmit,
    setError,
    reset,
    formState: { errors },
  } = useForm<PropertyFormValues>({
    resolver: zodResolver(propertySchema),
    defaultValues: DEFAULT_VALUES,
    mode: "onBlur",
  });

  useEffect(() => {
    if (!serverErrors) return;
    for (const [field, message] of Object.entries(serverErrors)) {
      if (field in DEFAULT_VALUES) {
        setError(field as keyof PropertyFormValues, { type: "server", message });
      }
    }
  }, [serverErrors, setError]);

  return (
    <Paper
      variant="outlined"
      sx={{
        p: { xs: 3, md: 4.5 },
        bgcolor: "rgba(5,6,10,.55)",
        backdropFilter: "blur(22px)",
        WebkitBackdropFilter: "blur(22px)",
        borderColor: "rgba(236,232,223,.28)",
      }}
    >
      <Box component="form" noValidate aria-label="Property details" onSubmit={handleSubmit(onSubmit)}>
        <Stack spacing={0}>
          <Section title="Dimensions">
            <Grid size={{ xs: 12, sm: 6 }}>
              <NumberField name="gr_liv_area" label="Above Ground Living Area" unit="sq ft" register={register} error={errors.gr_liv_area} />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <NumberField
                name="total_bsmt_sf"
                label="Total Basement Area"
                unit="sq ft"
                register={register}
                error={errors.total_bsmt_sf}
                helper="Enter 0 if there is no basement"
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <NumberField name="lot_area" label="Lot Size" unit="sq ft" register={register} error={errors.lot_area} />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <Controller
                name="full_bath"
                control={control}
                render={({ field, fieldState }) => (
                  <CountPicker label="Full bathrooms" value={field.value} onChange={field.onChange} error={fieldState.error?.message} />
                )}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <Controller
                name="half_bath"
                control={control}
                render={({ field, fieldState }) => (
                  <CountPicker label="Half bathrooms" value={field.value} onChange={field.onChange} error={fieldState.error?.message} />
                )}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <Controller
                name="bsmt_full_bath"
                control={control}
                render={({ field, fieldState }) => (
                  <CountPicker
                    label="Basement full bathrooms"
                    value={field.value}
                    onChange={field.onChange}
                    error={fieldState.error?.message}
                  />
                )}
              />
            </Grid>
          </Section>

          <Section title="Condition">
            <Grid size={12}>
              <Controller
                name="overall_qual"
                control={control}
                render={({ field, fieldState }) => (
                  <RatingSlider
                    label="Overall Quality"
                    value={field.value}
                    min={1}
                    max={10}
                    onChange={field.onChange}
                    error={fieldState.error?.message}
                  />
                )}
              />
            </Grid>
            <Grid size={12}>
              <Controller
                name="overall_cond"
                control={control}
                render={({ field, fieldState }) => (
                  <RatingSlider
                    label="Overall Condition"
                    value={field.value}
                    min={1}
                    max={9}
                    onChange={field.onChange}
                    error={fieldState.error?.message}
                  />
                )}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <NumberField name="year_built" label="Year Built" register={register} error={errors.year_built} />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <NumberField
                name="year_remod_add"
                label="Year Remodeled"
                register={register}
                error={errors.year_remod_add}
                helper="Same as year built if never remodeled"
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <Controller
                name="kitchen_qual"
                control={control}
                render={({ field, fieldState }) => (
                  <SelectField
                    label="Kitchen Quality"
                    value={field.value}
                    onChange={field.onChange}
                    error={fieldState.error?.message}
                  >
                    {KITCHEN_OPTIONS.map((o) => (
                      <MenuItem key={o.value} value={o.value}>
                        {o.label}
                      </MenuItem>
                    ))}
                  </SelectField>
                )}
              />
            </Grid>
          </Section>

          <Section title="Amenities">
            <Grid size={{ xs: 12, sm: 6 }}>
              <Controller
                name="garage_cars"
                control={control}
                render={({ field, fieldState }) => (
                  <CountPicker label="Garage capacity" value={field.value} onChange={field.onChange} error={fieldState.error?.message} />
                )}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <Controller
                name="fireplaces"
                control={control}
                render={({ field, fieldState }) => (
                  <CountPicker label="Fireplaces" value={field.value} onChange={field.onChange} error={fieldState.error?.message} />
                )}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <Controller
                name="neighborhood"
                control={control}
                render={({ field, fieldState }) => (
                  <SelectField
                    label="Neighborhood (Ames, Iowa)"
                    value={field.value}
                    onChange={field.onChange}
                    error={fieldState.error?.message}
                  >
                    {NEIGHBORHOODS.map(([code, name]) => (
                      <MenuItem key={code} value={code}>
                        {name}
                      </MenuItem>
                    ))}
                  </SelectField>
                )}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }} sx={{ display: "flex", alignItems: "flex-end", pb: 0.5, minHeight: { sm: 72 } }}>
              <Controller
                name="central_air"
                control={control}
                render={({ field }) => (
                  <FormControlLabel
                    control={<Switch checked={field.value} onChange={(e) => field.onChange(e.target.checked)} inputRef={field.ref} />}
                    label="Central air"
                  />
                )}
              />
            </Grid>
          </Section>

          <Stack direction={{ xs: "column-reverse", sm: "row" }} spacing={1.5} sx={{ pt: 3.5 }} justifyContent="flex-start">
            <Button type="button" variant="outlined" size="small" disabled={isLoading} onClick={() => reset(DEFAULT_VALUES)}>
              Reset to typical home
            </Button>
            <Button
              type="submit"
              variant="contained"
              size="large"
              disabled={isLoading}
              startIcon={isLoading ? <CircularProgress size={18} color="inherit" /> : undefined}
            >
              {isLoading ? "Estimating..." : "Estimate price"}
            </Button>
          </Stack>
        </Stack>
      </Box>
    </Paper>
  );
}
