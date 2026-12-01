# Azure setup

Azure deployment is optional for learning the Databricks notebooks. The `raw` container is private. Databricks Free Edition has restricted outbound internet access, so transfer files from Azure to a Unity Catalog volume manually before running the notebooks.

## Prerequisites

- Azure subscription and Azure CLI
- Terraform 1.5 or newer
- Azure Functions Core Tools v4 and Python 3.11 for local collector development

## Provision infrastructure

From the repository root in PowerShell:

```powershell
az login
Copy-Item infrastructure/azure/terraform.tfvars.example infrastructure/azure/terraform.tfvars
```

Edit `infrastructure/azure/terraform.tfvars` with a globally unique, lowercase storage account name (3-24 letters or digits). Then inspect the plan before applying:

```powershell
terraform -chdir=infrastructure/azure init
terraform -chdir=infrastructure/azure validate
terraform -chdir=infrastructure/azure plan
terraform -chdir=infrastructure/azure apply
```

Terraform creates a resource group, storage account and containers, Function App, and monitoring resources. The Function App uses a managed identity to write to the raw container. Its host uses the storage connection string held in Terraform state; protect the state file and never commit it.

## Run locally

Copy `data-platform/ingestion/collectors/azure_function_app/local.settings.example.json` to `local.settings.json` in the same directory. Set both storage connection-string values to the connection string for the provisioned account. Retrieve it with:

```powershell
az storage account show-connection-string --resource-group <resource-group> --name <storage-account> --query connectionString --output tsv
```

Start the local Function host:

```powershell
az login
Set-Location data-platform/ingestion/collectors/azure_function_app
func start
```

The timer triggers run on their configured schedules. The LinkedIn collector runs weekly and needs the `APIFY_TOKEN` app setting; optional AMS and Statistik Austria datasets are skipped when their URLs are empty.

## Publish and verify

Use the `function_app_name` Terraform output:

```powershell
func azure functionapp publish <function-app-name> --build remote
az storage blob list --account-name <storage-account> --container-name raw --prefix linkedin --output table
```

The Function App identity needs `Storage Blob Data Contributor` on the raw container. Allow a short time for role assignment propagation after provisioning.

## Use collected data in Databricks Free Edition

The sample data under `data/sample/` can be uploaded directly to a Unity Catalog volume. For live snapshots, download blobs with the storage connection string and upload them through the Databricks UI, preserving the `linkedin/jobs/`, `ams-jobs/`, and `statistik-austria/` folders:

```powershell
$connectionString = az storage account show-connection-string --resource-group <resource-group> --name <storage-account> --query connectionString --output tsv
az storage blob download-batch --source raw --destination .\data\downloaded --connection-string $connectionString
```

Set the `raw_volume_path` widget in notebook `01` to the volume root path, such as `/Volumes/<catalog>/<schema>/<volume>`. The notebooks do not connect directly to Azure Blob Storage.

## Cost and teardown

Azure resources can incur charges. Check current prices, configure an Azure budget, and inspect every Terraform plan. When finished, review the destroy plan before removing the resources:

```powershell
terraform -chdir=infrastructure/azure plan -destroy
terraform -chdir=infrastructure/azure destroy
```

Destroying the storage account permanently deletes its data. Back up anything you want to keep first.
