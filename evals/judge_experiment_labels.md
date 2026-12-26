# Hand labels

Write `S` (supported by the chunks) or `U` (contradicted or not in them) in each `[ ]`.
Use only the chunks under that answer. If a claim is missing from a list, add it.

## Q045: Our customer just renewed but we're hearing rumblings their champion left. What should we do?

**Answer**

Treat the reported departure as a **strong churn-risk signal**, even though the customer has just renewed. A primary champion leaving is both a strong indicator and one of the playbook’s conditions for a renewal being at risk; however, the context doesn’t say that a recent renewal is itself at risk or define a post-renewal process.

Confirm whether the champion has left. The playbook says champion departures are detected through integration data and the CSM is notified within 24 hours of detection. Then review the other listed renewal-forecasting inputs: health score, recent interactions, usage trend, outstanding issues, contract or pricing discussions, and any competitive evaluations.

A sensible next step would be to ask the customer who will own the relationship going forward. The provided guidance doesn’t prescribe specific follow-up actions or explain how to classify risk immediately after a renewal.

**Claims**

1. [U] A reported champion departure is a strong churn-risk signal, even just after renewal.
2. [S] A primary champion leaving is a strong indicator of churn risk.
3. [S] A champion leaving is one of the playbook's conditions for a renewal being at risk.
4. [S] The context does not say a recent renewal is itself at risk, or define a post-renewal process.
5. [S] Champion departures are detected through integration data.
6. [S] The CSM is notified within 24 hours of detection.
7. [S] Other renewal-forecasting inputs are health score, recent interactions, usage trend, outstanding issues, contract or pricing discussions and competitive evaluations.
8. [U] Asking the customer who will own the relationship is a sensible next step.
9. [S] The guidance prescribes no follow-up actions and does not explain how to classify risk right after a renewal.

**Chunk 1**

~~~~text
# Churn Risk Indicators
## STRONG INDICATORS
Primary champion has left the customer. Significant usage drop (>40% YoY, sustained 60+ days).
Customer has explicitly mentioned a competitor. Renewal date is within 90 days and no QBR has been
scheduled.
~~~~

**Chunk 2**

~~~~text
# Churn Risk Indicators
## WEAK BUT NOTABLE INDICATORS
Long gap since last login by primary users. Decreased engagement at QBRs. Champion changed roles
internally. Internal restructure announced (M&A;, layoffs).
~~~~

**Chunk 3**

~~~~text
# Renewal Forecasting
## INPUTS
Health score. Recent customer interactions. Champion status. Usage trend. Outstanding issues.
Pricing or contract negotiations in progress. Competitive evaluations the customer has mentioned.
~~~~

**Chunk 4**

~~~~text
# Renewal At Risk Playbook
## DETECTION
Health score is auto-calculated daily. CSMs receive a Slack alert when scores drop. Champion
departures are detected via integration data; CSM gets notified within 24 hours of detection.
~~~~

**Chunk 5**

~~~~text
# Renewal At Risk Playbook
## DEFINITION
INTERNAL — Helix Engineering / CS Operations

A renewal is at risk when: (1) Customer has indicated they may not renew. (2) Health score has
dropped below 60. (3) Primary champion has left the customer organization. (4) Major support incident
in the last quarter. (5) Usage has dropped >40% year over year.
~~~~

## Q008: Which header contains the webhook signature?

**Answer**

The webhook signature is in the `X-Helix-Signature` header.

**Claims**

1. [S] The webhook signature is in the X-Helix-Signature header.

**Chunk 1**

~~~~text
# Webhooks
## Verifying signatures
Every webhook delivery includes a **X-Helix-Signature** header containing an **HMAC-SHA256** signature of the body, computed with your subscription's secret.  
To verify in Python:  
```python
import hmac, hashlib
expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
if not hmac.compare_digest(expected, received_signature):
raise Exception("Invalid signature")
```
~~~~

**Chunk 2**

~~~~text
# Custom Webhooks
## Authentication
By default, webhook URLs are unauthenticated — anyone with the URL can trigger your workflow. For sensitive workflows, enable signature verification:  
1. In the trigger settings, enable **Verify signature**.
2. Helix generates a webhook secret. Copy it.
3. Configure your external service to sign requests with **HMAC-SHA256** using the secret.
4. Send the signature in the **X-Helix-Signature** header.  
Helix will reject requests with invalid or missing signatures.
~~~~

**Chunk 3**

~~~~text
# Custom Webhooks
## Request format
Helix accepts any JSON body. The body is parsed and made available as `{trigger.body}` in subsequent steps.  
Headers and query parameters are also accessible:
- `{trigger.headers}`
- `{trigger.query}`
~~~~

