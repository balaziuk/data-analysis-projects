import { useMediaQuery } from "@mui/material";

/** Charts skip their draw-in animation when the OS asks for reduced motion. */
export const useReducedMotion = () => useMediaQuery("(prefers-reduced-motion: reduce)");
