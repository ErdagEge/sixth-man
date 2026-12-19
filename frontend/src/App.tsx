import { Alert, Container, Loader, Stack, Text, Title } from '@mantine/core'
import { useEffect, useState } from 'react'

type BackendState =
  | { kind: 'loading' }
  | { kind: 'ok'; message: string }
  | { kind: 'error'; detail: string }

export default function App() {
  const [backend, setBackend] = useState<BackendState>({ kind: 'loading' })

  useEffect(() => {
    fetch('/api/hello')
      .then(async (res) => {
        if (!res.ok) throw new Error(`Backend answered with status ${res.status}`)
        const body: { message: string } = await res.json()
        setBackend({ kind: 'ok', message: body.message })
      })
      .catch((err: unknown) => {
        setBackend({ kind: 'error', detail: err instanceof Error ? err.message : String(err) })
      })
  }, [])

  return (
    <Container size="sm" py="xl">
      <Stack gap="md">
        <Title order={1}>Hello</Title>
        <Text c="dimmed">Sixth Man: fantasy NBA tool</Text>

        {backend.kind === 'loading' && <Loader size="sm" />}
        {backend.kind === 'ok' && (
          <Alert color="green" title="Backend connected">
            {backend.message}
          </Alert>
        )}
        {backend.kind === 'error' && (
          <Alert color="red" title="Can't reach the backend">
            {backend.detail}. Is it running? Start everything with <code>./start.sh</code>.
          </Alert>
        )}
      </Stack>
    </Container>
  )
}
