# GitHub Actions workflows

Copy these files into `.github/workflows/` to enable CI/CD:

```bash
mkdir -p .github/workflows
cp deploy/github-workflows/ci.yml .github/workflows/
cp deploy/github-workflows/aws-deploy.yml .github/workflows/
```

Your GitHub Personal Access Token needs the `workflow` scope to push files under `.github/workflows/`.
