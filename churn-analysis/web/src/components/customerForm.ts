/** Pure logic of the customer form: options, consistent values, validation and conversion. */
import { t } from "../strings";
import type { CustomerRequest } from "../types";

/** Numbers stay as text while typing, so the field can be empty or hold "12.". */
export interface CustomerForm {
  gender: string;
  SeniorCitizen: string;
  Partner: string;
  Dependents: string;
  tenure: string;
  PhoneService: string;
  MultipleLines: string;
  InternetService: string;
  OnlineSecurity: string;
  OnlineBackup: string;
  DeviceProtection: string;
  TechSupport: string;
  StreamingTV: string;
  StreamingMovies: string;
  Contract: string;
  PaperlessBilling: string;
  PaymentMethod: string;
  MonthlyCharges: string;
  TotalCharges: string;
}

export type CustomerField = keyof CustomerForm;
export type NumericField = "tenure" | "MonthlyCharges" | "TotalCharges";
export type SelectField = Exclude<CustomerField, NumericField>;
export type FormErrors = Partial<Record<NumericField, string>>;

const YES_NO = ["Yes", "No"];
const NO_INTERNET = "No internet service";
const NO_PHONE = "No phone service";
const ADDON_VALUES = ["Yes", "No", NO_INTERNET];

export const INTERNET_ADDONS: SelectField[] = [
  "OnlineSecurity",
  "OnlineBackup",
  "DeviceProtection",
  "TechSupport",
  "StreamingTV",
  "StreamingMovies",
];

/** The same values the API accepts (api/app/schemas/customer.py). */
export const OPTIONS: Record<SelectField, string[]> = {
  gender: ["Female", "Male"],
  SeniorCitizen: ["0", "1"],
  Partner: YES_NO,
  Dependents: YES_NO,
  PhoneService: YES_NO,
  MultipleLines: ["Yes", "No", NO_PHONE],
  InternetService: ["DSL", "Fiber optic", "No"],
  OnlineSecurity: ADDON_VALUES,
  OnlineBackup: ADDON_VALUES,
  DeviceProtection: ADDON_VALUES,
  TechSupport: ADDON_VALUES,
  StreamingTV: ADDON_VALUES,
  StreamingMovies: ADDON_VALUES,
  Contract: ["Month-to-month", "One year", "Two year"],
  PaperlessBilling: YES_NO,
  PaymentMethod: ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"],
};

export const RISKY_CUSTOMER: CustomerForm = {
  gender: "Female",
  SeniorCitizen: "0",
  Partner: "No",
  Dependents: "No",
  tenure: "2",
  PhoneService: "Yes",
  MultipleLines: "No",
  InternetService: "Fiber optic",
  OnlineSecurity: "No",
  OnlineBackup: "No",
  DeviceProtection: "No",
  TechSupport: "No",
  StreamingTV: "No",
  StreamingMovies: "No",
  Contract: "Month-to-month",
  PaperlessBilling: "Yes",
  PaymentMethod: "Electronic check",
  MonthlyCharges: "95",
  TotalCharges: "",
};

export const LOYAL_CUSTOMER: CustomerForm = {
  ...RISKY_CUSTOMER,
  Partner: "Yes",
  Dependents: "Yes",
  tenure: "70",
  InternetService: "DSL",
  OnlineSecurity: "Yes",
  TechSupport: "Yes",
  Contract: "Two year",
  PaymentMethod: "Credit card (automatic)",
  MonthlyCharges: "60",
  TotalCharges: "4200",
};

/** Change one field and keep the dependent ones possible: the API rejects "tech support without internet". */
export function applyChange(form: CustomerForm, field: CustomerField, value: string): CustomerForm {
  const next = { ...form, [field]: value };
  if (field === "InternetService") {
    const hadInternet = form.InternetService !== "No";
    const hasInternet = value !== "No";
    if (hadInternet !== hasInternet) {
      for (const addon of INTERNET_ADDONS) next[addon] = hasInternet ? "No" : NO_INTERNET;
    }
  }
  if (field === "PhoneService") next.MultipleLines = value === "Yes" ? "No" : NO_PHONE;
  return next;
}

export const addonsDisabled = (form: CustomerForm) => form.InternetService === "No";
export const multipleLinesDisabled = (form: CustomerForm) => form.PhoneService === "No";

/** Values a field can take right now, given the fields it depends on. */
export function optionsFor(form: CustomerForm, field: SelectField): string[] {
  if (INTERNET_ADDONS.includes(field)) return addonsDisabled(form) ? [NO_INTERNET] : YES_NO;
  if (field === "MultipleLines") return multipleLinesDisabled(form) ? [NO_PHONE] : YES_NO;
  return OPTIONS[field];
}

const isNumber = (text: string) => text.trim() !== "" && Number.isFinite(Number(text));

export function validate(form: CustomerForm): FormErrors {
  const errors: FormErrors = {};
  const tenure = Number(form.tenure);
  if (!isNumber(form.tenure) || !Number.isInteger(tenure) || tenure < 0 || tenure > 120) {
    errors.tenure = t.predict.errors.tenure;
  }
  const charges = Number(form.MonthlyCharges);
  if (!isNumber(form.MonthlyCharges) || charges <= 0 || charges > 1000) {
    errors.MonthlyCharges = t.predict.errors.MonthlyCharges;
  }
  if (form.TotalCharges.trim() !== "" && (!isNumber(form.TotalCharges) || Number(form.TotalCharges) < 0)) {
    errors.TotalCharges = t.predict.errors.TotalCharges;
  }
  return errors;
}

export function toRequest(form: CustomerForm): CustomerRequest {
  const { tenure, MonthlyCharges, TotalCharges, SeniorCitizen, ...text } = form;
  return {
    ...text,
    SeniorCitizen: Number(SeniorCitizen),
    tenure: Number(tenure),
    MonthlyCharges: Number(MonthlyCharges),
    // Left out when empty: the API then estimates it as tenure x MonthlyCharges.
    ...(TotalCharges.trim() === "" ? {} : { TotalCharges: Number(TotalCharges) }),
  };
}
