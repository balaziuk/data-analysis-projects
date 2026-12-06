import { Box, MenuItem, TextField, Typography } from "@mui/material";
import { fieldName, seniorName, t, valueName } from "../strings";
import {
  addonsDisabled,
  INTERNET_ADDONS,
  multipleLinesDisabled,
  optionsFor,
  type CustomerField,
  type CustomerForm,
  type FormErrors,
  type NumericField,
  type SelectField,
} from "./customerForm";

interface CustomerFormFieldsProps {
  form: CustomerForm;
  errors: FormErrors;
  onChange: (field: CustomerField, value: string) => void;
}

const SECTIONS: { title: string; fields: CustomerField[] }[] = [
  { title: t.predict.sections.profile, fields: ["gender", "SeniorCitizen", "Partner", "Dependents"] },
  {
    title: t.predict.sections.contract,
    fields: ["tenure", "Contract", "PaymentMethod", "PaperlessBilling", "MonthlyCharges", "TotalCharges"],
  },
  { title: t.predict.sections.services, fields: ["PhoneService", "MultipleLines", "InternetService"] },
  { title: t.predict.sections.addons, fields: INTERNET_ADDONS },
];

const NUMERIC: NumericField[] = ["tenure", "MonthlyCharges", "TotalCharges"];
const isNumeric = (field: CustomerField): field is NumericField => NUMERIC.includes(field as NumericField);

/** SeniorCitizen is 0/1 in the data; the form shows it as an age group. */
const optionLabel = (field: SelectField, value: string) =>
  field === "SeniorCitizen" ? seniorName(value) : valueName(value);

export default function CustomerFormFields({ form, errors, onChange }: CustomerFormFieldsProps) {
  const isDisabled = (field: SelectField) =>
    (INTERNET_ADDONS.includes(field) && addonsDisabled(form)) || (field === "MultipleLines" && multipleLinesDisabled(form));

  return (
    <>
      {SECTIONS.map((section) => (
        <Box key={section.title} sx={{ mb: 3 }}>
          <Typography variant="subtitle2" color="text.secondary" sx={{ mb: 1.5 }}>
            {section.title}
          </Typography>
          <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))" } }}>
            {section.fields.map((field) =>
              isNumeric(field) ? (
                <TextField
                  key={field}
                  label={fieldName(field)}
                  value={form[field]}
                  onChange={(e) => onChange(field, e.target.value)}
                  error={Boolean(errors[field])}
                  helperText={errors[field] ?? (field === "TotalCharges" ? t.predict.totalHelper : undefined)}
                  inputProps={{ inputMode: "decimal" }}
                  fullWidth
                />
              ) : (
                <TextField
                  key={field}
                  select
                  label={fieldName(field)}
                  value={form[field]}
                  onChange={(e) => onChange(field, e.target.value)}
                  disabled={isDisabled(field)}
                  fullWidth
                >
                  {optionsFor(form, field).map((value) => (
                    <MenuItem key={value} value={value}>
                      {optionLabel(field, value)}
                    </MenuItem>
                  ))}
                </TextField>
              ),
            )}
          </Box>
        </Box>
      ))}
    </>
  );
}
