import { Table, TableBody, TableCell, TableContainer, TableHead, TableRow } from "@mui/material";
import { pct } from "../format";
import { familyName, modelName } from "../strings";
import { palette } from "../theme";
import type { ModelMetrics } from "../types";

interface FamilyWapeTableProps {
  models: ModelMetrics[];
  families: string[];
}

export default function FamilyWapeTable({ models, families }: FamilyWapeTableProps) {
  return (
    <TableContainer sx={{ overflowX: "auto" }}>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell />
            {models.map((m) => (
              <TableCell key={m.model} align="right" sx={{ color: "text.secondary", fontWeight: 600, whiteSpace: "nowrap" }}>
                {modelName(m.model)}
              </TableCell>
            ))}
          </TableRow>
        </TableHead>
        <TableBody>
          {families.map((family) => {
            const values = models.map((m) => m.by_family[family]);
            const min = Math.min(...values);
            return (
              <TableRow key={family}>
                <TableCell sx={{ whiteSpace: "nowrap" }}>{familyName(family)}</TableCell>
                {values.map((v, i) => (
                  <TableCell
                    key={models[i].model}
                    align="right"
                    sx={{ fontVariantNumeric: "tabular-nums", fontWeight: v === min ? 700 : 400, color: v === min ? palette.ink : palette.muted }}
                  >
                    {pct(v)}
                  </TableCell>
                ))}
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </TableContainer>
  );
}
