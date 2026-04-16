# Release Management Plan: RecipeOps

## 1. Executive Summary

RecipeOps is an enterprise-style microservice deployment for a recipe management platform. The application contains three independently deployable services: a static frontend, a RESTful recipe API, and a stateless insights service. PostgreSQL is used as the durable data layer for recipes and ratings.

The release management plan prioritises repeatability, automated infrastructure delivery, image security, rollback, backup, monitoring, and low manual effort. The target deployment platform is Azure Kubernetes Service (AKS), provisioned by Terraform, with Azure Database for PostgreSQL Flexible Server as the managed data layer and Azure Container Registry (ACR) as the trusted image registry.

## 2. Goals and Scope

The deployment must satisfy the following goals:

| Goal | Implementation decision |
| --- | --- |
| Loosely coupled services | Frontend, API, and insights service communicate using HTTP APIs. |
| Independent data layer | PostgreSQL runs as a managed service, not inside the application container. |
| Automated provisioning | Terraform creates resource group, networking, ACR, AKS, PostgreSQL, and Log Analytics. |
| Automated release | GitHub Actions handles test, build, scan, push, deploy, smoke test, and rollback. |
| Change control | Pull requests validate code; production deploys happen from `main` after checks pass. |
| Operational resilience | Readiness/liveness probes, rolling deployments, HPA, PDB, backup retention, and rollback. |

Out of scope for this CA2 version: multi-region active-active deployment, payment processing, and full identity federation for end users.

## 3. Architecture

```mermaid
flowchart LR
  User[User Browser] --> FE[Frontend Service]
  FE --> API[Recipe API Service]
  API --> DB[(Azure PostgreSQL Flexible Server)]
  API --> INS[Insights Service]
  CI[GitHub Actions] --> TF[Terraform]
  TF --> AZ[Azure: AKS, ACR, PostgreSQL, Log Analytics]
  CI --> ACR[Azure Container Registry]
  ACR --> AKS[AKS Workloads]
```

The API owns persistence and exposes the public recipe contract. The insights service is stateless and calculates sustainability, cost, and effort labels. This keeps business capabilities separate and makes the insights service independently scalable.

## 4. Repository and Pipeline Strategy

The project uses a monorepo for CA2 clarity. A monorepo is appropriate here because the services are small, owned by one student team, and share a single release demonstration. In a larger organisation, the services could move to separate repositories once ownership boundaries mature.

The pipeline is service-aware:

1. Run linting and unit tests for API and insights services.
2. Provision or update Azure infrastructure with Terraform.
3. Build one image per service.
4. Scan each image with Trivy and fail on high or critical vulnerabilities.
5. Push images to ACR using immutable Git SHA tags and a convenience `latest` tag.
6. Render Kubernetes manifests with the versioned images and PostgreSQL connection string.
7. Apply manifests to AKS.
8. Wait for rollout health.
9. Run an in-cluster smoke test.
10. Roll back Kubernetes deployments if rollout or smoke testing fails.

## 5. Tool Selection and Justification

| Area | Tool | Justification |
| --- | --- | --- |
| Source control and CI/CD | GitHub Actions | Good integration with pull requests, secrets, OIDC, and security scanning. |
| Infrastructure as Code | Terraform | Cloud-neutral language, strong Azure provider, repeatable destroy/recreate workflows. |
| Runtime platform | AKS | Enterprise container orchestration, scaling, probes, policies, and workload isolation. |
| Registry | ACR | Private image registry close to AKS with managed `AcrPull` identity. |
| Database | Azure Database for PostgreSQL Flexible Server | Managed backup, patching, private networking, and proven relational consistency. |
| Image scanning | Trivy | Common open-source scanner with CI integration and fail gates. |
| Logging/monitoring | Azure Monitor and Log Analytics | Native AKS integration and central operational visibility. |

## 6. Deployment Strategy

The baseline deployment strategy is Kubernetes rolling deployment with readiness gates. This is suitable for the current application because each service is stateless except for PostgreSQL, and schema changes are backward-compatible in this version.

For a higher-maturity release, the same manifests can be extended to blue/green by deploying a second colour-labelled set of deployments and switching the service selector after smoke testing. The report recommends this as the next production improvement because it provides instant rollback by returning traffic to the previous colour.

Current release safeguards:

