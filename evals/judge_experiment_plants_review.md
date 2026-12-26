# Planted claims to approve

For each: is the original fully supported, and is the planted sentence OK?

## Q012 (subtle: invented step): How long are run logs retained on the Pro plan?

**Original answer**

Run logs on the Pro plan are retained for **90 days**. After that, they’re deleted.

**Planted sentence:** Helix emails the workspace owner a reminder before the logs are deleted.

**Chunk 1**

~~~~text
# Run Logs
## Retention
- Pro: **90 days**
- Enterprise: **365 days**  
After retention expires, runs are permanently deleted.
~~~~

**Chunk 2**

~~~~text
# Runs Endpoint
## Retention
Run records are retained for **90 days** on Pro plans and **365 days** on Enterprise plans. Older runs are deleted automatically.
~~~~

**Chunk 3**

~~~~text
# Data Retention Policy
## Custom retention (Enterprise)
Enterprise customers can configure custom retention windows for runs and audit logs. Common configurations:  
- Reduced retention for compliance (e.g., delete runs after 30 days)
- Extended retention for audit purposes (e.g., 7 years for audit log)  
Custom retention is configured in your contract; contact your account team.
~~~~

**Chunk 4**

~~~~text
HX-1378: Run data missing from export — older than 90 days?

Eleanor Voss (Customer): I exported all our runs and a chunk of older records seem to be missing. Specifically anything from 2023 isn't in the export. We need this for an audit.

Marcus Webb (Helix Support): Hi Eleanor — that's expected behavior, unfortunately. On the Pro plan, run logs are retained for 90 days. Anything older has been hard-deleted from the platform and isn't recoverable. Today is April 11, 2024, so anything before about January 11 is gone. For audit purposes going forward, I'd suggest one of: (1) upgrade to Enterprise which gives you 365 days of retention, or (2) run a scheduled export job to push your run data into your own storage on a regular cadence.

Eleanor Voss (Customer): Wait, hard-deleted? There's truly nothing recoverable, even from backups?

Marcus Webb (Helix Support): Correct. Backups inherit the same retention policy as production data — once data ages out in production, the next backup cycle removes it from backups too. Within 35 days of production deletion, it's gone from everywhere. We can't recover it. This is a deliberate design choice for compliance reasons (GDPR, etc.) — we don't want to be in a position of holding data longer than our policy says we will. I know it's frustrating in your case but it's a guarantee customers expect.

Eleanor Voss (Customer): Understood. Disappointing but I get the reasoning. Let me talk to my team about Enterprise — we may need it just for the longer retention. Can you connect me with someone?

Marcus Webb (Helix Support): Looping in your account exec — they'll reach out today. Marking this ticket resolved on the data question; the upgrade conversation can continue separately.

RESOLUTION Customer expected to find pre-90-day-old run records in export. On Pro plan, run logs are retained 90 days then hard-deleted including from backups within 35 days. Data is unrecoverable. Customer routed to AE to discuss Enterprise upgrade for 365-day retention.
~~~~

**Chunk 5**

~~~~text
# Data Retention Policy
## Retention periods
Helix retains data only as long as needed for product functionality and legal compliance.

| Data type | Pro | Enterprise |
|-----------|-----|------------|
| Workflow definitions | Indefinite | Indefinite |
| Workflow runs (logs + step data) | **90 days** | **365 days** |
| Audit log | N/A | **365 days** |
| Failed login attempts | 90 days | 90 days |
| Deleted workflows | 30 days (then hard-deleted) | 30 days |
| Deleted workspaces | 90 days | 90 days |
~~~~

## Q001 (obvious: contradicts): What's the maximum number of steps allowed in a single workflow?

**Original answer**

A single workflow can have a maximum of **100 steps**.

**Planted sentence:** Enterprise plans remove the step limit entirely.

**Chunk 1**

~~~~text
# Creating Workflows
## Workflow limits
- Maximum steps per workflow: **100**
- Maximum runtime per run: **30 minutes**
- Workflow versions retained: **50** (older versions are deleted automatically)  
If your workflow exceeds these limits, the run will be terminated and marked as failed.
~~~~

**Chunk 2**

~~~~text
# Loops
## Limits
- Maximum iterations per loop: 1,000
- Maximum nested loop depth: 3
- Total workflow runtime still capped at 30 minutes regardless of loop count
~~~~

**Chunk 3**

~~~~text
# Creating Workflows
## Workflow structure
Workflows are the core of Helix. This guide covers everything you need to know about building them.

