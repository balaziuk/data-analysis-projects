import { Alert, AlertTitle, Box, Button, Container, Paper, Stack, Typography } from "@mui/material";
import Grid from "@mui/material/Grid2";
import { useRef } from "react";
import { ApiError } from "../api/client";
import { usePredictPrice } from "../api/hooks";
import PredictionResult from "../components/PredictionResult";
import PropertyForm from "../components/PropertyForm";
import type { PropertyFormValues } from "../components/propertySchema";

export default function Estimate() {
  const mutation = usePredictPrice();
  const lastValues = useRef<PropertyFormValues | null>(null);

  const submit = (values: PropertyFormValues) => {
    lastValues.current = values;
    mutation.mutate(values);
  };

  const error = mutation.error instanceof ApiError ? mutation.error : null;
  const fieldErrors = error?.kind === "validation" ? error.fieldErrors : undefined;
  const generalError = mutation.isError
    ? error ?? new ApiError("server", "Something went wrong. Try again.")
    : null;

  return (
    <Container maxWidth="lg" disableGutters sx={{ py: { xs: 4, md: 6 }, px: "5vw", maxWidth: "1100px !important" }}>
      <Typography variant="h3" component="h1" gutterBottom sx={{ maxWidth: 880, textAlign: "left" }}>
        Estimate a{" "}
        <Box component="b" sx={{ fontWeight: 800 }}>
          price
        </Box>
      </Typography>
      <Typography color="text.secondary" sx={{ maxWidth: 680, mb: 4, textAlign: "left" }}>
        Fill in what you know about the home. The form starts with a typical Ames house, so change anything that doesn&apos;t match.
      </Typography>

      <Grid container spacing={4} alignItems="flex-start">
        <Grid size={{ xs: 12, md: 7 }}>
          <PropertyForm onSubmit={submit} isLoading={mutation.isPending} serverErrors={fieldErrors} />
        </Grid>

        <Grid
          size={{ xs: 12, md: 5 }}
          sx={{
            position: { md: "sticky" },
            top: { md: 88 },
            alignSelf: "flex-start",
          }}
        >
          <Stack spacing={2}>
            {generalError && (
              <Alert
                severity={generalError.kind === "validation" ? "warning" : "error"}
                action={
                  generalError.kind !== "validation" && lastValues.current ? (
                    <Button color="inherit" size="small" onClick={() => mutation.mutate(lastValues.current as PropertyFormValues)}>
                      Try again
                    </Button>
                  ) : undefined
                }
              >
                <AlertTitle>
                  {generalError.kind === "network"
                    ? "Server unreachable"
                    : generalError.kind === "validation"
                      ? "Check your details"
                      : "Couldn't get an estimate"}
                </AlertTitle>
                {generalError.message}
                {generalError.kind === "validation" && Object.keys(generalError.fieldErrors).length > 0 && (
                  <Box component="ul" sx={{ m: 0, mt: 1, pl: 2.5 }}>
                    {Object.entries(generalError.fieldErrors).map(([field, msg]) => (
                      <li key={field}>{msg}</li>
                    ))}
                  </Box>
                )}
              </Alert>
            )}

            {mutation.isSuccess ? (
              <PredictionResult result={mutation.data} updating={mutation.isPending} />
            ) : (
              <Paper variant="outlined" sx={{ p: 3, borderStyle: "dashed" }}>
                <Typography variant="h6" gutterBottom>
                  {mutation.isPending ? "Estimating..." : "Your estimate will appear here"}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {mutation.isPending
                    ? "Running the model on your details."
                    : "Press Estimate price once the form looks right."}
                </Typography>
              </Paper>
            )}
          </Stack>
        </Grid>
      </Grid>
    </Container>
  );
}
