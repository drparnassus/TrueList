import { useEffect, useState } from 'react'
import { getImport, listImports } from '../api'
import { formatScore, formatWhen } from '../format'
import type { ImportDetail, ImportSummary } from '../types'
import { Banner, Button, EmptyState, PageHeader, Panel } from '../ui'
import { ImportReportView, StatusBadge } from './ImportScreen'

export function HistoryScreen({
  importId,
  onOpen,
  onBack,
}: {
  importId?: string
  onOpen: (id: string) => void
  onBack: () => void
}) {
  if (importId) {
    return <HistoryDetail importId={importId} onBack={onBack} />
  }
  return <HistoryList onOpen={onOpen} />
}

function HistoryList({ onOpen }: { onOpen: (id: string) => void }) {
  const [items, setItems] = useState<ImportSummary[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function load() {
      try {
        const response = await listImports({ limit: 50, offset: 0 })
        setItems(response.items)
        setError(null)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Could not load import history.')
      } finally {
        setLoading(false)
      }
    }
    void load()
  }, [])

  return (
    <div className="space-y-5">
      <PageHeader
        title="Import history"
        description="Each upload keeps its own report, status, and quality score."
      />
      {error ? <Banner tone="error">{error}</Banner> : null}
      {loading ? <p className="text-sm text-stone-600">Loading history…</p> : null}
      {!loading && items.length === 0 ? (
        <EmptyState title="No imports yet" body="Uploaded files will appear here after the first import." />
      ) : null}
      {items.length > 0 ? (
        <Panel>
          <ul className="space-y-2">
            {items.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => onOpen(item.id)}
                  className="w-full rounded-xl border border-stone-200 px-3 py-3 text-left hover:bg-stone-50"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-medium text-stone-900">{item.filename}</p>
                    <StatusBadge status={item.status} />
                  </div>
                  <p className="mt-1 text-sm text-stone-600">
                    {formatWhen(item.created_at)} · {item.rows_arrived} rows · score {formatScore(item.quality_score)} ·{' '}
                    {item.review_open_count} open reviews
                  </p>
                </button>
              </li>
            ))}
          </ul>
        </Panel>
      ) : null}
    </div>
  )
}

function HistoryDetail({ importId, onBack }: { importId: string; onBack: () => void }) {
  const [detail, setDetail] = useState<ImportDetail | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const next = await getImport(importId)
        if (!cancelled) {
          setDetail(next)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Could not load this import.')
        }
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [importId])

  return (
    <div className="space-y-5">
      <PageHeader
        title="Import report"
        description="What arrived, what changed, and how each source scored."
        actions={
          <Button type="button" tone="secondary" onClick={onBack}>
            Back to history
          </Button>
        }
      />
      {error ? <Banner tone="error">{error}</Banner> : null}
      {!detail && !error ? <p className="text-sm text-stone-600">Loading report…</p> : null}
      {detail ? <ImportReportView detail={detail} /> : null}
    </div>
  )
}
