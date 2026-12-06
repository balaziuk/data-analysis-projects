import { Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";
import { units } from "../format";
import { t } from "../strings";
import type { TestMetrics } from "../types";

interface ConfusionMatrixProps {
  metrics: TestMetrics;
}

export default function ConfusionMatrix({ metrics }: ConfusionMatrixProps) {
  const text = t.models.confusion;
  return (
    <Table size="small">
      <TableHead>
        <TableRow>
          <TableCell>
            {text.actual} / {text.predicted.toLowerCase()}
          </TableCell>
          <TableCell align="right">{text.willStay}</TableCell>
          <TableCell align="right">{text.willLeave}</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        <TableRow>
          <TableCell>{text.stayed}</TableCell>
          <TableCell align="right">{units(metrics.tn)}</TableCell>
          <TableCell align="right">{units(metrics.fp)}</TableCell>
        </TableRow>
        <TableRow>
          <TableCell>{text.left}</TableCell>
          <TableCell align="right">{units(metrics.fn)}</TableCell>
          <TableCell align="right">{units(metrics.tp)}</TableCell>
        </TableRow>
      </TableBody>
    </Table>
  );
}
