// Keeps track of what data the backend has and runs the "Refresh data" button.
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { api, ApiError, type StatusResponse } from './api'

interface DataStatus {
  status: StatusResponse | null
  /** Error talking to the backend itself (not a failed refresh). */
  error: string | null
  refreshing: boolean
  startRefresh: () => Promise<void>
}

const Ctx = createContext<DataStatus | null>(null)
const POLL_MS = 1500

export function DataStatusProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<StatusResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [starting, setStarting] = useState(false)
  const timer = useRef<number | undefined>(undefined)

  // Check the status now; while a refresh runs, keep checking until it finishes.
  const check = useCallback(() => {
    window.clearTimeout(timer.current)
    const tick = async () => {
      try {
        const next = await api.status()
        setStatus(next)
        setError(null)
        if (next.refreshing) timer.current = window.setTimeout(tick, POLL_MS)
      } catch (err) {
        setError(err instanceof ApiError ? err.message : String(err))
      }
    }
    void tick()
  }, [])

  useEffect(() => {
    check()
    // Also notice refreshes made elsewhere (e.g. the `ingest` command): re-check
    // every minute and whenever this tab comes back into view.
    const every = window.setInterval(check, 60_000)
    const onVisible = () => document.visibilityState === 'visible' && check()
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      window.clearTimeout(timer.current)
      window.clearInterval(every)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [check])

  const startRefresh = useCallback(async () => {
    setStarting(true)
    try {
      await api.refresh()
    } catch {
      // 409 = a refresh is already running; other problems show up in the next status check.
    } finally {
      setStarting(false)
      check()
    }
  }, [check])

  const refreshing = starting || Boolean(status?.refreshing)
  return <Ctx.Provider value={{ status, error, refreshing, startRefresh }}>{children}</Ctx.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useDataStatus(): DataStatus {
  const value = useContext(Ctx)
  if (!value) throw new Error('useDataStatus must be used inside DataStatusProvider')
  return value
}