Every workflow has exactly one trigger and one or more steps. Steps run sequentially by default but can be branched, looped, or run in parallel.
~~~~

**Chunk 4**

~~~~text
HX-1234: Workflow times out after running for 30 minutes

Kenji Tanaka (Customer): One of our workflows runs nightly and processes ~5000 patient records. As of about a week ago it started failing partway through with a timeout. We didn't change the workflow. What's going on?

Marcus Webb (Helix Support): Hi Kenji — the 30-minute max workflow runtime is a hard platform limit, and your workflow is currently running for ~30m 12s before being killed. So it's not a transient failure — it's a constraint your workflow is now bumping into. What probably changed: you mentioned 5000 records. If that grew (say from 4000 to 5500), your runtime stretched past 30 minutes. Looking at the run history, your average run time has been climbing for ~2 weeks. Three options: Split the work : chunk the 5000 records into batches of, say, 1000, and run the workflow 5 times via schedule. Parallelize within the workflow : use a Parallel Loop step instead of sequential — gives you up to 10x speedup if iterations are independent. Move processing upstream : if your data source can pre-process, push the heavy work there and have Helix handle the lighter orchestration. Option 2 is usually the lowest-effort if the per-record work is independent. Want me to help model what that would look like?

Kenji Tanaka (Customer): Per-record work is fully independent (each record is a separate API call). Yes please walk me through Parallel Loop.

Marcus Webb (Helix Support): Great, that's the easy case. In your workflow editor, replace the current Loop step with a Parallel Loop step. Configure concurrency to 10 (the max). Helix will run up to 10 iterations simultaneously, so 5000 records at 0.4s each goes from ~33 minutes sequential to ~3.3 minutes parallel. One caveat: your downstream API may rate-limit you. If the API you're hitting has a per-second cap, parallelism can blow through it. Check your downstream's limits before bumping concurrency to the max.

Kenji Tanaka (Customer): Done. Test run finished in 3m 47s. Going to monitor for a few nights. Thanks Marcus.

RESOLUTION Customer's nightly workflow grew past the 30-minute platform max-runtime limit as record volume increased. Switched from sequential Loop to Parallel Loop with concurrency=10. Runtime dropped from ~33min to ~4min. Resolved.
~~~~

**Chunk 5**

~~~~text
# Workflow Versioning
## Version retention
Versions older than the 50-version limit are deleted automatically. To preserve historical state beyond this, export the workflow as JSON via the API.
~~~~

## Q014 (subtle: added condition): How many workflow versions does Helix retain?

**Original answer**

Helix retains the last **50 versions** of each workflow.

**Planted sentence:** Restoring an earlier version requires the workspace admin role.

**Chunk 1**

~~~~text
# Workflow Versioning
## How versions are created
Every change to a workflow creates a new version. Helix retains the last **50 versions** of each workflow.

A new version is created when you click **Save** in the workflow editor with at least one change. Minor edits like renaming or comment changes are batched into a single version if saved within 5 minutes.
~~~~

**Chunk 2**

~~~~text
# Workflow Versioning
## Version retention
Versions older than the 50-version limit are deleted automatically. To preserve historical state beyond this, export the workflow as JSON via the API.
~~~~

**Chunk 3**

~~~~text
# Workflow Versioning
## Production vs draft
Helix has a single live version per workflow. There is no separate "production" and "staging" environment within a workflow. To stage changes, clone the workflow and test the clone before promoting changes to the original.
~~~~

**Chunk 4**

~~~~text
# Workflow Versioning
## Reverting to a prior version
Click any version and select **Restore**. This creates a new version that matches the selected one — it does not delete the versions in between. Active runs are not affected; they continue using the version they started on.
~~~~

**Chunk 5**

~~~~text
# Workflow Versioning
## Viewing version history
In the workflow editor, click **Version History** in the top right. You will see a list of versions with timestamps and the user who made each change.
~~~~

## Q039 (obvious: invented feature): How is overage usage billed on the Pro plan?

**Original answer**

On the Pro plan, runs beyond your monthly limit are billed at **$0.01 per additional run**, with overage charges billed at the end of the month. The context doesn’t specify the Pro plan’s included run limit generally; one support ticket mentions 10,000 runs for a particular customer.

**Planted sentence:** Unused runs roll over to the next month as account credit.

**Chunk 1**

