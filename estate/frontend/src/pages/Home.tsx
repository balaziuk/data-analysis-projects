import { Box, Button, Stack, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { useModelInfo } from "../api/hooks";
import { int, usd } from "../format";

export default function Home() {
  const { data } = useModelInfo();
  const sales = data ? int(data.n_train + data.n_test) : "1,460";

  return (
    <Box component="section">
      <Box sx={{ width: "100%", maxWidth: 1100, mx: "auto", px: "5vw", py: { xs: 5, md: 9 } }}>
        <Box sx={{ maxWidth: 880, textAlign: "left" }}>
          <Typography variant="h1">
            What would this house{" "}
            <Box component="b" sx={{ fontWeight: 800 }}>
              sell
            </Box>{" "}
            for?
          </Typography>
          <Typography sx={{ mt: 3, fontSize: { xs: 16, md: 18 }, maxWidth: 560, color: "text.secondary", lineHeight: 1.55 }}>
          Educational proof of concept using public home sales data from Ames, Iowa (2006 to 2010). Not an appraisal or financial advice.
          </Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ mt: 4 }}>
            <Button component={RouterLink} to="/estimate" variant="contained" size="large">
              Get an estimate
            </Button>
            <Button component={RouterLink} to="/performance" variant="outlined" size="large">
              See the numbers
            </Button>
          </Stack>
          <Stack
            direction={{ xs: "column", sm: "row" }}
            spacing={{ xs: 3, sm: 6 }}
            sx={{ mt: 5 }}
          >
            <Box>
              <Typography sx={{ fontSize: { xs: 28, md: 34 }, fontWeight: 800, letterSpacing: "-0.03em", lineHeight: 1.1 }}>
                {data ? usd(data.metrics.mae) : "$16,979"}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                average error
              </Typography>
            </Box>
            <Box>
              <Typography sx={{ fontSize: { xs: 28, md: 34 }, fontWeight: 800, letterSpacing: "-0.03em", lineHeight: 1.1 }}>
                {data ? `${(data.metrics.r2 * 100).toFixed(0)}%` : "89%"}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                variance explained
              </Typography>
            </Box>
            <Box>
              <Typography sx={{ fontSize: { xs: 28, md: 34 }, fontWeight: 800, letterSpacing: "-0.03em", lineHeight: 1.1 }}>
                {sales}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                real sales
              </Typography>
            </Box>
          </Stack>
        </Box>
      </Box>
    </Box>
  );
}