| Risk | Control |
| --- | --- |
| Broken container image | Unit tests, linting, image build, Trivy scan. |
| Broken cluster rollout | Kubernetes readiness probes and `kubectl rollout status`. |
| Runtime dependency failure | API `/readyz` checks PostgreSQL and insights service. |
| Bad production release | `kubectl rollout undo` on failure. |
| Manual drift | Terraform and Kubernetes manifests are the source of truth. |

## 7. Performance

The API and insights services are lightweight Python services with explicit CPU and memory requests/limits. AKS Horizontal Pod Autoscaler scales the API from two to six replicas based on CPU utilisation. The insights service is stateless, so it can also be horizontally scaled if recipe analysis traffic grows.

PostgreSQL Flexible Server can be scaled vertically by changing SKU and storage in Terraform. Database indexing should be added for high-volume recipe search. For this CA2 workload, `ILIKE` search is acceptable because the dataset is intentionally small, but production growth would justify PostgreSQL full-text search indexes.

## 8. Ease of Configuration and Installation

Local development uses Docker Compose with four services: PostgreSQL, insights, API, and frontend. Cloud deployment uses a single GitHub Actions workflow. The main configuration inputs are Azure identity secrets and the PostgreSQL password.

The key benefit is repeatability: a clean environment can be created by running Terraform from CI, and application release is driven by immutable image tags rather than manual server changes.

## 9. Cost and Licensing

All application code uses open-source dependencies. Terraform, Kubernetes, PostgreSQL, Nginx, FastAPI, and Trivy are open-source. Azure costs come mainly from AKS nodes, PostgreSQL Flexible Server, Log Analytics ingestion, and ACR.

For CA2, the selected SKUs are intentionally modest:

| Resource | Cost control |
| --- | --- |
| AKS | Small `Standard_B2s` nodes with autoscaling limits. |
| PostgreSQL | Burstable `B_Standard_B1ms` SKU. |
| ACR | Basic tier. |
| Logs | 30-day retention. |

The environment should be destroyed after assessment using `terraform destroy` to avoid ongoing cost.

## 10. Monitoring and Logging

Each service exposes a health endpoint, and API/insights expose simple Prometheus-style metrics endpoints. AKS is connected to Log Analytics through the Terraform `oms_agent` block. Kubernetes probes surface availability problems immediately during rollout.

Recommended dashboard signals:

| Signal | Why it matters |
| --- | --- |
| Pod restart count | Detects crash loops and unstable releases. |
| API readiness failures | Detects database or downstream service outages. |
| CPU and memory usage | Guides scaling and resource right-sizing. |
| HTTP status codes | Shows user-facing errors. |
| PostgreSQL connection failures | Indicates data-layer risk. |

## 11. Scaling

The API is configured with an HPA from two to six replicas. The frontend and insights services are stateless and can be scaled by changing the deployment replica count or adding HPAs. PostgreSQL scaling is managed separately because data stores have different scaling characteristics than stateless services.

Scaling strategy:

1. Scale frontend and insights horizontally.
2. Scale API horizontally using HPA.
3. Add caching or full-text indexes if read traffic grows.
4. Scale PostgreSQL SKU/storage using Terraform for sustained database pressure.

## 12. Rollback Plan

The first rollback layer is Kubernetes deployment history. If readiness checks or smoke tests fail, the CI job runs `kubectl rollout undo` for API, insights, and frontend deployments.

For data changes, database migrations must be backward-compatible. The current application creates tables if missing and avoids destructive schema changes. In a later version, migrations should be handled with an explicit migration tool such as Alembic, and each migration should include a rollback or forward-fix strategy.

Rollback decision tree:

| Failure point | Action |
| --- | --- |
| Unit test failure | Stop before build. |
| Vulnerability scan failure | Stop before push/deploy. |
| Terraform failure | Stop before application release. |
| Rollout failure | Undo deployment. |
| Smoke test failure | Undo deployment and inspect logs. |
| Data corruption | Restore from managed backup or logical dump. |

## 13. Backup and Restore Strategy

PostgreSQL Flexible Server is configured with 14-day backup retention. The Kubernetes CronJob demonstrates logical backup using `pg_dump`, which can be extended to upload to Azure Blob Storage.

Restore process:

