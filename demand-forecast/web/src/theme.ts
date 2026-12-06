import { createTheme } from "@mui/material/styles";
import type {} from "@mui/x-data-grid/themeAugmentation";

/** Shared tokens for charts that sit outside the MUI theme tree.
 *  Warm charcoal, two steps apart: page, then cards. Not pure black. */
export const palette = {
  ink: "#f3f0e8",
  bg: "#1a1917",
  paper: "#242320",
  muted: "rgba(243,240,232,.64)",
  faint: "#8f897e",
  line: "rgba(243,240,232,.14)",
  /** Categorical series, dark-mode steps (fixed order, never cycled). */
  series: ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300", "#9085e9", "#e66767"],
  forecast: "#6ea2e8",
  band: "rgba(110,162,232,.22)",
  good: "#3cba8c",
  bad: "#e37872",
};

const surface = {
  backgroundImage: "none",
  backgroundColor: palette.paper,
  boxShadow: "none",
  border: `1px solid ${palette.line}`,
  borderRadius: 12,
};

export const theme = createTheme({
  palette: {
    mode: "dark",
    primary: { main: palette.ink, contrastText: palette.bg },
    secondary: { main: palette.forecast },
    background: { default: palette.bg, paper: palette.paper },
    text: { primary: palette.ink, secondary: palette.muted },
    divider: palette.line,
    success: { main: palette.good },
    error: { main: palette.bad },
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
});
