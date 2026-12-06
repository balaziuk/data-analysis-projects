import { ukUA as coreUkUA } from "@mui/material/locale";
import { createTheme } from "@mui/material/styles";
import { ukUA as dataGridUkUA } from "@mui/x-data-grid/locales";
import type {} from "@mui/x-data-grid/themeAugmentation";

/** Shared tokens for charts that sit outside the MUI theme tree.
 *  The same warm charcoal as the other course projects. */
export const palette = {
  ink: "#f3f0e8",
  bg: "#1a1917",
  paper: "#242320",
  muted: "rgba(243,240,232,.64)",
  faint: "#8f897e",
  line: "rgba(243,240,232,.14)",
  /** Categorical series, dark-mode steps (fixed order, never cycled). */
  series: ["#3987e5", "#d95926", "#199e70", "#c98500"],
  accent: "#6ea2e8",
  /** Reserved for risk levels only and always shown together with a text label. */
  risk: { low: "#199e70", medium: "#c98500", high: "#d55181" },
  /** What pushes a prediction up or down in a SHAP explanation. */
  raises: "#d95926",
  lowers: "#3987e5",
};

const surface = {
  backgroundImage: "none",
  backgroundColor: palette.paper,
  boxShadow: "none",
  border: `1px solid ${palette.line}`,
  borderRadius: 12,
};

export const theme = createTheme(
  {
    palette: {
      mode: "dark",
      primary: { main: palette.ink, contrastText: palette.bg },
      secondary: { main: palette.accent },
      background: { default: palette.bg, paper: palette.paper },
      text: { primary: palette.ink, secondary: palette.muted },
      divider: palette.line,
      success: { main: palette.risk.low },
      warning: { main: palette.risk.medium },
      error: { main: palette.risk.high },
    },
    shape: { borderRadius: 12 },
    typography: {
      fontFamily: "Manrope, system-ui, sans-serif",
      h3: { fontWeight: 500, letterSpacing: "-0.03em", fontSize: "clamp(30px, 4.4vw, 48px)", lineHeight: 1.1 },
      h5: { fontWeight: 600, letterSpacing: "-0.01em" },
      h6: { fontWeight: 600 },
      body1: { fontSize: 16, lineHeight: 1.55 },
      body2: { fontSize: 14, lineHeight: 1.5 },
      button: { textTransform: "none", fontWeight: 600 },
    },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          "html, body": { backgroundColor: palette.bg, colorScheme: "dark" },
          "@media (prefers-reduced-motion: reduce)": {
            "*": { animationDuration: "0.01ms !important", transitionDuration: "0.01ms !important" },
          },
        },
      },
      MuiAppBar: {
        defaultProps: { elevation: 0, color: "transparent" },
        styleOverrides: {
          root: {
            backgroundColor: "rgba(26,25,23,.86)",
            backgroundImage: "none",
            backdropFilter: "blur(18px)",
            borderBottom: `1px solid ${palette.line}`,
          },
        },
      },
      MuiPaper: { styleOverrides: { root: surface } },
      MuiCard: { styleOverrides: { root: surface } },
      MuiButton: { defaultProps: { disableElevation: true }, styleOverrides: { root: { borderRadius: 999 } } },
      MuiTextField: { defaultProps: { size: "small" } },
      MuiToggleButton: {
        styleOverrides: {
          root: {
            color: palette.muted,
            borderColor: palette.line,
            "&.Mui-selected": { backgroundColor: palette.ink, color: palette.bg, "&:hover": { backgroundColor: palette.ink } },
          },
        },
      },
      MuiMenu: { styleOverrides: { paper: { backgroundColor: palette.paper, border: `1px solid ${palette.line}` } } },
      MuiDataGrid: {
        styleOverrides: {
          root: { border: `1px solid ${palette.line}`, borderRadius: 12, backgroundColor: palette.paper },
          columnHeaders: { color: palette.muted },
          cell: { borderColor: palette.line },
        },
      },
    },
  },
  dataGridUkUA,
  coreUkUA,
);
