import { createRootRoute, Outlet } from '@tanstack/react-router'
import { Box, Container } from '@mui/joy'
import { Navbar } from '../components/Navbar'

export const Route = createRootRoute({
  component: () => (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.body' }}>
      <Navbar />
      <Container maxWidth="lg" sx={{ py: 3 }}>
        <Outlet />
      </Container>
    </Box>
  ),
})
