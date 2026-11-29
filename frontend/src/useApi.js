import { useCallback, useEffect, useState } from 'react'

export const LIVE_REFRESH_MS = 15000

export function useApi(loader, params, options = {}) {
  const refreshMs = options.refreshMs || 0
  const key = JSON.stringify(params || {})
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState({
    data: null,
    loading: true,
    error: '',
    lastUpdated: null,
    refreshing: false,
    stale: false,
  })

  useEffect(() => {
    let cancelled = false
    let timer = null
    let loaded = false

    function load(background) {
      if (background) {
        setState((previous) => ({ ...previous, refreshing: true }))
      } else {
        setState((previous) => ({ ...previous, loading: true, error: '' }))
      }
      loader(JSON.parse(key))
        .then((data) => {
          if (cancelled) return
          loaded = true
          setState({
            data,
            loading: false,
            error: '',
            lastUpdated: Date.now(),
            refreshing: false,
            stale: false,
          })
        })
        .catch((error) => {
          if (cancelled) return
          setState((previous) =>
            loaded || previous.data
              ? { ...previous, loading: false, refreshing: false, stale: true }
              : {
                  data: null,
                  loading: false,
                  error: error.message,
                  lastUpdated: null,
                  refreshing: false,
                  stale: false,
                },
          )
        })
    }

    load(false)
    if (refreshMs > 0) {
      timer = setInterval(() => load(true), refreshMs)
    }

    return () => {
      cancelled = true
      if (timer) clearInterval(timer)
    }
  }, [key, attempt, refreshMs])

  const reload = useCallback(() => setAttempt((value) => value + 1), [])

  return { ...state, reload }
}
