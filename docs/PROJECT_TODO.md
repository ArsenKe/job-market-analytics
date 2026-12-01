# Project completion checklist

## Project goal

Build a reproducible learning project that takes Austrian IT job postings from raw input to useful analytics:

1. Collect or provide a small sample of public job data.
2. Load the raw files into a Databricks Bronze Delta table.
3. Clean and enrich the postings in Silver.
4. Produce understandable Gold analytics and answer a few market questions.
5. Document how to run, validate, and safely clean up the project.

The learning path uses **Python, SQL, PySpark, Databricks, Delta Lake, Azure Storage, Azure Functions, and Terraform**. Databricks Free Edition has restricted outbound internet access, so use a Unity Catalog volume as notebook input and transfer Azure files manually. Direct Azure-to-Databricks integration is not required for the initial project.

## Definition of done

- A new learner can follow the documentation from the sample data to the Gold tables without guessing paths or configuration.
- Running the notebooks in order creates the documented Bronze, Silver, and Gold tables.
- Data quality checks catch missing IDs, duplicate jobs, empty inputs, and invalid derived values.
- At least three useful queries or charts are documented and can be reproduced.
- Python/configuration checks pass, and the Azure Terraform configuration validates when Terraform is available.
- No credentials, private job data, or cloud state files are committed.
- Cloud deployment is optional, cost-aware, and has verified cleanup instructions.

## Current foundation

- [x] Focus the repository on Azure and Databricks; remove the GCP implementation.
- [x] Add an ordered Databricks learning plan.
- [x] Add sample LinkedIn-shaped job data.
- [x] Add Bronze, Silver, and Gold notebook starting points.
- [x] Document that Databricks Free Edition requires manual transfer from Azure.

## P0 - Finish the Databricks MVP

### 1. Set up the learning workspace

- [ ] Create or sign in to a Databricks Free Edition workspace.
- [ ] Create a Unity Catalog catalog, schema, and volume for project input files.
- [ ] Upload `data/sample/linkedin/jobs/sample_jobs.json` to the volume, preserving the `linkedin/jobs/` folder structure.
- [ ] Import the notebooks in `notebooks/databricks/free_edition/`.
- [ ] Set the `raw_volume_path` notebook widget to `/Volumes/<catalog>/<schema>/<volume>`.
- [ ] Record the actual setup steps and any workspace-specific differences in the README.

**Done when:** notebook 01 can list the uploaded sample file from the volume.

### 2. Run and verify Bronze

- [ ] Run `01_bronze_ingest.py` from a clean workspace.
- [ ] Confirm `bronze.linkedin_jobs` is created and contains the sample jobs.
- [ ] Check that `source`, `source_file`, and `ingested_at` are populated.
- [ ] Test what happens when the volume is empty or the expected folder is missing.
- [ ] Decide whether reruns should replace the Bronze snapshot or append history; document that behavior.

**Done when:** a documented query shows the expected records and ingestion metadata.

### 3. Complete and verify Silver

- [ ] Run `02_silver_it_jobs.py` against Bronze.
- [ ] Check flattened fields, clean text fields, parsed dates, remote status, state, and extracted skills.
- [ ] Add checks for missing job IDs and duplicate IDs before writing Silver.
- [ ] Review state detection and skill matching against the sample rows; correct false matches.
- [ ] Test missing or optional fields and confirm the notebook fails clearly when required input is absent.
- [ ] Document known limitations of the sample-data-based rules.

**Done when:** `silver.it_jobs` contains one row per valid job and its derived fields pass the checks.

### 4. Complete and verify Gold

- [ ] Run `03_gold_market_analytics.py` after Silver completes.
- [ ] Confirm `gold.top_skills` ranks skills by job count.
- [ ] Confirm `gold.job_market_by_state` groups jobs by state and remote status.
- [ ] Add at least three business questions as runnable SQL queries, for example:
  - Which skills are requested most often?
  - Which Austrian states have the most postings?
  - What share of postings is marked remote?
- [ ] Add a simple Databricks visualization for one query and explain how to reproduce it.

**Done when:** the Gold tables and queries return understandable results from the sample input.

## P1 - Make the code reliable and easy to repeat

- [ ] Separate notebook setup, transformations, writes, and validation into clearly explained sections.
- [ ] Avoid silently treating failed table reads as valid empty data.
- [ ] Add a small, repeatable validation checklist for Bronze, Silver, and Gold.
- [ ] Confirm all notebook paths and table names match `docs/data_model.md`.
- [ ] Add or update a simple test for pure Python collector helpers where feasible.
- [ ] Add a single-command local syntax/configuration check and document its prerequisites.
- [ ] Run Python syntax checks and validate all JSON configuration files.
- [ ] Export or save notebook outputs that demonstrate a successful end-to-end run without including private data.

**Done when:** another person can repeat the sample-data run and understand any failure from the reported error.

## P2 - Optional Azure ingestion

Only start this phase after the Databricks sample pipeline works. Azure resources can incur charges.

- [ ] Install and verify Azure CLI, Terraform, Azure Functions Core Tools, and Python 3.11.
- [ ] Check the Azure Terraform plan and provider configuration before creating resources.
- [ ] Confirm the raw and code containers remain private and the Function App identity has only the required blob role.
- [ ] Configure local settings without committing connection strings.
- [ ] Run the LinkedIn collector locally and verify the resulting JSON blob and path.
- [ ] Deploy only after reviewing costs and confirming the correct Azure subscription.
- [ ] Verify deployed timer execution and inspect Function logs.
- [ ] Download a collected file and manually upload it to the Databricks volume.
- [ ] Test Terraform teardown in a disposable environment and verify the resulting plan before destroying anything.
- [ ] Document actual service costs observed and any resources that must be removed manually.

**Done when:** one public-data snapshot can be collected in Azure, transferred to the Databricks volume, and processed through Gold.

## P3 - Portfolio polish

- [ ] Replace any placeholder setup values with clear instructions, not real secrets.
- [ ] Add an architecture diagram showing the manual transfer used with Free Edition.
- [ ] Add screenshots or sanitized result samples for Bronze, Silver, Gold, and one visualization.
- [ ] Explain which features are implemented and which are future work (for example AMS/Statistik Austria transformations).
- [ ] Add a short demo walkthrough and lessons learned.
- [ ] Review the repository for credentials, local settings, Terraform state, and accidentally committed datasets.

**Done when:** the README communicates the goal, architecture, setup, results, limitations, and cost/security considerations.

## Not part of the initial finish line

- [ ] Direct, scheduled Azure-to-Databricks connectivity.
- [ ] Production-grade orchestration, streaming, or high availability.
- [ ] ML salary prediction or personal skill matching.
- [ ] Adding another cloud provider.

Consider these only after the MVP is complete and there is a specific learning or product reason to add them.
