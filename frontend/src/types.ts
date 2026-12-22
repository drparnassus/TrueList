export type ImportStatus =
  | 'staged'
  | 'failed_schema'
  | 'processing'
  | 'completed'
  | 'failed'

export type ReviewItemKind =
  | 'missing_required'
  | 'invalid_value'
  | 'ambiguous_date'
  | 'suspicious_value'
  | 'field_conflict'
  | 'weak_match'
  | 'import_conflict'

export type ReviewItemStatus = 'open' | 'approved' | 'rejected' | 'edited'

export type Disposition =
  | 'skipped_blank'
  | 'working'
  | 'flagged'
  | 'pending_review'
  | 'trusted'
  | 'rejected'
  | 'merged_loser'

export type ClusterStatus = 'open' | 'auto_merged' | 'pending_review' | 'resolved'

export type CandidateDecision = 'auto_merge' | 'review' | 'reject'

export type AuditActor = 'pipeline' | 'reviewer' | 'system'

export type ErrorType =
  | 'schema'
  | 'coercion'
  | 'missing'
  | 'invalid'
  | 'suspicious'
  | 'identity'

export type RuleAction = 'coerce' | 'flag' | 'review' | 'reject_import'

export type RuleSeverity = 'info' | 'warning' | 'error' | 'critical'

export type PageMeta = {
  total: number
  limit: number
  offset: number
}

export type ProblemTypeCounts = {
  schema?: number
  schema_errors?: number
  coercion: number
  missing: number
  invalid: number
  suspicious: number
  identity: number
}

export type QualityCounts = {
  expected_fields: number
  present_valid_not_in_review: number
  score: number
  counts_before: ProblemTypeCounts
  counts_after: ProblemTypeCounts
}

export type SourceQuality = {
  source: string
  record_count: number
  quality: QualityCounts
}

export type ImportReport = {
  rows_arrived: number
  blank_rows_skipped: number
  extra_headers: string[]
  coerced_count: number
  flagged_count: number
  review_open_count: number
  trusted_count: number
  rejected_count: number
  counts_before: ProblemTypeCounts
  counts_after: ProblemTypeCounts
  quality: QualityCounts
  quality_by_source: SourceQuality[]
}

export type ImportSummary = {
  id: string
  filename: string
  status: ImportStatus
  rule_pack_version: string
  created_at: string
  completed_at: string | null
  rows_arrived: number
  review_open_count: number
  quality_score: number | null
}

export type ImportCreateResponse = {
  id: string
  filename: string
  status: ImportStatus
  error_message: string | null
}

export type ImportDetail = ImportSummary & {
  content_sha256: string
  blank_rows_skipped: number
  extra_headers: string[]
  error_message: string | null
  report: ImportReport | null
}

export type ImportListResponse = {
  items: ImportSummary[]
  page: PageMeta
}

export type IssueOut = {
  error_type: ErrorType
  field: string | null
  rule_id: string | null
  action: RuleAction
  severity: RuleSeverity
  message: string
  original_value: unknown
  working_value: unknown
  details: Record<string, unknown>
}

export type ReviewItemSummary = {
  id: string
  import_id: string
  kind: ReviewItemKind
  status: ReviewItemStatus
  field: string | null
  record_id: string | null
  cluster_id: string | null
  property_id: string | null
  reason: string
  created_at: string
}

export type ClusterMemberOut = {
  record_id: string
  record_key: string
  source: string | null
  disposition: Disposition
  working_values: Record<string, unknown>
  issues: IssueOut[]
}

export type ClusterCandidateOut = {
  left_record_id: string
  right_record_id: string
  score: number
  reason: string
  strategy_id: string
  decision: CandidateDecision
}

export type ClusterDetail = {
  id: string
  import_id: string
  cluster_key: string
  blocking_key: string
  status: ClusterStatus
  canonical_property_id: string | null
  members: ClusterMemberOut[]
  candidates: ClusterCandidateOut[]
  field_candidates: Record<string, Array<Record<string, unknown>>>
}

export type ReviewItemDetail = ReviewItemSummary & {
  current_value: unknown
  proposed_value: unknown
  payload: Record<string, unknown>
  resolution: Record<string, unknown> | null
  resolved_at: string | null
  resolved_by: string | null
  cluster: ClusterDetail | null
}

export type ReviewItemListResponse = {
  items: ReviewItemSummary[]
  page: PageMeta
}

export type ReviewActionResponse = {
  item: ReviewItemDetail
  property_id: string | null
}

export type PropertySummary = {
  id: string
  trusted: boolean
  address: string | null
  city: string | null
  state: string | null
  zip: string | null
  property_type: string | null
  list_price: number | null
  status: string | null
  source: string | null
  listed_date: string | null
}

export type AuditEventOut = {
  id: string
  actor: AuditActor
  actor_detail: string
  entity_type: string
  entity_id: string
  field: string | null
  old_value: unknown
  new_value: unknown
  reason: string
  rule_id: string | null
  import_id: string | null
  created_at: string
}

export type PropertyDetail = PropertySummary & {
  cluster_id: string | null
  beds: number | null
  baths: number | null
  sqft: number | null
  year_built: number | null
  lot_sqft: number | null
  arv_estimate: number | null
  repair_estimate: number | null
  rent_estimate_monthly: number | null
  days_listed: number | null
  estimate_fields: string[]
  field_lineage: Record<string, unknown>
  last_review_edit_at: string | null
  last_import_id: string | null
  audit_timeline: AuditEventOut[]
  cluster: ClusterDetail | null
}

export type PropertyListResponse = {
  items: PropertySummary[]
  page: PageMeta
}

export const CATALOG_FIELDS = [
  'record_id',
  'id',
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

export type CatalogField = (typeof CATALOG_FIELDS)[number]

export const ESTIMATE_FIELDS = [
  'arv_estimate',
  'repair_estimate',
  'rent_estimate_monthly',
] as const

export const PROBLEM_TYPES = [
  'schema',
  'coercion',
  'missing',
  'invalid',
  'suspicious',
  'identity',
] as const