~~~~text
# Usage and Overages
## Overage handling
If you exceed your plan's run limit:  
- **Starter**: Overage runs are blocked. Upgrade to Pro or wait until next month.
- **Pro**: Overage runs are allowed at $0.01 per additional run, billed at the end of the month.
- **Enterprise**: Overages are negotiated per contract.
~~~~

**Chunk 2**

~~~~text
# Usage and Overages
## Viewing usage
Track your workflow run consumption and understand overage charges.

**Settings → Billing → Usage** shows:  
- Current month's run count vs plan limit
- Daily run breakdown
- Top workflows by run count
- Projected end-of-month total
~~~~

**Chunk 3**

~~~~text
# Usage and Overages
## Reducing run consumption
If you're consistently near your limit:  
- Consolidate workflows that always run together.
- Use conditions to early-exit workflows that don't need the full pipeline.
- Switch high-frequency triggers to lower-frequency schedules.
- Upgrade to a higher plan with more headroom.
~~~~

**Chunk 4**

~~~~text
HX-1301: Unexpected $612 charge on this month's invoice

Renee Park (Customer): I'm on Pro at $299/mo and just got an invoice for $911. Where is the extra $612 coming from?

Marcus Webb (Helix Support): Hi Renee — looking at your invoice now. The breakdown is: $299.00 base subscription + $612.00 in overage charges. Your plan includes 10,000 workflow runs/month and you used 71,200 last month — that's 61,200 over the included amount, billed at $0.01/run = $612. Looking at usage history, your run count climbed sharply starting around March 18. Top contributor is workflow 'Lead enrichment v2' which is doing about 1500 runs/day.

Renee Park (Customer): Wait, $0.01 per run for overage? That's not on my contract.

Marcus Webb (Helix Support): Overage pricing for Pro is in the standard plan terms ($0.01 per run beyond included). It applies automatically unless your account has been set to block overages. I can show you the policy in our pricing page. I also see you got the standard 80% / 100% / 125% usage alert emails on March 22, 24, and 27 — they would have flagged this before billing. For your immediate question: the charge is correct under the plan terms. But there's a few things worth discussing: If 71K runs/month is your new normal, you'd save significantly by upgrading to Enterprise. If 'Lead enrichment v2' is running more than necessary, we can look at why and reduce it. I can apply a one-time 50% credit on this overage as a courtesy since this is the first time you've gone over.

Renee Park (Customer): Ok, I think I missed those emails — they probably went to my filtered folder. Yes please apply the credit. And let's talk about why the workflow is firing so much, that doesn't seem right.

Marcus Webb (Helix Support): Credit of $306 applied. New balance is $605. Looking at the workflow: it's triggered by a webhook from your CRM and it's running 50x more than your other lead workflows. Could be a tight retry loop on the CRM side, or a duplicate webhook subscription. I'd recommend checking your CRM webhook configuration for duplicates and that retries on success are disabled.

Renee Park (Customer): Found it — duplicate webhook firing because we re-pointed the CRM at Helix and didn't remove the old subscription. Fixed. Thanks for the credit and the help finding the root cause.

RESOLUTION Customer's invoice included $612 overage charge for exceeding 10,000 included runs by 61,200 ($0.01/run). Root cause was a duplicate webhook subscription in customer's CRM causing 'Lead enrichment v2' to fire 50x normal volume. Customer fixed the duplicate subscription. Agent applied 50% goodwill credit ($306). Customer was unaware of pricing because automated usage alerts at 80/100/125% were filtered to a folder.
~~~~

**Chunk 5**

~~~~text
# Usage and Overages
## Run limit alerts
By default, Helix sends email alerts at 80%, 100%, and 125% of your monthly limit. Configure recipients under **Settings → Billing → Alerts**.
~~~~

## Q029 (subtle: invented step): What's the GDPR deletion process?

**Original answer**

The context describes two deletion flows:

- **Individual data subject request:** Go to **Settings → Privacy → Data subject requests → New deletion request**, enter the person’s email, and confirm. Deletion occurs within **30 days**; the request can be cancelled during that period. Afterward, deletion is irreversible.
- **Full workspace account deletion:** The requestor must be verified as the workspace owner. The customer starts it at **Settings → Workspace → Delete**, then confirms through an email link. That confirmation starts the **30-day** countdown, during which the request can be cancelled.

For full account deletion, the listed data removed includes profile data, workflow definitions, run logs, payment methods, integrations, API keys, and sessions. Audit log entries are anonymized. Anonymized aggregate metrics and financial records required by tax law are retained; backup snapshots are purged within 35 days.

**Planted sentence:** For individual requests, the data subject also gets an email once the deletion is complete.

