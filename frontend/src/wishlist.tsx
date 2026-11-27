import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { useAuth } from './auth'

// Favorites. Signed-in customers: saved in the database through the backend (kept after logging out).
// Guests: saved in this browser only (localStorage), and moved into the account when they log in.
const LOCAL_KEY = 'cc_wishlist'

type WishlistState = { ids: string[]; has: (id: string) => boolean; toggle: (id: string) => Promise<void>; ready: boolean }
const WishlistContext = createContext<WishlistState | null>(null)

const readLocal = (): string[] => {
  try {
    const v = JSON.parse(localStorage.getItem(LOCAL_KEY) ?? '[]')
    return Array.isArray(v) ? v.filter((x) => typeof x === 'string') : []
  } catch {
    return []
  }
}
const writeLocal = (ids: string[]) => localStorage.setItem(LOCAL_KEY, JSON.stringify(ids))

async function call(method: string, path: string, body?: unknown): Promise<string[]> {
  const r = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!r.ok) throw new Error(String(r.status))
  return ((await r.json()) as { product_ids: string[] }).product_ids
}

export function WishlistProvider({ children }: { children: ReactNode }) {
  const { user, ready: authReady } = useAuth()
  const [ids, setIds] = useState<string[]>([])
  const [ready, setReady] = useState(false)
  const signedIn = useRef(false)

  useEffect(() => {
    if (!authReady) return
    signedIn.current = !!user
    setReady(false)
    if (!user) {
      setIds(readLocal())
      setReady(true)
      return
    }
    const guestIds = readLocal()
    const load = guestIds.length ? call('POST', '/api/wishlist', { product_ids: guestIds }) : call('GET', '/api/wishlist')
    load
      .then((server) => {
        if (guestIds.length) writeLocal([]) // moved into the account
        setIds(server)
      })
      .catch(() => setIds([]))
      .finally(() => setReady(true))
  }, [user, authReady])

  const toggle = useCallback(
    async (id: string) => {
      const on = ids.includes(id)
      const next = on ? ids.filter((x) => x !== id) : [id, ...ids]
      setIds(next) // update immediately; roll back if the server refuses
      if (!signedIn.current) {
        writeLocal(next)
        return
      }
      try {
        setIds(on ? await call('DELETE', `/api/wishlist/${encodeURIComponent(id)}`) : await call('POST', '/api/wishlist', { product_ids: [id] }))
      } catch {
        setIds(ids)
      }
    },
    [ids],
  )

  return (
    <WishlistContext.Provider value={{ ids, has: (id) => ids.includes(id), toggle, ready }}>{children}</WishlistContext.Provider>
  )
}

export function useWishlist() {
  const ctx = useContext(WishlistContext)
  if (!ctx) throw new Error('useWishlist must be used inside WishlistProvider')
  return ctx
}
