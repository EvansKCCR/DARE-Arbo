"""Streamlit workspace for adapting a checklist without changing official pages."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from typing import Any

import pandas as pd
import streamlit as st

from custom_appraisal import (
    CUSTOM_DOMAINS, DEFAULT_TEMPLATE, MAX_ADDED_QUESTIONS, MAX_ITEM_POINTS, CustomTemplate,
    create_template, custom_batch_tables, make_custom_record, read_custom_json, read_custom_records, read_template,
)
from dare_arbo import (
    CRITERIA, CRITERIA_BY_CODE, ENDPOINTS, ENDPOINTS_BY_KEY, NUMERATOR_PROVENANCE,
    SYNTHESIS_PATHS_BY_ENDPOINT, SYNTHESIS_PATHS_BY_KEY, criterion_is_applicable,
    extract_citation_or_doi, extract_pdf_text, score_assessment, suggest_scores,
)

TEMPLATE_TAB = ":material/edit_note: 1 · Template"
ASSESS_TAB = ":material/fact_check: 2 · Custom Assessor"
BATCH_TAB = ":material/table_chart: 3 · Custom Appraiser"


def _workspace() -> dict[str, Any]:
    return st.session_state.setdefault("custom_appraisal_state", {
        "active": DEFAULT_TEMPLATE.version_id,
        "templates": {DEFAULT_TEMPLATE.version_id: DEFAULT_TEMPLATE},
        "drafts": {}, "registry": {}, "generations": {},
    })


def _version_label(template: CustomTemplate) -> str:
    return f"{template.name} · {template.version_id[:8]}"


def _activate(template: CustomTemplate, message: str) -> None:
    state = _workspace()
    state["templates"][template.version_id] = template
    state["active"] = template.version_id
    state["notice"] = message
    st.rerun()


def _template_editor(template: CustomTemplate) -> None:
    st.subheader("Adapt your question set")
    st.caption("Keep the original questions you need, unselect others, or write your own. Retained questions keep their original rubric and endpoint applicability.")
    state = _workspace()
    template_ids = list(state["templates"])
    chosen = st.selectbox(
        "Template version", template_ids, index=template_ids.index(template.version_id),
        format_func=lambda version: _version_label(state["templates"][version]),
        key=f"custom_template_select_{template.version_id}",
    )
    if chosen != template.version_id and st.button("Use selected version", key="custom_use_template_version"):
        _activate(state["templates"][chosen], "Template version selected.")

    with st.form(f"custom_template_form_{template.version_id}"):
        name = st.text_input("Template name", value=template.name, max_chars=100, key="custom_template_name")
        retained = st.multiselect(
            "Standard questions to keep", options=[item.code for item in CRITERIA], default=list(template.retained),
            format_func=lambda code: f"{code} · {CRITERIA_BY_CODE[code].label}", key="custom_template_keep",
            help="Remove a question here only for this template. The standard Assessor and Appraiser remain unchanged.",
        )
        st.markdown("**Additional questions**")
        st.caption("Use the + row to add a question and the row controls to edit or remove it. Define what each score means in Scoring guidance.")
        added = pd.DataFrame([item.as_dict() for item in template.added], columns=["question", "domain", "maximum", "guidance"])
        added = added.astype({"question": "string", "domain": "string", "maximum": "Int64", "guidance": "string"})
        edited = st.data_editor(
            added, key=f"custom_added_{template.version_id}", width="stretch", hide_index=True, num_rows="dynamic",
            column_config={
                "question": st.column_config.TextColumn("Question", required=True, max_chars=500, width="large"),
                "domain": st.column_config.SelectboxColumn("Domain", options=list(CUSTOM_DOMAINS), default="Additional criteria", required=True),
                "maximum": st.column_config.NumberColumn("Maximum points", min_value=1, max_value=MAX_ITEM_POINTS, step=1, default=1, required=True),
                "guidance": st.column_config.TextColumn("Scoring guidance", max_chars=1500, width="large"),
            },
        )
        apply_changes = st.form_submit_button("Apply template", type="primary")
    if apply_changes:
        try:
            rows = []
            for row in edited.astype(object).where(edited.notna(), None).to_dict("records"):
                if row["maximum"] is not None and float(row["maximum"]).is_integer():
                    row["maximum"] = int(row["maximum"])
                rows.append(row)
            updated = create_template(name, retained, rows)
        except (ValueError, TypeError) as error:
            st.error(str(error))
        else:
            if updated.version_id == template.version_id:
                st.info("This template is already active; no changes were found.")
            else:
                _activate(updated, "New template version applied. Earlier drafts and records are unchanged.")

    st.caption(f"Add up to {MAX_ADDED_QUESTIONS} questions. Download the template to reuse it after this session.")
    left, right = st.columns(2)
    with left:
        _download_json("Download template JSON", template.as_dict(), f"custom_template_{template.version_id[:8]}.json", "custom_template_download")
    with right:
        upload = st.file_uploader("Import a custom template JSON", type="json", key="custom_template_upload")
        if upload and st.button("Import and apply template", key="custom_template_import"):
            try:
                imported = read_template(read_custom_json(upload.getvalue()))
            except ValueError as error:
                st.error(str(error))
            else:
                _activate(imported, "Custom template imported and applied.")


def _draft_key(template: CustomTemplate, field: str) -> str:
    generation = _workspace()["generations"].get(template.version_id, 0)
    return f"custom_assessment_{template.version_id}_{generation}_{field}"


def _entry(template: CustomTemplate, draft: dict[str, Any], field: str, widget: Any, *args: Any, **kwargs: Any) -> Any:
    """Keep custom input values in a non-widget dictionary across page switches."""
    key = _draft_key(template, field)
    if key not in st.session_state and field in draft:
        st.session_state[key] = draft[field]
    value = widget(*args, key=key, **kwargs)
    draft[field] = value
    return value


def _plain_label(value: str) -> str:
    return re.sub(r"([\\`*_{}\[\]<>!])", r"\\\1", value)


def _download_json(label: str, value: Any, filename: str, key: str) -> None:
    st.download_button(
        label, json.dumps(value, indent=2, ensure_ascii=False).encode("utf-8"), filename,
        "application/json", key=key, width="stretch", on_click="ignore",
    )


def _download_csv(label: str, rows: list[dict[str, Any]], filename: str, key: str) -> None:
    # Keep spreadsheet software from treating reviewer-entered text as formulas.
    safe_rows = [
        {key: "'" + value if isinstance(value, str) and (
            value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@"))
        ) else value for key, value in row.items()}
        for row in rows
    ]
    st.download_button(
        label, pd.DataFrame(safe_rows).to_csv(index=False).encode("utf-8-sig"), filename,
        "text/csv", key=key, width="stretch", on_click="ignore",
    )


def _pdf_evidence(template: CustomTemplate, draft: dict[str, Any], scope: str, endpoint: Any, path: Any, inputs: dict[str, Any]) -> dict[str, Any]:
    if not template.retained:
        return {}
    evidence_key = f"{scope}pdf_evidence"
    with st.expander("Optional PDF evidence for retained questions"):
        st.caption("The standard reader may suggest scores for retained DARE-Arbo questions only. Added questions are assessed manually. Suggestions are never scored automatically.")
        upload = st.file_uploader("Article PDF", type="pdf", key=_draft_key(template, f"{scope}pdf"))
        if upload and st.button("Find evidence for retained questions", key=_draft_key(template, f"{scope}extract")):
            draft.pop(evidence_key, None)
            try:
                source = upload.getvalue()
                extracted = extract_pdf_text(source)
                if extracted["scanned_or_empty"]:
                    st.warning("No searchable text was found. Use an OCR copy or enter judgments manually.")
                else:
                    suggestions = suggest_scores(
                        extracted["pages"], endpoint.default_pathway, endpoint.key, path.verification_design,
                        synthesis_path_key=path.key, counts=inputs, target_population=inputs["target_population"],
                        primary_assay=inputs["primary_assay"], confirmatory_assay=inputs["confirmatory_assay"],
                    )
                    citation = extract_citation_or_doi(extracted["pages"], extracted["metadata"])
                    draft[evidence_key] = (upload.name, sha256(source).hexdigest(), citation, suggestions)
            except Exception:
                st.error("The article could not be read. Try a searchable PDF or continue manually.")
        evidence = draft.get(evidence_key)
        if not evidence:
            return {}
        name, digest, citation, suggestions = evidence
        if upload and sha256(upload.getvalue()).hexdigest() != digest:
            st.info("Extract evidence from the newly selected PDF to use it for this assessment.")
            return {}
        inputs["source_pdf_sha256"] = digest
        st.text(f"Evidence source: {name}")
        if citation and citation.get("value"):
            st.text(f"Citation or DOI found: {citation['value']}")
        return suggestions


def _custom_assessor(template: CustomTemplate, count_fields: dict[str, tuple[str, str]]) -> None:
    st.subheader("Assess one study outcome")
    st.caption("Scores here follow this custom template. They are not standard DARE-Arbo totals.")
    state = _workspace()
    draft = state["drafts"].setdefault(template.version_id, {})
    left, right = st.columns(2)
    with left:
        study_id = _entry(template, draft, "study_id", st.text_input, "Study ID", max_chars=100)
        assessor = _entry(template, draft, "assessor_id", st.text_input, "Assessor ID", max_chars=100)
        citation = _entry(template, draft, "citation", st.text_input, "Citation or DOI", max_chars=400)
    with right:
        virus = _entry(template, draft, "virus", st.text_input, "Arbovirus", max_chars=100)
        population = _entry(template, draft, "population", st.text_input, "Target population", max_chars=500)
        endpoint_key = _entry(
            template, draft, "endpoint", st.selectbox, "Synthesis endpoint", [item.key for item in ENDPOINTS],
            format_func=lambda key: ENDPOINTS_BY_KEY[key].label,
        )
    endpoint = ENDPOINTS_BY_KEY[endpoint_key]
    path_key = _entry(
        template, draft, f"strategy_{endpoint.key}", st.selectbox, "Testing strategy",
        [path.key for path in SYNTHESIS_PATHS_BY_ENDPOINT[endpoint.key]],
        format_func=lambda key: SYNTHESIS_PATHS_BY_KEY[key].testing_strategy,
    )
    path = SYNTHESIS_PATHS_BY_KEY[path_key]
    scope = f"{path.key}_"
    inputs = {
        "study_id": study_id, "assessor_id": assessor, "citation": citation, "virus": virus,
        "target_population": population, "endpoint_key": endpoint.key, "synthesis_path_key": path.key,
    }
    with st.expander("Assays and estimator counts"):
        st.caption(f"{path.summary_estimator} · Numerator: {path.numerator} · Denominator: {path.denominator}")
        inputs["primary_assay"] = _entry(template, draft, f"{scope}primary_assay", st.text_input, "Primary assay", max_chars=150)
        inputs["confirmatory_assay"] = _entry(template, draft, f"{scope}confirmatory_assay", st.text_input, "Confirmatory assay", max_chars=150)
        inputs["numerator_provenance"] = _entry(
            template, draft, f"{scope}provenance", st.selectbox, "Numerator provenance", list(NUMERATOR_PROVENANCE),
            format_func=NUMERATOR_PROVENANCE.get,
        )
        fields = dict.fromkeys((*path.required_counts, "total_recruited_n", *(("planned_retest_n",) if "number_retested_n" in path.required_counts else ())))
        for field in fields:
            label, help_text = count_fields.get(field, (field.replace("_", " "), None))
            inputs[field] = _entry(
                template, draft, f"{scope}{field}", st.number_input, label, min_value=0,
                max_value=1_000_000_000, value=None, step=1, help=help_text,
            )

    suggestions = _pdf_evidence(template, draft, scope, endpoint, path, inputs)
    st.subheader("Score the template questions")
    scores, comments = {}, {}
    guidance = {f"C{index}": row.guidance for index, row in enumerate(template.added, 1)}
    for item in template.criteria:
        if not criterion_is_applicable(item.code, endpoint.default_pathway, endpoint.key):
            st.caption(f"{item.code} — Not applicable to this endpoint.")
            continue
        with st.expander(f"{item.code} · {_plain_label(item.label)}", expanded=False):
            st.caption(f"{item.domain} · 0–{item.maximum} points")
            if item.question != item.label:
                st.text(item.question)
            for points, rule in item.rules.items():
                st.text(f"{points}: {rule}")
            if guidance.get(item.code):
                st.text(guidance[item.code])
            score_field = f"{scope}score_{item.code}"
            suggestion = suggestions.get(item.code)
            if suggestion and suggestion.score is not None:
                st.caption(f"PDF draft: {suggestion.score}/{item.maximum} · {suggestion.confidence} confidence")
                st.text(suggestion.rationale)
                for excerpt in suggestion.evidence:
                    st.text(f"Page {excerpt.page}: {excerpt.text}")
                st.button(
                    f"Use draft score for {item.code}", key=_draft_key(template, f"{scope}use_{item.code}"),
                    on_click=_apply_score, args=(template, score_field, suggestion.score),
                )
            scores[item.code] = _entry(
                template, draft, score_field, st.selectbox, f"Score for {item.code}",
                [None, *range(item.maximum + 1)], format_func=lambda value: "Not scored" if value is None else str(value),
            )
            comments[item.code] = _entry(
                template, draft, f"{scope}comment_{item.code}", st.text_area, f"Audit comment for {item.code}", max_chars=4_000,
            )

    result = score_assessment(scores, endpoint.default_pathway, endpoint.key, criteria=template.criteria)
    st.subheader("Review and save the adapted assessment")
    total, completeness = st.columns(2)
    total.metric("Custom score", f"{result['total']} / {result['maximum']}")
    completeness.metric("Applicable questions scored", f"{result['scored_count']} / {result['applicable_count']}")
    if not result["applicable_count"]:
        st.warning("No template questions apply to this endpoint. Retain other questions or add a custom question to continue.")
        return
    if not result["complete"]:
        st.info("Incomplete draft: unanswered items are not zero scores. Draft totals include only points entered so far.")
    st.dataframe(pd.DataFrame([
        {"Item": item.code, "Question": item.question, "Domain": item.domain,
         "Score": result["scores"].get(item.code), "Comment": comments.get(item.code, "")}
        for item in template.criteria if criterion_is_applicable(item.code, endpoint.default_pathway, endpoint.key)
    ]), hide_index=True, width="stretch")
    if not study_id.strip():
        st.caption("Enter a Study ID to save this assessment or download its record.")
        return
    inputs["assessment_started_at_utc"] = draft.setdefault("started", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    record = make_custom_record(template, inputs, scores, comments)
    if record["results"]["endpoint_count_issues"]:
        st.warning("Estimator count audit: " + record["results"]["endpoint_count_issues"])
    items = custom_batch_tables([record])[1]
    cols = st.columns(3)
    with cols[0]:
        already_saved = record["record_id"] in state["registry"]
        st.button(
            "Save to Custom Appraiser", key="custom_save_assessment", type="primary", width="stretch",
            disabled=not assessor.strip() or already_saved, on_click=_save_record, args=(record,),
            help="An Assessor ID is required to save in this session.",
        )
    with cols[1]:
        _download_json("Download assessment JSON", record, f"custom_assessment_{record['record_id'][:8]}.json", "custom_record_json")
    with cols[2]:
        _download_csv("Download item scores CSV", items, f"custom_items_{record['record_id'][:8]}.csv", "custom_record_csv")
    if already_saved:
        st.success("This version is available in Custom Appraiser for the current session.")
        st.button("Start another assessment", key="custom_start_another", on_click=_new_draft, args=(template,))


def _apply_score(template: CustomTemplate, field: str, score: int) -> None:
    _workspace()["drafts"][template.version_id][field] = score
    st.session_state[_draft_key(template, field)] = score


def _save_record(record: dict[str, Any]) -> None:
    _workspace()["registry"][record["record_id"]] = record


def _new_draft(template: CustomTemplate) -> None:
    state = _workspace()
    revision = template.version_id
    state["drafts"].pop(revision, None)
    state["generations"][revision] = state["generations"].get(revision, 0) + 1


def _custom_appraiser() -> None:
    st.subheader("Compare custom assessments")
    st.caption("This registry is separate from the standard Appraiser. Compare records with the same template version and synthesis endpoint; export JSON for future sessions.")
    state = _workspace()
    uploads = st.file_uploader("Import custom assessment JSON", type="json", accept_multiple_files=True, key="custom_records_upload")
    if uploads and st.button("Import records into Custom Appraiser", key="custom_import_records"):
        count = 0
        for upload in uploads:
            try:
                imported = read_custom_records(read_custom_json(upload.getvalue()))
            except ValueError as error:
                st.error(str(error))
                continue
            for record in imported:
                record_id = record["record_id"]
                if record_id not in state["registry"]:
                    state["registry"][record_id] = record
                    count += 1
                state["templates"].setdefault(record["template_id"], read_template(record["template"]))
        st.success(f"Added {count} new custom assessment record(s). Duplicates were not added.")
    if not state["registry"]:
        st.info("Save a record in Custom Assessor or import a previously downloaded Custom appraisal JSON.")
        return
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for record in state["registry"].values():
        groups.setdefault((record["template_id"], record["inputs"]["endpoint_key"]), []).append(record)
    group = st.selectbox(
        "Template version and endpoint", list(groups), key="custom_batch_group",
        format_func=lambda group: f"{_version_label(state['templates'][group[0]])} · {ENDPOINTS_BY_KEY[group[1]].label}",
    )
    records = groups[group]
    summary, items = custom_batch_tables(records)
    if any(not row["custom_complete"] for row in summary):
        st.info("This group includes drafts. Compare totals only after checking which applicable questions have been scored.")
    st.dataframe(pd.DataFrame(summary)[[
        "study_id", "virus", "assessor_id", "custom_total", "custom_applicable_maximum", "custom_items_scored",
        "custom_applicable_items", "custom_complete", "synthesis_tier",
    ]], hide_index=True, width="stretch")
    with st.expander("Inspect item-level scores and comments"):
        st.dataframe(pd.DataFrame(items)[[
            "study_id", "criterion", "question", "applicable", "score", "maximum", "audit_comment",
        ]], hide_index=True, width="stretch")
    left, middle, right = st.columns(3)
    with left:
        _download_csv("Download batch summary CSV", summary, "custom_appraisal_batch_summary.csv", "custom_batch_summary")
    with middle:
        _download_csv("Download batch items CSV", items, "custom_appraisal_batch_items.csv", "custom_batch_items")
    with right:
        _download_json("Download batch JSON", records, "custom_appraisal_batch.json", "custom_batch_json")


def render_custom_appraisal(count_fields: dict[str, tuple[str, str]]) -> None:
    state = _workspace()
    template = state["templates"][state["active"]]
    if notice := state.pop("notice", ""):
        st.success(notice)
    st.text(f"Active template: {_version_label(template)} · {len(template.criteria)} configured questions")
    st.info("Changes in this workspace do not change the standard DARE-Arbo question set, scores, or registry. Download templates and assessments to reuse them after the session ends.")
    template_tab, assess_tab, batch_tab = st.tabs([TEMPLATE_TAB, ASSESS_TAB, BATCH_TAB], key="custom_workflow_tabs", on_change="rerun")
    with template_tab:
        _template_editor(template)
    with assess_tab:
        _custom_assessor(template, count_fields)
    with batch_tab:
        _custom_appraiser()