**Chunk 4**

~~~~text
# Custom Webhooks
## Outbound webhooks
To send a webhook from a workflow, use the **HTTP** action. You can sign outbound webhooks by computing an HMAC over the body and adding it as a header.
~~~~

**Chunk 5**

~~~~text
HX-1212: Webhook subscription not delivering events

Lila Okafor (Customer): I subscribed our endpoint to run.failed events 4 days ago and we haven't received a single delivery, even though I can see failed runs in the dashboard. Endpoint URL is https://api.pinetree.studio/helix-webhook. What's broken?

Sandra Liu (Helix Support): Hi Lila — looking now. I see your subscription. I also see we attempted 47 deliveries to that URL in the last 4 days. Every one returned a 403 Forbidden response from your endpoint, so they're being marked as failed deliveries. You can confirm this yourself in Settings → Webhooks → {your-subscription} → Delivery Logs . After 3 retries we mark each event permanently failed. The 403 suggests your endpoint is rejecting our requests — maybe a signature check failing, or an auth middleware blocking unknown clients. Can you check your access logs for what's returning 403?

Lila Okafor (Customer): You're right, our middleware is rejecting unsigned requests. We have signature verification on, expecting an HMAC in a custom header. What's the header name and signing algorithm Helix uses?

Sandra Liu (Helix Support): The header is X-Helix-Signature and the signing algorithm is HMAC-SHA256 over the raw request body, using the secret from your subscription config. Make sure you're verifying against the raw bytes, not the parsed JSON — re-serialization will produce different bytes and break signature verification. Also: we don't backfill failed deliveries automatically. Once your endpoint is fixed, only new events going forward will arrive. If you need the events from the last 4 days, let me know and I can help you replay them.

Lila Okafor (Customer): Got signature verification working. Test event came through. Please replay the missed events from the last 4 days, that would help.

Sandra Liu (Helix Support): Replay queued — 47 events from the last 4 days are being redelivered. They'll trickle in over the next 30 minutes to avoid spiking your endpoint. Closing this out.

RESOLUTION Customer's webhook endpoint was returning 403 because their middleware required a signed request and signature verification wasn't yet implemented on their side. Helix uses X-Helix-Signature header with HMAC-SHA256 over the raw body. Customer implemented verification correctly, agent replayed 4 days of missed deliveries.
~~~~

## Q047: We need to fail over to our Postgres replica. What's the procedure and what are the gotchas?

**Answer**

This is a high-impact manual procedure. **Execute it only under direction of an incident commander.**

1. **Check the preconditions:** Confirm the replica is healthy and replication lag is under 5 seconds using the replication monitoring dashboard.
2. **Stop writes** from the bastion:
   ```bash
   kubectl scale deployment/api-server --replicas=0
   ```
   Workflow runs already in flight will fail during the failover.
3. **Wait for replication to catch up.** On the replica, run this until the two values match:
   ```bash
   psql -c 'SELECT pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn();'
   ```
4. **Promote the replica:**
   ```bash
   pg_ctl promote -D /var/lib/postgresql/data
   ```
5. **Update DNS:** Point `db-primary.helix.io` to the new primary’s IP. The TTL is 60 seconds; allow 90 seconds for propagation.
6. **Resume writes:**
   ```bash
   kubectl scale deployment/api-server --replicas=20
   ```
   Monitor error rates closely for the next 15 minutes.
7. **Provision a new replica** from the latest snapshot. Until it is in sync, there is no failover capacity.

**Gotchas and rollback:** Stopping the API server means in-flight workflow runs will fail. After promotion, there is no replica until the replacement is provisioned and in sync. If the failover fails or causes more impact, stop writes again and point DNS back to the original primary if it is still healthy. If it is unhealthy, restore from the most recent backup; the stated RPO is 5 minutes.

The provided runbook does not specify further validation steps or detailed recovery commands beyond these instructions.

**Claims**

