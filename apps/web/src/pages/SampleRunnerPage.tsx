import { Suspense } from "react";
import { Box, CircularProgress, Stack, Typography } from "@mui/joy";
import { useApiSuspense, type Run } from "../lib/api";

const RUN_ID = "85f889613de5468995cd67ad20fb8e9b";

function SampleRunnerPageRecords() {
  const { data } = useApiSuspense<Run>(["run", RUN_ID], `/runs/${RUN_ID}`);
  return (
    <Stack spacing={1}>
      <Box
        sx={{
          p: 1.5,
          borderRadius: "sm",
          bgcolor: "neutral.softBg",
          border: "1px solid",
          borderColor: "neutral.outlinedBorder",
        }}
      >
        <Typography level="title-sm">
          {data.kind} · {data.status}
        </Typography>
        <Typography level="body-xs" textColor="text.secondary">
          {data.id} · {data.updated_at}
        </Typography>
        {data.error && (
          <Typography
            level="body-sm"
            textColor="danger.plainColor"
            sx={{ mt: 0.5 }}
          >
            {data.error}
          </Typography>
        )}
        <Typography
          level="body-sm"
          component="pre"
          sx={{ mt: 0.5, overflow: "auto", m: 0 }}
        >
          {JSON.stringify(data.output, null, 2)}
        </Typography>
      </Box>
    </Stack>
  );
}

export function SampleRunnerPage() {
  return (
    <Stack spacing={2}>
      <Typography level="h2">Sample Runner</Typography>
      <Suspense fallback={<CircularProgress />}>
        <SampleRunnerPageRecords />
      </Suspense>
    </Stack>
  );
}
