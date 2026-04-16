# Presentation Outline

## Slide 1: RecipeOps CA2

Microservice recipe platform with automated enterprise deployment.

Speaker note: introduce the application and the CA2 focus on release management, not just application code.

## Slide 2: Assessment Requirement Mapping

- Two communicating services plus PostgreSQL.
- Fully automated CI/CD.
- Infrastructure as Code.
- Automated release orchestration.
- Rollback, backup, monitoring, security, scaling, and sustainability.
- Additional features: search, ratings, insights.

Speaker note: make it clear the design was driven by the rubric.

## Slide 3: Application Architecture

Show frontend, API, insights service, PostgreSQL, GitHub Actions, Terraform, ACR, and AKS.

Speaker note: the API owns persistence; insights is stateless and independently scalable.

## Slide 4: CI/CD Release Flow

Pull request checks, merge to main, Terraform apply, image build, Trivy scan, ACR push, AKS deploy, smoke test, rollback.

Speaker note: emphasise automated quality gates and drift prevention.

## Slide 5: Infrastructure as Code

Terraform provisions resource group, VNet, AKS, ACR, PostgreSQL Flexible Server, and Log Analytics.

Speaker note: destroy and rebuild is possible because infrastructure is declarative.

## Slide 6: Operational Controls

Readiness probes, liveness probes, HPA, PDB, network policy, managed backup, logical backup job, central logs.

Speaker note: these controls convert the app into an operable service.

## Slide 7: Evaluation Criteria

Compare performance, ease of setup, cost, monitoring, scaling, rollback, backup, security, support, vulnerability checks, and sustainability.

Speaker note: mention one trade-off: AKS is powerful but more complex than a simple app service.

## Slide 8: Demo and Evidence

Show app, create recipe, rate recipe, search recipe, inspect workflow, inspect Azure resources, show rollout status.

Speaker note: close with proof that the architecture and RMP were implemented.
