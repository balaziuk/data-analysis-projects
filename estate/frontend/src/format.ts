export const usd = (value: number, digits = 0) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  }).format(value);

/** Compact dollars for ranges, e.g. 151_555 → "$152K". */
export const usdCompact = (value: number) => {
  const k = Math.round(value / 1000);
  return `$${k.toLocaleString("en-US")}K`;
};

export const int = (value: number) => new Intl.NumberFormat("en-US").format(value);
