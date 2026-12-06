import { Alert, Button } from "@mui/material";
import { ApiError } from "../api/client";
import { t } from "../strings";

interface ErrorStateProps {
  error: Error;
  onRetry?: () => void;
  retrying?: boolean;
}

export default function ErrorState({ error, onRetry, retrying = false }: ErrorStateProps) {
  const message = error instanceof ApiError ? error.message : t.errors.server;
  return (
    <Alert
      severity="error"
      action={
        onRetry && (
          <Button color="inherit" size="small" onClick={onRetry} disabled={retrying}>
            {t.errors.retry}
          </Button>
        )
      }
    >
      {message}
    </Alert>
  );
}
