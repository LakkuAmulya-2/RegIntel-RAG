#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
TF_DIR="$ROOT_DIR/deploy/aws/terraform"

usage() {
  cat <<EOF
Usage: $0 <command>

Commands:
  init      Initialize Terraform backend
  plan      Run terraform plan
  apply     Apply infrastructure
  destroy   Destroy infrastructure
  outputs   Show terraform outputs
EOF
}

require_tfvars() {
  if [[ ! -f "$TF_DIR/terraform.tfvars" ]]; then
    echo "Copy terraform.tfvars.example to terraform.tfvars and edit values."
    exit 1
  fi
}

case "${1:-}" in
  init)
    cp -n "$TF_DIR/backend.hcl.example" "$TF_DIR/backend.hcl" 2>/dev/null || true
    terraform -chdir="$TF_DIR" init -backend-config=backend.hcl
    ;;
  plan)
    require_tfvars
    terraform -chdir="$TF_DIR" plan
    ;;
  apply)
    require_tfvars
    terraform -chdir="$TF_DIR" apply
    ;;
  destroy)
    require_tfvars
    terraform -chdir="$TF_DIR" destroy
    ;;
  outputs)
    terraform -chdir="$TF_DIR" output
    ;;
  *)
    usage
    exit 1
    ;;
esac