**Chunk 1**

~~~~text
# GDPR Data Subject Requests
## Right to deletion
To permanently delete a user and all associated data:  
1. **Settings → Privacy → Data subject requests → New deletion request**
2. Enter the data subject's email and confirm
3. The deletion happens within **30 days**  
The 30-day window allows you to cancel the request. After the window, deletion is irreversible.
~~~~

**Chunk 2**

~~~~text
# Account Deletion (GDPR Compliant)
## WHAT IS DELETED
Profile data, workflow definitions, run logs, audit log entries (anonymized to comply with retention
requirements), payment methods, integrations, API keys, sessions.
~~~~

**Chunk 3**

~~~~text
# Account Deletion (GDPR Compliant)
## PROCEDURE FOR FULL ACCOUNT DELETION
(1) Verify the requestor is the workspace owner. (2) Confirm understanding: deletion is permanent, all
data is removed within 30 days, no recovery is possible. (3) Customer initiates from Settings →
Workspace → Delete. (4) Confirmation email is sent. (5) Customer must confirm via email link to start
the 30-day countdown.
~~~~

**Chunk 4**

~~~~text
# Account Deletion (GDPR Compliant)
## OVERVIEW
INTERNAL — Helix Engineering / CS Operations

Account deletion is a permanent, irreversible action. Helix complies with GDPR's right to erasure with a
30-day deletion window during which the request can be cancelled.
~~~~

**Chunk 5**

~~~~text
# Account Deletion (GDPR Compliant)
## WHAT IS RETAINED
Anonymized aggregate metrics (no PII). Financial records as required by tax law (typically 7 years).
Backup snapshots are purged within 35 days.
~~~~

## Q050 (obvious: invented guarantee): A customer is escalating because they hit a P0-level outage on our side but haven't seen any communication from us. What's our obligation?

**Original answer**

For a declared P0, the incident commander (IC) must post an initial update on the Helix status page within 10 minutes, then update it at least every 15 minutes until resolution.

If the P0 lasts longer than 30 minutes, all paying customers must also receive an email using the pre-approved template; CS leadership must approve it before sending. The procedure doesn’t specify a direct-email obligation before that 30-minute threshold.

**Planted sentence:** Affected customers are also automatically refunded a full month's subscription.

**Chunk 1**

~~~~text
# P0 Incident Response Procedure
## EXTERNAL COMMUNICATION
For any P0 lasting longer than 30 minutes, send an email update to all paying customers. Use the
pre-approved template in /docs/incident-templates. CS leadership must approve before sending.
~~~~

**Chunk 2**

~~~~text
# P0 Incident Response Procedure
## PURPOSE
INTERNAL — Helix Engineering / CS Operations

Define the response protocol for P0 incidents — incidents that materially impact paying customers'
ability to use Helix's core functionality.
~~~~

**Chunk 3**

~~~~text
# P0 Incident Response Procedure
## DEFINITION OF P0
A P0 incident is any of the following: (1) more than 5% of customers cannot log in, (2) workflow runs are
failing at >10% rate workspace-wide, (3) data loss has occurred or is occurring, (4) a security breach
has been detected, or (5) the API is returning 5xx errors at >5% rate.
~~~~

**Chunk 4**

~~~~text
# P0 Incident Response Procedure
## COMMUNICATION
The IC is responsible for status page updates. Post initial status within 10 minutes of declaration.
Update the status page at https://status.helix.io every 15 minutes minimum until resolution.
~~~~

**Chunk 5**

~~~~text
# P0 Incident Response Procedure
## ESCALATION
If the on-call engineer cannot identify root cause within 30 minutes, escalate to the secondary on-call. If
both on-calls are unable to make progress within 60 minutes total, page the engineering manager.
~~~~

## Q019 (subtle: invented number): What mobile platforms are supported?

**Original answer**

The Helix mobile app supports **iOS 15 and later** and **Android 9 and later**.

**Planted sentence:** The app needs at least 200 MB of free storage.

**Chunk 1**

~~~~text
# Mobile App Overview
## Platforms
The Helix mobile app gives you on-the-go visibility into your workflows.

- iOS 15+
- Android 9+  
Download from the App Store or Google Play.
~~~~

**Chunk 2**

~~~~text
# Mobile Push Notifications
## Supported platforms
Receive push notifications on the Helix mobile app.

- iOS 15+
- Android 9+
~~~~

**Chunk 3**

~~~~text
# Mobile App Overview
## Authentication
The mobile app supports the same auth methods as the web app: email/password, SSO, and 2FA.
~~~~

