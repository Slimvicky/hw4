// All data comes from the FastAPI backend (backend/main.py), which reads data/campus_customs.db.

export type SizeStock = { size: string; quantity: number; in_stock: boolean; low_stock: boolean }

export type Product = {
  product_id: string
  name: string
  garment_type: string
  category: string
  category_name: string
  description: string
  short_description: string
  description_missing: boolean
  colors: string[]
  color_families: string[]
  price: number
  image_url: string
  sizes: SizeStock[]
  total_stock: number
  sizes_in_stock: string[]
}

export type Filters = {
  categories: { slug: string; name: string; count: number; image_url: string }[]
  colors: { slug: string; name: string; count: number }[]
  price_min: number
  price_max: number
  product_count: number
}

export type User = { first_name: string }

export type Collection = { slug: string; name: string; tagline: string; count: number; products: Product[] }

// Chat: must match ChatRequest / ChatResponse / ChatHistoryMessage in backend/models.py
export type PageContext = { page: string; path: string; product_id: string | null }
export type ChatProduct = Pick<
  Product,
  'product_id' | 'name' | 'price' | 'image_url' | 'short_description' | 'category_name' | 'total_stock' | 'sizes_in_stock' | 'sizes'
>
export type ChatResponse = {
  reply: string
  products: ChatProduct[]
  display: 'none' | 'results'
  results_heading: string | null
  results: ChatProduct[]
  saved: boolean
}
export type ChatHistoryMessage = { role: 'user' | 'assistant'; content: string; products: ChatProduct[]; created_at: string }

export class ApiError extends Error {
  status: number
  fieldErrors: Record<string, string>
  constructor(message: string, status: number, fieldErrors: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.fieldErrors = fieldErrors
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, {
      credentials: 'same-origin',
      headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
      ...init,
    })
  } catch {
    throw new ApiError("We can't reach the store right now. Please check your connection and try again.", 0)
  }
  let data: unknown = null
  try {
    data = await res.json()
  } catch {
    /* non-JSON error page */
  }
  if (!res.ok) {
    const d = (data ?? {}) as { detail?: unknown; field_errors?: Record<string, string> }
    const message =
      typeof d.detail === 'string'
        ? d.detail
        : res.status >= 500
          ? 'Something went wrong on our side. Please try again shortly.'
          : 'Something went wrong. Please try again.'
    throw new ApiError(message, res.status, d.field_errors ?? {})
  }
  return data as T
}

export const formatPrice = (n: number) =>
  n.toLocaleString('en-US', { style: 'currency', currency: 'USD' })

export const api = {
  products: (params: Record<string, string>) =>
    request<{ count: number; products: Product[] }>(`/api/products?${new URLSearchParams(params)}`),
  product: (id: string) => request<Product>(`/api/products/${encodeURIComponent(id)}`),
  filters: () => request<Filters>('/api/filters'),
  featured: () => request<{ products: Product[] }>('/api/featured'),
  collections: () => request<{ collections: Collection[] }>('/api/collections'),

  me: () => request<{ user: User | null }>('/api/auth/me'),
  login: (email: string, password: string) =>
    request<{ user: User }>('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  logout: () => request<{ message: string }>('/api/auth/logout', { method: 'POST' }),
  register: (body: {
    first_name: string
    last_name: string
    email: string
    password: string
    confirm_password: string
  }) => request<{ message: string }>('/api/auth/register', { method: 'POST', body: JSON.stringify(body) }),
  account: () => request<{ first_name: string; message: string }>('/api/account'),

  chat: (message: string, context: PageContext) =>
    request<ChatResponse>('/api/chat', { method: 'POST', body: JSON.stringify({ message, context }) }),
  chatHistory: () => request<ChatHistoryMessage[]>('/api/chat/history'),
}
