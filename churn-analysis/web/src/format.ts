const LOCALE = "uk-UA";

export const units = (value: number) => new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 }).format(value);

export const num = (value: number, digits = 0) =>
  new Intl.NumberFormat(LOCALE, { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);

/** Takes a share: 0.265 → "26,5 %". */
export const share = (value: number, digits = 1) => `${num(100 * value, digits)} %`;

export const money = (value: number) => `$${units(value)}`;

export const signed = (value: number, digits = 2) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${num(Math.abs(value), digits)}`;