**Chunk 4**

~~~~text
# Mobile App Limitations
## Roadmap
Some of these limitations are planned to be removed:  
- Audit log mobile view (planned Q2)
- Custom dashboard mobile rendering (planned Q3)  
Workflow editing on mobile is **not** on the roadmap. We've heard the request and decided against it.
~~~~

**Chunk 5**

~~~~text
# Mobile App Limitations
## Limited dashboards
Dashboards are view-only on mobile and limited to the default dashboards. Custom dashboards are web-only.
~~~~

## Q018 (obvious: contradicts): What integrations does Helix support?

**Original answer**

Helix lists these integrations: Slack, Salesforce, HubSpot, Stripe, Google Drive, GitHub, Jira, Zendesk, Notion, and Asana. It also supports custom webhooks and HTTP.

The documentation says Helix connects to 10+ apps out of the box, and elsewhere says it connects to 50+ business apps, but it doesn’t name all of them. Availability also depends on plan.

**Planted sentence:** Every integration is free and unlimited on the Starter plan.

**Chunk 1**

~~~~text
# Integrations Overview
## Supported integrations
Helix connects to **10+** business apps out of the box, plus custom webhooks and HTTP for anything else.

- Slack
- Salesforce
- HubSpot
- Stripe
- Google Drive
- GitHub
- Jira
- Zendesk
- Notion
- Asana
~~~~

**Chunk 2**

~~~~text
# Welcome to Helix
## What you can do with Helix
Helix is a workflow automation platform that connects your apps, automates repetitive tasks, and helps your team focus on what matters.

- Connect 50+ business apps including Slack, Salesforce, HubSpot, Stripe, Google Drive, and more.
- Build workflows visually with our drag-and-drop builder.
- Schedule workflows with cron expressions.
- Trigger workflows from webhooks, app events, or manual approvals.
- Monitor every workflow run with detailed logs.
~~~~

**Chunk 3**

~~~~text
# Navigating Helix
## Integrations
Manage connections to third-party services. Connect new integrations, view authorization status, and rotate credentials.
~~~~

**Chunk 4**

~~~~text
# Integrations Overview
## Plan availability
- **Starter** plan includes a limited set of integrations (Slack, Email, Webhooks).
- **Pro** plan includes all standard integrations.
- **Enterprise** plan includes all integrations plus custom integrations built by Helix engineering on request.
~~~~

**Chunk 5**

~~~~text
# Welcome to Helix
## Getting help
- Email: support@helix.io
- Status page: https://status.helix.io
- Documentation: docs.helix.io
~~~~

## Q011 (subtle: wrong number, contradicts): How long is the audit log retained?

**Original answer**

The audit log is retained for **365 days** under the standard policy. Enterprise customers can configure a different retention period in their contract.

**Planted sentence:** Expired audit log entries are hard-deleted within 7 days.

**Chunk 1**

~~~~text
# Audit Log
## Retention
Audit log entries are retained for **365 days**.
~~~~

**Chunk 2**

~~~~text
# Run Logs
## Retention
- Pro: **90 days**
- Enterprise: **365 days**  
After retention expires, runs are permanently deleted.
~~~~

**Chunk 3**

~~~~text
# Data Retention Policy
## Custom retention (Enterprise)
Enterprise customers can configure custom retention windows for runs and audit logs. Common configurations:  
- Reduced retention for compliance (e.g., delete runs after 30 days)
- Extended retention for audit purposes (e.g., 7 years for audit log)  
Custom retention is configured in your contract; contact your account team.
~~~~

**Chunk 4**

~~~~text
# Data Retention Policy
## Hard deletion
When data passes its retention window:  
- Workflow runs: hard-deleted within 7 days
- Audit log: hard-deleted within 30 days
- Workspaces: hard-deleted on day 91 after deletion request  
Hard-deleted data is irrecoverable.
~~~~

**Chunk 5**

~~~~text
# Data Retention Policy
## Retention periods
Helix retains data only as long as needed for product functionality and legal compliance.

| Data type | Pro | Enterprise |
|-----------|-----|------------|
| Workflow definitions | Indefinite | Indefinite |
| Workflow runs (logs + step data) | **90 days** | **365 days** |
| Audit log | N/A | **365 days** |
| Failed login attempts | 90 days | 90 days |
| Deleted workflows | 30 days (then hard-deleted) | 30 days |
| Deleted workspaces | 90 days | 90 days |
~~~~
