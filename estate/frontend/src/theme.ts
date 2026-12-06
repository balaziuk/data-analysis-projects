import { createTheme } from "@mui/material/styles";

/** Shared UI tokens for charts/SVG that sit outside the MUI theme tree. */
export const palette = {
  ink: "#ece8df",
  inkDark: "#05060a",
  paper: "transparent",
  steel: "rgba(236,232,223,.08)",
  line: "rgba(236,232,223,.18)",
  flag: "#ece8df",
  text: "#ece8df",
  muted: "rgba(236,232,223,.62)",
};

export const theme = createTheme({
  palette: {
    mode: "dark",
    primary: { main: "#ece8df", contrastText: "#05060a" },
    secondary: { main: "#ece8df", contrastText: "#05060a" },
    background: { default: "transparent", paper: "transparent" },
    text: { primary: "#ece8df", secondary: "rgba(236,232,223,.62)" },
    divider: "rgba(236,232,223,.18)",
  },
  shape: { borderRadius: 12 },
  typography: {
    fontFamily: "Manrope, system-ui, sans-serif",
    h1: {
      fontWeight: 500,
      letterSpacing: "-0.04em",
      lineHeight: 1.02,
      fontSize: "clamp(40px, 6.4vw, 92px)",
    },
    h2: {
      fontWeight: 500,
      letterSpacing: "-0.04em",
      lineHeight: 1.02,
    },
    h3: { fontWeight: 500, letterSpacing: "-0.03em" },
    h4: { fontWeight: 500, letterSpacing: "-0.02em" },
    h5: { fontWeight: 500 },
    h6: { fontWeight: 600 },
    body1: { fontSize: 17, lineHeight: 1.55 },
    body2: { fontSize: 15, lineHeight: 1.5 },
    button: { textTransform: "none", fontWeight: 600 },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: { backgroundColor: "#05060a" },
        "@media (prefers-reduced-motion: reduce)": {
          "*": { animationDuration: "0.01ms !important", transitionDuration: "0.01ms !important" },
        },
      },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: {
          borderRadius: 999,
          padding: "12px 22px",
          boxShadow: "none",
          transition: "background-color 0.2s, color 0.2s, border-color 0.2s",
        },
        contained: {
          backgroundColor: "#ece8df",
          color: "#05060a",
          border: "1px solid #ece8df",
          "&:hover": {
            backgroundColor: "transparent",
            color: "#ece8df",
            border: "1px solid #ece8df",
            boxShadow: "none",
          },
        },
        outlined: {
          border: "1px solid #ece8df",
          color: "#ece8df",
          "&:hover": {
            backgroundColor: "#ece8df",
            color: "#05060a",
            border: "1px solid #ece8df",
          },
        },
      },
    },
    MuiAppBar: {
      defaultProps: { elevation: 0, color: "transparent" },
      styleOverrides: {
        root: {
          backgroundColor: "rgba(5,6,10,.55)",
          backgroundImage: "none",
          backdropFilter: "blur(22px)",
          WebkitBackdropFilter: "blur(22px)",
          boxShadow: "none",
          border: "none",
          borderRadius: 0,
          borderBottom: "1px solid rgba(236,232,223,.18)",
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: "none",
          backgroundColor: "rgba(5,6,10,.55)",
          backdropFilter: "blur(22px)",
          WebkitBackdropFilter: "blur(22px)",
          boxShadow: "none",
          border: "1px solid rgba(236,232,223,.28)",
          borderRadius: 12,
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          backgroundImage: "none",
          backgroundColor: "rgba(5,6,10,.55)",
          backdropFilter: "blur(22px)",
          WebkitBackdropFilter: "blur(22px)",
          boxShadow: "none",
          border: "1px solid rgba(236,232,223,.28)",
          borderRadius: 12,
        },
      },
    },
    MuiLink: {
      styleOverrides: {
        root: {
          color: "rgba(236,232,223,.62)",
          textDecoration: "none",
          fontSize: 14,
          transition: "color 0.2s",
          "&:hover": { color: "#ece8df" },
        },
      },
    },
    MuiTextField: { defaultProps: { size: "small", variant: "outlined" } },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          backgroundColor: "rgba(5,6,10,.35)",
          backdropFilter: "blur(10px)",
          WebkitBackdropFilter: "blur(10px)",
          transition: "border-color 0.2s, background-color 0.2s",
          "& .MuiOutlinedInput-notchedOutline": { borderColor: "rgba(236,232,223,.42)" },
          "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: "rgba(236,232,223,.65)" },
          "&.Mui-focused .MuiOutlinedInput-notchedOutline": { borderColor: "#ece8df", borderWidth: 1 },
        },
      },
    },
    MuiSlider: {
      styleOverrides: {
        root: { color: "#ece8df", padding: "12px 0" },
        rail: { opacity: 0.28, backgroundColor: "#ece8df" },
        track: { border: "none" },
        thumb: {
          width: 16,
          height: 16,
          backgroundColor: "#ece8df",
          "&:hover, &.Mui-focusVisible": { boxShadow: "0 0 0 6px rgba(236,232,223,.16)" },
        },
        mark: { backgroundColor: "rgba(236,232,223,.35)" },
        markActive: { backgroundColor: "#05060a" },
      },
    },
    MuiMenu: {
      styleOverrides: {
        paper: {
          backgroundColor: "#0c0d12",
          backgroundImage: "none",
          border: "1px solid rgba(236,232,223,.28)",
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          border: "1px solid rgba(236,232,223,.18)",
          backgroundColor: "transparent",
          color: "#ece8df",
        },
      },
    },
    MuiToggleButton: {
      styleOverrides: {
        root: {
          color: "rgba(236,232,223,.62)",
          borderColor: "rgba(236,232,223,.18)",
          transition: "background-color 0.2s, color 0.2s, border-color 0.2s",
          "&.Mui-selected": {
            backgroundColor: "#ece8df",
            color: "#05060a",
            "&:hover": { backgroundColor: "#ece8df" },
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: { borderColor: "rgba(236,232,223,.18)" },
        head: { color: "rgba(236,232,223,.62)", fontWeight: 600 },
      },
    },
    MuiTableRow: {
      styleOverrides: {
        root: {
          "&.Mui-selected, &.Mui-selected:hover": {
            backgroundColor: "rgba(236,232,223,.08)",
          },
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: { border: "1px solid rgba(236,232,223,.18)", backgroundImage: "none" },
      },
    },
  },
});
