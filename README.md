# Team RED · VADOC Procurement BI

Team RED's response to the Virginia Division of Purchases and Supply (DPS) Business Intelligence RFP (INFO 465).
A cleaned, central view of eVA procurement data with standard reports, SWAM compliance, vendor risk tiers, and a tested spend forecast, starting with the Virginia Department of Corrections (VADOC, entity code A711).

**Our one word: RELIABLE.**

## Open the working tech

Open **`app/index.html`** in any browser (Chrome recommended). It works offline and recomputes every figure from all 50,000 order lines.

| Tab | What it shows |
| --- | --- |
| 01 Overview | Spend by Virginia fiscal year (Jul 1 to Jun 30) and a fiscal year comparison |
| 02 Spend by category | Spend by NIGP commodity, with the vendors behind each category |
| 03 SWAM compliance | % of spend to SWAM-certified suppliers by fiscal year and certification type |
| 04 Vendor risk | k-means risk tiers: high risk, key supplier, low risk |
| 05 Forecast | Four models tested on held-out months; the winner forecasts the next 6 months |
| 06 Data quality | The validation checklist and the cleanup it drives |

## Repository layout

| Path | Contents |
| --- | --- |
| `app/` | The live scorecard (`index.html`) and the scripts that build it from the raw data |
| `src/clean.py` | Validation checklist and cleaning: date formats, duplicate order versions, rollups, vendor names |
| `src/reports.py` | RFP reports: spend by fiscal year, by category, SWAM % by agency and fiscal year |
| `src/vendor_tiers.py` | k-means vendor risk tiers |
| `src/forecast.py` | Model test on held-out months and six-month forecast |
| `outputs/` | Report and model tables written by the scripts |
| `data/raw/` | The two eVA sample files from Canvas (Jul 2019 to Jun 2022, Jul 2022 to Jun 2024) |
| `docs/` | Business proposal, architecture document, presentation, speaker script, sprint plan, diagrams |

## Run the pipeline

```bash
pip install -r requirements.txt
python src/clean.py          # validation checklist + cleaned table (data/processed/)
python src/reports.py        # standard and compliance reports (outputs/)
python src/vendor_tiers.py   # vendor risk tiers (outputs/)
python src/forecast.py       # model test + 6-month forecast (outputs/)
python app/prep_data.py && python app/build_page.py   # rebuild app/index.html
```

## Key results (sample data)

- **$15.6M of $73.6M recorded spend (21%) was double counted or booked in the wrong month.** $9.0M was older copies of amended orders (4,363 lines); $6.56M was one annual blanket order logged in July 2023.
- **Clean spend: $64.6M** across 17,293 purchase orders and 480 vendors (668 name spellings merged).
- **SWAM:** 17.5% of spend went to SWAM-certified suppliers in the years with complete SWAM data (FY2020 to FY2022).
- **Vendor risk:** 9 high-risk vendors hold 13% of spend; 61 key suppliers carry 66%.
- **Forecast:** linear trend won the model test (11.9% error on 6 held-out months). Jul to Dec 2024: about $8.2M (range $7.2M to $9.2M), about 345 orders a month.

## Team and Scrum

Six sprints, a demo every sprint, and every member held every Scrum role once.

| Sprint | Product Owner | Scrum Master | Demo |
| --- | --- | --- | --- |
| 1 | Rahaf K. | Fiza K. | Connor M. |
| 2 | Elijah D. | Alen P. | Iman S. |
| 3 | Connor M. | Rahaf K. | Fiza K. |
| 4 | Iman S. | Elijah D. | Alen P. |
| 5 | Fiza K. | Connor M. | Rahaf K. |
| 6 | Alen P. | Iman S. | Elijah D. |

## Notes

- Each file is a 25,000-line sample, so dollar totals show patterns and the size of problems, not VADOC's full budget.
- The second file holds about 1.5x more lines per month than the first, so years are compared by average spend per order line.
- Per the RFP, changes to eVA and extraction from eVA are out of scope; DPS provides the data.
