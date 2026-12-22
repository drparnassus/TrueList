#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FUNCTION_NAME="${LAMBDA_FUNCTION_NAME:-truelist}"
ROLE_NAME="${LAMBDA_ROLE_NAME:-truelist-lambda-role}"
RUNTIME="python3.14"
HANDLER="app.lambda_handler.handler"
ZIP="$ROOT/build/lambda.zip"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-}}"
SKIP_LIVE_CHECK="${SKIP_LIVE_CHECK:-0}"

if [[ -z "$REGION" ]]; then
  echo "Set AWS_REGION before deploying." >&2
  exit 1
fi
if [[ ! -f "$ZIP" ]]; then
  echo "Missing $ZIP. Run bash scripts/package-lambda.sh first." >&2
  exit 1
fi
if ! command -v aws >/dev/null 2>&1; then
  echo "AWS CLI is required for deploy." >&2
  exit 1
fi

AWS_ARGS=(--region "$REGION")
if [[ -n "${AWS_PROFILE:-}" ]]; then
  AWS_ARGS=(--profile "$AWS_PROFILE" --region "$REGION")
fi

aws_cli() {
  aws "${AWS_ARGS[@]}" "$@"
}

if ! ROLE_ARN="$(aws_cli iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text)"; then
  echo "Missing IAM role $ROLE_NAME. Create it before deploying." >&2
  exit 1
fi

ZIP_URI="fileb://$ZIP"
if command -v cygpath >/dev/null 2>&1; then
  ZIP_URI="fileb://$(cygpath -w "$ZIP")"
fi

if aws_cli lambda get-function --function-name "$FUNCTION_NAME" >/dev/null 2>&1; then
  aws_cli lambda update-function-code \
    --function-name "$FUNCTION_NAME" \
    --zip-file "$ZIP_URI" \
    --query "{FunctionName:FunctionName,LastUpdateStatus:LastUpdateStatus}" \
    --output json
  aws_cli lambda wait function-updated --function-name "$FUNCTION_NAME"
  aws_cli lambda update-function-configuration \
    --function-name "$FUNCTION_NAME" \
    --runtime "$RUNTIME" \
    --handler "$HANDLER" \
    --timeout 60 \
    --memory-size 1024 \
    --role "$ROLE_ARN" \
    --query "{FunctionName:FunctionName,LastUpdateStatus:LastUpdateStatus}" \
    --output json
  aws_cli lambda wait function-updated --function-name "$FUNCTION_NAME"
else
  aws_cli lambda create-function \
    --function-name "$FUNCTION_NAME" \
    --runtime "$RUNTIME" \
    --handler "$HANDLER" \
    --role "$ROLE_ARN" \
    --zip-file "$ZIP_URI" \
    --timeout 60 \
    --memory-size 1024 \
    --query "{FunctionName:FunctionName,State:State}" \
    --output json
  aws_cli lambda wait function-active --function-name "$FUNCTION_NAME"
fi

# Preserve the existing Function URL auth type and resource policy.
# Those are administrator-managed. This deploy user must not change them.
if ! FUNCTION_URL="$(aws_cli lambda get-function-url-config \
  --function-name "$FUNCTION_NAME" \
  --query FunctionUrl \
  --output text)"; then
  echo "Missing Function URL for $FUNCTION_NAME. Create it before deploying." >&2
  exit 1
fi
AUTH_TYPE="$(aws_cli lambda get-function-url-config \
  --function-name "$FUNCTION_NAME" \
  --query AuthType \
  --output text)"
FUNCTION_URL="${FUNCTION_URL%/}/"

echo "Function URL: ${FUNCTION_URL}"
echo "Auth type: ${AUTH_TYPE}"
echo "Set DATABASE_URL on the Lambda function in the AWS console before the live check."

if [[ "$SKIP_LIVE_CHECK" == "1" ]]; then
  echo "Skipped live URL check."
  exit 0
fi

echo "Live URL check: ${FUNCTION_URL}health"
curl -fsS "${FUNCTION_URL}health"
echo
