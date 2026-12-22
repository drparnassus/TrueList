import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, createImport, getImport, listImports } from '../api'
import { formatScore, formatWhen, problemCount } from '../format'
import { IconUpload } from '../icons'
import type { ImportDetail, ImportReport } from '../types'
import { PROBLEM_TYPES } from '../types'
import { Badge, Banner, Button, EmptyState, Field, PageHeader, Panel, Stat, inputClass } from '../ui'

export function ImportScreen({
  onOpenReview,
  onOpenHistory,
}: {
  onOpenReview: () => void
  onOpenHistory: (id: string) => void
}) {
  const [file, setFile] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [latest, setLatest] = useState<ImportDetail | null>(null)
  const [loading, setLoading] = useState(true)

  async function loadLatest() {
    setLoading(true)
    try {
      const list = await listImports({ limit: 1, offset: 0 })
      if (list.items[0]) {
        setLatest(await getImport(list.items[0].id))
      } else {
        setLatest(null)
      }
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load the latest import.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadLatest()
  }, [])

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (!file) {
      setError('Choose a CSV file to import.')
      return
    }
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      const created = await createImport(file)
      setNotice(`Imported ${created.filename}.`)
      setLatest(await getImport(created.id))
      setFile(null)
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message)
        const detail = err.detail
        if (detail && typeof detail === 'object' && 'id' in detail) {
          const failedId = String((detail as { id: string }).id)
          try {
            setLatest(await getImport(failedId))
          } catch {
            await loadLatest()
          }
        }
      } else {
        setError(err instanceof Error ? err.message : 'Import failed.')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Import"
        description="Upload a property CSV. TrueList reports what arrived, what was coerced, what was flagged, and what still needs a decision."
      />

      <Panel title="Upload CSV">
        <form className="space-y-4" onSubmit={onSubmit}>
          <Field label="Listing file">
            <input
              className={inputClass}
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
          </Field>
          <Button type="submit" disabled={busy}>
            <IconUpload className="h-4 w-4" />
            {busy ? 'Importing…' : 'Import file'}
          </Button>
        </form>
        {error ? <div className="mt-4"><Banner tone="error">{error}</Banner></div> : null}
        {notice ? <div className="mt-4"><Banner tone="ok">{notice}</Banner></div> : null}
      </Panel>

      {loading ? <p className="text-sm text-stone-600">Loading the latest report…</p> : null}

      {!loading && !latest ? (
        <EmptyState
          title="No imports yet"
          body="Upload a CSV to see the first quality report."
        />
      ) : null}

      {latest ? (
        <ImportReportView
          detail={latest}
          title="Latest report"
          onOpenReview={onOpenReview}
          onOpenHistory={() => onOpenHistory(latest.id)}
        />
      ) : null}
    </div>
  )
}

export function ImportReportView({
  detail,
  title = 'Import report',
  onOpenReview,
  onOpenHistory,
}: {
  detail: ImportDetail
  title?: string
  onOpenReview?: () => void
  onOpenHistory?: () => void
}) {
  return (
    <div className="space-y-5">
      <Panel
        title={title}
        actions={
          <div className="flex flex-col gap-2 sm:flex-row">
            {onOpenHistory ? (
              <Button type="button" tone="secondary" onClick={onOpenHistory}>
                Open history
              </Button>
            ) : null}
            {onOpenReview ? (
              <Button type="button" tone="secondary" onClick={onOpenReview}>
                Review queue
              </Button>
            ) : null}
          </div>
        }
      >
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-medium text-stone-900">{detail.filename}</p>
          <StatusBadge status={detail.status} />
        </div>
        <p className="mt-1 text-sm text-stone-600">
          {formatWhen(detail.created_at)} · pack {detail.rule_pack_version}
        </p>
        {detail.error_message ? (
          <div className="mt-3">
            <Banner tone="error">{detail.error_message}</Banner>
          </div>
        ) : null}
        {detail.extra_headers.length > 0 ? (
          <p className="mt-3 text-sm text-stone-600">
            Extra columns retained: {detail.extra_headers.join(', ')}
          </p>
        ) : null}
        {detail.report ? <ReportBody report={detail.report} /> : null}
        {!detail.report && detail.status !== 'failed_schema' ? (
          <p className="mt-3 text-sm text-stone-600">This import has no report yet.</p>
        ) : null}
      </Panel>
    </div>
  )
}

function ReportBody({ report }: { report: ImportReport }) {
  return (
    <div className="mt-4 space-y-5">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Rows arrived" value={report.rows_arrived} />
        <Stat label="Blank rows skipped" value={report.blank_rows_skipped} />
        <Stat label="Coerced" value={report.coerced_count} />
        <Stat label="Flagged" value={report.flagged_count} />
        <Stat label="Needs decision" value={report.review_open_count} />
        <Stat label="Trusted" value={report.trusted_count} />
        <Stat label="Rejected" value={report.rejected_count} />
        <Stat label="Quality score" value={formatScore(report.quality.score)} />
      </div>

      <div>
        <h3 className="text-sm font-semibold text-stone-900">Counts by problem type</h3>
        <div className="mt-2 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead>
              <tr className="border-b border-stone-200 text-stone-500">
                <th className="py-2 pr-4 font-medium">Type</th>
                <th className="py-2 pr-4 font-medium">Before</th>
                <th className="py-2 font-medium">After</th>
              </tr>
            </thead>
            <tbody>
              {PROBLEM_TYPES.map((type) => (
                <tr key={type} className="border-b border-stone-100">
                  <td className="py-2 pr-4 capitalize">{type}</td>
                  <td className="py-2 pr-4">{problemCount(report.counts_before, type)}</td>
                  <td className="py-2">{problemCount(report.counts_after, type)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <h3 className="text-sm font-semibold text-stone-900">Quality by source</h3>
        {report.quality_by_source.length === 0 ? (
          <p className="mt-2 text-sm text-stone-600">No source scores for this import.</p>
        ) : (
          <div className="mt-2 space-y-2">
            {report.quality_by_source.map((row) => (
              <div
                key={row.source}
                className="flex flex-col gap-1 rounded-xl bg-stone-50 px-3 py-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <p className="font-medium text-stone-900">{row.source}</p>
                  <p className="text-sm text-stone-600">{row.record_count} records</p>
                </div>
                <p className="text-sm font-semibold text-stone-900">
                  Score {formatScore(row.quality.score)}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export function StatusBadge({ status }: { status: string }) {
  const tone =
    status === 'completed' || status === 'trusted' || status === 'approved'
      ? 'good'
      : status === 'failed_schema' || status === 'failed' || status === 'rejected'
        ? 'bad'
        : status === 'open' || status === 'pending_review'
          ? 'warn'
          : 'neutral'
  return <Badge tone={tone}>{status.replaceAll('_', ' ')}</Badge>
}
