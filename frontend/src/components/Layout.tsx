import { Alert, Anchor, AppShell, Button, Container, Group, Stack, Text, Title } from '@mantine/core'
import type { ReactNode } from 'react'
import { useDataStatus } from '../dataStatus'
import { fmtAgo, fmtDate } from '../format'
import { links, type Route } from '../router'

function StatusBanners() {
  const { status, error, refreshing } = useDataStatus()

  if (error) {
    return (
      <Alert color="red" title="Can't reach the backend">
        {error}
      </Alert>
    )
  }
  if (!status) return null

  const last = status.last_run
  const failed = last?.status === 'failed'
  return (
    <Stack gap="xs">
      {refreshing && (
        <Alert color="blue" title="Refreshing NBA data…">
          Downloading this season's player list and game logs from stats.nba.com. This usually takes a few seconds.
        </Alert>
      )}
      {failed && !refreshing && (
        <Alert color="red" title="The last refresh failed">
          <Text size="sm">{last?.message}</Text>
          <Text size="sm" mt={4}>
            {status.has_data
              ? `The numbers below are from the last successful refresh (games through ${fmtDate(status.data_through, true)}).`
              : 'There is no NBA data yet.'}
          </Text>
        </Alert>
      )}
      {!status.has_data && !refreshing && !failed && (
        <Alert color="yellow" title="No NBA data yet">
          Click <b>Refresh data</b> (top right) to download the {status.season} season's stats. It takes a few seconds.
        </Alert>
      )}
      {status.last_success?.message && !refreshing && (
        <Alert color="yellow">{status.last_success.message}</Alert>
      )}
    </Stack>
  )
}

function RefreshControl() {
  const { status, refreshing, startRefresh } = useDataStatus()
  return (
    <Group gap="sm" wrap="nowrap">
      {status?.has_data && (
        <Text size="sm" c="dimmed" visibleFrom="sm" ta="right" lh={1.3}>
          Games through <b>{fmtDate(status.data_through)}</b>
          <br />
          refreshed {fmtAgo(status.last_success?.finished_at)}
        </Text>
      )}
      <Button onClick={startRefresh} loading={refreshing} variant="light">
        Refresh data
      </Button>
    </Group>
  )
}

export function Layout({ route, children }: { route: Route; children: ReactNode }) {
  return (
    <AppShell header={{ height: 60 }} padding="md">
      <AppShell.Header>
        <Container size="xl" h="100%">
          <Group h="100%" justify="space-between" wrap="nowrap">
            <Group gap="xl" wrap="nowrap">
              <Anchor href={links.players} underline="never" c="inherit">
                <Title order={3}>Sixth Man</Title>
              </Anchor>
              <Anchor href={links.players} fw={route.page === 'players' ? 700 : 400}>
                Players
              </Anchor>
              <Anchor href={links.rankings} fw={route.page === 'rankings' ? 700 : 400}>
                Rankings
              </Anchor>
            </Group>
            <RefreshControl />
          </Group>
        </Container>
      </AppShell.Header>
      <AppShell.Main>
        <Container size="xl">
          <Stack gap="md">
            <StatusBanners />
            {children}
          </Stack>
        </Container>
      </AppShell.Main>
    </AppShell>
  )
}
