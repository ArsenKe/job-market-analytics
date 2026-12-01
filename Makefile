.PHONY: help format validate-azure plan-azure apply-azure clean

help:
	@echo "Available commands:"
	@echo "  make format        - Format Azure Terraform files"
	@echo "  make validate-azure - Validate Azure Terraform configuration (run init first)"
	@echo "  make plan-azure    - Preview Azure infrastructure changes"
	@echo "  make apply-azure   - Apply Azure infrastructure changes"
	@echo "  make clean         - Remove local Python cache files"

format:
	terraform fmt -recursive infrastructure/azure

validate-azure:
	terraform -chdir=infrastructure/azure validate

plan-azure:
	terraform -chdir=infrastructure/azure plan

apply-azure:
	terraform -chdir=infrastructure/azure apply

clean:
	python -c "import pathlib, shutil; [shutil.rmtree(path) for path in pathlib.Path('.').rglob('__pycache__')]"