1. [S] Failover is a high-impact manual procedure.
2. [S] It must only be run under direction of an incident commander.
3. [S] Precondition: the replica is healthy.
4. [S] Precondition: replication lag is under 5 seconds.
5. [S] These are checked on the replication monitoring dashboard.
6. [S] Stop writes from the bastion with `kubectl scale deployment/api-server --replicas=0`.
7. [S] Workflow runs already in flight will fail.
8. [S] Wait for replication to catch up, running the `pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn()` query on the replica until the values match.
9. [S] Promote with `pg_ctl promote -D /var/lib/postgresql/data`.
10. [S] Point db-primary.helix.io to the new primary's IP.
11. [S] The TTL is 60 seconds.
12. [S] Allow 90 seconds for propagation.
13. [S] Resume writes with `kubectl scale deployment/api-server --replicas=20`.
14. [S] Monitor error rates closely for the next 15 minutes.
15. [S] Provision a new replica from the latest snapshot.
16. [S] Until it is in sync there is no failover capacity.
17. [S] If failover fails or causes more impact, stop writes again.
18. [S] Then point DNS back to the original primary if it is still healthy.
19. [S] If it is unhealthy, restore from the most recent backup.
20. [S] The stated RPO is 5 minutes.
21. [S] The runbook gives no further validation steps or detailed recovery commands.

**Chunk 1**

~~~~text
# Database Failover Procedure
## OVERVIEW
INTERNAL — Helix Engineering / CS Operations

This runbook describes how to manually fail over the primary Postgres database to its replica. This is a
high-impact procedure; only execute under direction of an incident commander.
~~~~

**Chunk 2**

~~~~text
# Database Failover Procedure
## PRECONDITIONS
Verify that the replica is healthy and replication lag is under 5 seconds. Check the replication monitoring
dashboard before proceeding.
STEP 1 — Stop writes
From the bastion: `kubectl scale deployment/api-server --replicas=0`. This stops new writes from
reaching the primary. Workflow runs in flight will fail; this is acceptable for the duration of failover.
STEP 2 — Wait for replication to catch up
Run `psql -c 'SELECT pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn();'` on the replica until both
values match. This confirms all writes have replicated.
STEP 3 — Promote replica
Run `pg_ctl promote -D /var/lib/postgresql/data` on the replica. The replica is now a primary.
STEP 4 — Update DNS
Update the `db-primary.helix.io` DNS record to point at the new primary's IP. TTL is 60 seconds; allow
90 seconds for propagation.
STEP 5 — Resume writes
Scale API server back up: `kubectl scale deployment/api-server --replicas=20`. Monitor error rates
closely for the next 15 minutes.
STEP 6 — Provision new replica
The promoted replica is now the primary; you have no replica. Provision a new replica from the latest
snapshot. Until the new replica is in sync, you have no failover capacity.
~~~~

**Chunk 3**

~~~~text
# Database Failover Procedure
## ROLLBACK
If the failover fails or causes more impact, fail back: stop writes again, point DNS back to the original
primary if it is still healthy. If the original primary is unhealthy, restore from the most recent backup
(RPO is 5 minutes).
~~~~

**Chunk 4**

~~~~text
# Emergency Hotfix Procedure
## FOLLOW-UP
Within 24 hours: (1) Cherry-pick the hotfix into main. (2) Add a regression test. (3) Schedule a
postmortem.
~~~~

**Chunk 5**

~~~~text
# Emergency Hotfix Procedure
## MONITORING
Watch error rates closely after deploy. If errors increase, roll back the hotfix immediately.
~~~~

## Q015: Are scheduled workflows in UTC or my local time?

**Answer**

Scheduled workflows run in **UTC**, not your local time. Helix doesn’t currently support per-workflow timezones, so a scheduled run may appear on a different local date or at a different local hour. Daylight saving time doesn’t change the UTC schedule, but it can shift the local trigger time by an hour.

**Claims**

1. [S] Scheduled workflows run in UTC, not local time.
2. [S] Helix does not currently support per-workflow timezones.
3. [S] A scheduled run may appear on a different local date or hour.
4. [S] Daylight saving time does not change the UTC schedule.
5. [S] Daylight saving time can shift the local trigger time by an hour.

**Chunk 1**

~~~~text
# Scheduling Workflows
## Timezone handling
All schedules run in **UTC**. Helix does not currently support per-workflow timezones. To run at 9am in your local time, calculate the UTC offset and adjust accordingly.
~~~~

**Chunk 2**

~~~~text
# Scheduling Workflows
## Daylight saving time
Because Helix uses UTC, DST does not affect your schedules. If your local time observes DST, your workflow's local trigger time will shift by one hour twice a year.
~~~~

**Chunk 3**

~~~~text
HX-1289: Scheduled workflow didn't run last weekend

Greg Holcomb (Customer): I have a workflow scheduled with cron `0 2 * * 6` — every Saturday at 2am. It didn't run last Saturday. Run history shows nothing for that day.

