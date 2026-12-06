import { z } from "zod";

export const CURRENT_YEAR = new Date().getFullYear();

export const NEIGHBORHOODS = [
  ["Blmngtn", "Bloomington Heights"], ["Blueste", "Bluestem"], ["BrDale", "Briardale"],
  ["BrkSide", "Brookside"], ["ClearCr", "Clear Creek"], ["CollgCr", "College Creek"],
  ["Crawfor", "Crawford"], ["Edwards", "Edwards"], ["Gilbert", "Gilbert"],
  ["IDOTRR", "Iowa DOT and Rail Road"], ["MeadowV", "Meadow Village"], ["Mitchel", "Mitchell"],
  ["NAmes", "North Ames"], ["NoRidge", "Northridge"], ["NPkVill", "Northpark Villa"],
  ["NridgHt", "Northridge Heights"], ["NWAmes", "Northwest Ames"], ["OldTown", "Old Town"],
  ["SWISU", "South & West of Iowa State University"], ["Sawyer", "Sawyer"], ["SawyerW", "Sawyer West"],
  ["Somerst", "Somerset"], ["StoneBr", "Stone Brook"], ["Timber", "Timberland"], ["Veenker", "Veenker"],
] as const;

type NeighborhoodCode = (typeof NEIGHBORHOODS)[number][0];
const NEIGHBORHOOD_CODES = NEIGHBORHOODS.map(([code]) => code) as [NeighborhoodCode, ...NeighborhoodCode[]];

export const KITCHEN_OPTIONS = [
  { value: "Ex", label: "Excellent" },
  { value: "Gd", label: "Good" },
  { value: "TA", label: "Typical / average" },
  { value: "Fa", label: "Fair" },
] as const;

export const RATING_LABELS: Record<number, string> = {
  10: "Very excellent", 9: "Excellent", 8: "Very good", 7: "Good", 6: "Above average",
  5: "Average", 4: "Below average", 3: "Fair", 2: "Poor", 1: "Very poor",
};
export const QUALITY_OPTIONS = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1].map((n) => ({ value: n, label: `${n} - ${RATING_LABELS[n]}` }));
export const CONDITION_OPTIONS = [9, 8, 7, 6, 5, 4, 3, 2, 1].map((n) => ({ value: n, label: `${n} - ${RATING_LABELS[n]}` }));

export const ratingCaption = (n: number) => `${n} · ${RATING_LABELS[n] ?? ""}`;

const count = (label: string, min: number, max: number) =>
  z
    .number({ invalid_type_error: `${label}: enter a number` })
    .int(`${label} must be a whole number`)
    .min(min, `${label} must be at least ${min}`)
    .max(max, `${label} must be at most ${max}`);

export const propertySchema = z
  .object({
    gr_liv_area: count("Living area", 300, 6000),
    total_bsmt_sf: count("Basement area", 0, 6500),
    lot_area: count("Lot size", 1000, 250000),
    full_bath: count("Full bathrooms", 0, 4),
    half_bath: count("Half bathrooms", 0, 3),
    bsmt_full_bath: count("Basement bathrooms", 0, 3),
    overall_qual: count("Overall quality", 1, 10),
    overall_cond: count("Overall condition", 1, 9),
    year_built: count("Year built", 1800, CURRENT_YEAR),
    year_remod_add: count("Year remodeled", 1800, CURRENT_YEAR),
    kitchen_qual: z.enum(["Ex", "Gd", "TA", "Fa"], { errorMap: () => ({ message: "Choose a kitchen quality" }) }),
    garage_cars: count("Garage capacity", 0, 5),
    fireplaces: count("Fireplaces", 0, 4),
    central_air: z.boolean(),
    neighborhood: z.enum(NEIGHBORHOOD_CODES, { errorMap: () => ({ message: "Choose a neighborhood" }) }),
  })
  .refine((v) => v.year_remod_add >= v.year_built, {
    path: ["year_remod_add"],
    message: "Remodel year can't be earlier than the year built (use the build year if never remodeled)",
  });

export type PropertyFormValues = z.infer<typeof propertySchema>;

/** A typical Ames home, so the form is usable immediately. */
export const DEFAULT_VALUES: PropertyFormValues = {
  gr_liv_area: 1500,
  total_bsmt_sf: 1000,
  lot_area: 9500,
  full_bath: 2,
  half_bath: 0,
  bsmt_full_bath: 0,
  overall_qual: 6,
  overall_cond: 5,
  year_built: 1975,
  year_remod_add: 1995,
  kitchen_qual: "TA",
  garage_cars: 2,
  fireplaces: 1,
  central_air: true,
  neighborhood: "NAmes",
};
