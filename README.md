# Austrian Job Market Analytics

A hands-on data engineering learning project. It collects public Austrian job-market data, lands raw snapshots in Azure Blob Storage, and transforms the data with Databricks into Bronze, Silver, and Gold Delta tables.

## Learning stack

- Python 3.11 and HTTP APIs for ingestion
- Azure Functions for scheduled collection
- Azure Blob Storage for raw files
- Databricks Free Edition, PySpark, SQL, and Delta Lake for transformations
- Terraform for Azure infrastructure
- Git for version control

Databricks Free Edition restricts outbound network access, so the learning notebooks read files uploaded to a Unity Catalog volume. Azure Blob Storage and Functions are an optional ingestion exercise; copy the collected files into the volume before running the Databricks notebooks.

## Data flow

```text
Apify LinkedIn Actor / public statistics
             |
             v
      Azure Function
             |
             v
 Azure Blob Storage (raw)
             |
        manual transfer
             v
 Unity Catalog volume
             |
             v
 Databricks Bronze -> Silver -> Gold
```

The first end-to-end dataset is LinkedIn job postings for Austria, collected with the Apify Actor `harvestapi/linkedin-job-search` (needs an `APIFY_TOKEN`; runs cost Apify credits). AMS and Statistik Austria collectors are optional inputs; configure and verify their download URLs before enabling them. Further job APIs can be added as a new collector plus a `flatten_<source>` function in notebook `02`.

## Start learning

1. Follow [DATABRICKS_LEARNING_PLAN.md](./DATABRICKS_LEARNING_PLAN.md) in order.
2. Track project completion with the [project TODO checklist](./docs/PROJECT_TODO.md).
3. Create a Databricks Free Edition workspace and a Unity Catalog volume you can use.
4. Upload `data/sample/linkedin/jobs/sample_jobs.json` to the volume, keeping the `linkedin/jobs/` folders.
5. Import notebooks from `notebooks/databricks/free_edition/`, set the `raw_volume_path` widget to `/Volumes/<catalog>/<schema>/<volume>`, and run notebooks `01`, `02`, and `03` in order.
6. Add Azure ingestion after you understand the notebooks. Azure Functions and storage may incur charges.

## Run the Azure collector

Prerequisites: Azure CLI, Terraform, Azure Functions Core Tools v4, and Python 3.11.

```powershell
az login
Copy-Item infrastructure/azure/terraform.tfvars.example infrastructure/azure/terraform.tfvars
# Edit terraform.tfvars and set a globally unique storage_account_name.
terraform -chdir=infrastructure/azure init
terraform -chdir=infrastructure/azure validate
terraform -chdir=infrastructure/azure plan
```

Review the plan and Azure pricing before applying it:

```powershell
terraform -chdir=infrastructure/azure apply
```

For local Function development, copy `local.settings.example.json` to `local.settings.json` in `data-platform/ingestion/collectors/azure_function_app/`. Set `AzureWebJobsStorage` and `AZURE_STORAGE_CONNECTION_STRING` to the connection string for the provisioned account; do not commit the local settings file. Sign in with `az login`, then run:

```powershell
Set-Location data-platform/ingestion/collectors/azure_function_app
func start
```

To publish the collector, use the Function App name printed by Terraform:

```powershell
func azure functionapp publish <function-app-name> --build remote
```

The LinkedIn timer runs weekly on Mondays and needs `APIFY_TOKEN` (set `APIFY_DATASET_ID` to download an existing dataset instead of running the Actor). The other collectors skip datasets whose URLs are not configured. To use newly collected data with Free Edition, download the private blobs and upload them to your Unity Catalog volume while preserving the `linkedin/jobs/`, `ams-jobs/`, and `statistik-austria/` folders:

```powershell
$connectionString = az storage account show-connection-string --resource-group <resource-group> --name <storage-account> --query connectionString --output tsv
az storage blob download-batch --source raw --destination .\data\downloaded --connection-string $connectionString
```

Set the `raw_volume_path` widget in notebook `01` to the volume root. A direct, scheduled Azure-to-Databricks connection is outside this Free Edition project.

## Security and cost

The `raw` and `code` containers are private. Databricks Free Edition reads from a managed Unity Catalog volume, not directly from Azure. Keep connection strings in local settings or secure storage; never commit them or paste them into notebooks.

Terraform creates billable Azure resources. Inspect `terraform plan`, set an Azure budget, and run `terraform destroy` when you no longer need the environment. Keep Terraform state and `terraform.tfvars` private.

## Repository map

- `data-platform/ingestion/collectors/azure_function_app/` - Azure Functions collector
- `infrastructure/azure/` - Azure resources managed with Terraform
- `notebooks/databricks/free_edition/` - Bronze, Silver, and Gold learning notebooks
- `docs/` - Setup and data-model documentation
- `docs/PROJECT_TODO.md` - Actionable checklist and definition of done
- `DATABRICKS_LEARNING_PLAN.md` - Sequenced study plan and project milestones
