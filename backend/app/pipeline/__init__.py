"""Pipeline stages for staging, coercion, validation, matching, and merge."""

from app.pipeline.coerce import CatalogCoerceStage
from app.pipeline.match import AddressMatcherV1, AddressMatchStage
from app.pipeline.merge import ClusterMergeStage, FieldAwareMergePolicy
from app.pipeline.stage import CsvImportStage
from app.pipeline.validate import RuleValidateStage

__all__ = [
    "AddressMatchStage",
    "AddressMatcherV1",
    "CatalogCoerceStage",
    "ClusterMergeStage",
    "CsvImportStage",
    "FieldAwareMergePolicy",
    "RuleValidateStage",
]
