# RecipeOps Demonstration Script

## Timing

Target length: 8 to 10 minutes.

## 1. Opening

"My CA2 project is RecipeOps, a microservice recipe platform. It has a frontend service, a REST API service, an insights service, and a PostgreSQL data layer. The deployment is automated with Terraform, GitHub Actions, Azure Container Registry, AKS, and Azure Database for PostgreSQL."

## 2. Architecture Walkthrough

Show the architecture diagram from the RMP.

Key points:

- Frontend calls the API.
- API stores data in PostgreSQL.
- API calls the insights service for sustainability, effort, and cost labels.
- Services are independently containerised.
- PostgreSQL is an independent managed data layer.

## 3. Local Application Demo

Run:

```bash
docker compose up --build
```

Open:

```text
http://localhost:8080
```

Demo actions:

1. Add a recipe.
2. Show the recipe card appears.
3. Point out the insight badges and sustainability score summary.
4. Rate the recipe.
5. Search for an ingredient or category.

## 4. API and Service Communication

Show:

```bash
curl http://localhost:8080/api/recipes
curl http://localhost:8080/api/readyz
```

Explain that `/readyz` checks both PostgreSQL and the insights service, proving dependencies are part of release health.

## 5. CI/CD Walkthrough

Open `.github/workflows/ci-cd.yml`.

Highlight:

- Tests and linting.
- Terraform validation and apply.
- Image build per service.
- Trivy vulnerability scan.
- Push to ACR.
- AKS rollout checks.
- Smoke test.
- Rollback on failure.

## 6. Infrastructure as Code

Open `infra/terraform/main.tf`.

Highlight:

- Resource group.
- VNet and private PostgreSQL subnet.
- AKS.
- ACR.
- PostgreSQL Flexible Server.
- Log Analytics.
- AKS permission to pull from ACR.

## 7. Kubernetes Release Controls

Open `deploy/kubernetes/recipeops.yaml`.

Highlight:

- Readiness and liveness probes.
- Replicas.
- Resource requests/limits.
- HPA.
- PodDisruptionBudget.
- NetworkPolicy.
- Backup CronJob.

## 8. Rollback and Recovery

Say:

"If rollout or smoke testing fails, the pipeline runs `kubectl rollout undo`. For data recovery, PostgreSQL has managed backup retention, and the logical backup CronJob demonstrates portable dumps."

Optional command:

```bash
kubectl rollout undo deployment/recipeops-api -n recipeops
```

## 9. Close

"The key design decision was to keep release management automated and repeatable. Terraform controls infrastructure, Kubernetes controls runtime state, CI controls release quality, and the RMP explains the trade-offs for cost, scaling, rollback, backup, security, monitoring, and sustainability."

## Evidence Checklist

Capture these screenshots before submission:

- Running app UI.
- Recipe created and rated.
- API `/readyz` response.
- Docker Compose services healthy.
- GitHub Actions successful run.
- Terraform apply output.
- Azure resource group.
- AKS workloads.
- ACR images with Git SHA tag.
- PostgreSQL Flexible Server backup settings.
