import UploadFileIcon from "@mui/icons-material/UploadFile";
import { Alert, Box, Button, Paper, Stack, ToggleButton, ToggleButtonGroup, Typography } from "@mui/material";
import { useMemo, useState, type ChangeEvent } from "react";
import { usePredictBatch } from "../api/hooks";
import BatchGrid from "../components/BatchGrid";
import ErrorState from "../components/ErrorState";
import KpiCard from "../components/KpiCard";
import PageHeader from "../components/PageHeader";
import { units } from "../format";
import { t } from "../strings";
import type { RiskLevel } from "../types";

type RiskFilter = RiskLevel | "all";
const FILTERS: RiskFilter[] = ["all", "high", "medium", "low"];

export default function Batch() {
  const batch = usePredictBatch();
  const [fileName, setFileName] = useState<string | null>(null);
  const [filter, setFilter] = useState<RiskFilter>("all");
  const data = batch.data;

  const visible = useMemo(
    () => (data ? (filter === "all" ? data.customers : data.customers.filter((c) => c.risk_level === filter)) : []),
    [data, filter],
  );

  const upload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = ""; // lets the same file be chosen again after it was fixed
    if (!file) return;
    setFileName(file.name);
    setFilter("all");
    batch.mutate(file);
  };

  return (
    <>
      <PageHeader title={t.batch.title} accent={t.batch.accent} subtitle={t.batch.subtitle} />

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3 }}>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ alignItems: { sm: "center" } }}>
          <Button component="label" variant="contained" startIcon={<UploadFileIcon />} disabled={batch.isPending} sx={{ flex: "0 0 auto" }}>
            {batch.isPending ? t.batch.uploading : t.batch.choose}
            <input type="file" accept=".csv,text/csv" hidden onChange={upload} />
          </Button>
          <Typography variant="body2" color="text.secondary" sx={{ minWidth: 0, overflowWrap: "anywhere" }}>
            {fileName ? t.batch.fileName(fileName) : t.batch.empty}
          </Typography>
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          {t.batch.trainNote}
        </Typography>
      </Paper>

      {batch.error && (
        <Box sx={{ mb: 3 }}>
          <ErrorState error={batch.error} />
        </Box>
      )}

      {data && !batch.error && (
        <>
          <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))", lg: "repeat(4, minmax(0, 1fr))" }, mb: 3 }}>
            <KpiCard
              label={t.batch.customers}
              value={units(data.summary.customers)}
              caption={data.summary.rejected_rows > 0 ? t.batch.rejected(data.summary.rejected_rows) : undefined}
            />
            <KpiCard
              label={t.batch.high}
              value={units(data.summary.risk_levels.high)}
              caption={t.batch.shareCaption(data.summary.risk_levels.high, data.summary.customers)}
            />
            <KpiCard
              label={t.batch.medium}
              value={units(data.summary.risk_levels.medium)}
              caption={t.batch.shareCaption(data.summary.risk_levels.medium, data.summary.customers)}
            />
            <KpiCard
              label={t.batch.loss}
              value={t.batch.lossValue(data.summary.potential_monthly_loss)}
              caption={t.batch.lossCaption}
            />
          </Box>

          {data.summary.rejected_rows > 0 && (
            <Alert severity="warning" sx={{ mb: 3 }}>
              <Typography variant="body2" gutterBottom>
                {t.batch.errorsTitle(data.summary.rejected_rows)}{" "}
                {data.errors.length < data.summary.rejected_rows && t.batch.errorsShown(data.errors.length)}
              </Typography>
              <Box component="ul" sx={{ m: 0, pl: 2.5, maxHeight: 180, overflowY: "auto" }}>
                {data.errors.map((e) => (
                  <li key={e.line}>{t.batch.errorLine(e.line, e.field, e.msg)}</li>
                ))}
              </Box>
            </Alert>
          )}

          <ToggleButtonGroup
            exclusive
            size="small"
            value={filter}
            onChange={(_e, value: RiskFilter | null) => value && setFilter(value)}
            sx={{ mb: 2, flexWrap: "wrap" }}
          >
            {FILTERS.map((value) => (
              <ToggleButton key={value} value={value} sx={{ px: 2 }}>
                {value === "all" ? t.batch.filterAll : t.risk[value]}
              </ToggleButton>
            ))}
          </ToggleButtonGroup>

          {/* The grid scrolls its own columns; it only needs a parent with a definite width. */}
          <Box sx={{ display: "flex", flexDirection: "column", width: "100%", minWidth: 0 }}>
            <BatchGrid customers={visible} />
          </Box>
        </>
      )}
    </>
  );
}
