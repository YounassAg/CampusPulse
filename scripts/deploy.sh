#!/usr/bin/env bash
# Usage: bash scripts/deploy.sh <image tag>
set -euo pipefail

TAG="${1:?give the image tag (the commit sha)}"
NS=campuspulse

render() { sed "s|:IMAGE_TAG|:$TAG|" "$1" | kubectl apply -f -; }

kubectl apply -f k8s/namespace.yaml -f k8s/postgres.yaml
kubectl -n "$NS" rollout status statefulset/postgres --timeout=300s
kubectl -n "$NS" delete job campuspulse-migrate --ignore-not-found
render k8s/migrate-job.yaml
kubectl -n "$NS" wait --for=condition=complete job/campuspulse-migrate --timeout=300s
render k8s/app.yaml
kubectl -n "$NS" rollout status deployment/campuspulse --timeout=300s