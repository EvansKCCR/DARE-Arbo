# About DARE-Arbo Framework
Design, Assay, and Reporting Evaluation for Arboviruses (DARE-Arbo) framework provides a structured approach for linking the epidemiological population, biological endpoint, assay pathway and estimand within a single appraisal framework. Its pilot evaluation demonstrates that systematic source-level discrepancy auditing can identify and resolve methodological ambiguities that conventional total scores may obscure. DARE-Arbo offers a scalable platform to improve transparency, comparability, and methodological harmonisation of arbovirus surveillance evidence, with particular relevance to African surveillance systems and evidence synthesis

# DARE-Arbo Assessor and Appraiser

This directory contains one consolidated Streamlit application that operationalizes the audited DARE-Arbo framework for article-outcome appraisal and multi-study evidence synthesis.

## What is implemented

- **Assessor:** one PDF and one study-virus-estimand at a time, with controlled target and sampling-frame classification, target-frame decision support, endpoint-first assay roles, all 12 DARE-Arbo criteria, audit comments, Assessor ID plus automatic UTC start/completion timing, page-aware evidence suggestions, endpoint-specific applicability, synthesis-tier classification, and PNG/CSV/JSON exports.
- **Appraiser:** import completed Assessor outputs, preserve Assessor ID and timing audit fields, perform direct article-PDF appraisal through the shared Assessor/Appraiser document-intelligence layer, review separate study-virus-endpoint candidates before committing them, retain source excerpts/confidence/conflicts/user overrides, enter and manage studies in an editable batch grid, calculate endpoint-specific totals and domain scores, inspect a descriptive criterion heatmap, and export synthesis-ready tables.
- **DARE-Arbo Paper Assistant:** ask constrained methodological questions about the active uploaded article and study-virus-endpoint, generate a DARE-Arbo-specific paper summary, inspect Q1–Q10 source evidence, surface conflicting counts, and open page-specific source previews without using web search, external literature, model background knowledge, or silent appraisal edits.
- **DARE-Arbo Designer:** plan single or mixed endpoints, active/passive/hybrid surveillance, and single-virus or multiplex studies using the same target-frame, recruitment, assay-pathway, denominator, and reporting rules; download a flow PNG, JSON plan, and deterministic protocol-oriented study-design report.
- **Framework reference:** item ranges, serologic/direct-detection applicability, endpoint definitions, tier rules, and interpretation guardrails.
- **Comments and support:** every workspace page includes a non-persistent feedback form that opens a user-reviewed email draft addressed to `evansasamoahadu@gmail.com`.
- **Reusable engines:** scoring, validation, classification, evidence-to-score mapping, and serialization remain separated from the Streamlit interface in `dare_arbo.py`; PDF reading, source localization, endpoint separation, structured evidence, conflict detection, confidence, and provenance are shared through `document_intelligence.py`.

## Shared PDF document intelligence

The Assessor compatibility function `extract_pdf_text()` and the Appraiser direct-PDF workflow now use the same reader in `document_intelligence.py`. The Appraiser parses a main article plus optional supplements once, then constructs separate candidate records for each detected virus and biological endpoint. It preserves three distinct layers: source evidence, DARE-Arbo interpretation, and draft appraisal score.

Every extracted field retains its original value, normalized value, evidence excerpt, document/page/section location, confidence, inference level, conflicts, extraction engine/version, source hash, rule version, and any later reviewer override. Missing evidence is represented as unresolved rather than as an affirmative negative. A reviewer must select an endpoint and may accept, edit, or mark fields unresolved before adding an editable batch draft. The complete evidence and provenance model can be downloaded as JSON.

The parser uses pypdf for page text and local pdfplumber geometry for ruled tables. It preserves table captions, row labels and count-column headers. A reported n/N or a labelled positive count paired with its tested denominator may support extraction. Percentages alone, unclear multi-level headers, and unlinked counts are not reconstructed. The Paper Assistant shows the document, page, table, and data row when available. Layout failures fall back to narrative text with a warning.

The parser distinguishes planned confirmation from completed verification and does not interpret “not all” as full coverage. Observed outcome counts are linked to the virus and assay endpoint before being proposed. For staged records, screening and verification counts are separate from the outcome among retested samples; a retesting fraction or a validation-subset result is not a population prevalence. Conflicting pairs are shown with sources and are not resolved automatically. Borderless, complex merged-header and image-only tables may still require manual review. No model downloads, credentials, or external document services are needed.

## DARE-Arbo Paper Assistant

`paper_assistant.py` implements a deterministic, document-only retrieval and answer service over the canonical `DocumentEvidenceModel`. It does not call an LLM, the OpenAI API, the web, PubMed, Crossref, an external vector database, or another paper corpus. Consequently, no API key or third-party PDF transmission is required.

The assistant first classifies question scope, maps in-scope questions to DARE-Arbo concepts, searches section-aware page chunks from the current PDF bundle, enforces the active virus/endpoint boundary, and returns a concise finding with source excerpts, document/page/section locations, DARE-Arbo relevance and evidence confidence. Prompt-like text embedded in a PDF is treated as untrusted source content and cannot alter assistant behavior. Questions requiring external knowledge are refused with a document-specific alternative.

