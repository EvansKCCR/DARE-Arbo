# DARE-Arbo appraisal tool

DARE-Arbo (Design, Assay, and Reporting Evaluation for Arboviruses) helps researchers, reviewers, and surveillance teams assess published estimates and plan studies that report interpretable outcomes. An assessment covers **one study–virus–estimand**: target population, biological endpoint, endpoint-defining assay, testing or verification population, numerator and denominator, and summary estimator.

[Hosted appraisal tool](https://dare-arbo-tool.streamlit.app/) · [Project information](https://evanskccr.github.io/DARE-Arbo/)

## Use the app

- **Dashboard:** choose Assess, Compare, or Design in **Find your workspace**, or open a workspace directly. **This session** shows how many applicable items are scored in the current draft and how many assessments are saved in the session.
- **Assessor:** choose the endpoint and testing strategy, add study details, and appraise the applicable criteria. Enter evidence manually or start with draft suggestions from one text-based PDF. The **Next** and **Back** buttons move between steps and domains without clearing answers. In **Review & export**, check the responses and comments, then save to the shared Assessor/Appraiser session registry or download CSV, JSON, or a PNG overview. Saving requires an Assessor ID; downloads do not.
- **Appraiser:** import Assessor records, use the in-session registry, edit batch rows, or review PDF-derived candidates before adding them to a batch. A main article and optional supplements can support separate virus–endpoint candidates. Review contradictions and missing fields before synthesis.
- **Paper Assistant:** ask about the active uploaded article and endpoint. Answers are grounded in document excerpts with page references where available. The assistant does not search the web or edit scores.
- **Designer:** plan single or mixed endpoints, active/passive/hybrid surveillance, and single-virus or multiplex studies. Download the study flow PNG, JSON plan, or study-design report PDF.
- **Framework and About:** open **More workspaces** for criterion guidance and app information. In **Settings**, choose a workspace background; the default palette is soft blue and white. Presentation colors for the downloadable overview are separate.
- **Custom appraisal:** open **More workspaces → Custom appraisal** to adapt the checklist without changing the standard Assessor or Appraiser.

Saved assessments and the active draft stay in the browser session. Starting a new assessment clears the draft, not saved registry rows. Download **CSV or JSON** to keep the complete record after the session ends. The PNG is a summary, not a full backup.

### Adapt a questionnaire

1. In **Template**, keep or remove standard criteria and add your own questions with a domain, maximum points, and scoring guidance. Select **Apply template** to create a distinct version. To reword a standard question, remove it and add your own version. The unchanged standard criteria retain their rules and endpoint applicability, including Q10.
2. In **Custom Assessor**, define the study outcome and testing strategy, score the active questions, and add comments. Optional PDF suggestions are available only for retained standard questions. Save to **Custom Appraiser** or download JSON and item-level CSV.
3. In **Custom Appraiser**, compare records by template version and synthesis endpoint. Download custom batch summaries, item-level data, or JSON. Template and record JSON files can be imported into this workspace in a later session. Custom exports are not accepted by the standard Appraiser.

An adapted score is not a standard DARE-Arbo score. Report the template and version alongside results, and do not pool scores across different question sets as if they were equivalent. The engine preserves earlier saved records when a new template version is applied.

## Interpret the results

Scores are continuous; the app does not assign official low, unclear, or high risk-of-bias categories. Q10 applies to prior-exposure/binding-antibody seroprevalence, IgM, and NS1 (maximum 19). Other implemented endpoint categories record Q10 as not applicable (maximum 18). Designer planning coverage indicates documentation completeness, not study quality.

PDF extraction is a draft aid. Confirm the source text, table labels, virus, endpoint, and counts. A screening or verification subset is not automatically a population prevalence estimate. Percentages alone and ambiguous counts are not sufficient to reconstruct an observed result. Image-only PDFs generally need OCR before upload; complex tables may still need manual review.

Uploaded PDFs are processed on the app server for the active session; there is no intentional app-side document archive or external document-analysis API. Only process material you are allowed to use. Do not upload confidential or identifiable participant records to the public instance. See the [project privacy policy](https://evanskccr.github.io/DARE-Arbo/privacy.html).

## Local setup and tests

Use Python 3.11 or a compatible newer version. From this directory, in an activated virtual environment:

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

For the regression suite:

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

The workspace uses Streamlit 1.55 or later for the Assessor step buttons. Its runtime requirements also include the PDF parser, table extraction, PNG rendering, and ReportLab for Designer PDFs.

## Prepare a deployment

1. Use `quality_appraisal/streamlit_app.py` as the Streamlit entry point in the deployment repository. Release the interface, scoring core, custom workspace modules, document reader, Paper Assistant, dependencies, and public assets together. Use the [Streamlit file organization guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization) when placing `.streamlit/config.toml` and the dependency file.
2. Use only release-approved documents and assets; exclude private PDFs, assessment outputs, credentials, and local caches.
3. Smoke-test the published release in a fresh session: switch workspaces, use Assessor **Next** and **Back**, review and save, download CSV/JSON/PNG, load a saved record into Appraiser, and download a Designer PDF.

Implementation: [interface](streamlit_app.py), [scoring and exports](dare_arbo.py), [custom templates and records](custom_appraisal.py), [custom workspace UI](custom_appraisal_ui.py), [document intelligence](document_intelligence.py), and [Paper Assistant](paper_assistant.py).

Framework sources: [application principles](DARE-Arbo_application_principle.docx), [design library](DARE_Arbo_Design_library.xlsx), and [assessment workbook](DARE_Arbo_workbook.xlsx). Related protocol: [Adu et al. (2026)](https://doi.org/10.1186/s13643-025-02879-z).

For questions or feedback, [email the DARE-Arbo team](mailto:evansasamoahadu@gmail.com).
