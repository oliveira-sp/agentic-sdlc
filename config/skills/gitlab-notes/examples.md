# GitLab note examples

These are hypothetical rewrites. Each After uses only facts in its Before;
adapt the style, never invent facts.

## Status

### Short

**Before:**
> I updated the CSV validator and spent time running tests. It now checks for a
> missing header and returns `Header row missing.` The unit test passes locally;
> I haven't tested the browser flow. Please let me know if you have questions.

**After:**
> CSV imports now reject missing headers before parsing and return
> `Header row missing.` The unit test passes locally; the browser flow is
> untested.

### Fuller

**Before:**
> ## Work completed
>
> This week I worked on CSV import validation, reviewed the diff, ran the unit
> suite, and updated the ticket. I want to make sure everyone is aligned.
>
> ## Details
>
> A pre-parse check rejects a missing header and returns `Header row missing.`
> The unit test passed locally. The browser flow is not tested yet.

**After:**
> CSV import validation now rejects a missing header before parsing and returns
> `Header row missing.`
>
> - **Verified:** The missing-header unit test passes locally.
> - **Not verified:** Browser flow.
> - **Next:** Verify the browser flow.

## Decision

### Short

**Before:**
> We ended up choosing 25 MB rather than the 100 MB in the issue description.
> Larger uploads time out behind the proxy; this is just to record where we
> landed.

**After:**
> **Decision:** Cap uploads at 25 MB; larger files time out behind the proxy.
> This supersedes the 100 MB limit in the issue description.

### Fuller

**Before:**
> We considered keeping the 100 MB limit and raising the proxy timeout, but
> that would affect other routes, so we chose the smaller cap as the immediate
> fix. This closes the earlier proposal in #41; we can revisit larger uploads
> when proxy config changes.

**After:**
> **Decision:** Cap uploads at 25 MB, superseding the proposal in #41. Raising
> the proxy timeout would affect other routes, so revisit larger uploads when
> proxy config changes.

## Ask

### Short

**Before:**
> Payment unit and integration tests run in one CI job that takes about 18
> minutes. I looked at options: splitting into separate jobs or retrying the
> flaky integration tests, which I haven't tried. Would it be okay to split
> them? @marta, what do you think?

**After:**
> **Need from you:** @marta, should I split payment integration tests into a
> separate CI job? The combined job takes about 18 minutes. A retry-only
> approach is another option, but I haven't tried it.

### Fuller (proposal seeking sign-off)

**Before:**
> Payment CI runs unit and integration tests together, so feedback takes about
> 18 minutes. I propose splitting the integration tests into a separate job;
> retrying flaky tests is another option, but I haven't tried it. I need backend
> lead agreement before changing pipeline config. @marta, what do you think?

**After:**
> Proposal: split payment integration tests into a separate job; the combined
> job takes about 18 minutes. Retry-only is another option, but I haven't tried
> it.
>
> - **Need from you:** @marta, approve the split or suggest another option
>   before I change pipeline config.

## Findings

### Short

**Before:**
> I checked the gateway and app logs. `POST /api/export` returned intermittent
> 502s; the gateway timed out at 30s while the handler was still running at
> 35s. `client.ts:42` sets `30000ms`; I don't know whether that value is
> intentional.

**After:**
> Intermittent 502s on `POST /api/export` coincide with the gateway's 30s
> timeout while the handler is still running at 35s. `client.ts:42` sets
> `30000ms`; whether that timeout is intentional remains unconfirmed.

### Fuller (process log to conclusions)

**Before:**
> First I ran export tests and saw intermittent 502s on `/api/export` in
> v1.4.2. Then I checked the gateway logs and found an upstream timeout after
> 30s for `POST /api/export`. Next I looked at the app logs; the handler was
> still running at 35s. I opened `client.ts:42` and found `30000ms`. I couldn't
> reproduce the issue on v1.4.3. I'm not sure whether the timeout is intended.

**After:**
> Intermittent 502s on `/api/export` in v1.4.2 are consistent with the gateway's
> 30s timeout while the handler is still running at 35s.
>
> - `client.ts:42` sets the timeout to `30000ms`.
> - **Not verified:** I couldn't reproduce the issue on v1.4.3; whether the
>   timeout is intentional remains unconfirmed.

## Handoff

### Short

**Before:**
> I made partial progress on the export 502 issue on `fix/export-timeout`
> (!88). `client.ts:42` sets `30000ms`; I haven't checked v1.4.3 or confirmed
> whether the value is intended. Reproduce on v1.4.3 with the same payload.

**After:**
> Export 502 handoff on `fix/export-timeout` (!88): `client.ts:42` sets
> `30000ms` (verified); v1.4.3 and the intended value remain unverified.
> **Next:** Reproduce on v1.4.3 with the same payload.

### Fuller

**Before:**
> I reproduced the export 502 locally on v1.4.2 and confirmed
> `client.ts:42` sets `30000ms`. I haven't tested v1.4.3 or asked backend owners
> whether 30s is intended; don't assume it's a bug. Remaining work: confirm the
> intended timeout, test v1.4.3, then adjust it or make it configurable. Changing
> it without confirmation could hide gateway failures. First reproduce on
> v1.4.3 with the same payload.

**After:**
> Handoff for the export 502 investigation; cause is not confirmed.
>
> - **Verified:** Reproduced locally on v1.4.2; `client.ts:42` sets `30000ms`.
> - **Not verified:** Whether v1.4.3 reproduces it or whether 30s is intended.
> - **Remaining:** Confirm the intended timeout with backend owners, test on
>   v1.4.3, then adjust it or make it configurable; changing it without
>   confirmation could hide gateway failures.
> - **Next:** Reproduce on v1.4.3 with the same payload.

## Lightweight replies and review comments

These examples are not five-type spines; respond directly to the point.

### Review question

**Before:**
> I can't find a timeout in controller startup and don't know if one is
> handled elsewhere. Could a missing controller response leave startup waiting
> indefinitely?

**After:**
> What happens if the controller doesn't respond? I don't see a timeout in the
> startup path; could startup wait indefinitely, or is that handled elsewhere?

### Evidence-based pushback

**Before:**
> Reviewer: "Let's cache the permission map in a module-level global so we
> don't recompute it on every request."
> Author: "Great point, thanks for raising this! You're right — I'll switch to
> a module-level global cache."
> Facts in the thread and `auth_spec.rb`: the map depends on the current user's
> roles; a module-level global could leak state across requests; the same
> pattern caused test pollution in `auth_spec.rb` last quarter; request-scoped
> memoization avoids recomputing within a request without sharing users' state.

**After:**
> I'd avoid a module-level global: the map depends on the current user's roles,
> so it could leak state across requests. We saw the same pattern pollute
> `auth_spec.rb` last quarter. Request-scoped memoization avoids recomputing
> within a request without sharing state between users. Does that address the
> recomputation cost you're targeting?