Conversation records are stored only in the current Streamlit session and keyed by the complete PDF bundle fingerprint plus endpoint candidate. Replacing the main PDF or a supplement, or switching endpoints, uses a different evidence and conversation context. Stored observability data includes the question, classified intent, retrieved source citations, answer, confidence, bundle ID, endpoint candidate and assistant version—never hidden reasoning. Clicking a source opens the canonical extracted-text preview for that document page. Where available, the Appraiser shows its current draft rationale separately from the assistant’s paper evidence. The assistant may flag a potential update, but the reviewer must make any change through the existing review controls.

## Expert scientific workspace interface

The Streamlit interface opens on a dashboard and uses a responsive top navigation bar. Icon-labelled workspace tabs highlight the current page, and **More workspaces** opens Framework and About. The rule engine and export schemas are unchanged:

- **Dashboard:** entry cards for Assessor, Appraiser, and Designer, with in-session draft and registry indicators plus links to Framework and support.
- **Assess:** Assessor and Appraiser are adjacent navigation destinations. Assessor uses directly navigable Endpoint, Study & evidence, Domain appraisal, and Review & export stages. Appraiser uses Import & registry, Rapid batch entry, and Results & exports stages.
- **Design:** the Designer retains one protocol state while linking Objective, Planning pillars, and Review & downloads.
- **Reference:** the Framework page presents endpoint applicability, criterion ranges, synthesis paths, and interpretation guardrails as read-only reference material.
- **System:** About & deployment retains the full DARE-Arbo banner and deployment/privacy guidance.

Working pages use a compact header and context strip for Study, Virus, Endpoint, Pathway, and Status. The full brand banner is reserved for About. Shared interface functions in `streamlit_app.py` render headers, context, workflow navigation, endpoint summaries, assay pathways, criteria, analysis-unit tables, readiness, status badges, and review summaries. Scientific definitions and scoring decisions remain in `dare_arbo.py`.


DARE-Arbo totals are continuous methodological-quality scores. The application does not invent low/moderate/high bands. Q10 applies to prior-exposure / antibody-seroprevalence, IgM, and NS1 endpoints, producing an applicable maximum of 19. Mixed/inseparable serology, neutralizing-antibody prevalence, confirmed direct detection, assay-performance, and other explicitly defined endpoints record Q10 as N/A and have an applicable maximum of 18.

## Run locally

From this directory:

```powershell
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

The legacy entry points `risk_bias_assesor.py` and `risk_of_bias_scoring.py` now open the same consolidated application.

## Streamlit Cloud deployment

Deploy `quality_appraisal/streamlit_app.py` and keep `quality_appraisal/dare_arbo.py` in the same repository directory. These two files form a versioned interface/core pair and must be committed and deployed together. After updating either file, reboot the Streamlit Cloud app so its Python process cannot retain an older imported core module. The current compatible core API is `2026.09.11.1`; a mismatched deployment now shows an explicit synchronization message instead of an opaque import failure.

## Designer report architecture

The Designer report keeps planning logic and presentation separate:

1. `evaluate_study_design_plan()` applies the existing Designer rules and constructs stream-virus-endpoint units.
2. `build_designer_report_model()` normalizes the completed session into a deterministic, JSON-serializable report model, assigns assay roles from each estimand, validates estimator readiness, and creates specific planning priorities.
3. `generate_designer_narrative()` produces controlled protocol-oriented prose without an LLM or external report service.
4. `render_designer_report_pdf()` renders the model with the existing ReportLab stack; `render_surveillance_design_report_pdf()` remains the compatibility entry point used by the Streamlit page.

Planning coverage in this report is a documentation-completeness indicator. It is not a risk-of-bias, methodological-validity, or study-quality score.

## Test the rule engine

```powershell
python -m unittest discover -s tests -v
```

## PDF behavior and privacy

The Assessor keeps the current draft in the open Streamlit session when you switch workspaces. Use **Open Appraiser** and **Back to Assessor** to move between the pages. **Refresh / start new assessment** (or **Reset assessment** in Review & export) clears only the current Assessor draft, including its retained PDF. If the current version has not been saved to Appraiser or exported as CSV/JSON, the app offers save, download, keep editing, or explicitly discard. A PNG is an overview, not a full backup. Saved Appraiser records and the batch grid are not cleared. Use an export for durable storage outside the active session.

The app follows the user’s native Streamlit theme (System, Light, or Dark, under the app menu → Settings). The workspace toolbar’s **Settings** menu, available in every workspace, offers an optional custom workspace background under Appearance. Presentation colors for downloaded overviews are separate.

Uploaded PDFs are processed in memory and are not persisted by the app. Text-based PDFs work directly. Image-only/scanned articles require OCR before upload. Evidence suggestions use explicit, local rules and page-aware text matches; they are drafts that reviewers must verify against the article, tables, supplements, and stated target population.

## Primary framework sources in this directory

- `DARE_Arbo_Design_library.xlsx` - 2026-09-10 controlled target, frame, recruitment, Q1/Q3/Q4, matrix, and worked-example library.
- `DARE-Arbo_application_principle.docx` - endpoint-first assay roles, measurement pathways, confirmation coverage, and Q1-Q10 application rules.
- `DARE_Arbo_workbook.xlsx` - legacy audited study-level scoring structure and examples retained for compatibility.
- `DARE-Arbo_manuscript.docx` - framework rationale and methods description.
