# Agent setup instructions
_Exported on 12/22/2026 at 13:34:11 CST from Grok Build (3.35.11)_

---

**User**

You are agent 6. Please follow agents.md. I will warn you ahead of time that as of now I have only setup neon, out of all the outside services that we need. The documents specify protocol for when you need a service that you aren't sure I've setup yet. 

---

**Grok Build**

I'll start by reading the project docs in the order AGENTS.md specifies, then the agent 6 packet so I know which files this slice owns.

The Agent 6 packet covers CI, Lambda packaging, and deploy. I’ll inspect the owned workflow files, local run commands, and how the app is currently served.

I’ll add the Lambda handler, one-URL SPA serving, and packaging next. Live AWS deploy still waits on setup you have not confirmed yet.

Agent 6 is ready up to live deploy. Tests, the SPA build, Lambda packaging, and a local Lambda runtime check all passed. I cannot finish the slice until AWS and GitHub are set up.

**What already works locally**
- `python -m pytest -q`: 66 passed
- Frontend production build succeeded
- Linux Lambda zip is about 21 MB and includes FastAPI, Mangum, the rule pack, and the built SPA
- The official Lambda Python 3.14 image served `/health`, `/`, and `/api/rules` from that package

FastAPI now serves the SPA and `/api/*` together, which is what the one Function URL needs. Cleaning rules and product routes are unchanged.

**Setup I need from you**

Please do these yourself. Do not paste connection strings, passwords, tokens, or keys into chat.

1. **AWS CLI**  
   Install AWS CLI v2, then run `aws configure` in your own terminal. Use an IAM user that can manage Lambda, Lambda Function URLs, and a Lambda execution role.

2. **GitHub remote**  
   This repo has no `origin` yet. Create a **public** GitHub repository for TrueList and add it as `origin`. The current branch is `master`; the workflow accepts `main` or `master`. I will not commit or push unless you ask.

3. **GitHub Actions secrets** (after the remote exists)  
   In the repo: Settings → Secrets and variables → Actions, add:
   - `AWS_ACCESS_KEY_ID`
   - `AWS_SECRET_ACCESS_KEY`
   - `AWS_REGION`
   - `DATABASE_URL` (the Neon pooled URL, same name as in `.env`)

Neon is already in place locally. After you confirm the AWS CLI and GitHub remote are ready, I can create the `truelist` Lambda function, attach a public Function URL, and run the live check: `GET {Function URL}health` should return `{"status":"ok"}`.

If you want, I can also add a short `docs/deploy.md` with those Function URL notes. I have not written that file yet.

---

**User**

<timestamp>Tuesday, Dec 22, 2026, 11:04 AM (UTC-6)</timestamp>
<system_notification>
The following task has finished. If you were already aware, ignore this notification and do not restate prior responses.

<task>
kind: shell
status: success
task_id: 225650
title: Start Docker Desktop for Linux packaging
tool_call_id: call-9f077f21-7770-4526-8dd3-e80669a338fe-58
fc_ecbfdf85-4b6e-9215-b547-2c8d28ee9fda_1
</task>
</system_notification>
<user_query>Briefly inform the user about the task result and perform any follow-up actions (if needed). If there's no follow-ups needed, don't explicitly say that.</user_query>

---

**Grok Build**

Docker Desktop started successfully and was used to build the Linux Lambda package. That zip already passed a local Lambda runtime check for `/health`, the SPA, and `/api/rules`.

Live deploy is still waiting on AWS CLI setup and a GitHub remote. Do not paste secrets into chat.

---

**User**

<timestamp>Tuesday, Dec 22, 2026, 11:04 AM (UTC-6)</timestamp>
<system_notification>
The following task has finished. If you were already aware, ignore this notification and do not restate prior responses.

<task>
kind: shell
status: success
task_id: 225650
title: Start Docker Desktop for Linux packaging
tool_call_id: call-9f077f21-7770-4526-8dd3-e80669a338fe-58
fc_ecbfdf85-4b6e-9215-b547-2c8d28ee9fda_1
</task>
</system_notification>
<user_query>Briefly inform the user about the task result and perform any follow-up actions (if needed). If there's no follow-ups needed, don't explicitly say that.</user_query>

---

**Grok Build**

Docker Desktop is already up from that earlier start. The Lambda package and local runtime check finished after that, and live deploy is still waiting on AWS CLI and a GitHub remote.

