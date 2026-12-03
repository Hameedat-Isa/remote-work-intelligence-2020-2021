# Remote Work Intelligence (2020–2021)
**AnalystLab Africa | Experience Lab | Week 7 | Data Analytics**

## Purpose
Support HR and workplace strategy decisions about remote-work participation, preferences, perceived productivity, organizational support, barriers, daily time allocation and employer policies. The unit is a survey response, not an employee followed through time. No predictive model or AI assistant is required for this individual Data Analytics track.

## Evidence and structure
- `01_Raw_Data/`: two original CSV files (private). 2020: 1,507 × 73; 2021: 1,512 × 109.
- `02_Scripts/`: Python preparation, analysis/validation and HTML dashboard generation.
- `03_Cleaned_Data/`: eight analytical tables, full column quality profile, question mapping and cleaning issues.
- `Remote_Work_Analysis.ipynb`: executed analysis notebook with outputs and figures.
- `04_Dashboard/`: five-page interactive HTML dashboard (offline browser reference), Power BI measures and native handoff.
- `05_Documentation/`: executive summary, data-quality assessment, KPI definitions and presentation slides (speaker notes included).
- `06_Validation/`: validation evidence.
- `07_Screenshots/`: five screenshots of the dashboard.

## Methodology and decisions
Inspect original types, categories, missingness and ID uniqueness. Trim whitespace and harmonize suitable industry, occupation and size labels. Create `SurveyYear` and `RespondentKey = year-ID`; append standardized respondents, never join raw years on Response ID. Map question wording and reference periods; unpivot relevant fields into seven child tables. Retain conditional blanks; blank six invalid 2020 hour values and use paired activity responses. Exclude three inconsistent 2020 barrier question pairs (columns 56–61), deduplicate repeated option labels within each question, and calculate best/worst or most/least rates using offered opportunities. The single-person organization-size mapping is approximate. Retain 2021 minor total-day discrepancies rather than forcing totals to 24. No numeric values are imputed for percentage ranges. All tables connect one-to-many from Respondents using RespondentKey.

## Findings and conclusion
In the 2021 sample, 34.72% preferred more remote time versus 25.08% in 2020; perceived higher productivity was 63.89% versus 53.48%. Isolation worsened for 24.14% in 2021. Paired reports indicate lower preparation/commuting hours on remote days; 69.51% of 2021 respondents viewed employer policy positively. Recommend role-sensitive flexibility pilots, deliberate collaboration and mentoring, wellbeing safeguards and clear policy rules, evaluated against employee feedback and independently measured performance. These are descriptive survey patterns, not causal estimates or nationally representative statistics.

## Validation and success criteria
63 independent source reconciliation and model-integrity checks passed; all five HTML views rendered without JS errors and 2020 (1,507), 2021 (1,512) and 2021 Metro (1,159) filter counts reconciled. Percentage denominators exclude missing values; conditional hybrid-frequency and required-time questions use 921 and 762 valid answers respectively. Power BI Desktop was not available and no existing PBIX was supplied, so native Power BI measures and interactions are not certified. Follow `04_Dashboard/Power_BI_Handoff.md` to finish the actual PBIX and native screenshots. Do not mark untested Power BI checks as passed.

## Project execution schedule
Planned sequence: Day 1 scope and inspect; Day 2 clean and map; Day 3 model and define KPIs; Days 4–5 build five pages; Day 6 validate and document; Day 7 record presentation, organize files and update portfolio. Each phase depends on completion of the preceding data or validation step. This is a proposed schedule, not a claim of historical time spent.

## Sources and privacy
Source: supplied `2020_rws.csv`, `2021_rws.csv`, and AnalystLab Africa Week 7 brief. Tools: Python/pandas/numpy/matplotlib/Jupyter, HTML/CSS/JavaScript, Power BI/DAX handoff, ReportLab, spreadsheet and presentation authoring tools. Survey data are respondent-level records. Keep raw and cleaned files and the embedded-data HTML private; public GitHub/LinkedIn/X material should contain only permitted code, aggregate outputs and project descriptions. Do not publish personal data. The brief also requires a 5–10 minute individual recording, GitHub update and public posts; these are actions for the intern, not represented as completed.
