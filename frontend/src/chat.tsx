import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api, ApiError, type ChatProduct, type PageContext } from './api'
import { useAuth } from './auth'

export type ChatMessage = {
  role: 'assistant' | 'user' | 'error'
  text: string
  products?: ChatProduct[]
  retryText?: string // for errors: the message to send again
}

export type ChatResults = { heading: string; products: ChatProduct[]; query: string }

type ChatState = {
  open: boolean
  setOpen: (o: boolean | ((o: boolean) => boolean)) => void
  messages: ChatMessage[]
  sending: boolean
  send: (text: string) => Promise<void>
  results: ChatResults | null
  clearResults: () => void
  historyLoaded: boolean
}

const WELCOME: ChatMessage = {
  role: 'assistant',
  text: "Welcome to Campus Customs! I'm your Bulldog Concierge. Tell me who you're shopping for, your size or your budget, and I'll find the right Yale piece, with real prices and live stock.",
}

const ChatContext = createContext<ChatState | null>(null)

// Tells the assistant which page the customer is on (and which product, on a product page).
function pageContext(pathname: string): PageContext {
  const m = pathname.match(/^\/products\/([^/]+)$/)
  if (m) return { page: 'product', path: pathname, product_id: decodeURIComponent(m[1]) }
  const map: Record<string, string> = {
    '/': 'home', '/products': 'products', '/about': 'about', '/login': 'login', '/register': 'register', '/account': 'account',
  }
  return { page: map[pathname] ?? 'other', path: pathname, product_id: null }
}

export function ChatProvider({ children }: { children: ReactNode }) {
  const { user, ready } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME])
  const [sending, setSending] = useState(false)
  const [results, setResults] = useState<ChatResults | null>(null)
  const [historyLoaded, setHistoryLoaded] = useState(false)
  const pathRef = useRef(location.pathname)
  pathRef.current = location.pathname

  // When the signed-in customer changes (log in / log out), reset the chat and load
  // that customer's own saved conversation. Logging out clears everything on screen.
  useEffect(() => {
    if (!ready) return
    setMessages([WELCOME])
    setResults(null)
    setHistoryLoaded(false)
    if (!user) return
    api
      .chatHistory()
      .then((h) => {
        if (h.length) {
          setMessages([
            { role: 'assistant', text: `Welcome back, ${user.first_name}! Here's our conversation so far.` },
            ...h.map((m) => ({ role: m.role, text: m.content, products: m.products })),
          ])
        }
      })
      .catch(() => undefined)
      .finally(() => setHistoryLoaded(true))
  }, [user, ready])

  const send = useCallback(
    async (text: string) => {
      const message = text.trim()
      if (!message || sending) return
      setMessages((m) => [...m.filter((x) => !(x.role === 'error' && x.retryText === message)), { role: 'user', text: message }])
      setSending(true)
      try {
        const r = await api.chat(message, pageContext(pathRef.current))
        setMessages((m) => [...m, { role: 'assistant', text: r.reply, products: r.products }])
        if (r.display === 'results') {
          setResults({ heading: r.results_heading || 'Results from your chat', products: r.results, query: message })
          // Show the results on the Products page; the chat stays open.
          navigate('/products?view=assistant', { replace: pathRef.current === '/products' })
        }
      } catch (e) {
        const msg =
          e instanceof ApiError && e.status !== 0
            ? e.message
            : "I can't reach the assistant right now. Please check your connection and try again."
        setMessages((m) => [...m, { role: 'error', text: msg, retryText: message }])
      } finally {
        setSending(false)
      }
    },
    [sending, navigate],
  )

  const clearResults = useCallback(() => setResults(null), [])

  return (
    <ChatContext.Provider value={{ open, setOpen, messages, sending, send, results, clearResults, historyLoaded }}>
      {children}
    </ChatContext.Provider>
  )
}

export function useChat() {
  const ctx = useContext(ChatContext)
  if (!ctx) throw new Error('useChat must be used inside ChatProvider')
  return ctx
}