---

**User**

I want to keep both the GitHub repository and the deployed application private for now.

Review the challenge requirements and determine whether public access is explicitly required for submission or merely a decision made in our implementation plan.

Adjust the deployment approach to support a private GitHub repository and an authenticated Lambda Function URL. Explain any implications for testing, CI/CD, and eventual submission.

Continue to enforce the credential access rules in AGENTS.md. Do not create public endpoints, incur new AWS charges, commit, or push without my explicit approval.

Provide updated setup instructions for me, and do not implement architectural changes until I approve them.

---

**Grok Build**

I’ll check the Track 3 challenge brief against our design decisions, then propose a private-repo and authenticated Function URL approach without changing architecture yet.

Public access is a submission option, and our plan treated it as the default. The challenge allows a private repo if you share it later, and it allows a login wall if evaluators get a demo account. An IAM-authenticated Function URL can keep the app private while we build, but a normal browser click cannot open it.

**Approve private deploy approach**

> **Which private deployment approach should I implement after you approve? I will not create public endpoints, commit, or push until you say so.**
> - Private repo + IAM Function URL for now (Recommended for your request). Browser UI will not work on the live URL until a later submission change.
> - Same IAM setup now, and also write down the later submission switch: either a public Function URL, or a login wall with a demo account. ✔
> - Private repo, but keep a clickable URL and add an app login with a demo account. This creates a public Function URL.
> - Do not change deploy yet. I only wanted the requirements review and setup notes.

You approved IAM Function URL auth for now, plus a written later switch for submission. I’ll update the deploy scripts and design notes, and I will not create a public endpoint, deploy, commit, or push.

Public access is **not** an explicit challenge requirement. The brief asks for a deployed URL that works when clicked, and a **public or shared** repo. A login wall is allowed if evaluators get a demo account. Our earlier plan chose a public repo, no login wall, and a public Function URL.

I updated the private-build approach you approved. Nothing was deployed, committed, or pushed.

**What changed**
- The Function URL deploy path now uses `AWS_IAM`.
- The old public invoke permission is removed if it exists.
- The live check is a signed `GET {Function URL}health`.
- Design notes now record the later submission switch.

**Implications**
- **Testing:** pytest and the local Lambda package check still work. A browser cannot open the IAM URL. Live checks need signed AWS requests.
- **CI/CD:** A private repo still works with GitHub Actions. GitHub Free includes $12 of private-repo compute per month, about 2,000 Linux minutes. Stay inside that allowance and do not add a paid AWS service.
- **Submission:** later, share the repo, then either switch the Function URL to public `NONE` auth or add an app login with a demo account. That switch still needs your approval.

**Setup instructions**

Do these yourself. Do not paste keys, tokens, or connection strings into chat.

1. Install AWS CLI v2 and run `aws configure`. Use an IAM user that can manage Lambda, Function URLs, the Lambda execution role, and `lambda:InvokeFunctionUrl` plus `lambda:InvokeFunction`.
2. Create a **private** GitHub repository and add it as `origin`. The current branch is `master`.
3. After the remote exists, add these Actions secrets: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `DATABASE_URL`.
4. Keep the repo private. Do not create a public Function URL.

Neon is already set up locally. After you confirm AWS CLI and the private remote are ready, I can deploy the IAM-authenticated function and run the signed health check.

---

**User**

AWS CLI is authenticated using a dedicated IAM user.

Profile: truelist
IAM user: truelist-deploy
Region: us-east-2

Provide the exact least-privilege IAM policy and Lambda execution role required for deployment. Do not execute deployment commands yet.

Keep the GitHub repository private and use an authenticated Lambda Function URL as agreed.

---

**Grok Build**

I’ll inspect the deploy script and list every AWS action it needs, then give you a least-privilege policy and Lambda execution role. I will not run any deploy commands.

Use two identities: `truelist-deploy` deploys, and `truelist-lambda-role` only lets the function write its own logs. Create the execution role yourself so the deploy user never needs `iam:CreateRole`. I have not run any deploy commands.

Replace `ACCOUNT_ID` with your 12-digit AWS account ID. You can read it locally with:

```bash
aws sts get-caller-identity --profile truelist --query Account --output text
```

Do not paste keys, tokens, or the account ID into chat.

## 1. Lambda execution role: `truelist-lambda-role`

Trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Permissions policy, named `truelist-lambda-logs`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "CreateTrueListLogGroup",
      "Effect": "Allow",
      "Action": "logs:CreateLogGroup",
      "Resource": "arn:aws:logs:us-east-2:ACCOUNT_ID:*"
    },
    {
      "Sid": "WriteTrueListLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-2:ACCOUNT_ID:log-group:/aws/lambda/truelist:*"
    }
  ]
}
```

This role does not need Neon, S3, or IAM permissions. Lambda reads `DATABASE_URL` from the function environment.

## 2. Deploy user policy: attach to `truelist-deploy`

Name it `truelist-deploy`. This matches the current deploy script, except the script still tries to create the role if it is missing. Create the role first so that path is never used.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadLambdaRole",
      "Effect": "Allow",
      "Action": "iam:GetRole",
      "Resource": "arn:aws:iam::ACCOUNT_ID:role/truelist-lambda-role"
    },
    {
      "Sid": "PassLambdaRole",
      "Effect": "Allow",
      "Action": "iam:PassRole",
      "Resource": "arn:aws:iam::ACCOUNT_ID:role/truelist-lambda-role",
      "Condition": {
        "StringEquals": {
          "iam:PassedToService": "lambda.amazonaws.com"
        }
      }
    },
    {
      "Sid": "ManageTrueListFunction",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunction",
        "lambda:GetFunction",
        "lambda:GetFunctionConfiguration",
        "lambda:ListTags",
        "lambda:UpdateFunctionCode",
        "lambda:UpdateFunctionConfiguration",
        "lambda:CreateFunctionUrlConfig",
        "lambda:GetFunctionUrlConfig",
        "lambda:UpdateFunctionUrlConfig",
        "lambda:RemovePermission"
      ],
      "Resource": [
        "arn:aws:lambda:us-east-2:ACCOUNT_ID:function:truelist",
        "arn:aws:lambda:us-east-2:ACCOUNT_ID:function:truelist:*"
      ]
    },
    {
      "Sid": "InvokePrivateFunctionUrl",
      "Effect": "Allow",
      "Action": "lambda:InvokeFunctionUrl",
      "Resource": "arn:aws:lambda:us-east-2:ACCOUNT_ID:function:truelist",
      "Condition": {
        "StringEquals": {
          "lambda:FunctionUrlAuthType": "AWS_IAM"
        }
      }
    },
    {
      "Sid": "InvokeViaFunctionUrl",
      "Effect": "Allow",
      "Action": "lambda:InvokeFunction",
      "Resource": "arn:aws:lambda:us-east-2:ACCOUNT_ID:function:truelist",
      "Condition": {
        "Bool": {
          "lambda:InvokedViaFunctionUrl": "true"
        }
      }
    }
  ]
}
```

Do not attach `AdministratorAccess`, `IAMFullAccess`, or `AWSLambda_FullAccess`. Do not add a Function URL permission for principal `*`.

## 3. What to create in IAM

1. Create policy `truelist-lambda-logs` from the execution-role JSON.
2. Create role `truelist-lambda-role` with the Lambda trust policy, then attach `truelist-lambda-logs`.
3. Create policy `truelist-deploy` from the deploy-user JSON.
4. Attach `truelist-deploy` to IAM user `truelist-deploy`.

## Notes before any later deploy

- Keep the GitHub repo private. `origin` is already `https://github.com/drparnassus/TrueList.git`. I will not push unless you ask.
- The Function URL stays `AWS_IAM`. A browser click will not open it.
- The current deploy script uses the default AWS credential chain and does not pass `--profile truelist`. When you approve deploy, we will need `AWS_PROFILE=truelist` and `AWS_REGION=us-east-2`.
- If this profile uses `aws login`, the signed health check also needs the session token. The current script only reads access key and secret. That will need a small fix before deploy.
- GitHub Actions still needs repository secrets later: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `DATABASE_URL`. `aws login` sessions are not a substitute for those long-lived Actions secrets.

Tell me when the role and policy are attached. I will still wait for your explicit approval before packaging, deploying, committing, or pushing.

---

**User**

Setup is done. AWS profile is truelist, region is us-east-2. Both policies and the execution role are configured. I also added an explicit deny for public Function URLs. The private repo, origin, and all four Actions secrets are set up.

Go ahead with deployment and testing. Don't commit, push, or make anything public yet. Let me know if you run into any permission issues.

---

**Grok Build**

