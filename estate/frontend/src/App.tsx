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
import BackgroundGradient from "./components/BackgroundGradient";
import Estimate from "./pages/Estimate";
import Home from "./pages/Home";

// Recharts is heavy, so the performance page is loaded on demand.
const ModelPerformance = lazy(() => import("./pages/ModelPerformance"));

const NAV = [
  { to: "/estimate", label: "Estimate" },
  { to: "/performance", label: "Model performance" },
];

const pageShell = {
  width: "100%",
  maxWidth: 1100,
  mx: "auto",
  px: "5vw",
} as const;

const navLinkSx = {
  color: "text.secondary",
  fontSize: 14,
  fontWeight: 500,
  textDecoration: "none",
  minWidth: 0,
  px: 1.5,
  py: 1,
  borderRadius: 0,
  transition: "color 0.2s",
  "&:hover": { color: "text.primary", backgroundColor: "transparent" },
  "&.active": { color: "text.primary" },
} as const;

export default function App() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column", position: "relative" }}>
      <BackgroundGradient />

      <AppBar position="sticky">
        <Toolbar
          disableGutters
          sx={{
            ...pageShell,
            minHeight: { xs: 64, md: 72 },
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 2,
          }}
        >
          <Typography
            component={RouterLink}
            to="/"
            variant="h6"
            sx={{
              color: "text.primary",
              textDecoration: "none",
              fontWeight: 500,
              letterSpacing: "-0.03em",
            }}
          >
            <Box component="b" sx={{ fontWeight: 800 }}>
              estate
            </Box>
            .ai
          </Typography>

          <Box
            component="nav"
            sx={{
              display: { xs: "none", md: "flex" },
              "@media (max-width: 760px)": { display: "none" },
              "@media (min-width: 761px)": { display: "flex" },
              alignItems: "center",
              gap: 0.5,
              ml: "auto",
            }}
          >
            {NAV.map((item) => (
              <Button key={item.to} component={NavLink} to={item.to} color="inherit" sx={navLinkSx}>
                {item.label}
              </Button>
            ))}
          </Box>

          <IconButton
            edge="end"
            color="inherit"
            aria-label="Open menu"
            onClick={() => setMenuOpen(true)}
            sx={{
              display: { xs: "inline-flex", md: "none" },
              "@media (max-width: 760px)": { display: "inline-flex" },
              "@media (min-width: 761px)": { display: "none" },
              color: "text.primary",
              ml: "auto",
            }}
          >
            <MenuIcon />
          </IconButton>
        </Toolbar>
      </AppBar>

      <Drawer
        anchor="right"
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        PaperProps={{
          sx: {
            width: 280,
            bgcolor: "rgba(5,6,10,.55)",
            backdropFilter: "blur(22px)",
            WebkitBackdropFilter: "blur(22px)",
            borderLeft: "1px solid rgba(236,232,223,.18)",
            backgroundImage: "none",
            borderRadius: 0,
          },
        }}
      >
        <List sx={{ pt: 2 }}>
          {NAV.map((item) => (
            <ListItemButton
              key={item.to}
              component={NavLink}
              to={item.to}
              onClick={() => setMenuOpen(false)}
              sx={{
                color: "text.secondary",
                fontSize: 14,
                transition: "color 0.2s",
                "&.active, &:hover": { color: "text.primary", bgcolor: "transparent" },
              }}
            >
              <ListItemText primary={item.label} primaryTypographyProps={{ fontSize: 14, fontWeight: 500 }} />
            </ListItemButton>
          ))}
        </List>
      </Drawer>

      <Box component="main" sx={{ flex: 1 }}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/estimate" element={<Estimate />} />
          <Route
            path="/performance"
            element={
              <Suspense
                fallback={
                  <Box sx={{ display: "flex", justifyContent: "flex-start", py: 8, px: "5vw" }}>
                    <CircularProgress aria-label="Loading" sx={{ color: "text.primary" }} />
                  </Box>
                }
              >
                <ModelPerformance />
              </Suspense>
            }
          />
          <Route
            path="*"
            element={
              <Box sx={{ ...pageShell, py: 8, maxWidth: 880 }}>
                <Typography variant="h4" gutterBottom>
                  Page{" "}
                  <Box component="b" sx={{ fontWeight: 800 }}>
                    not found
                  </Box>
                </Typography>
                <Button component={RouterLink} to="/" variant="contained">
                  Back to home
                </Button>
              </Box>
            }
          />
        </Routes>
      </Box>

      <Box component="footer" sx={{ borderTop: "1px solid", borderColor: "divider", py: 2.5 }}>
        <Box sx={pageShell}>
          <Typography variant="caption" color="text.secondary">
            Educational proof of concept using public home sales data from Ames, Iowa (2006 to 2010). Not an appraisal or financial advice.
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}
