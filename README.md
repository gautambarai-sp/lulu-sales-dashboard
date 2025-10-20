diff --git a/README.md b/README.md
index 9f1175eac0a83699bce9e89f3f998cfe2b470db5..d2565a42860eb8debda19d6efb401c0935535d3b 100644
--- a/README.md
+++ b/README.md
@@ -1,2 +1,66 @@
-# Lulu Hypermart UAE - Sales Dashboard
-A demo Streamlit dashboard showing sales by demographic data.
+# Lulu Sales Decision Cockpit
+
+A Streamlit application that transforms two raw CSV exports (sales performance and campaign delivery) into an interactive decision dashboard. Business teams can quickly understand which cities, departments, store formats, campaigns and customer personas are winning or need intervention.
+
+## Features
+
+- **Dynamic column mapping** – Upload any CSV structure and map the relevant columns through the UI.
+- **City insights** – Discover top and underperforming departments, categories, brands, zones, store formats, campaigns and personas per city with tailored recommendations.
+- **Department drill-downs** – Compare departments across cities, store formats, ad campaigns and age groups. Highlight high-revenue / low-quantity opportunities for targeted pushes.
+- **Campaign & channel analytics** – Contrast high and low performing campaigns by department, city and age group. Visualise new vs loyal user acquisition when the campaign export provides the data.
+- **Store format lens** – Review performance for each format, personas they attract, and the campaigns that move the needle.
+- **People insights** – Identify the most loyal and underpenetrated personas to focus value-added benefits and marketing spend.
+- **Action trackers** – Each tab ends with a questionnaire panel to capture open questions or follow-ups.
+
+## Getting started
+
+### 1. Clone the repository
+
+```bash
+git clone https://github.com/<your-org>/lulu-sales-dashboard.git
+cd lulu-sales-dashboard
+```
+
+### 2. Create a virtual environment
+
+```bash
+python -m venv .venv
+source .venv/bin/activate  # On Windows use `.venv\Scripts\activate`
+```
+
+### 3. Install dependencies
+
+```bash
+pip install -r requirements.txt
+```
+
+### 4. Run the Streamlit app
+
+```bash
+streamlit run lulu-sales-dashboadexe.py
+```
+
+The app opens in your browser at http://localhost:8501.
+
+## Data expectations
+
+Two CSV files are required:
+
+1. **Sales performance** – One line per transaction, product or aggregated record that includes city, department, store format, campaign, demographic columns (age group, gender, nationality) and numeric performance metrics such as sales, revenue or quantity.
+2. **Campaign performance** – Results per campaign/channel combination with optional columns for new vs loyal users and seasonal tags.
+
+You can upload any schema: use the **Configure column mapping** panel to map your CSV columns to the dashboard’s semantic fields. Skip attributes you do not have; the related visualisations will gracefully degrade.
+
+## Customisation tips
+
+- Adjust the success criteria or thresholds by editing helper functions in `lulu-sales-dashboadexe.py`.
+- Extend the insights sections with your organisation’s playbooks or add more charts with Plotly Express.
+- If you track loyalty or cohorts differently, map the relevant column to `Customer status (New/Loyal)` and update the logic in `render_people_tab`.
+
+## Deployment
+
+The app is compatible with Streamlit Community Cloud, Azure App Service, Google Cloud Run or any environment that can execute `streamlit run`. Ensure both CSVs are under the 200 MB Streamlit upload limit or connect the code to your data warehouse for live refreshes.
+
+## Support
+
+Create an issue or reach out to the data team if you need additional metrics, integrations or visualisations.
