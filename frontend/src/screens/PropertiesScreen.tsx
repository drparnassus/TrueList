import { useEffect, useState, type FormEvent } from 'react'
import { getProperty, listProperties } from '../api'
import { ClusterView } from '../ClusterView'
import {
  displayValue,
  fieldLabel,
  formatMoney,
  formatWhen,
  isEstimateField,
  locationLine,
} from '../format'
import type { PropertyDetail, PropertySummary } from '../types'
import { Badge, Banner, Button, EmptyState, Field, PageHeader, Pager, Panel, inputClass } from '../ui'

const PAGE_SIZE = 50

const DETAIL_FIELDS = [
  'address',
  'city',
  'state',
  'zip',
  'property_type',
  'beds',
  'baths',
  'sqft',
  'year_built',
  'lot_sqft',
  'list_price',
  'arv_estimate',
  'repair_estimate',
  'rent_estimate_monthly',
  'days_listed',
  'status',
  'source',
  'listed_date',
] as const

export function PropertiesScreen({
  propertyId,
  onOpen,
  onBack,
}: {
  propertyId?: string
  onOpen: (id: string) => void
  onBack: () => void
}) {
  if (propertyId) {
    return <PropertyDetailScreen propertyId={propertyId} onBack={onBack} />
  }
  return <PropertyListScreen onOpen={onOpen} />
}

function PropertyListScreen({ onOpen }: { onOpen: (id: string) => void }) {
  const [q, setQ] = useState('')
  const [trusted, setTrusted] = useState('')
  const [items, setItems] = useState<PropertySummary[]>([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  async function load(search = q, trustedFilter = trusted, nextOffset = offset) {
    setLoading(true)
    try {
      const response = await listProperties({
        q: search || undefined,
        trusted: trustedFilter === '' ? undefined : trustedFilter === 'true',
        limit: PAGE_SIZE,
        offset: nextOffset,
      })
      setItems(response.items)
      setTotal(response.page.total)
      setOffset(nextOffset)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load properties.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
    // Initial list only.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    void load(q, trusted, 0)
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Properties"
        description="Open a house to see canonical values, estimate labels, cluster members, and the audit timeline."
      />
      <Panel>
        <form className="grid grid-cols-1 gap-3 sm:grid-cols-[minmax(0,1fr)_10rem_auto]" onSubmit={onSubmit}>
          <Field label="Search">
            <input
              className={inputClass}
              value={q}
              onChange={(event) => setQ(event.target.value)}
              placeholder="Address, city, or source"
            />
          </Field>
          <Field label="Trust">
            <select className={inputClass} value={trusted} onChange={(event) => setTrusted(event.target.value)}>
              <option value="">All</option>
              <option value="true">Trusted</option>
              <option value="false">Not trusted</option>
            </select>
          </Field>
          <div className="flex items-end">
            <Button type="submit">Apply</Button>
          </div>
        </form>
      </Panel>
      {error ? <Banner tone="error">{error}</Banner> : null}
      {loading ? <p className="text-sm text-stone-600">Loading properties…</p> : null}
      {!loading && items.length === 0 ? (
        <EmptyState title="No properties" body="Import a file, then resolve any open review items." />
      ) : null}
      {items.length > 0 ? (
        <Panel title={`${total} properties`}>
          <ul className="space-y-2">
            {items.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => onOpen(item.id)}
                  className="w-full rounded-xl border border-stone-200 px-3 py-3 text-left hover:bg-stone-50"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-medium text-stone-900">{locationLine(item)}</p>
                    <Badge tone={item.trusted ? 'good' : 'warn'}>
                      {item.trusted ? 'Trusted' : 'Held'}
                    </Badge>
                  </div>
                  <p className="mt-1 text-sm text-stone-600">
                    {formatMoney(item.list_price)} · {displayValue(item.status)} · {displayValue(item.source)}
                  </p>
                </button>
              </li>
            ))}
          </ul>
          <Pager
            total={total}
            limit={PAGE_SIZE}
            offset={offset}
            onOffset={(nextOffset) => {
              void load(q, trusted, nextOffset)
            }}
          />
        </Panel>
      ) : null}
    </div>
  )
}

function PropertyDetailScreen({ propertyId, onBack }: { propertyId: string; onBack: () => void }) {
  const [detail, setDetail] = useState<PropertyDetail | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const next = await getProperty(propertyId)
        if (!cancelled) {
          setDetail(next)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Could not load this property.')
        }
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [propertyId])

  return (
    <div className="space-y-5">
      <PageHeader
        title="Property detail"
        description="Canonical values, estimate labels, cluster members, and who changed what."
        actions={
          <Button type="button" tone="secondary" onClick={onBack}>
            Back to list
          </Button>
        }
      />
      {error ? <Banner tone="error">{error}</Banner> : null}
      {!detail && !error ? <p className="text-sm text-stone-600">Loading property…</p> : null}
      {detail ? (
        <>
          <Panel title={locationLine(detail)}>
            <div className="mb-4 flex flex-wrap gap-2">
              <Badge tone={detail.trusted ? 'good' : 'warn'}>
                {detail.trusted ? 'Trusted' : 'Held from export'}
              </Badge>
              {detail.last_review_edit_at ? (
                <Badge tone="info">Edited {formatWhen(detail.last_review_edit_at)}</Badge>
              ) : null}
            </div>
            <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {DETAIL_FIELDS.map((field) => {
                const estimate = isEstimateField(field) || detail.estimate_fields.includes(field)
                const value = detail[field]
                return (
                  <div key={field} className="rounded-xl bg-stone-50 px-3 py-3">
                    <dt className="text-xs uppercase tracking-wide text-stone-500">
                      {fieldLabel(field)}
                      {estimate ? ' · estimate' : ''}
                    </dt>
                    <dd className="mt-1 text-sm text-stone-900">
                      {field === 'list_price' || estimate ? formatMoney(typeof value === 'number' ? value : null) : displayValue(value)}
                    </dd>
                  </div>
                )
              })}
            </dl>
          </Panel>

          {detail.cluster ? (
            <Panel title="Duplicate cluster">
              <ClusterView cluster={detail.cluster} />
            </Panel>
          ) : null}

          <Panel title="History">
            {detail.audit_timeline.length === 0 ? (
              <EmptyState title="No history yet" body="Pipeline and review changes will appear here." />
            ) : (
              <ol className="space-y-3">
                {detail.audit_timeline.map((event) => (
                  <li key={event.id} className="rounded-xl border border-stone-200 p-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge>{event.actor}</Badge>
                      <span className="text-sm font-medium text-stone-900">{event.actor_detail}</span>
                    </div>
                    <p className="mt-2 text-sm text-stone-800">{event.reason}</p>
                    <p className="mt-1 text-sm text-stone-600">
                      {event.field ? `${fieldLabel(event.field)}: ` : ''}
                      {displayValue(event.old_value)} → {displayValue(event.new_value)}
                    </p>
                    <p className="mt-1 text-xs text-stone-500">{formatWhen(event.created_at)}</p>
                  </li>
                ))}
              </ol>
            )}
          </Panel>
        </>
      ) : null}
    </div>
  )
}
