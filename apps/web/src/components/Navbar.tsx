import { Link as RouterLink } from "@tanstack/react-router";
import { Box, Stack, Link } from "@mui/joy";

export function Navbar() {
  return (
    <Box
      component="nav"
      sx={{
        px: 2,
        py: 1.5,
        borderBottom: "1px solid",
        borderColor: "neutral.outlinedBorder",
        bgcolor: "background.surface",
      }}
    >
      <Stack direction="row" spacing={3}>
        <Link component={RouterLink} to="/" level="title-md">
          Home
        </Link>
        <Link component={RouterLink} to="/sample-data" level="title-md">
          Sample data
        </Link>
        <Link component={RouterLink} to="/sample-runner" level="title-md">
          Sample runner
        </Link>
      </Stack>
    </Box>
  );
}