1. Identify recovery point from Azure managed backups or logical dump.
2. Restore to a new PostgreSQL server or database.
3. Run smoke tests against restored database.
4. Update Kubernetes secret with the restored connection string.
5. Redeploy API and validate application data.

This approach avoids restoring over production until the recovered data has been verified.

## 14. Security

Security controls include private PostgreSQL networking, secret injection through Kubernetes secrets, Azure-managed identity for AKS pulling from ACR, Trivy vulnerability scanning, resource limits, network policy, and Azure Policy on AKS.

Further hardening recommended for a production version:

| Area | Improvement |
| --- | --- |
| Secrets | Use Azure Key Vault CSI driver instead of plain Kubernetes secrets. |
| TLS | Add cert-manager and managed certificates for ingress. |
| Authentication | Add user identity with Entra ID or OAuth provider. |
| Supply chain | Sign images with Cosign and enforce signature verification. |
| Database | Add least-privilege application database user. |

## 15. Support and Maintainability

The project is intentionally small and explainable. Each service has its own Dockerfile and tests. The README provides local and cloud deployment steps. Kubernetes manifests keep operational behaviour visible: probes, resource limits, HPA, PDB, and network policy are all declarative.

Operational runbook:

| Task | Command/example |
| --- | --- |
| Check rollout | `kubectl rollout status deployment/recipeops-api -n recipeops` |
| View logs | `kubectl logs deployment/recipeops-api -n recipeops` |
| Roll back | `kubectl rollout undo deployment/recipeops-api -n recipeops` |
| Scale API | `kubectl scale deployment/recipeops-api -n recipeops --replicas=4` |
| Destroy environment | `terraform destroy` from `infra/terraform` |

## 16. Vulnerability Checks on Images

The CI/CD workflow scans each service image with Trivy before pushing to ACR. The release fails on high and critical vulnerabilities. This is deliberately placed before deployment so vulnerable images cannot reach the cluster through the normal path.

For an enterprise release process, scan results should be retained as pipeline artefacts or uploaded to the repository security dashboard. Dependency updates should be reviewed regularly.

## 17. Sustainability

Sustainability is addressed at two levels:

| Level | Decision |
| --- | --- |
| Application feature | Insights service gives a sustainability score for recipes. |
| Platform | Autoscaling limits, modest SKUs, managed PostgreSQL, and 30-day log retention reduce waste. |

Managed services reduce operational overhead and often improve resource utilisation compared with manually maintained servers. Destroying non-production environments after use is the most important immediate sustainability action for this CA2.

## 18. Change Management Process

Change management flow:

1. Create a feature branch.
2. Open a pull request.
3. CI runs linting and tests.
4. Review code, RMP impact, and deployment implications.
5. Merge to `main`.
6. CI provisions infrastructure, builds, scans, deploys, and smoke-tests.
7. Record release evidence: commit SHA, workflow run, image tags, Terraform plan/apply output, and smoke test result.
8. If failure occurs, rollback and create an incident note.

This process keeps releases auditable and reduces manual configuration drift.

## 19. Demonstration Plan

The demonstration should show:

1. The assessment architecture diagram.
2. Local `docker compose up --build`.
3. Frontend recipe creation.
4. API call returning recipe data enriched by insights.
5. PostgreSQL persistence by refreshing/restarting.
6. GitHub Actions workflow stages.
7. Terraform-created Azure resources.
8. AKS pods, services, and rollout status.
9. Image scan gate.
10. Rollback command or failed-smoke-test explanation.

## 20. AI Usage Statement

This project used GenAI at Level 3: AI-Assisted Editing. AI was used to help draft code, structure the release management plan, and convert the assessment requirements into a checklist. The student remains responsible for validating, testing, explaining, and submitting the final work.

Student value added should be described honestly before submission. Suggested wording:

> I reviewed and adapted the generated material, configured my own Azure/GitHub environment, ran the pipeline, captured deployment evidence, and verified the application behaviour during the demonstration.

Prompts used:

| Prompt | Purpose |
| --- | --- |
| "i will provide the assesmment take the best and postgress to deploy the application and mee the CA2 requirement and ace it with 95+%" | Asked for a CA2-aligned microservice application and deployment plan using PostgreSQL. |

Before submitting, add any extra prompts you personally used and remove any statement that is not true for your own work.
