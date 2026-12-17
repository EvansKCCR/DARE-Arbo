"""Versioned templates and isolated records for adapted DARE-Arbo assessments."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from collections.abc import Iterable, Mapping
from typing import Any

from dare_arbo import (
    CRITERIA, CRITERIA_BY_CODE, DOMAINS, ENDPOINTS_BY_KEY, GUIDE_VERSION,
    NUMERATOR_PROVENANCE, SYNTHESIS_PATHS_BY_KEY, Criterion, build_export_record,
    classify_synthesis, criterion_is_applicable, score_assessment,
)

TEMPLATE_TYPE = "dare-arbo.custom-template.v1"
RECORD_TYPE = "dare-arbo.custom-assessment.v1"
CUSTOM_DOMAINS = (*DOMAINS, "Additional criteria")
MAX_ADDED_QUESTIONS = 30
MAX_ITEM_POINTS = 10
MAX_IMPORT_BYTES = 5_000_000
TEXT_FIELDS = (
    "study_id", "citation", "virus", "assessor_id", "target_population",
    "primary_assay", "confirmatory_assay", "source_pdf_sha256", "assessment_started_at_utc",
)
EXPORT_CONTEXT = (
    "endpoint_key", "endpoint_label", "measurement_pathway", "synthesis_path_key",
    "selected_synthesis_tier", "synthesis_tier", "estimand_ready", "endpoint_counts_valid",
    "endpoint_count_issues", "missing_estimator_quantities", "synthesis_denominator_n",
    "endpoint_observed_prevalence",
)


@dataclass(frozen=True)
class AddedQuestion:
    question: str
    domain: str
    maximum: int
    guidance: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"question": self.question, "domain": self.domain, "maximum": self.maximum, "guidance": self.guidance}


@dataclass(frozen=True)
class CustomTemplate:
    name: str
    retained: tuple[str, ...]
    added: tuple[AddedQuestion, ...]

    @property
    def criteria(self) -> tuple[Criterion, ...]:
        retained = tuple(CRITERIA_BY_CODE[code] for code in self.retained)
        additional = tuple(
            Criterion(f"C{index}", item.domain, item.question, item.maximum, item.question, {})
            for index, item in enumerate(self.added, 1)
        )
        return retained + additional

    def as_dict(self) -> dict[str, Any]:
        return {
            "template_type": TEMPLATE_TYPE, "source_guide_version": GUIDE_VERSION,
            "name": self.name, "retained": list(self.retained),
            "added": [item.as_dict() for item in self.added],
        }

    @property
    def version_id(self) -> str:
        return _fingerprint(self.as_dict())


def _fingerprint(payload: Mapping[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _text(value: Any, field: str, limit: int, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str) or len(value.strip()) > limit:
        raise ValueError(f"{field} must be text of at most {limit} characters.")
    if required and not value.strip():
        raise ValueError(f"Enter {field.lower()}.")
    return value.strip()


def _count(value: Any, field: str, limit: int) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= limit:
        raise ValueError(f"{field} must be a whole number between 0 and {limit}.")
    return value


def create_template(name: Any, retained: Any, added: Any) -> CustomTemplate:
    name = _text(name, "Template name", 100, required=True)
    if not isinstance(retained, (list, tuple)) or any(
        not isinstance(code, str) or code not in CRITERIA_BY_CODE for code in retained
    ) or len(set(retained)) != len(retained):
        raise ValueError("Retained questions must be distinct DARE-Arbo criterion codes.")
    if not isinstance(added, (list, tuple)) or len(added) > MAX_ADDED_QUESTIONS:
        raise ValueError(f"Add no more than {MAX_ADDED_QUESTIONS} custom questions per template.")
    retained_codes = tuple(item.code for item in CRITERIA if item.code in retained)
    questions = []
    seen = {CRITERIA_BY_CODE[code].question.casefold() for code in retained_codes}
    for row, value in enumerate(added, 1):
        if not isinstance(value, Mapping):
            raise ValueError(f"Custom question {row} must be a question definition.")
        question = _text(value.get("question"), f"Custom question {row}", 500, required=True)
        if question.casefold() in seen:
            raise ValueError(f"Custom question {row} duplicates another question.")
        seen.add(question.casefold())
        domain = value.get("domain")
        if domain not in CUSTOM_DOMAINS:
            raise ValueError(f"Select a valid domain for custom question {row}.")
        maximum = _count(value.get("maximum"), f"Maximum for custom question {row}", MAX_ITEM_POINTS)
        if not maximum:
            raise ValueError(f"Custom question {row} must award at least 1 point.")
        guidance = _text(value.get("guidance"), f"Scoring guidance for question {row}", 1500)
        questions.append(AddedQuestion(question, domain, maximum, guidance))
    if not retained_codes and not questions:
        raise ValueError("Keep or add at least one question.")
    return CustomTemplate(name, retained_codes, tuple(questions))


DEFAULT_TEMPLATE = create_template("My adapted DARE-Arbo template", list(CRITERIA_BY_CODE), [])


def read_template(payload: Any) -> CustomTemplate:
    if not isinstance(payload, Mapping) or payload.get("template_type") != TEMPLATE_TYPE:
        raise ValueError("This is not a supported Custom appraisal template JSON.")
    if payload.get("source_guide_version") != GUIDE_VERSION:
        raise ValueError("This template was created against a different version of the DARE-Arbo rules.")
    return create_template(payload.get("name"), payload.get("retained"), payload.get("added"))


def read_custom_json(source: bytes) -> Any:
    if len(source) > MAX_IMPORT_BYTES:
        raise ValueError("This JSON file exceeds the 5 MB import limit.")
    try:
        return json.loads(source.decode("utf-8-sig"))
    except (ValueError, UnicodeError, RecursionError) as error:
        raise ValueError("Upload a valid UTF-8 JSON file.") from error


def make_custom_record(
    template: CustomTemplate,
    metadata: Mapping[str, Any],
    scores: Mapping[str, Any],
    comments: Mapping[str, Any],
) -> dict[str, Any]:
    """Apply shared endpoint, count-audit, score and export rules to one custom record."""
    if not all(isinstance(value, Mapping) for value in (metadata, scores, comments)):
        raise ValueError("Study details, scores, and comments must be objects.")
    pathway_key = _text(metadata.get("synthesis_path_key"), "Testing strategy", 100, required=True)
    path = SYNTHESIS_PATHS_BY_KEY.get(pathway_key)
    if path is None:
        raise ValueError("Choose a recognized testing strategy.")
    endpoint = ENDPOINTS_BY_KEY[path.endpoint_key]
    if metadata.get("endpoint_key") not in (None, "", endpoint.key):
        raise ValueError("The testing strategy does not belong to this endpoint.")
    inputs = {field: _text(metadata.get(field), field.replace("_", " "), 1_500, required=field == "study_id") for field in TEXT_FIELDS}
    inputs.update(endpoint_key=endpoint.key, endpoint_label=endpoint.label, synthesis_path_key=path.key,
                  verification_design=path.verification_design)
    provenance = _text(metadata.get("numerator_provenance"), "Numerator provenance", 100) or "observed"
    if provenance not in NUMERATOR_PROVENANCE:
        raise ValueError("Unknown numerator provenance.")
    inputs["numerator_provenance"] = provenance
    for field in dict.fromkeys((*path.required_counts, "total_recruited_n", "planned_retest_n")):
        inputs[field] = _count(metadata.get(field), field.replace("_", " "), 1_000_000_000)

    criteria = template.criteria
    if (set(scores) | set(comments)) - {item.code for item in criteria}:
        raise ValueError("Responses contain questions that are not in this template.")
    normalized = {}
    notes = {}
    for criterion in criteria:
        value = _count(scores.get(criterion.code), criterion.code, criterion.maximum)
        if value is not None and not criterion_is_applicable(criterion.code, endpoint.default_pathway, endpoint.key):
            raise ValueError(f"{criterion.code} does not apply to the selected endpoint.")
        normalized[criterion.code] = value
        notes[criterion.code] = _text(comments.get(criterion.code), f"Comment for {criterion.code}", 4_000)

    record = {
        "record_type": RECORD_TYPE, "template_id": template.version_id,
        "template": template.as_dict(), "inputs": inputs, "scores": normalized, "comments": notes,
    }
    classification = classify_synthesis(endpoint.key, path.verification_design)
    results = build_export_record(
        inputs, normalized, notes, endpoint.default_pathway, classification, custom_criteria=criteria,
    )
    return {**record, "record_id": _fingerprint(record), "results": results}


def read_custom_records(payload: Any) -> list[dict[str, Any]]:
    items = payload if isinstance(payload, list) else [payload]
    if not items or len(items) > 1_000:
        raise ValueError("Import between 1 and 1,000 custom assessments per file.")
    records = []
    for index, item in enumerate(items, 1):
        if not isinstance(item, Mapping) or item.get("record_type") != RECORD_TYPE:
            raise ValueError(f"Record {index} is not a Custom appraisal record. Standard exports belong in Appraiser.")
        try:
            template = read_template(item.get("template"))
            if item.get("template_id") != template.version_id:
                raise ValueError("The template version does not match the saved questions.")
            records.append(make_custom_record(template, item.get("inputs"), item.get("scores"), item.get("comments")))
        except ValueError as error:
            raise ValueError(f"Record {index}: {error}") from error
    return records


def custom_batch_tables(records: Iterable[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return comparable batch totals and item-level scores using the shared scoring engine."""
    summary, item_rows = [], []
    for record in records:
        template = read_template(record["template"])
        inputs = record["inputs"]
        endpoint = ENDPOINTS_BY_KEY[inputs["endpoint_key"]]
        result = score_assessment(record["scores"], endpoint.default_pathway, endpoint.key, criteria=template.criteria)
        identity = {
            "record_type": RECORD_TYPE, "record_id": record["record_id"],
            "template_id": template.version_id, "template_name": template.name,
            **{field: inputs[field] for field in ("study_id", "citation", "virus", "assessor_id")},
        }
        summary.append({
            **identity,
            **{field: record["results"].get(field) for field in EXPORT_CONTEXT},
            "custom_total": result["total"], "custom_applicable_maximum": result["maximum"],
            "custom_items_scored": result["scored_count"], "custom_applicable_items": result["applicable_count"],
            "custom_complete": result["complete"],
        })
        for criterion in template.criteria:
            applicable = criterion_is_applicable(criterion.code, endpoint.default_pathway, endpoint.key)
            score = result["scores"][criterion.code]
            item_rows.append({
                **identity, "endpoint_key": endpoint.key, "criterion": criterion.code,
                "question": criterion.question, "domain": criterion.domain, "applicable": applicable,
                "score": score, "maximum": criterion.maximum if applicable else None,
                "attainment_percent": 100 * score / criterion.maximum if score is not None else None,
                "audit_comment": record["comments"].get(criterion.code, ""),
            })
    return summary, item_rows
