# RecipeOps CA2 Platform

RecipeOps is a small enterprise-style microservice deployment designed for the CA2 Enterprise Architecture Deployment brief. It uses a frontend service, a recipe API service, an insights service, and a PostgreSQL data layer.

## Assessment Fit

| CA2 requirement | Where it is covered |
| --- | --- |
| At least two communicating services | Frontend calls the API; API calls the insights service over HTTP. |
| Data layer | PostgreSQL stores recipes and ratings. |
| Fully automated CI/CD | `.github/workflows/ci-cd.yml` tests, builds, scans, provisions Azure, deploys to AKS, smoke-tests, and rolls back. |
| IaC provisioning | `infra/terraform/main.tf` provisions resource group, VNet, AKS, ACR, PostgreSQL Flexible Server, and Log Analytics. |
| Release orchestration | Kubernetes manifests include rolling deployments, readiness probes, HPA, PDB, network policy, and backup job. |
| Additional features | Recipe search/filtering, ratings, sustainability/cost/effort insights, health/metrics endpoints. |
| RMP report | `docs/release-management-plan.md`. |
| Demo/presentation | `docs/demo-script.md` and `docs/presentation.md`. |

## Local Demo

### Option A: Run Without Docker Desktop

1. Install Python dependencies:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-local.ps1
```

2. Initialise the portable PostgreSQL database once:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\init-postgres-local.ps1
```

3. Start PostgreSQL, the insights service, the API service, and the frontend:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-local.ps1
```

4. Open `http://localhost:8080`.

### Option B: Run With Docker Compose

1. Copy `.env.example` to `.env`.
2. Run the stack:

```bash
docker compose up --build
```

3. Open `http://localhost:8080`.
4. Add a recipe, search by ingredient/category, and rate a recipe.

## Service URLs

| Service | Local URL |
| --- | --- |
| Frontend | `http://localhost:8080` |
| API health | `http://localhost:8080/api/healthz` |
| API readiness | `http://localhost:8080/api/readyz` |
| API recipes | `http://localhost:8080/api/recipes` |

## Cloud Deployment

The GitHub Actions workflow expects these repository/environment secrets:

| Secret | Purpose |
| --- | --- |
| `AZURE_CLIENT_ID` | Federated workload identity for Azure login. |
| `AZURE_TENANT_ID` | Azure tenant. |
| `AZURE_SUBSCRIPTION_ID` | Azure subscription. |
| `POSTGRES_PASSWORD` | Password injected into Terraform as `TF_VAR_postgres_password`. |

Deployment flow:

1. Pull request runs service tests and linting.
2. Merge to `main` runs Terraform.
3. Pipeline builds API, insights, and frontend images.
4. Pipeline scans images with Trivy and fails on high/critical findings.
5. Images are pushed to the Terraform-created Azure Container Registry.
6. AKS manifests are rendered with immutable image tags and the managed PostgreSQL connection string.
7. Kubernetes applies the release and waits for rollout readiness.
8. A smoke test runs from inside the cluster.
9. Failed deployments trigger `kubectl rollout undo`.

## Suggested Submission Notes

Use the report as a strong first draft, but make it your own before submission. Add screenshots of your GitHub Actions run, Terraform output, Azure resource group, AKS workloads, app UI, and smoke test. The strongest demo is a live run followed by screenshots as backup.
