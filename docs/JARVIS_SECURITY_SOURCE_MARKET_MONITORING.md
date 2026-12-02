# JARVIS Security, Evidence Reliability and Market Monitoring

This change set adds three read-only workspaces on top of the existing JARVIS
confidence/decision-learning branch.

## 1. Security & Reliability Center

- Admin-only route guarded by verified Supabase Auth and the
  `system.diagnostics` permission.
- Shows configuration presence only; secret values and tokens are never rendered.
- Reads the current research-worker state and derives operational alerts.
- Reads the automation-control state without changing any switch.
- Calls `verify_logs_audit_chain()` to verify the append-only audit hash chain.
- Displays the trusted server-side RBAC permission matrix.
- Does not pause/start workers, change roles, edit configuration, or write business data.

The existing System Control page remains the place for explicitly approved
operational controls. The new Security Center is a separate read-only oversight
view and does not replace the independently authenticated Audit Log page.

## 2. Source Reliability & Freshness

- Reads the existing `intelligence_evidence` index through the caller's
  authenticated Supabase client.
- Uses the existing transparent metadata scoring model: provenance,
  excerpt completeness and observed-date freshness.
- Aggregates quality metadata by source domain and exposes undated,
  older-than-90-day and contradicting evidence.
- Does not claim that a high metadata score proves factual truth.
- Does not create publisher reputation scores, modify confidence values,
  or retrain any model.
- Bounded to the latest 5,000 indexed evidence records.

## 3. Market Change Monitoring

- Compares immutable company research snapshots by lead and content hash.
- Highlights changed dossier fields between the latest two versions.
- Surfaces market patterns created in the last 30 days and recorded human
  review decisions.
- Flags company dossiers older than 90 days or without a usable research date.
- Bounded to 2,000 snapshots and 500 market patterns/review events per read.
- Read-only: it does not enqueue refresh jobs, start a worker, send alerts or
  write to business tables.

### Important scope boundary

This first release detects changes already captured in JARVIS research
snapshots and market-pattern records. It does not yet connect a separate
external news/market feed, continuously crawl competitors, or start automatic
research refreshes. Those capabilities require a separately approved source
strategy, rate limits, budget policy and scheduler activation.

## Release and safety boundary

- All new pages use existing schema objects; no new migration is required.
- Existing migrations in the repository are not applied to production.
- No production database writes, worker starts, scheduled automation changes,
  outbound emails or hosting deployments are performed.
- The Security Center and the two intelligence pages are read-only.
