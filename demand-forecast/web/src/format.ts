const LOCALE = "uk-UA";

export const units = (value: number) => new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 }).format(value);

/** Compact units, e.g. 4_528_271 → "4,5 млн". */
export const unitsCompact = (value: number) =>
  new Intl.NumberFormat(LOCALE, { notation: "compact", maximumFractionDigits: 1 }).format(value);

export const pct = (value: number, digits = 1) => `${value.toFixed(digits).replace(".", ",")} %`;

export const signedPct = (value: number, digits = 1) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${pct(Math.abs(value), digits)}`;

export const num = (value: number, digits = 0) =>
  new Intl.NumberFormat(LOCALE, { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);

const DATE = new Intl.DateTimeFormat(LOCALE, { day: "2-digit", month: "2-digit", year: "numeric" });
const DATE_SHORT = new Intl.DateTimeFormat(LOCALE, { day: "2-digit", month: "short" });
const WEEKDAY = new Intl.DateTimeFormat(LOCALE, { weekday: "short" });

/** API dates are "YYYY-MM-DD"; parse them as local dates so they never shift a day. */
export const parseDate = (iso: string) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
};

export const date = (value: Date | string) => DATE.format(typeof value === "string" ? parseDate(value) : value);
export const dateShort = (value: Date | string) => DATE_SHORT.format(typeof value === "string" ? parseDate(value) : value);
export const weekday = (value: Date | string) => WEEKDAY.format(typeof value === "string" ? parseDate(value) : value);