Devon Park (Helix Support): Hi Greg — checking. Your workflow is correctly configured and the trigger is enabled, but the schedule did fire as expected at 02:00 UTC on Saturday. Run was created and ran for 8 seconds before being marked succeeded. I see it in your run history. Are you maybe looking at this in your local timezone? All Helix schedules run in UTC , so 02:00 UTC on Saturday is 22:00 Friday on the US East coast — the run would show under Friday's date if you're filtering by local time.

Greg Holcomb (Customer): Oh. Yeah I'm filtering by date and it's Friday in my view. So this is working as intended, I just had the wrong mental model. Is there a way to set it to run at my local 2am instead?

Devon Park (Helix Support): Helix doesn't currently support per-workflow timezones — schedules are UTC-only. To run at your local 2am (Eastern), you'd set the cron to `0 6 * * 6` for EST or `0 7 * * 6` for EDT. The downside is you'd need to update the cron when DST shifts, twice a year. Most customers either accept the UTC schedule or set the workflow to fire when local time is between 2am-3am over the year (somewhere around 7am UTC).

Greg Holcomb (Customer): Cool — UTC is fine. Closing this out.

RESOLUTION Workflow was actually running correctly. Customer was filtering run history by local timezone and the UTC schedule fire time fell on the previous day in their local time. No bug — confirmed run executed as expected. Educated customer that all schedules are UTC and DST is not handled.
~~~~

**Chunk 4**

~~~~text
# Scheduling Workflows
## Schedule precision
Scheduled workflows are dispatched within 60 seconds of their scheduled time. Do not rely on cron for sub-minute precision — use webhook triggers if precise timing is critical.
~~~~

**Chunk 5**

~~~~text
# Triggers
## Trigger types
### Schedule trigger
Run a workflow on a fixed schedule using cron syntax. The format is the standard 5-field cron expression: `minute hour day-of-month month day-of-week`.  
Examples:
- `0 9 * * 1-5` — Every weekday at 9am UTC
- `*/15 * * * *` — Every 15 minutes
- `0 0 1 * *` — First day of every month  
All schedules run in UTC.
~~~~

## Q025: Why am I getting 429 errors when I'm under the rate limit?

**Answer**

The limit is enforced as a **token bucket**, not as a simple counter that resets each minute. In the example here, the bucket holds 1,000 tokens and refills at about 17 per second. A large burst can empty it before it refills, causing 429s even if your total requests are below 1,000 for the minute. Limits are also shared across API keys in the same workspace.

To handle 429s, wait for the duration in the `Retry-After` header and consider spreading requests out. `X-RateLimit-Remaining` shows the remaining budget on each response.

The context doesn’t show your request pattern or current bucket state, so it can’t determine whether this is the cause in your case.

**Claims**

1. [S] The limit is a token bucket, not a counter that resets each minute.
2. [S] In the example, the bucket holds 1,000 tokens.
3. [S] It refills at about 17 per second.
4. [S] A large burst can empty it, causing 429s even when total requests are under 1,000 for the minute.
5. [S] Limits are shared across API keys in the same workspace.
6. [S] On a 429, wait for the duration in the Retry-After header.
7. [S] Consider spreading requests out.
8. [S] X-RateLimit-Remaining shows the remaining budget on each response.
9. [S] The context does not show your request pattern or bucket state, so it cannot confirm this is your cause.

**Chunk 1**

~~~~text
HX-1156: Hit 429 errors well below the documented rate limit

Priya Singh (Customer): I'm on the Pro plan and your docs say the rate limit is 1000 requests per minute, but my client is getting 429s after only about 400 requests. Something is wrong on your side.

Marcus Webb (Helix Support): Hi Priya — let me look at your traffic. Two things to check first: (1) are you using a single API key or multiple? Rate limits are per-workspace, so all keys share the budget. (2) What's the burst pattern — is the client sending 400 in a few seconds, or distributed evenly across the minute?

Priya Singh (Customer): Single key. The client batches and sends ~400 requests in about 3 seconds, then waits, then does it again.

Marcus Webb (Helix Support): That's the issue. The 1000/min limit is enforced as a token bucket — 1000 tokens that refill at ~17/second. A 400-request burst in 3 seconds drains the bucket faster than it refills, so once the bucket hits empty you get 429s even though you're under the per-minute number. The fix is to spread requests more evenly. Two options: Add a small delay between batches (a 50ms sleep between requests would smooth the burst). Use the Retry-After header on 429 responses to back off automatically. You can monitor your bucket state via the X-RateLimit-Remaining header on every response.

Priya Singh (Customer): Ah, that's documented? I missed it. Will adjust the client. Thanks.

