import {
  Box,
  Paper,
  Skeleton,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { useState } from "react";
import { useFeatureImportance, useMetrics } from "../api/hooks";
import ConfusionMatrix from "../components/ConfusionMatrix";
import CurvesChart, { type CurveKind } from "../components/CurvesChart";
import ErrorState from "../components/ErrorState";
import ImportanceChart, { type ImportanceKey } from "../components/ImportanceChart";
import KpiCard from "../components/KpiCard";
import MetricsGrid from "../components/MetricsGrid";
import PageHeader from "../components/PageHeader";
import RiskChip from "../components/RiskChip";
import { num, share, units } from "../format";
import { modelName, t } from "../strings";
import type { CiMetric } from "../types";

const KPI_METRICS: { key: CiMetric; label: string }[] = [
  { key: "roc_auc", label: "ROC-AUC" },
  { key: "pr_auc", label: "PR-AUC" },
  { key: "recall", label: "Recall" },
  { key: "precision", label: "Precision" },
];

const IMPORTANCE_KEYS: ImportanceKey[] = ["shap", "gain", "permutation"];
const twoColumns = { display: "grid", gap: 3, gridTemplateColumns: { xs: "minmax(0, 1fr)", lg: "repeat(2, minmax(0, 1fr))" }, mb: 3 };

export default function Models() {
  const metrics = useMetrics();
  const importance = useFeatureImportance();
  const [tuned, setTuned] = useState(true);
  const [curve, setCurve] = useState<CurveKind>("roc");
  const [importanceKey, setImportanceKey] = useState<ImportanceKey>("shap");

  const error = metrics.error ?? importance.error;
  if (error) {
    return (
      <ErrorState
        error={error}
        onRetry={() => {
          metrics.refetch();
          importance.refetch();
        }}
        retrying={metrics.isFetching || importance.isFetching}
      />
    );
  }

  const data = metrics.data;
  const best = data?.models.find((m) => m.model === data.best_model);
  const final = best?.test_at_threshold;

  return (
    <>
      <PageHeader
        title={t.models.title}
        accent={t.models.accent}
        subtitle={data ? t.models.subtitle(data.data.test_customers, data.data.train_customers) : <Skeleton width={480} />}
      />

      {data && final ? (
        <>
          <Typography variant="h6" gutterBottom>
            {t.models.bestTitle(modelName(data.best_model), data.threshold)}
          </Typography>
          <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))", lg: "repeat(4, minmax(0, 1fr))" }, mb: 3 }}>
            {KPI_METRICS.map(({ key, label }) => (
              <KpiCard key={key} label={label} value={num(final[key], 3)} caption={t.models.ci(data.best_model_details.test_ci_95[key])} />
            ))}
          </Box>
        </>
      ) : (
        <Skeleton variant="rounded" height={140} sx={{ mb: 3 }} />
      )}

      <Paper sx={{ p: { xs: 2, md: 3 }, mb: 3 }}>
        <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 2, mb: 1 }}>
          <Typography variant="h6">{t.models.gridTitle}</Typography>
          <ToggleButtonGroup exclusive size="small" value={tuned} onChange={(_e, value: boolean | null) => value !== null && setTuned(value)}>
            <ToggleButton value={true} sx={{ px: 2 }}>
              {t.models.thresholdTuned}
            </ToggleButton>
            <ToggleButton value={false} sx={{ px: 2 }}>
              {t.models.thresholdHalf}
            </ToggleButton>
          </ToggleButtonGroup>
        </Box>
        {data ? (
          <>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
              {t.models.thresholdHint(data.min_precision)}
            </Typography>
            {/* The grid scrolls its own columns; it only needs a parent with a definite width. */}
            <Box sx={{ display: "flex", flexDirection: "column", width: "100%", minWidth: 0 }}>
              <MetricsGrid models={data.models} best={data.best_model} tuned={tuned} />
            </Box>
          </>
        ) : (
          <Skeleton variant="rounded" height={280} />
        )}
      </Paper>

      <Box sx={twoColumns}>
        <Paper sx={{ p: { xs: 2, md: 3 }, minWidth: 0 }}>
          <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 2, mb: 1.5 }}>
            <Typography variant="h6">{t.models.curvesTitle}</Typography>
            <ToggleButtonGroup exclusive size="small" value={curve} onChange={(_e, value: CurveKind | null) => value && setCurve(value)}>
              <ToggleButton value="roc" sx={{ px: 2 }}>
                ROC
              </ToggleButton>
              <ToggleButton value="pr" sx={{ px: 2 }}>
                PR
              </ToggleButton>
            </ToggleButtonGroup>
          </Box>
          {data ? <CurvesChart metrics={data} kind={curve} /> : <Skeleton variant="rounded" height={340} />}
        </Paper>

        <Paper sx={{ p: { xs: 2, md: 3 }, minWidth: 0 }}>
          <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 2, mb: 1 }}>
            <Typography variant="h6">{t.models.importanceTitle}</Typography>
            <ToggleButtonGroup exclusive size="small" value={importanceKey} onChange={(_e, value: ImportanceKey | null) => value && setImportanceKey(value)}>
              {IMPORTANCE_KEYS.map((key) => (
                <ToggleButton key={key} value={key} sx={{ px: 1.5 }}>
                  {t.models.importanceLabels[key]}
                </ToggleButton>
              ))}
            </ToggleButtonGroup>
          </Box>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
            {t.models.importanceHints[importanceKey]}
          </Typography>
          {importance.data ? <ImportanceChart items={importance.data} metric={importanceKey} /> : <Skeleton variant="rounded" height={560} />}
        </Paper>
      </Box>

      {data && final && (
        <Box sx={{ ...twoColumns, mb: 0 }}>
          <Paper sx={{ p: { xs: 2, md: 3 }, minWidth: 0 }}>
            <Typography variant="h6" gutterBottom>
              {t.models.confusionTitle(data.threshold)}
            </Typography>
            <ConfusionMatrix metrics={final} />
          </Paper>
          <Paper sx={{ p: { xs: 2, md: 3 }, minWidth: 0 }}>
            <Typography variant="h6" gutterBottom>
              {t.models.riskTitle}
            </Typography>
            <Box sx={{ overflowX: "auto" }}>
              <Table size="small" sx={{ "& .MuiTableCell-root": { px: { xs: 1, md: 2 } } }}>
                <TableHead>
                  <TableRow>
                    <TableCell>{t.models.riskColumns.level}</TableCell>
                    <TableCell align="right">{t.models.riskColumns.customers}</TableCell>
                    <TableCell align="right">{t.models.riskColumns.mean}</TableCell>
                    <TableCell align="right">{t.models.riskColumns.actual}</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.best_model_details.risk_levels_test.map((row) => (
                    <TableRow key={row.level}>
                      <TableCell>
                        <RiskChip level={row.level} />
                      </TableCell>
                      <TableCell align="right">{units(row.customers)}</TableCell>
                      <TableCell align="right">{row.mean_probability === null ? "—" : share(row.mean_probability)}</TableCell>
                      <TableCell align="right">{row.actual_churn === null ? "—" : share(row.actual_churn)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Box>
          </Paper>
        </Box>
      )}
    </>
  );
}
