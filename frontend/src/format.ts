import {
  ESTIMATE_FIELDS,
  type ProblemTypeCounts,
  type ReviewItemKind,
} from './types'

const FIELD_LABELS: Record<string, string> = {
  record_id: 'Record id',
  id: 'Inbound id',
  address: 'Address',
  city: 'City',
  state: 'State',
  zip: 'ZIP',
  property_type: 'Property type',
  beds: 'Beds',
  baths: 'Baths',
  sqft: 'Sqft',
  year_built: 'Year built',
  lot_sqft: 'Lot sqft',
  list_price: 'List price',
  arv_estimate: 'ARV estimate',
  repair_estimate: 'Repair estimate',
  rent_estimate_monthly: 'Monthly rent estimate',
  days_listed: 'Days listed',
  status: 'Status',
  source: 'Source',
  listed_date: 'Listed date',
}

const KIND_LABELS: Record<ReviewItemKind, string> = {
  missing_required: 'Missing required',
  invalid_value: 'Invalid value',
  ambiguous_date: 'Ambiguous date',
  suspicious_value: 'Suspicious value',
  field_conflict: 'Field conflict',
  weak_match: 'Weak match',
  import_conflict: 'Import conflict',
}

export function fieldLabel(name: string): string {
  return FIELD_LABELS[name] ?? name.replaceAll('_', ' ')
}

export function isEstimateField(name: string): boolean {
  return (ESTIMATE_FIELDS as readonly string[]).includes(name)
}

export function kindLabel(kind: ReviewItemKind): string {
  return KIND_LABELS[kind]
}

export function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === '') {
    return '—'
  }
  if (typeof value === 'boolean') {
    return value ? 'Yes' : 'No'
  }
  if (typeof value === 'number') {
    return Number.isInteger(value) ? String(value) : String(value)
  }
  if (typeof value === 'string') {
    return value
  }
  try {
    return JSON.stringify(value)
  } catch {
    return String(value)
  }
}

export function formatMoney(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return '—'
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatScore(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return '—'
  }
  return `${Math.round(value * 10) / 10}`
}

export function formatWhen(value: string | null | undefined): string {
  if (!value) {
    return '—'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return date.toLocaleString()
}

export function problemCount(counts: ProblemTypeCounts, key: string): number {
  if (key === 'schema') {
    return counts.schema ?? counts.schema_errors ?? 0
  }
  const value = counts[key as keyof ProblemTypeCounts]
  return typeof value === 'number' ? value : 0
}

export function locationLine(parts: {
  address?: string | null
  city?: string | null
  state?: string | null
  zip?: string | null
}): string {
  const cityState = [parts.city, parts.state].filter(Boolean).join(', ')
  return [parts.address, cityState, parts.zip].filter(Boolean).join(' · ') || 'Untitled property'
}
