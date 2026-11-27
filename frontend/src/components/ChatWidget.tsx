import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Crest } from './Motifs'
import { Link } from 'react-router-dom'
import { formatPrice } from '../api'
import { useAuth } from '../auth'
import { useChat } from '../chat'
import ProductImage from './ProductImage'

const SUGGESTIONS = ['Help me find a gift', 'Show me items under $50', 'Find something for game day', "What's available in my size?"]

export default function ChatWidget() {
  const { open, setOpen, messages, sending, send } = useChat()
  const { user } = useAuth()
  const [input, setInput] = useState('')
  const endRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end' })
  }, [messages, open, sending])

  useEffect(() => {
    if (open) inputRef.current?.focus()
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false)
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, setOpen])

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    const text = input
    setInput('')
    void send(text)
  }

  const fresh = messages.length === 1
  // keep the panel mounted briefly after closing so it can animate out
  const [visible, setVisible] = useState(open)
  useEffect(() => {
    if (open) setVisible(true)
    else {
      const t = setTimeout(() => setVisible(false), 220)
      return () => clearTimeout(t)
    }
  }, [open])

  return (
    <>
      {visible && (
        <section className={`chat-panel ${open ? 'is-open' : 'is-closing'}`} role="dialog" aria-label="Your Bulldog Concierge, the Campus Customs shopping assistant">
          <header className="chat-head">
            <div className="chat-avatar" aria-hidden="true">
              <Crest className="chat-avatar-crest" />
            </div>
            <div className="chat-head-text">
              <div className="chat-title">Your Bulldog Concierge</div>
              <div className="chat-status">
                <span className="dot dot-on" /> {user ? `Online · chatting as ${user.first_name}` : 'Online · guest chat (not saved)'}
              </div>
            </div>
            <button className="chat-close" aria-label="Close chat" onClick={() => setOpen(false)}>
              ✕
            </button>
          </header>

          <div className="chat-body" aria-live="polite">
            {messages.map((m, i) => (
              <div key={i} className={`msg msg-${m.role}`}>
                <div className={`bubble bubble-${m.role === 'error' ? 'notice' : m.role}`}>
                  {m.text}
                  {m.role === 'error' && m.retryText && (
                    <button className="retry" onClick={() => void send(m.retryText!)} disabled={sending}>
                      Try again
                    </button>
                  )}
                </div>
                {m.products && m.products.length > 0 && (
                  <div className="chat-cards">
                    {m.products.slice(0, 6).map((p) => (
                      <Link key={p.product_id} to={`/products/${p.product_id}`} className="chat-card">
                        <div className="chat-card-img">
                          <ProductImage src={p.image_url} alt={p.name} />
                        </div>
                        <div className="chat-card-body">
                          <span className="chat-card-name">{p.name}</span>
                          <span className="chat-card-price">
                            {formatPrice(p.price)}
                            {p.total_stock === 0 && <em> · Sold out</em>}
                          </span>
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="bubble bubble-assistant typing" aria-label="Assistant is typing">
                <span />
                <span />
                <span />
              </div>
            )}
            {fresh && !sending && (
              <div className="chat-suggestions">
                <span className="eyebrow">How can I help?</span>
                {SUGGESTIONS.map((s) => (
                  <button key={s} className="chip" onClick={() => void send(s)}>
                    {s}
                  </button>
                ))}
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form className="chat-input" onSubmit={onSubmit}>
            <input
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about products, sizes or gifts…"
              aria-label="Message"
              maxLength={1000}
            />
            <button className="btn btn-primary btn-sm" type="submit" disabled={!input.trim() || sending}>
              Send
            </button>
          </form>
        </section>
      )}

      <button
        className={`chat-fab ${open ? 'is-open' : ''}`}
        aria-label={open ? 'Close shopping assistant' : 'Open shopping assistant'}
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
      >
        {open ? (
          <span aria-hidden="true">✕</span>
        ) : (
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path
              d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 4v-4h0A2.5 2.5 0 0 1 4 13.5v-8Z"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinejoin="round"
            />
            <circle cx="9" cy="9.5" r="1" fill="currentColor" />
            <circle cx="12" cy="9.5" r="1" fill="currentColor" />
            <circle cx="15" cy="9.5" r="1" fill="currentColor" />
          </svg>
        )}
      </button>
    </>
  )
}