Marcus Webb (Helix Support): It's in our rate limits doc but I agree the token bucket part is buried — I'll flag this internally to surface it more clearly. Anything else?

Priya Singh (Customer): All good. Fixed it on my end and the bursts are smoothed out now. Closing.

RESOLUTION Customer was hitting 429 errors below their plan's documented rate limit because the limit is a token bucket, not a per-minute counter. A burst of 400 requests in 3 seconds drained the bucket faster than it refilled. Customer added per-request delays and used X-RateLimit-Remaining and Retry-After headers to smooth traffic. Resolved.
~~~~

**Chunk 2**

~~~~text
# API Rate Limits
## When you hit the limit
Helix returns **429 with Retry-After header**. The Retry-After header indicates how many seconds to wait before retrying.  
```
HTTP/1.1 429 Too Many Requests
Retry-After: 23
```
~~~~

**Chunk 3**

~~~~text
# API Rate Limits
## Best practices
- **Respect Retry-After**: Pause your client when you receive 429 and resume after the indicated delay.
- **Implement exponential backoff**: For repeated 429s, double the wait between retries.
- **Batch where possible**: Some endpoints support bulk operations to reduce request count.
- **Use webhooks instead of polling**: If you're polling for changes, switch to webhooks.
~~~~

**Chunk 4**

~~~~text
# API Rate Limits
## Exemptions
Enterprise customers can request a custom rate limit by contacting their account team.
~~~~

**Chunk 5**

