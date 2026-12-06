import { Alert, Box, List, ListItem, ListItemText, Paper, Stack, Typography } from "@mui/material";
import { share, signed } from "../format";
import { factorValue, fieldName, t } from "../strings";
import { palette } from "../theme";
import type { PredictResponse } from "../types";
import RiskChip from "./RiskChip";

interface PredictionResultProps {
  result: PredictResponse;
  stale: boolean;
}

export default function PredictionResult({ result, stale }: PredictionResultProps) {
  const strongest = Math.max(...result.top_factors.map((f) => Math.abs(f.shap)));
  const features = result.top_factors.map((f) => f.feature);
  const showsRelated = features.includes("tenure") && features.includes("TotalCharges");

  return (
    <Stack spacing={3} sx={{ opacity: stale ? 0.6 : 1 }}>
      {stale && <Alert severity="info">{t.predict.stale}</Alert>}

      <Paper sx={{ p: { xs: 2, md: 3 } }}>
        <Typography variant="body2" color="text.secondary" gutterBottom>
          {t.predict.probability}
        </Typography>
        <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 1.5 }}>
          <Typography sx={{ fontSize: { xs: 40, md: 48 }, fontWeight: 600, letterSpacing: "-0.02em", lineHeight: 1.1 }}>
            {share(result.churn_probability)}
          </Typography>
          <RiskChip level={result.risk_level} size="medium" />
        </Box>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          {result.should_contact ? t.predict.contactYes(result.threshold) : t.predict.contactNo(result.threshold)}
        </Typography>
        {result.total_charges_estimated && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            {t.predict.estimatedTotal}
          </Typography>
        )}
      </Paper>

      <Paper sx={{ p: { xs: 2, md: 3 } }}>
        <Typography variant="h6" gutterBottom>
          {t.predict.factorsTitle}
        </Typography>
        <Stack spacing={1.5}>
          {result.top_factors.map((factor) => {
            const raises = factor.direction === "increases";
            return (
              <Box key={factor.feature}>
                <Box sx={{ display: "flex", justifyContent: "space-between", gap: 1, mb: 0.5 }}>
                  <Typography variant="body2" sx={{ minWidth: 0 }}>
                    {fieldName(factor.feature)}:{" "}
                    <Box component="span" sx={{ color: "text.secondary" }}>
                      {factorValue(factor.feature, factor.value)}
                    </Box>
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ whiteSpace: "nowrap" }}>
                    {raises ? t.predict.raises : t.predict.lowers} {signed(factor.shap)}
                  </Typography>
                </Box>
                <Box sx={{ height: 8, borderRadius: 4, bgcolor: palette.line }}>
                  <Box
                    sx={{
                      height: "100%",
                      width: `${(100 * Math.abs(factor.shap)) / strongest}%`,
                      borderRadius: 4,
                      bgcolor: raises ? palette.raises : palette.lowers,
                    }}
                  />
                </Box>
              </Box>
            );
          })}
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          {t.predict.factorsNote} {showsRelated && t.predict.relatedNote}
        </Typography>
      </Paper>

      <Paper sx={{ p: { xs: 2, md: 3 } }}>
        <Typography variant="h6" gutterBottom>
          {t.predict.recommendationsTitle}
        </Typography>
        {result.recommendations.length === 0 ? (
          <Typography color="text.secondary">{t.predict.noRecommendations}</Typography>
        ) : (
          <>
            <List dense disablePadding sx={{ listStyle: "decimal", pl: 2.5 }}>
              {result.recommendations.map((item) => (
                <ListItem key={item.code} disableGutters sx={{ display: "list-item" }}>
                  <ListItemText primary={item.text} primaryTypographyProps={{ variant: "body1" }} />
                </ListItem>
              ))}
            </List>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
              {t.predict.recommendationsNote}
            </Typography>
          </>
        )}
      </Paper>
    </Stack>
  );
}
