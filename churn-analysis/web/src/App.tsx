import MenuIcon from "@mui/icons-material/Menu";
import {
  AppBar,
  Box,
  Button,
  CircularProgress,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemText,
  Toolbar,
  Typography,
} from "@mui/material";
import { lazy, Suspense, useState } from "react";
import { Link as RouterLink, NavLink, Route, Routes } from "react-router-dom";
import PageHeader from "./components/PageHeader";
import { t } from "./strings";

// Charts and the DataGrid are heavy, so every page loads on demand.
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Predict = lazy(() => import("./pages/Predict"));
const Batch = lazy(() => import("./pages/Batch"));
const Models = lazy(() => import("./pages/Models"));

const NAV = [
  { to: "/", label: t.nav.dashboard, end: true },
  { to: "/predict", label: t.nav.predict, end: false },
  { to: "/batch", label: t.nav.batch, end: false },
  { to: "/models", label: t.nav.models, end: false },
];

const pageShell = { width: "100%", maxWidth: 1200, mx: "auto", px: { xs: 2, md: 4 } } as const;

const navLinkSx = {
  color: "text.secondary",
  fontSize: 14,
  fontWeight: 500,
  px: 1.5,
  borderRadius: 999,
  "&:hover": { color: "text.primary", backgroundColor: "transparent" },
  "&.active": { color: "text.primary" },
} as const;

const loading = (
  <Box sx={{ py: 8 }}>
    <CircularProgress aria-label="Loading" sx={{ color: "text.primary" }} />
  </Box>
);

export default function App() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <AppBar position="sticky">
        <Toolbar disableGutters sx={{ ...pageShell, minHeight: { xs: 60, md: 68 }, gap: 2 }}>
          <Typography component={RouterLink} to="/" variant="h6" sx={{ color: "text.primary", textDecoration: "none", fontWeight: 500 }}>
            {t.appName}{" "}
            <Box component="b" sx={{ fontWeight: 800 }}>
              {t.appNameAccent}
            </Box>
          </Typography>

          <Box component="nav" sx={{ display: { xs: "none", sm: "flex" }, gap: 0.5, ml: "auto" }}>
            {NAV.map((item) => (
              <Button key={item.to} component={NavLink} to={item.to} end={item.end} color="inherit" sx={navLinkSx}>
                {item.label}
              </Button>
            ))}
          </Box>

          <IconButton
            edge="end"
            aria-label={t.nav.openMenu}
            onClick={() => setMenuOpen(true)}
            sx={{ display: { xs: "inline-flex", sm: "none" }, ml: "auto", color: "text.primary" }}
          >
            <MenuIcon />
          </IconButton>
        </Toolbar>
      </AppBar>

      <Drawer anchor="right" open={menuOpen} onClose={() => setMenuOpen(false)} PaperProps={{ sx: { width: 260, borderRadius: 0 } }}>
        <List sx={{ pt: 2 }}>
          {NAV.map((item) => (
            <ListItemButton
              key={item.to}
              component={NavLink}
              to={item.to}
              end={item.end}
              onClick={() => setMenuOpen(false)}
              sx={{ color: "text.secondary", "&.active": { color: "text.primary" } }}
            >
              <ListItemText primary={item.label} />
            </ListItemButton>
          ))}
        </List>
      </Drawer>

      <Box component="main" sx={{ ...pageShell, flex: 1, minWidth: 0, py: { xs: 3, md: 5 } }}>
        <Suspense fallback={loading}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/predict" element={<Predict />} />
            <Route path="/batch" element={<Batch />} />
            <Route path="/models" element={<Models />} />
            <Route
              path="*"
              element={
                <>
                  <PageHeader title={t.notFound.title} accent={t.notFound.accent} />
                  <Button component={RouterLink} to="/" variant="contained">
                    {t.notFound.back}
                  </Button>
                </>
              }
            />
          </Routes>
        </Suspense>
      </Box>

      <Box component="footer" sx={{ borderTop: "1px solid", borderColor: "divider", py: 2.5 }}>
        <Box sx={pageShell}>
          <Typography variant="caption" color="text.secondary">
            {t.footer}
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}