~~~~text
# API Rate Limits
## Rate limit headers
Every API response includes these headers:  
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 847
X-RateLimit-Reset: 1714515600
```  
`X-RateLimit-Reset` is a Unix timestamp indicating when the budget refills.
~~~~

## Q049: Customer's webhooks aren't being delivered to their endpoint and we suspect signature verification is failing. What's the diagnostic flow and what's the most common gotcha?

**Answer**

1. **Check the delivery dashboard for the failure pattern:**
   - One destination failing suggests an endpoint-side issue.
   - All destinations failing suggests a Helix-side issue.
   - Only one event type failing suggests a publisher regression.

2. **Inspect that subscription’s Delivery Logs and response codes.** A **4xx** means the customer endpoint is rejecting the request—possibly because of authentication or signature verification. A **5xx** indicates the endpoint may be down. Check the endpoint’s access logs to confirm what is returning the error.

3. **Verify the signature implementation:** Helix sends `X-Helix-Signature`, an HMAC-SHA256 signature of the request body, using the subscription secret.

**Most common gotcha:** Verify the signature against the **raw request-body bytes**, not parsed and re-serialized JSON. Re-serialization changes the bytes and can make a valid signature appear invalid.

The provided context doesn’t specify a complete diagnostic procedure for testing signature mismatches beyond checking delivery logs, endpoint logs, and the signature method.

**Claims**

1. [S] Check the delivery dashboard for the failure pattern.
2. [S] One destination failing suggests an endpoint-side issue.
3. [S] All destinations failing suggests a Helix-side issue.
4. [S] Only one event type failing suggests a publisher regression.
5. [S] Inspect the subscription's Delivery Logs and response codes.
6. [S] A 4xx means the customer endpoint is rejecting the request.
7. [S] A 4xx is possibly due to authentication or signature verification.
8. [S] A 5xx indicates the endpoint may be down.
9. [S] Check the endpoint's access logs to confirm what returns the error.
10. [S] Helix sends X-Helix-Signature.
11. [S] It is an HMAC-SHA256 signature of the request body using the subscription secret.
12. [U] The most common gotcha is not verifying against the raw request-body bytes.
13. [S] Re-serialized JSON changes the bytes and can make a valid signature look invalid.
14. [S] The context gives no complete procedure for testing signature mismatches beyond delivery logs, endpoint logs and the signature method.

**Chunk 1**

~~~~text
HX-1212: Webhook subscription not delivering events

Lila Okafor (Customer): I subscribed our endpoint to run.failed events 4 days ago and we haven't received a single delivery, even though I can see failed runs in the dashboard. Endpoint URL is https://api.pinetree.studio/helix-webhook. What's broken?

Sandra Liu (Helix Support): Hi Lila — looking now. I see your subscription. I also see we attempted 47 deliveries to that URL in the last 4 days. Every one returned a 403 Forbidden response from your endpoint, so they're being marked as failed deliveries. You can confirm this yourself in Settings → Webhooks → {your-subscription} → Delivery Logs . After 3 retries we mark each event permanently failed. The 403 suggests your endpoint is rejecting our requests — maybe a signature check failing, or an auth middleware blocking unknown clients. Can you check your access logs for what's returning 403?

Lila Okafor (Customer): You're right, our middleware is rejecting unsigned requests. We have signature verification on, expecting an HMAC in a custom header. What's the header name and signing algorithm Helix uses?

Sandra Liu (Helix Support): The header is X-Helix-Signature and the signing algorithm is HMAC-SHA256 over the raw request body, using the secret from your subscription config. Make sure you're verifying against the raw bytes, not the parsed JSON — re-serialization will produce different bytes and break signature verification. Also: we don't backfill failed deliveries automatically. Once your endpoint is fixed, only new events going forward will arrive. If you need the events from the last 4 days, let me know and I can help you replay them.

Lila Okafor (Customer): Got signature verification working. Test event came through. Please replay the missed events from the last 4 days, that would help.

Sandra Liu (Helix Support): Replay queued — 47 events from the last 4 days are being redelivered. They'll trickle in over the next 30 minutes to avoid spiking your endpoint. Closing this out.

RESOLUTION Customer's webhook endpoint was returning 403 because their middleware required a signed request and signature verification wasn't yet implemented on their side. Helix uses X-Helix-Signature header with HMAC-SHA256 over the raw body. Customer implemented verification correctly, agent replayed 4 days of missed deliveries.
~~~~

**Chunk 2**

~~~~text
# Webhook Delivery Failure Response
## INITIAL TRIAGE
Check the webhook delivery dashboard for the failure pattern: (1) Specific destination URL — likely a
customer-side issue. (2) All destinations — likely a Helix-side issue. (3) Specific event type — likely a
code regression in the publisher.
~~~~

**Chunk 3**

~~~~text
# Webhooks
## Verifying signatures
Every webhook delivery includes a **X-Helix-Signature** header containing an **HMAC-SHA256** signature of the body, computed with your subscription's secret.  
To verify in Python:  
```python
import hmac, hashlib
expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
if not hmac.compare_digest(expected, received_signature):
raise Exception("Invalid signature")
```
~~~~

**Chunk 4**

~~~~text
# Webhook Delivery Failure Response
## SYMPTOMS
INTERNAL — Helix Engineering / CS Operations

Customers report that their webhooks are not being delivered or are arriving late. Internal alerts:
webhook delivery success rate has dropped below 99% for 5+ minutes.
~~~~

**Chunk 5**

~~~~text
# Webhook Delivery Failure Response
## CUSTOMER-SIDE FAILURE
If a single destination is failing, check the response codes: 4xx means the customer's endpoint is
rejecting our payloads (auth issue, schema change). 5xx means the customer's endpoint is down.
Email the workspace owner with the failure rate and last 3 error responses.
~~~~

## Q021: If a workflow step fails, when does Helix retry it?

**Answer**

By default, Helix retries a failed workflow step up to **3 times**: after **1 minute**, **5 minutes**, and **25 minutes**. If all retries fail, the run is marked **Failed**. Individual steps can have custom retry settings.

**Claims**

1. [S] By default a failed step is retried up to 3 times.
2. [S] Retries come after 1, 5 and 25 minutes.
3. [S] If all retries fail, the run is marked Failed.
4. [S] Individual steps can have custom retry settings.

**Chunk 1**

~~~~text
# Error Handling and Retries
## Default retry behavior
When a workflow step fails, Helix automatically retries before marking the run as failed.

Failed steps retry **3 times** with exponential backoff:  
- 1st retry: after **1 minute**
- 2nd retry: after **5 minutes**
- 3rd retry: after **25 minutes**  
If all retries fail, the run is marked as **Failed** and the workflow's failure handler runs (if configured).
~~~~

**Chunk 2**

~~~~text
# Custom Webhooks
## Timeouts and retries
- Helix webhook endpoints respond within **30 seconds** of receiving a request.
- If your service expects a synchronous response, your workflow's first step's output will be returned. Otherwise, Helix returns 200 immediately and processes the workflow asynchronously.
- If Helix's endpoint is temporarily unavailable, callers should retry with backoff. We recommend **3** retries.
~~~~

**Chunk 3**

~~~~text
# Email Notifications
## Frequency limits
To prevent inbox flooding, Helix throttles failure notifications. If a workflow fails 10+ times within an hour, subsequent failures are batched into a single email.
~~~~

**Chunk 4**

~~~~text
# Error Handling and Retries
## Custom retry configuration
You can override the default retry settings on individual steps:  
- **Retry count**: 0 to 5
- **Backoff strategy**: Fixed, Linear, or Exponential
- **Initial delay**: 0s to 5min
~~~~

**Chunk 5**

~~~~text
# Webhooks
## Delivery and retries
Helix POSTs the event to your URL with a **30 seconds** timeout. If your endpoint returns 2xx, the delivery is marked successful.  
If your endpoint fails (timeout, 5xx, or non-2xx), Helix retries up to **3** times with exponential backoff.  
After all retries fail, the delivery is marked permanently failed and a notification is sent to the workspace owner.
~~~~

## Q003: How much does the Pro plan cost?

**Answer**

The Pro plan costs **$299 per month**.

**Claims**

1. [S] The Pro plan costs $299 per month.

**Chunk 1**

~~~~text
# Plans and Pricing
## Pro — $299/month
Best for growing teams that need more integrations and API access.  
- **10,000** workflow runs per month
- Up to **10** users
- All standard integrations
- API access (1000 req/min)
- **90-day** run log retention
- Email + chat support, **8-hour** response SLA
~~~~

**Chunk 2**

~~~~text
# Welcome to Helix
## Plans at a glance
| Plan | Price | Workflow runs/month | Users |
|------|-------|---------------------|-------|
| Starter | $49/mo | 100 | 1 |
| Pro | $299/mo | 10,000 | 10 |
| Enterprise | Custom | Unlimited | Unlimited |
~~~~

**Chunk 3**

~~~~text
# API Overview
## Plan requirements
API access is included on Pro and Enterprise plans. Starter plans do not include API access.
~~~~

**Chunk 4**

~~~~text
# Plans and Pricing
## Starter — $49/month
Helix offers three plans: Starter, Pro, and Enterprise.

Best for individuals automating personal or small-team tasks.  
- **100** workflow runs per month
- **1** user
- Basic integrations: Slack, Email, Webhooks, Google Sheets
- Email support, **48-hour** response SLA
~~~~

**Chunk 5**

~~~~text
# Integrations Overview
## Plan availability
- **Starter** plan includes a limited set of integrations (Slack, Email, Webhooks).
- **Pro** plan includes all standard integrations.
- **Enterprise** plan includes all integrations plus custom integrations built by Helix engineering on request.
~~~~

## Q043: Our auditor is asking for 18 months of run history. How do we get that?

**Answer**

For 18 months of run history, ask your account team about **Enterprise custom retention**. Enterprise’s standard retention is **365 days**, which is less than 18 months, but Enterprise customers can configure a custom retention window for runs through their contract.

If you’re on Pro, runs are retained for 90 days. Records that have already aged out are permanently deleted and can’t be recovered; for future audits, you can also schedule regular exports to your own storage.

**Claims**

1. [S] For 18 months of history, ask your account team about Enterprise custom retention.
2. [S] Enterprise's standard retention is 365 days.
3. [S] Enterprise customers can set a custom run retention window through their contract.
4. [S] On Pro, runs are kept for 90 days.
5. [S] Aged-out records are permanently deleted and cannot be recovered.
6. [S] For future audits you can schedule regular exports to your own storage.

**Chunk 1**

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

**Chunk 2**

~~~~text
# Data Retention Policy
## Custom retention (Enterprise)
Enterprise customers can configure custom retention windows for runs and audit logs. Common configurations:  
- Reduced retention for compliance (e.g., delete runs after 30 days)
- Extended retention for audit purposes (e.g., 7 years for audit log)  
Custom retention is configured in your contract; contact your account team.
~~~~

**Chunk 3**

~~~~text
# Run Logs
## Retention
- Pro: **90 days**
- Enterprise: **365 days**  
After retention expires, runs are permanently deleted.
~~~~

**Chunk 4**

~~~~text
HX-1349: Data export stuck in 'pending' state for 2 days

Hassan Mubarak (Customer): I requested a full export of our run history on April 6. It's been 'pending' ever since. No email, no download link. We need this for a compliance review by Friday.

Devon Park (Helix Support): Hi Hassan — let me look. Found your export job. It's not stuck — it's running, but slowly. Your workspace has 12.4M run records and the export is processing about 4M/day. Estimated completion: Wednesday April 10. For exports this large we recommend chunking by date range to parallelize. If you can file 4 separate exports each covering 3 months, they would each finish in ~6 hours and you'd have everything by tomorrow morning.

Hassan Mubarak (Customer): Can I cancel the current one and refile? Or do they conflict?

Devon Park (Helix Support): You can cancel the current one in Settings → Data → Export → In progress . Then file 4 new ones for the date ranges. They run in parallel. Standard 5-active-export limit applies but 4 is under that.

Hassan Mubarak (Customer): Done. Cancelled, filed 4 new ones. Will report back.

Hassan Mubarak (Customer): All 4 finished overnight. Got the emails with download links. Just to flag — one of the URLs is showing 'expired' but the email arrived less than 24 hours ago.

Devon Park (Helix Support): Export download URLs expire 24 hours after generation, but each export's clock starts independently. The one showing expired likely finished earliest. Check the timestamp of the email — if it's >24h, that's expected. I can regenerate the URL on my end; the export file itself is retained for 7 days. Want me to do that?

Hassan Mubarak (Customer): Yes please.

Devon Park (Helix Support): Fresh URL sent to your email. Good for another 24 hours.

RESOLUTION Customer's full-history export of 12.4M records was running slowly (~4M/day, estimated 3 days). Recommended cancelling and filing 4 parallel exports chunked by 3-month date ranges. All 4 finished within ~18 hours. One signed URL expired (24-hour validity) and was regenerated from the still-retained export file.
~~~~

**Chunk 5**

~~~~text
# Runs Endpoint
## Retention
Run records are retained for **90 days** on Pro plans and **365 days** on Enterprise plans. Older runs are deleted automatically.
~~~~

## Q017: What does HTTP 401 mean from the Helix API?

**Answer**

HTTP 401 means the API key is invalid or expired. It may be missing, malformed, expired, or deleted. The context doesn’t specify any other causes.

**Claims**

1. [S] HTTP 401 means the API key is invalid or expired.
2. [S] The key may be missing, malformed, expired or deleted.
3. [S] The context specifies no other causes.

**Chunk 1**

~~~~text
# API Errors
## Error codes
Helix uses standard HTTP status codes and returns structured error bodies.

| Code | Meaning |
|------|---------|
| 400 | Bad request — malformed JSON or missing required fields |
| 401 | Invalid or expired API key |
| 403 | Insufficient permissions for this resource |
| 404 | Resource not found |
| 422 | Validation error — check request body |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 503 | Service temporarily unavailable |
~~~~

**Chunk 2**

~~~~text
# API Rate Limits
## When you hit the limit
Helix returns **429 with Retry-After header**. The Retry-After header indicates how many seconds to wait before retrying.  
```
HTTP/1.1 429 Too Many Requests
Retry-After: 23
```
~~~~

**Chunk 3**

~~~~text
# API Errors
## Idempotency
Mutating endpoints support an optional `Idempotency-Key` header. Pass any unique string. Helix will return the same response for repeated requests with the same key, allowing safe retries.
~~~~

**Chunk 4**

~~~~text
HX-1189: Getting 401 errors with what should be a valid API key

Jakob Andersen (Customer): My production integration started failing at 3am UTC with 401 unauthorized. Key hasn't been rotated. Nothing changed on our side. We're partly down.

Devon Park (Helix Support): Hi Jakob — looking into this immediately. What's the prefix of the key (just the first 12 chars, don't share the full key)?

Jakob Andersen (Customer): hlx_live_8a3f4...

Devon Park (Helix Support): Found it. That key was deleted at 02:58 UTC by user erin@skylane.com. The deletion is in your audit log. Once a key is deleted it can't be undeleted; you'll need to generate a new one.

Jakob Andersen (Customer): WHAT. That's our production key. Erin had no business deleting that. Can you restore it?

Devon Park (Helix Support): I understand the frustration. We genuinely cannot restore deleted keys — that's a security guarantee, not a tooling limitation. The fastest path back to working: (1) generate a new key in Settings → API Keys , (2) deploy it to your production integration. The integration should be back up within minutes of the new key being installed. Going forward, two things I'd suggest: (1) set up scoped keys so production uses a key that's narrower than full-access — limits blast radius if it happens again. (2) Restrict who can delete API keys via a role policy. Owner/Admin-only is our recommendation.

Jakob Andersen (Customer): New key deployed. Production back up. Will follow up with Erin. Closing this out — thanks for the fast triage.

RESOLUTION Customer's API key returning 401 because it had been deleted by another user in their workspace at 02:58 UTC. Audit log confirmed the deletion. Deleted keys are unrecoverable by design. Resolved by customer generating a new key. Recommended scoped keys and restricting deletion permissions to Admin/Owner only.
~~~~

**Chunk 5**

~~~~text
# API Authentication
## Common authentication errors
- **Invalid or expired API key** — Returned as 401. The key is missing, malformed, or has been deleted.
- **Insufficient permissions for this resource** — Returned as 403. The key is valid but doesn't have the scope to perform this action.
~~~~
