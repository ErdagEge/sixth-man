import { Layout } from './components/Layout'
import { DataStatusProvider } from './dataStatus'
import { PlayerPage } from './pages/PlayerPage'
import { PlayersPage } from './pages/PlayersPage'
import { useRoute } from './router'

export default function App() {
  const route = useRoute()
  return (
    <DataStatusProvider>
      <Layout route={route}>
        {route.page === 'player' ? <PlayerPage id={route.id} /> : <PlayersPage />}
      </Layout>
    </DataStatusProvider>
  )
}
