import { Suspense } from "react";
import { Box, CircularProgress, Stack, Typography } from "@mui/joy";
import { useApiSuspense, type RawRecord } from "../lib/api";

function SampleDataPageRecords() {
  const { data } = useApiSuspense<RawRecord[]>(
    ["raw", "extract_result"],
    "/raw",
    { params: { source: "extract_result", limit: 10 } },
  );
  return (
    <Stack spacing={1}>
      {data.map((record) => (
        <Box
          key={record.id}
          sx={{
            p: 1.5,
            borderRadius: "sm",
            bgcolor: "neutral.softBg",
            border: "1px solid",
            borderColor: "neutral.outlinedBorder",
          }}
        >
          <Typography level="title-sm">#{record.id}</Typography>
          <Typography level="body-xs" textColor="text.secondary">
            {record.created_at}
          </Typography>
          <Typography
            level="body-sm"
            component="pre"
            sx={{ mt: 0.5, overflow: "auto", m: 0 }}
          >
            {JSON.stringify(record.data, null, 2)}
          </Typography>
        </Box>
      ))}
    </Stack>
  );
}

export function SampleDataPage() {
  return (
    <Stack spacing={2}>
      <Typography level="h2">Sample Data</Typography>
      <Suspense fallback={<CircularProgress />}>
        <SampleDataPageRecords />
      </Suspense>
    </Stack>
  );
}
