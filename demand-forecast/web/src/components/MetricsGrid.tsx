import { Chip } from "@mui/material";
import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import { num, pct } from "../format";
import { modelName, t } from "../strings";
import type { ModelMetrics } from "../types";

interface MetricsGridProps {
  models: ModelMetrics[];
  best: string;
}

export default function MetricsGrid({ models, best }: MetricsGridProps) {
  const columns: GridColDef<ModelMetrics>[] = [
    {
      field: "model",
      headerName: t.models.colModel,
      flex: 1,
      minWidth: 230,
      valueGetter: (_v, row) => modelName(row.model),
      renderCell: ({ row, value }) => (
        <>
          {value}
          {row.model === best && <Chip label={t.models.bestChip} size="small" color="secondary" sx={{ ml: 1 }} />}
        </>
      ),
    },
    { field: "kind", headerName: t.models.colKind, width: 150, valueGetter: (_v, row) => t.kinds[row.kind] },
    { field: "wape", headerName: "WAPE", type: "number", width: 100, valueFormatter: (v: number) => pct(v, 2) },
    { field: "mae", headerName: "MAE", type: "number", width: 90, valueFormatter: (v: number) => num(v) },
    { field: "rmse", headerName: "RMSE", type: "number", width: 100, valueFormatter: (v: number) => num(v) },
    { field: "wape_fold_std", headerName: t.models.colStd, type: "number", width: 100, valueFormatter: (v: number) => num(v, 2) },
    { field: "coverage_80", headerName: t.models.colCoverage, type: "number", width: 130, valueFormatter: (v: number) => pct(v) },
    { field: "served", headerName: t.models.colServed, width: 80, valueFormatter: (v: boolean) => (v ? t.models.yes : "") },
  ];

  return (
    <DataGrid
      rows={models}
      columns={columns}
      getRowId={(row) => row.model}
      initialState={{ sorting: { sortModel: [{ field: "wape", sort: "asc" }] } }}
      density="compact"
      autoHeight
      hideFooter
      disableRowSelectionOnClick
      sx={{ "& .MuiDataGrid-columnHeaderTitle": { fontWeight: 600 } }}
    />
  );
}
