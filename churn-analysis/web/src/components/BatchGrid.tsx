import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import { useMemo } from "react";
import { num, share } from "../format";
import { t, valueName } from "../strings";
import type { BatchCustomer } from "../types";
import RiskChip from "./RiskChip";

interface BatchGridProps {
  customers: BatchCustomer[];
}

// Row id is the position: customerID may repeat in a user's file or be empty.
type Row = BatchCustomer & { id: number };

const columns: GridColDef<Row>[] = [
  { field: "customerID", headerName: t.batch.columns.id, flex: 1, minWidth: 130 },
  {
    field: "churn_probability",
    headerName: t.batch.columns.probability,
    type: "number",
    width: 150,
    valueFormatter: (value: number) => share(value),
  },
  {
    field: "risk_level",
    headerName: t.batch.columns.risk,
    width: 120,
    // Sorted by probability, because alphabetical order of the level names means nothing.
    sortComparator: (_a, _b, cellA, cellB) =>
      (cellA.api.getCellValue(cellA.id, "churn_probability") as number) -
      (cellB.api.getCellValue(cellB.id, "churn_probability") as number),
    renderCell: ({ row }) => <RiskChip level={row.risk_level} />,
  },
  { field: "tenure", headerName: t.batch.columns.tenure, type: "number", width: 105 },
  {
    field: "Contract",
    headerName: t.batch.columns.contract,
    width: 135,
    valueFormatter: (value: string) => valueName(value),
  },
  {
    field: "MonthlyCharges",
    headerName: t.batch.columns.charges,
    type: "number",
    width: 135,
    valueFormatter: (value: number) => num(value, 2),
  },
];

export default function BatchGrid({ customers }: BatchGridProps) {
  const rows = useMemo<Row[]>(() => customers.map((customer, id) => ({ ...customer, id })), [customers]);

  return (
    <DataGrid
      rows={rows}
      columns={columns}
      initialState={{
        sorting: { sortModel: [{ field: "churn_probability", sort: "desc" }] },
        pagination: { paginationModel: { pageSize: 25 } },
      }}
      pageSizeOptions={[25, 50, 100]}
      density="compact"
      autoHeight
      disableRowSelectionOnClick
      sx={{ "& .MuiDataGrid-columnHeaderTitle": { fontWeight: 600 } }}
    />
  );
}
