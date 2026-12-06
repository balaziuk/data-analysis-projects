import { Chip } from "@mui/material";
import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import { num } from "../format";
import { modelName, t } from "../strings";
import type { ModelRow, TestMetrics } from "../types";

interface MetricsGridProps {
  models: ModelRow[];
  best: string;
  tuned: boolean;
}

type Row = TestMetrics & { model: string; cvRocAuc: number };

const metric = (field: keyof TestMetrics, headerName: string, width = 104): GridColDef<Row> => ({
  field,
  headerName,
  type: "number",
  width,
  valueFormatter: (value: number) => num(value, 3),
});

/** Dummy models have no tuned threshold, so they keep their 0.5 row. */
const toRow = (model: ModelRow, tuned: boolean): Row => ({
  ...(tuned && model.test_at_threshold ? model.test_at_threshold : model.test_at_0_5),
  model: model.model,
  cvRocAuc: model.cv.roc_auc,
});

export default function MetricsGrid({ models, best, tuned }: MetricsGridProps) {
  const columns: GridColDef<Row>[] = [
    {
      field: "model",
      headerName: t.models.colModel,
      flex: 1,
      minWidth: 200,
      valueGetter: (_value, row) => modelName(row.model),
      renderCell: ({ row, value }) => (
        <>
          {value}
          {row.model === best && <Chip label={t.models.bestChip} size="small" color="secondary" sx={{ ml: 1 }} />}
        </>
      ),
    },
    // Key metrics first: on a phone only the first columns are visible without scrolling.
    metric("roc_auc", "ROC-AUC", 125), // wider: this column shows the sort arrow by default
    metric("pr_auc", "PR-AUC"),
    metric("precision", "Precision"),
    metric("recall", "Recall"),
    metric("f1", "F1"),
    metric("accuracy", "Accuracy"),
    { field: "threshold", headerName: t.models.colThreshold, type: "number", width: 80, valueFormatter: (value: number) => num(value, 3) },
    { field: "cvRocAuc", headerName: t.models.colCv, type: "number", width: 115, valueFormatter: (value: number) => num(value, 3) },
  ];

  return (
    <DataGrid
      rows={models.map((m) => toRow(m, tuned))}
      columns={columns}
      getRowId={(row) => row.model}
      initialState={{ sorting: { sortModel: [{ field: "roc_auc", sort: "desc" }] } }}
      density="compact"
      autoHeight
      hideFooter
      disableRowSelectionOnClick
      sx={{ "& .MuiDataGrid-columnHeaderTitle": { fontWeight: 600 } }}
    />
  );
}
