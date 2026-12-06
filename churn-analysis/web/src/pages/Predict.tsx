import { Box, Button, Paper, Stack, Typography } from "@mui/material";
import { useMemo, useState, type FormEvent } from "react";
import { usePredict } from "../api/hooks";
import CustomerFormFields from "../components/CustomerFormFields";
import {
  applyChange,
  LOYAL_CUSTOMER,
  RISKY_CUSTOMER,
  toRequest,
  validate,
  type CustomerField,
  type CustomerForm,
  type FormErrors,
} from "../components/customerForm";
import ErrorState from "../components/ErrorState";
import PageHeader from "../components/PageHeader";
import PredictionResult from "../components/PredictionResult";
import { t } from "../strings";

export default function Predict() {
  const [form, setForm] = useState<CustomerForm>(RISKY_CUSTOMER);
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitted, setSubmitted] = useState<CustomerForm | null>(null);
  const predict = usePredict();

  // Comparing the values, not a "dirty" flag: editing a field and changing it back is not stale.
  const stale = useMemo(() => submitted !== null && JSON.stringify(submitted) !== JSON.stringify(form), [submitted, form]);

  const change = (field: CustomerField, value: string) => {
    setForm((current) => applyChange(current, field, value));
    setErrors((current) => ({ ...current, [field]: undefined }));
  };

  const loadExample = (example: CustomerForm) => {
    setForm(example);
    setErrors({});
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const found = validate(form);
    setErrors(found);
    if (Object.keys(found).length > 0) return;
    setSubmitted(form);
    predict.mutate(toRequest(form));
  };

  return (
    <>
      <PageHeader title={t.predict.title} accent={t.predict.accent} subtitle={t.predict.subtitle} />

      <Box sx={{ display: "grid", gap: 3, alignItems: "start", gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "minmax(0, 7fr) minmax(0, 5fr)" } }}>
        <Paper component="form" noValidate onSubmit={submit} sx={{ p: { xs: 2, md: 3 } }}>
          <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: "wrap", alignItems: "center", mb: 3 }}>
            <Typography variant="body2" color="text.secondary">
              {t.predict.examples}
            </Typography>
            <Button size="small" variant="outlined" onClick={() => loadExample(RISKY_CUSTOMER)}>
              {t.predict.exampleRisky}
            </Button>
            <Button size="small" variant="outlined" onClick={() => loadExample(LOYAL_CUSTOMER)}>
              {t.predict.exampleLoyal}
            </Button>
          </Stack>

          <CustomerFormFields form={form} errors={errors} onChange={change} />

          <Button type="submit" variant="contained" size="large" disabled={predict.isPending}>
            {predict.isPending ? t.predict.submitting : t.predict.submit}
          </Button>
        </Paper>

        <Box sx={{ minWidth: 0, position: { md: "sticky" }, top: { md: 88 } }}>
          {predict.error ? (
            <ErrorState error={predict.error} />
          ) : predict.data ? (
            <PredictionResult result={predict.data} stale={stale} />
          ) : (
            <Paper sx={{ p: { xs: 2, md: 3 } }}>
              <Typography color="text.secondary">{t.predict.empty}</Typography>
            </Paper>
          )}
        </Box>
      </Box>
    </>
  );
}
