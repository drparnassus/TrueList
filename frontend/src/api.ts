import type {
  ClusterDetail,
  ImportCreateResponse,
  ImportDetail,
  ImportListResponse,
  PropertyDetail,
  PropertyListResponse,
  ReviewActionResponse,
  ReviewItemListResponse,
} from './types'

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, message: string, detail: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

function messageFromDetail(detail: unknown, fallback: string): string {
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (detail && typeof detail === 'object') {
    const record = detail as Record<string, unknown>
    if (typeof record.error_message === 'string' && record.error_message.trim()) {
      return record.error_message
    }
    if (typeof record.detail === 'string' && record.detail.trim()) {
      return record.detail
    }
  }
  return fallback
}

async function parseError(response: Response): Promise<ApiError> {
  let detail: unknown = null
  try {
    const body = (await response.json()) as { detail?: unknown }
    detail = body.detail ?? body
  } catch {
    detail = null
  }
  return new ApiError(
    response.status,
    messageFromDetail(detail, `Request failed (${response.status})`),
    detail,
  )
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (!response.ok) {
    throw await parseError(response)
  }
  return (await response.json()) as T
}

function query(params: Record<string, string | number | boolean | undefined | null>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') {
      continue
    }
    search.set(key, String(value))
  }
  const encoded = search.toString()
  return encoded ? `?${encoded}` : ''
}

export async function createImport(file: File): Promise<ImportCreateResponse> {
  const body = new FormData()
  body.append('file', file)
  const response = await fetch('/api/imports', { method: 'POST', body })
  if (!response.ok) {
    throw await parseError(response)
  }
  return (await response.json()) as ImportCreateResponse
}

export function listImports(params: {
  status?: string
  limit?: number
  offset?: number
} = {}): Promise<ImportListResponse> {
  return request(`/api/imports${query(params)}`)
}

export function getImport(id: string): Promise<ImportDetail> {
  return request(`/api/imports/${id}`)
}

export function listReviewItems(params: {
  status?: string
  import_id?: string
  kind?: string
  limit?: number
  offset?: number
} = {}): Promise<ReviewItemListResponse> {
  return request(`/api/review-items${query(params)}`)
}

export function approveReviewItem(id: string, reason: string): Promise<ReviewActionResponse> {
  return request(`/api/review-items/${id}/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason, actor: 'reviewer' }),
  })
}

export function rejectReviewItem(id: string, reason: string): Promise<ReviewActionResponse> {
  return request(`/api/review-items/${id}/reject`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason, actor: 'reviewer' }),
  })
}

export function editReviewItem(
  id: string,
  values: Record<string, unknown>,
  reason: string,
): Promise<ReviewActionResponse> {
  return request(`/api/review-items/${id}/edit`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ values, reason, actor: 'reviewer' }),
  })
}

export function getCluster(id: string): Promise<ClusterDetail> {
  return request(`/api/clusters/${id}`)
}

export function listProperties(params: {
  trusted?: boolean
  city?: string
  state?: string
  source?: string
  status?: string
  q?: string
  limit?: number
  offset?: number
} = {}): Promise<PropertyListResponse> {
  return request(`/api/properties${query(params)}`)
}

export function getProperty(id: string): Promise<PropertyDetail> {
  return request(`/api/properties/${id}`)
}

export async function downloadTrustedCsv(): Promise<void> {
  const response = await fetch('/api/exports/properties.csv')
  if (!response.ok) {
    throw await parseError(response)
  }
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'properties.csv'
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}
