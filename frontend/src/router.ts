// Tiny hash-based page switching: #/players, #/player/123. No extra library needed.
import { useEffect, useState } from 'react'

export type Route = { page: 'players' } | { page: 'player'; id: number }

function parse(hash: string): Route {
  const match = hash.match(/^#\/player\/(\d+)/)
  if (match) return { page: 'player', id: Number(match[1]) }
  return { page: 'players' }
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parse(window.location.hash))
  useEffect(() => {
    const onChange = () => {
      setRoute(parse(window.location.hash))
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}

export const links = {
  players: '#/players',
  player: (id: number) => `#/player/${id}`,
}
