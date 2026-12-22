import { displayValue, fieldLabel, isEstimateField } from './format'
import type { ClusterDetail } from './types'
import { Badge } from './ui'

const MEMBER_FIELDS = [
  'address',
  'city',
  'state',
  'zip',
  'list_price',
  'status',
  'source',
  'sqft',
  'beds',
  'baths',
] as const

export function ClusterView({ cluster }: { cluster: ClusterDetail }) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="info">{cluster.status.replaceAll('_', ' ')}</Badge>
        <span className="text-sm text-stone-600">{cluster.members.length} member records</span>
      </div>
      <div className="space-y-3">
        {cluster.members.map((member) => (
          <article key={member.record_id} className="rounded-xl border border-stone-200 p-3">
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-medium text-stone-900">{member.source ?? 'Unknown source'}</p>
              <Badge>{member.disposition.replaceAll('_', ' ')}</Badge>
            </div>
            <dl className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {MEMBER_FIELDS.map((field) => (
                <div key={field}>
                  <dt className="text-xs uppercase tracking-wide text-stone-500">
                    {fieldLabel(field)}
                    {isEstimateField(field) ? ' · estimate' : ''}
                  </dt>
                  <dd className="text-sm text-stone-800">{displayValue(member.working_values[field])}</dd>
                </div>
              ))}
            </dl>
            {member.issues.length > 0 ? (
              <ul className="mt-3 space-y-1 text-sm text-stone-700">
                {member.issues.map((issue, index) => (
                  <li key={`${member.record_id}-${index}`}>
                    <span className="font-medium">{issue.error_type}</span>
                    {issue.field ? ` · ${fieldLabel(issue.field)}` : ''}: {issue.message}
                  </li>
                ))}
              </ul>
            ) : null}
          </article>
        ))}
      </div>
      {cluster.candidates.length > 0 ? (
        <div>
          <h3 className="text-sm font-semibold text-stone-900">Match reasons</h3>
          <ul className="mt-2 space-y-2">
            {cluster.candidates.map((candidate, index) => (
              <li key={`${candidate.left_record_id}-${candidate.right_record_id}-${index}`} className="text-sm text-stone-700">
                Score {candidate.score.toFixed(2)} · {candidate.decision.replaceAll('_', ' ')} · {candidate.reason}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  )
}