I’ll verify the AWS profile, keep the Function URL private, and deploy without committing or pushing. First I’m checking credentials and whether `DATABASE_URL` is already available in the environment.

Deployment did not start. Two local blockers stopped it before any Lambda create or update.

**What is ready**
- Profile `truelist` authenticates as `truelist-deploy`.
- Role `truelist-lambda-role` exists.
- Pytest: 66 passed.
- Linux Lambda zip rebuilt, about 21 MB.
- The deploy script now uses the existing role, `AWS_IAM` auth, and session credentials. Nothing was committed, pushed, or made public.

**Blockers**
1. **Clock skew.** This machine is about 5.5 minutes behind AWS. Lambda rejected `GetFunction` with `InvalidSignatureException: Signature expired`. Please sync Windows time: Settings → Time & language → Date & time → Sync now.
2. **`DATABASE_URL` is not in this shell.** I do not read `.env`. Lambda still needs that value in the function environment.

Reply with both of these when ready:
- Confirm the clock is synced.
- Approve loading `DATABASE_URL` from the local `.env` for this deploy only. I will not print the value.

After that I can create the private function, keep the Function URL on `AWS_IAM`, and run the signed live checks.

---

**User**

Clock is synced. The existing AGENTS.md credential access rules still apply. Do not read .env or access DATABASE_URL.

I will configure DATABASE_URL manually through the AWS console. Adjust the deployment sequence accordingly and tell me when I need to enter it.

---

**Grok Build**

I’ll deploy without reading or setting `DATABASE_URL`, then pause so you can enter it in the AWS console. First I’m checking the clock and removing `DATABASE_URL` from the deploy path.

The private Lambda function is up. This is the point where you need to enter `DATABASE_URL`.

**Deployed**
- Function: `truelist` in `us-east-2`
- Runtime: `python3.14`
- Handler: `app.lambda_handler.handler`
- Function URL: `https://3tlucfdvcxa6seyatsbejjuxeq0fmehv.lambda-url.us-east-2.on.aws/`
- Auth: `AWS_IAM`
- Unsigned `GET /health` returns **403**

The deploy script no longer reads or sets `DATABASE_URL`. Later deploys will also leave the console value unchanged.

**Enter `DATABASE_URL` now**
1. Open AWS Console → Lambda → Functions → `truelist`
2. Configuration → Environment variables → Edit
3. Add key `DATABASE_URL`
4. Paste the Neon pooled connection string as the value
5. Save

Do not paste the value into chat. After you save it, tell me and I will run the signed live checks.

---

**User**

done

---

**Grok Build**

I’ll run the signed live checks now, without reading `.env` or `DATABASE_URL`.

Signed live checks passed. The private deploy is working.

- Unsigned `GET /health`: **403**
- Signed `GET /health`: **200** `{"status":"ok"}`
- Signed `GET /`: **200** SPA HTML
- Signed `GET /api/rules`: **200**
- Signed `GET /api/imports`: **200**
- Pytest: **66 passed**

The Function URL is still `AWS_IAM`:
`https://3tlucfdvcxa6seyatsbejjuxeq0fmehv.lambda-url.us-east-2.on.aws/`

A normal browser click will not open it. Nothing was committed, pushed, or made public. Agent 7 can start integration next, using signed requests against that URL.

---

**User**

commit your work

---

**Grok Build**

Committed locally on `master` as `b57c590`:

**Add private Lambda CI, packaging, and IAM Function URL deploy.**

The commit includes the CI workflow, Lambda packaging and deploy scripts, SPA serving, Mangum handler, tests, and the progress/design notes. `.env` was not included. Nothing was pushed.

---

**User**

project ready for agent 7?

---

**Grok Build**

Yes. Agent 7 can start.

The repo is on `master` at `b57c590`, the working tree is clean, and the progress log names Agent 7 as next. Frontend, API, pipeline, pytest, and the private Lambda deploy are in place.

Agent 7 should know these limits:

- Local integration can use the real API and browser flow.
- The live URL is `https://3tlucfdvcxa6seyatsbejjuxeq0fmehv.lambda-url.us-east-2.on.aws/`, with `AWS_IAM` auth. Signed requests work. A normal browser click does not.
- The commit has not been pushed, so GitHub Actions has not run on the remote.
- Do not read `.env` or Lambda environment values.
- Do not make the repo or Function URL public unless you approve the later submission switch.

