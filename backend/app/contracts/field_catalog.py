"""v1 field catalog.

Import is driven by this catalog, not by column positions in any one CSV.
Header matching uses `normalize_header`. Extra columns are retained on the
raw row. Missing required headers fail the import before any canonical write.

Required headers are the minimum needed to identify a house and place a
listing. Other catalog fields are optional headers so an unseen file can omit
a column; omitted optional headers are treated as missing values on every row.

Inbound `id` is stored and never trusted as house identity.
`record_id` and `listed_date` are catalog fields that may be absent.
Estimate fields stay labeled as estimates.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.contracts.enums import FieldType, MergeRole


def normalize_header(name: str) -> str:
    """Case-fold and trim a CSV header for catalog matching."""
    return name.strip().lower()


@dataclass(frozen=True)
class FieldSpec:
    name: str
    required_header: bool
    required_value: bool
    important: bool
    counts_toward_quality: bool
    field_type: FieldType
    merge_role: MergeRole
    estimate: bool
    normalizers: tuple[str, ...]
    validators: tuple[str, ...]
    description: str


# Canonical enum labels. Incoming values match after case, spacing, and
# punctuation normalization. Unknown values stay unknown after normalize.
PROPERTY_TYPE_VALUES: tuple[str, ...] = ("Single Family", "Duplex", "Townhouse")
STATUS_VALUES: tuple[str, ...] = ("New", "Active", "Pending")

# Canonical source labels used by default precedence. Unknown sources are kept
# as cleaned labels and rank after known sources unless the rule pack says otherwise.
CANONICAL_SOURCES: tuple[str, ...] = (
    "County Records",
    "Legacy System",
    "Partner Feed",
    "Agent Listing",
    "Manual Entry",
)

FIELD_CATALOG: tuple[FieldSpec, ...] = (
    FieldSpec(
        name="record_id",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=False,
        field_type=FieldType.STRING,
        merge_role=MergeRole.NONE,
        estimate=False,
        normalizers=("trim",),
        validators=("parseable",),
        description="Inbound row identifier from a messy feed. Not house identity.",
    ),
    FieldSpec(
        name="id",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=False,
        field_type=FieldType.STRING,
        merge_role=MergeRole.NONE,
        estimate=False,
        normalizers=("trim",),
        validators=("parseable",),
        description="Inbound property identifier. Unreliable; never used as identity.",
    ),
    FieldSpec(
        name="address",
        required_header=True,
        required_value=True,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.STRING,
        merge_role=MergeRole.IDENTITY,
        estimate=False,
        normalizers=("trim", "collapse_whitespace", "address_tokens"),
        validators=("required", "parseable"),
        description="Street address. Matching uses normalized tokens and suffixes.",
    ),
    FieldSpec(
        name="city",
        required_header=True,
        required_value=True,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.STRING,
        merge_role=MergeRole.IDENTITY,
        estimate=False,
        normalizers=("trim", "collapse_whitespace", "title_case", "alias_map"),
        validators=("required", "parseable"),
        description="City. Trim, case, alias map, then majority spelling by state+ZIP.",
    ),
    FieldSpec(
        name="state",
        required_header=True,
        required_value=True,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.STATE,
        merge_role=MergeRole.IDENTITY,
        estimate=False,
        normalizers=("trim", "state_normalize"),
        validators=("required", "state_code"),
        description="Two-letter state code after normalization.",
    ),
    FieldSpec(
        name="zip",
        required_header=True,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.ZIP,
        merge_role=MergeRole.IDENTITY,
        estimate=False,
        normalizers=("trim", "zip_normalize"),
        validators=("zip_pattern", "zip_length"),
        description="Store 5-digit ZIP as canonical. Keep ZIP+4 on the original value.",
    ),
    FieldSpec(
        name="property_type",
        required_header=False,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.ENUM,
        merge_role=MergeRole.PHYSICAL,
        estimate=False,
        normalizers=("trim", "enum_normalize"),
        validators=("enum_known",),
        description="Dwelling type. Canonical labels live in PROPERTY_TYPE_VALUES.",
    ),
    FieldSpec(
        name="beds",
        required_header=False,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.DECIMAL,
        merge_role=MergeRole.PHYSICAL,
        estimate=False,
        normalizers=("trim", "number_parse"),
        validators=("parseable", "non_negative"),
        description="Bedroom count.",
    ),
    FieldSpec(
        name="baths",
        required_header=False,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.DECIMAL,
        merge_role=MergeRole.PHYSICAL,
        estimate=False,
        normalizers=("trim", "number_parse"),
        validators=("parseable", "non_negative"),
        description="Bathroom count. Half baths are valid decimals.",
    ),
    FieldSpec(
        name="sqft",
        required_header=False,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.AREA,
        merge_role=MergeRole.PHYSICAL,
        estimate=False,
        normalizers=("trim", "number_parse"),
        validators=("parseable", "positive", "area_bounds", "outlier"),
        description="Interior area. Units and thousands separators are coerced.",
    ),
    FieldSpec(
        name="year_built",
        required_header=False,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.INTEGER,
        merge_role=MergeRole.PHYSICAL,
        estimate=False,
        normalizers=("trim", "integer_parse"),
        validators=("parseable", "year_built_bounds"),
        description="Year built, bounded relative to the current year by the rule pack.",
    ),
    FieldSpec(
        name="lot_sqft",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=True,
        field_type=FieldType.AREA,
        merge_role=MergeRole.PHYSICAL,
        estimate=False,
        normalizers=("trim", "number_parse"),
        validators=("parseable", "positive", "area_bounds", "outlier"),
        description="Lot area. Units and thousands separators are coerced.",
    ),
    FieldSpec(
        name="list_price",
        required_header=True,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.MONEY,
        merge_role=MergeRole.LISTING,
        estimate=False,
        normalizers=("trim", "money_parse"),
        validators=("parseable", "positive", "money_bounds", "outlier", "cross_field_ratio"),
        description="Asking price. Currency symbols, separators, and trailing decimals coerce.",
    ),
    FieldSpec(
        name="arv_estimate",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=True,
        field_type=FieldType.MONEY,
        merge_role=MergeRole.ESTIMATE,
        estimate=True,
        normalizers=("trim", "money_parse"),
        validators=("parseable", "non_negative", "money_bounds", "outlier", "cross_field_ratio"),
        description="After-repair value estimate. Not a fact.",
    ),
    FieldSpec(
        name="repair_estimate",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=True,
        field_type=FieldType.MONEY,
        merge_role=MergeRole.ESTIMATE,
        estimate=True,
        normalizers=("trim", "money_parse"),
        validators=("parseable", "non_negative", "money_bounds"),
        description="Repair cost estimate. Not a fact.",
    ),
    FieldSpec(
        name="rent_estimate_monthly",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=True,
        field_type=FieldType.MONEY,
        merge_role=MergeRole.ESTIMATE,
        estimate=True,
        normalizers=("trim", "money_parse"),
        validators=("parseable", "non_negative", "money_bounds"),
        description="Monthly rent estimate. Not a fact.",
    ),
    FieldSpec(
        name="days_listed",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=True,
        field_type=FieldType.INTEGER,
        merge_role=MergeRole.LISTING,
        estimate=False,
        normalizers=("trim", "integer_parse"),
        validators=("parseable", "non_negative"),
        description="Days on market.",
    ),
    FieldSpec(
        name="status",
        required_header=False,
        required_value=False,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.ENUM,
        merge_role=MergeRole.LISTING,
        estimate=False,
        normalizers=("trim", "enum_normalize"),
        validators=("enum_known",),
        description="Listing status. Canonical labels live in STATUS_VALUES.",
    ),
    FieldSpec(
        name="source",
        required_header=True,
        required_value=True,
        important=True,
        counts_toward_quality=True,
        field_type=FieldType.SOURCE,
        merge_role=MergeRole.PROVENANCE,
        estimate=False,
        normalizers=("trim", "source_slug", "alias_map"),
        validators=("required", "parseable"),
        description="Feed label. Normalize by slug, then alias map. Unknown sources are kept.",
    ),
    FieldSpec(
        name="listed_date",
        required_header=False,
        required_value=False,
        important=False,
        counts_toward_quality=True,
        field_type=FieldType.DATE,
        merge_role=MergeRole.LISTING,
        estimate=False,
        normalizers=("trim", "date_parse"),
        validators=("calendar_date", "date_ambiguity"),
        description="Listing date. Ambiguous day/month parses go to review.",
    ),
)

V1_FIELD_NAMES: tuple[str, ...] = tuple(field.name for field in FIELD_CATALOG)
REQUIRED_HEADERS: tuple[str, ...] = tuple(
    field.name for field in FIELD_CATALOG if field.required_header
)
OPTIONAL_HEADERS: tuple[str, ...] = tuple(
    field.name for field in FIELD_CATALOG if not field.required_header
)
QUALITY_FIELDS: tuple[str, ...] = tuple(
    field.name for field in FIELD_CATALOG if field.counts_toward_quality
)
ESTIMATE_FIELDS: tuple[str, ...] = tuple(
    field.name for field in FIELD_CATALOG if field.estimate
)
IDENTITY_FIELDS: tuple[str, ...] = tuple(
    field.name for field in FIELD_CATALOG if field.merge_role == MergeRole.IDENTITY
)
PHYSICAL_FIELDS: tuple[str, ...] = tuple(
    field.name for field in FIELD_CATALOG if field.merge_role == MergeRole.PHYSICAL
)
LISTING_FIELDS: tuple[str, ...] = tuple(
    field.name for field in FIELD_CATALOG if field.merge_role == MergeRole.LISTING
)

_FIELD_BY_NAME: dict[str, FieldSpec] = {field.name: field for field in FIELD_CATALOG}


def get_field(name: str) -> FieldSpec:
    """Return the catalog spec for a canonical field name or normalized header."""
    key = normalize_header(name)
    try:
        return _FIELD_BY_NAME[key]
    except KeyError as exc:
        raise KeyError(f"Unknown catalog field: {name}") from exc


def catalog_header_map() -> dict[str, str]:
    """Map normalized header -> canonical field name."""
    return {normalize_header(field.name): field.name for field in FIELD_CATALOG}
