import { useEffect, useMemo, useState } from 'react'
import {
  approveReviewItem,
  editReviewItem,
  getCluster,
  getProperty,
  listReviewItems,
  rejectReviewItem,
} from '../api'
import { ClusterView } from '../ClusterView'
import { displayValue, fieldLabel, formatWhen, isEstimateField, kindLabel } from '../format'
import { IconCheck, IconClose, IconPencil } from '../icons'
import type {
  ClusterDetail,
  PropertyDetail,
  ReviewItemDetail,
  ReviewItemKind,
  ReviewItemSummary,
} from '../types'
import { CATALOG_FIELDS } from '../types'
import {
  Badge,
  Banner,
  Button,
  EmptyState,
  Field,
  PageHeader,
  Pager,
  Panel,
  inputClass,
} from '../ui'

import { StatusBadge } from './ImportScreen'

const PAGE_SIZE = 50

const KINDS: Array<ReviewItemKind | ''> = [
  '',
  'missing_required',
  'invalid_value',
  'ambiguous_date',
  'suspicious_value',
  'field_conflict',
  'weak_match',
  'import_conflict',
]

export function ReviewScreen({
  selectedId,
  onSelect,
}: {
  selectedId?: string
  onSelect: (id?: string) => void
}) {
  const [status, setStatus] = useState('open')
  const [kind, setKind] = useState('')
  const [items, setItems] = useState<ReviewItemSummary[]>([])
  const [selectedItem, setSelectedItem] = useState<ReviewItemSummary | null>(null)
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  async function findSelected(id: string): Promise<ReviewItemSummary | null> {
    let nextOffset = 0
    while (true) {
      const response = await listReviewItems({
        status: status || undefined,
        kind: kind || undefined,
        limit: PAGE_SIZE,
        offset: nextOffset,
      })
      const match = response.items.find((item) => item.id === id)
      if (match) {
        return match
      }
      nextOffset += PAGE_SIZE
      if (nextOffset >= response.page.total) {
        return null
      }
    }
  }

  async function load(nextOffset = offset) {
    setLoading(true)
    try {
      const response = await listReviewItems({
        status: status || undefined,
        kind: kind || undefined,
        limit: PAGE_SIZE,
        offset: nextOffset,
      })
      setItems(response.items)
      setTotal(response.page.total)
      setError(null)
      const pageMatch = selectedId ? response.items.find((item) => item.id === selectedId) ?? null : null
      if (pageMatch) {
        setSelectedItem(pageMatch)
      } else if (selectedId) {
        const found = await findSelected(selectedId)
        setSelectedItem(found)
        if (!found && response.items[0]) {
          onSelect(response.items[0].id)
        }
      } else if (response.items[0]) {
        onSelect(response.items[0].id)
        setSelectedItem(response.items[0])
      } else {
        setSelectedItem(null)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load the review queue.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    setOffset(0)
    void load(0)
    // Reload when filters change. Selection is handled after the list returns.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, kind])

  useEffect(() => {
    if (!selectedId) {
      return
    }
    const pageMatch = items.find((item) => item.id === selectedId)
    if (pageMatch) {
      setSelectedItem(pageMatch)
      return
    }
    let cancelled = false
    void findSelected(selectedId).then((found) => {
      if (!cancelled) {
        setSelectedItem(found)
      }
    })
    return () => {
      cancelled = true
    }
    // Look up a selected item even when it is not on the current page.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [items, selectedId, status, kind])

  const selected = selectedItem && selectedItem.id === selectedId ? selectedItem : items.find((item) => item.id === selectedId) ?? null

  return (
    <div className="space-y-5">
      <PageHeader
        title="Review queue"
        description="Approve, reject, or edit items that still need a human decision. Cluster members stay visible on the item."
      />
      <Panel>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <Field label="Status">
            <select className={inputClass} value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="open">Open</option>
              <option value="approved">Approved</option>
              <option value="rejected">Rejected</option>
              <option value="edited">Edited</option>
              <option value="">All</option>
            </select>
          </Field>
          <Field label="Kind">
            <select className={inputClass} value={kind} onChange={(event) => setKind(event.target.value)}>
              {KINDS.map((value) => (
                <option key={value || 'all'} value={value}>
                  {value ? kindLabel(value) : 'All kinds'}
                </option>
              ))}
            </select>
          </Field>
        </div>
      </Panel>

      {error ? <Banner tone="error">{error}</Banner> : null}
      {loading ? <p className="text-sm text-stone-600">Loading review items…</p> : null}
      {!loading && items.length === 0 ? (
        <EmptyState title="No review items" body="Nothing matches these filters." />
      ) : null}

      {items.length > 0 ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,18rem)_minmax(0,1fr)]">
          <Panel title={`${total} items`}>
            <ul className="space-y-2">
              {items.map((item) => (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => onSelect(item.id)}
                    className={`w-full rounded-xl border px-3 py-3 text-left ${
                      item.id === selectedId
                        ? 'border-teal-700 bg-teal-50'
                        : 'border-stone-200 bg-white'
                    }`}
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-medium text-stone-900">{kindLabel(item.kind)}</span>
                      <StatusBadge status={item.status} />
                    </div>
                    <p className="mt-1 line-clamp-2 text-sm text-stone-600">{item.reason}</p>
                  </button>
                </li>
              ))}
            </ul>
            <Pager
              total={total}
              limit={PAGE_SIZE}
              offset={offset}
              onOffset={(nextOffset) => {
                setOffset(nextOffset)
                void load(nextOffset)
              }}
            />
          </Panel>
          {selected ? (
            <ReviewDetail
              item={selected}
              onResolved={() => {
                void load()
              }}
            />
          ) : (
            <EmptyState title="Select an item" body="Choose a queue item to approve, reject, or edit." />
          )}
        </div>
      ) : null}
    </div>
  )
}

function ReviewDetail({
  item,
  onResolved,
}: {
  item: ReviewItemSummary
  onResolved: () => void
}) {
  const [cluster, setCluster] = useState<ClusterDetail | null>(null)
  const [property, setProperty] = useState<PropertyDetail | null>(null)
  const [resolved, setResolved] = useState<ReviewItemDetail | null>(null)
  const [reason, setReason] = useState('')
  const [editValues, setEditValues] = useState<Record<string, string>>({})
  const [originalValues, setOriginalValues] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    setResolved(null)
    setReason('')
    setError(null)
    setNotice(null)
    setCluster(null)
    setProperty(null)
    const nextValues: Record<string, string> = {}
    for (const field of item.field ? [item.field] : ['address', 'city', 'state', 'zip', 'list_price']) {
      nextValues[field] = ''
    }
    setEditValues(nextValues)
    setOriginalValues(nextValues)

    async function loadContext() {
      try {
        if (item.cluster_id) {
          const detail = await getCluster(item.cluster_id)
          setCluster(detail)
          const member = detail.members.find((row) => row.record_id === item.record_id) ?? detail.members[0]
          if (member) {
            const filled: Record<string, string> = {}
            for (const field of item.field ? [item.field] : CATALOG_FIELDS) {
              const value = member.working_values[field]
              filled[field] = value === null || value === undefined ? '' : String(value)
            }
            setEditValues(filled)
            setOriginalValues(filled)
          }
        }
        if (item.property_id) {
          const detail = await getProperty(item.property_id)
          setProperty(detail)
          if (!item.cluster_id) {
            const filled: Record<string, string> = {}
            for (const field of item.field ? [item.field] : ['address', 'city', 'state', 'zip', 'list_price']) {
              const value = detail[field as keyof PropertyDetail]
              filled[field] = value === null || value === undefined ? '' : String(value)
            }
            setEditValues(filled)
            setOriginalValues(filled)
          }
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Could not load item context.')
      }
    }

    void loadContext()
  }, [item])

  const editFields = useMemo(() => Object.keys(editValues), [editValues])

  async function run(action: 'approve' | 'reject' | 'edit') {
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      const result =
        action === 'approve'
          ? await approveReviewItem(item.id, reason || defaultReason(action, item))
          : action === 'reject'
            ? await rejectReviewItem(item.id, reason || defaultReason(action, item))
            : await editReviewItem(
                item.id,
                changedEditValues(editValues, originalValues, item.field),
                reason || defaultReason(action, item),
              )
      setResolved(result.item)
      setNotice(`Item ${result.item.status}.`)
      onResolved()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Review action failed.')
    } finally {
      setBusy(false)
    }
  }

  const open = item.status === 'open' && !resolved

  return (
    <Panel title={kindLabel(item.kind)}>
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status={resolved?.status ?? item.status} />
          {item.field ? <Badge>{fieldLabel(item.field)}</Badge> : null}
        </div>
        <p className="text-sm text-stone-800">{item.reason}</p>
        <p className="text-xs text-stone-500">Opened {formatWhen(item.created_at)}</p>

        {resolved ? (
          <div className="space-y-2 rounded-xl bg-stone-50 p-3 text-sm">
            <p>
              Current value: {displayValue(resolved.current_value)}
            </p>
            <p>
              Proposed value: {displayValue(resolved.proposed_value)}
            </p>
            {resolved.resolution ? <p>Resolution: {displayValue(resolved.resolution)}</p> : null}
          </div>
        ) : null}

        {property ? (
          <div className="rounded-xl border border-stone-200 p-3">
            <p className="text-sm font-medium text-stone-900">Linked property</p>
            <p className="mt-1 text-sm text-stone-700">
              {displayValue(property.address)}, {displayValue(property.city)} {displayValue(property.state)}
            </p>
            <p className="text-sm text-stone-600">
              List price {displayValue(property.list_price)} · {property.trusted ? 'Trusted' : 'Not trusted'}
            </p>
          </div>
        ) : null}

        {cluster ? (
          <div>
            <h3 className="mb-2 text-sm font-semibold text-stone-900">Cluster members</h3>
            <ClusterView cluster={cluster} />
          </div>
        ) : null}

        {error ? <Banner tone="error">{error}</Banner> : null}
        {notice ? <Banner tone="ok">{notice}</Banner> : null}

        {open ? (
          <div className="space-y-4">
            <Field label="Reason">
              <input
                className={inputClass}
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                placeholder="Why this decision is right"
              />
            </Field>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              <Button type="button" disabled={busy} onClick={() => void run('approve')}>
                <IconCheck className="h-4 w-4" />
                Approve
              </Button>
              <Button type="button" tone="danger" disabled={busy} onClick={() => void run('reject')}>
                <IconClose className="h-4 w-4" />
                Reject
              </Button>
              <Button type="button" tone="secondary" disabled={busy} onClick={() => void run('edit')}>
                <IconPencil className="h-4 w-4" />
                Save edit
              </Button>
            </div>
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-stone-900">Edit values</h3>
              {editFields.length === 0 ? (
                <Field label={item.field ? fieldLabel(item.field) : 'Field value'}>
                  <input
                    className={inputClass}
                    value={item.field ? (editValues[item.field] ?? '') : ''}
                    onChange={(event) => {
                      const field = item.field ?? 'address'
                      setEditValues({ [field]: event.target.value })
                    }}
                  />
                </Field>
              ) : (
                editFields.map((field) => (
                  <Field
                    key={field}
                    label={`${fieldLabel(field)}${isEstimateField(field) ? ' (estimate)' : ''}`}
                  >
                    <input
                      className={inputClass}
                      value={editValues[field] ?? ''}
                      onChange={(event) =>
                        setEditValues((current) => ({ ...current, [field]: event.target.value }))
                      }
                    />
                  </Field>
                ))
              )}
            </div>
          </div>
        ) : null}
      </div>
    </Panel>
  )
}

function defaultReason(action: 'approve' | 'reject' | 'edit', item: ReviewItemSummary): string {
  if (action === 'approve') {
    return `Approved ${kindLabel(item.kind).toLowerCase()}.`
  }
  if (action === 'reject') {
    return `Rejected ${kindLabel(item.kind).toLowerCase()}.`
  }
  return `Edited ${item.field ? fieldLabel(item.field).toLowerCase() : 'values'}.`
}

function changedEditValues(
  values: Record<string, string>,
  original: Record<string, string>,
  fallbackField: string | null,
): Record<string, unknown> {
  const parsed: Record<string, unknown> = {}
  for (const [field, value] of Object.entries(values)) {
    if ((original[field] ?? '') !== value) {
      parsed[field] = value.trim() === '' ? null : value
    }
  }
  if (Object.keys(parsed).length === 0 && fallbackField) {
    const value = values[fallbackField] ?? ''
    parsed[fallbackField] = value.trim() === '' ? null : value
  }
  return parsed
}
