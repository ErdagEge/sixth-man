import { useEffect, useState } from 'react'
import { ApiError } from './api'

export interface ApiState<T> {
  data: T | null
  error: string | null
  loading: boolean
}

/** Load something from the backend; reloads whenever `deps` change. Keeps the
 *  previous data on screen while the next request is in flight. */
export function useApi<T>(load: () => Promise<T>, deps: unknown[]): ApiState<T> {
  const key = JSON.stringify(deps)
  const [result, setResult] = useState<{ key: string | null; data: T | null; error: string | null }>({
    key: null,
    data: null,
    error: null,
  })

  useEffect(() => {
    let cancelled = false
    load()
      .then((data) => !cancelled && setResult({ key, data, error: null }))
      .catch((err: unknown) => {
        if (cancelled) return
        const message = err instanceof ApiError || err instanceof Error ? err.message : String(err)
        setResult({ key, data: null, error: message })
      })
    return () => {
      cancelled = true
    }
    // `load` is a new function each render; `key` captures what it depends on.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])

  return { data: result.data, error: result.error, loading: result.key !== key }
}
