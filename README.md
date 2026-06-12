# pacto
A LINE bot for group trip packing: assign who brings what, and never forget a thing

## Lambda CI/CD

This repository includes a GitHub Actions workflow at `.github/workflows/deploy-lambda.yml`.

It deploys `lambda_function.py` to AWS Lambda on:
- push to `main` when `lambda_function.py` changes
- manual run via `workflow_dispatch`

Required GitHub configuration:
- Secret: `AWS_ROLE_ARN` (IAM role ARN trusted by GitHub OIDC)
- Variable: `AWS_REGION` (for example `us-east-1`)
- Variable: `LAMBDA_FUNCTION_NAME` (existing Lambda function name)
