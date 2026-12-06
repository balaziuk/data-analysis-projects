import { Chip, Stack, Table, TableBody, TableCell, TableContainer, TableHead, TableRow } from "@mui/material";
import { date, units, weekday } from "../format";
import { t } from "../strings";
import type { ForecastPoint } from "../types";

interface ForecastTableProps {
  points: ForecastPoint[];
}

export default function ForecastTable({ points }: ForecastTableProps) {
  return (
    <TableContainer sx={{ maxHeight: 420 }}>
      <Table size="small" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell>{t.forecast.colDate}</TableCell>
            <TableCell align="right">{t.forecast.colYhat}</TableCell>
            <TableCell align="right" sx={{ display: { xs: "none", sm: "table-cell" } }}>
              {t.forecast.colInterval}
            </TableCell>
            <TableCell align="right">{t.forecast.colPromo}</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {points.map((p) => (
            <TableRow key={p.date}>
              <TableCell sx={{ whiteSpace: "nowrap" }}>
                <Stack direction="row" spacing={1} alignItems="center">
                  <span>
                    {weekday(p.date)}, {date(p.date)}
                  </span>
                  {p.is_holiday === 1 && <Chip size="small" label={t.forecast.holiday} />}
                  {p.is_closed === 1 && <Chip size="small" label={t.forecast.closed} />}
                </Stack>
              </TableCell>
              <TableCell align="right" sx={{ fontVariantNumeric: "tabular-nums", fontWeight: 600 }}>
                {units(p.yhat)}
              </TableCell>
              <TableCell
                align="right"
                sx={{ fontVariantNumeric: "tabular-nums", color: "text.secondary", display: { xs: "none", sm: "table-cell" } }}
              >
                {units(p.lower)} – {units(p.upper)}
              </TableCell>
              <TableCell align="right" sx={{ fontVariantNumeric: "tabular-nums", color: "text.secondary" }}>
                {p.onpromotion} · {p.promo_source === "plan" ? t.forecast.planned : t.forecast.typical}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}
