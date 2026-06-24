# AWS deployment for RegIntel RAG

## Architecture

```text
GitHub (main)
    │
    ├─ CI (tests)
    └─ AWS Deploy workflow
            │
            ▼
        Amazon ECR
            │
            ▼
    ECS Fargate cluster
    ├── api (ALB: /query, /documents, /health, ...)
    ├── worker (ARQ)
    └── frontend (ALB: default)
            │
    ┌───────┼───────┐
    ▼       ▼       ▼
  RDS    ElastiCache  S3 + EFS
Postgres   Redis    uploads + chroma
```

## Option A — GitHub Actions (recommended)

### 1. Provision infrastructure

```bash
cp deploy/aws/terraform/backend.hcl.example deploy/aws/terraform/backend.hcl
cp deploy/aws/terraform/terraform.tfvars.example deploy/aws/terraform/terraform.tfvars
# edit backend.hcl + terraform.tfvars

make aws-init
make aws-apply
```

### 2. Configure secrets

Update Secrets Manager secret `regintel-rag/app-secrets` with:

- `DATABASE_URL` (from RDS endpoint + master password)
- `GROQ_API_KEY`, `GEMINI_API_KEY`
- `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`
- `ADMIN_API_KEY`

### 3. GitHub repository secrets

| Secret | Value |
|--------|-------|
| `AWS_DEPLOY_ROLE_ARN` | Terraform output `github_deploy_role_arn` |

### 4. Deploy

Push to `main` → CI passes → `AWS Deploy` workflow builds, pushes to ECR, rolls ECS services.

Manual deploy:

```bash
make aws-deploy IMAGE_TAG=latest
```

## Option B — AWS CodePipeline

Deploy the CloudFormation stack:

```bash
aws cloudformation deploy \
  --template-file deploy/aws/cloudformation/codepipeline.yaml \
  --stack-name regintel-rag-pipeline \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides \
    GitHubOwner=YOUR_ORG \
    GitHubRepo=regintel-rag \
    GitHubToken=YOUR_GITHUB_PAT
```

CodeBuild uses `deploy/aws/codebuild/buildspec.yml`.

## Makefile targets

| Command | Description |
|---------|-------------|
| `make aws-init` | Terraform init |
| `make aws-plan` | Terraform plan |
| `make aws-apply` | Provision AWS stack |
| `make aws-deploy` | Build/push image + force ECS rollout |

## Post-deploy

- API: `http://<alb_dns>/health`
- UI: `http://<alb_dns>/`
- Uploads land in S3 (`S3_BUCKET` env)
- Chroma + local uploads use shared EFS at `/mnt/efs`

Add HTTPS by attaching an ACM certificate to the ALB listener (not included by default).
