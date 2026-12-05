-- Curated, low-cost external market intelligence feeds and immutable signal capture.
BEGIN;

ALTER TABLE public.jarvis_automation_controls
  DROP CONSTRAINT IF EXISTS jarvis_automation_controls_automation_key_check;
ALTER TABLE public.jarvis_automation_controls
  ADD CONSTRAINT jarvis_automation_controls_automation_key_check
  CHECK (automation_key IN (
    'company_research_schedule','email_inbox_monitor','daily_briefing',
    'proactive_monitor','global_lead_research','market_intelligence_watch'
  ));
ALTER TABLE public.jarvis_automation_control_events
  DROP CONSTRAINT IF EXISTS jarvis_automation_control_events_automation_key_check;
ALTER TABLE public.jarvis_automation_control_events
  ADD CONSTRAINT jarvis_automation_control_events_automation_key_check
  CHECK (automation_key IN (
    'company_research_schedule','email_inbox_monitor','daily_briefing',
    'proactive_monitor','global_lead_research','market_intelligence_watch'
  ));

INSERT INTO public.jarvis_automation_controls (automation_key, enabled, note)
VALUES ('market_intelligence_watch', false, 'External market intelligence starts disabled until explicitly enabled')
ON CONFLICT (automation_key) DO NOTHING;

CREATE TABLE IF NOT EXISTS public.market_intelligence_sources (
  source_key text PRIMARY KEY CHECK (source_key ~ '^[a-z0-9_]{3,80}$'),
  display_name text NOT NULL CHECK (length(btrim(display_name)) BETWEEN 1 AND 160),
  feed_url text NOT NULL CHECK (feed_url ~ '^https://'),
  source_kind text NOT NULL CHECK (source_kind IN ('market_news','technology','regulation')),
  topic_tags text[] NOT NULL DEFAULT '{}'::text[],
  enabled boolean NOT NULL DEFAULT true,
  etag text,
  last_modified text,
  last_fetched_at timestamptz,
  last_status text NOT NULL DEFAULT 'never'
    CHECK (last_status IN ('never','ok','not_modified','error')),
  last_error_code text NOT NULL DEFAULT '',
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.market_intelligence_signals (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source_key text NOT NULL REFERENCES public.market_intelligence_sources(source_key),
  source_name text NOT NULL CHECK (length(btrim(source_name)) BETWEEN 1 AND 240),
  source_kind text NOT NULL CHECK (source_kind IN ('market_news','technology','regulation')),
  title text NOT NULL CHECK (length(btrim(title)) BETWEEN 1 AND 500),
  summary text NOT NULL DEFAULT '' CHECK (length(summary) <= 4000),
  source_url text NOT NULL UNIQUE CHECK (
    source_url ~ '^https://[^/@[:space:]]+(/|[?#]|$)'
  ),
  source_domain text NOT NULL CHECK (length(btrim(source_domain)) BETWEEN 1 AND 253),
  topic_tags text[] NOT NULL DEFAULT '{}'::text[],
  published_at timestamptz,
  captured_at timestamptz NOT NULL DEFAULT now(),
  content_hash text NOT NULL CHECK (content_hash ~ '^[a-f0-9]{64}$'),
  status text NOT NULL DEFAULT 'new'
    CHECK (status IN ('new','reviewed','ignored')),
  reviewed_at timestamptz,
  review_note text NOT NULL DEFAULT '' CHECK (length(review_note) <= 1000),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (content_hash)
);

CREATE INDEX IF NOT EXISTS market_intelligence_signals_captured_idx
  ON public.market_intelligence_signals (captured_at DESC);
CREATE INDEX IF NOT EXISTS market_intelligence_signals_published_idx
  ON public.market_intelligence_signals (published_at DESC);
CREATE INDEX IF NOT EXISTS market_intelligence_signals_kind_idx
  ON public.market_intelligence_signals (source_kind, captured_at DESC);
CREATE INDEX IF NOT EXISTS market_intelligence_signals_status_idx
  ON public.market_intelligence_signals (status, captured_at DESC);
CREATE INDEX IF NOT EXISTS market_intelligence_signals_tags_idx
  ON public.market_intelligence_signals USING gin (topic_tags);

CREATE TABLE IF NOT EXISTS public.market_intelligence_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  started_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  status text NOT NULL CHECK (status IN ('running','succeeded','partial','failed')),
  sources_checked integer NOT NULL DEFAULT 0 CHECK (sources_checked >= 0),
  items_seen integer NOT NULL DEFAULT 0 CHECK (items_seen >= 0),
  items_inserted integer NOT NULL DEFAULT 0 CHECK (items_inserted >= 0),
  errors jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(errors) = 'array'),
  trigger text NOT NULL DEFAULT 'scheduled'
    CHECK (trigger IN ('scheduled','manual')),
  created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.market_intelligence_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.market_intelligence_signals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.market_intelligence_runs ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.market_intelligence_sources,
  public.market_intelligence_signals, public.market_intelligence_runs
  FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON TABLE public.market_intelligence_sources,
  public.market_intelligence_signals, public.market_intelligence_runs TO authenticated;
GRANT SELECT, INSERT, UPDATE ON TABLE public.market_intelligence_sources,
  public.market_intelligence_signals TO service_role;
GRANT SELECT, INSERT, UPDATE ON TABLE public.market_intelligence_runs TO service_role;

DROP POLICY IF EXISTS market_intelligence_sources_shared_read ON public.market_intelligence_sources;
CREATE POLICY market_intelligence_sources_shared_read
  ON public.market_intelligence_sources FOR SELECT TO authenticated
  USING ((SELECT auth.uid()) IS NOT NULL);
DROP POLICY IF EXISTS market_intelligence_signals_shared_read ON public.market_intelligence_signals;
CREATE POLICY market_intelligence_signals_shared_read
  ON public.market_intelligence_signals FOR SELECT TO authenticated
  USING ((SELECT auth.uid()) IS NOT NULL);
DROP POLICY IF EXISTS market_intelligence_runs_shared_read ON public.market_intelligence_runs;
CREATE POLICY market_intelligence_runs_shared_read
  ON public.market_intelligence_runs FOR SELECT TO authenticated
  USING ((SELECT auth.uid()) IS NOT NULL);

INSERT INTO public.market_intelligence_sources
  (source_key, display_name, feed_url, source_kind, topic_tags)
VALUES
  ('market_news_global',
   'Global business and software demand',
   'https://news.google.com/rss/search?q=%28small+business+OR+SME+OR+enterprise%29+%28automation+OR+software+OR+AI+OR+workflow%29&hl=en-US&gl=US&ceid=US:en',
   'market_news', ARRAY['market_demand','operations','software_technology']),
  ('market_news_europe',
   'European business and digital market',
   'https://news.google.com/rss/search?q=%28Europe+OR+European+Union%29+%28business+OR+digital+market+OR+automation%29&hl=en&gl=US&ceid=US:en',
   'market_news', ARRAY['market_demand','operations','software_technology']),
  ('market_news_industries',
   'Cross-industry software and SaaS demand',
   'https://news.google.com/rss/search?q=%28healthcare+OR+finance+OR+manufacturing+OR+logistics+OR+construction+OR+education+OR+retail+OR+hospitality+OR+real+estate+OR+legal+OR+agriculture+OR+energy%29+%28software+OR+automation+OR+digital+transformation+OR+AI%29&hl=en-US&gl=US&ceid=US:en',
   'market_news', ARRAY['market_demand','operations','software_technology']),
  ('technology_ai',
   'AI and applied research',
   'https://export.arxiv.org/rss/cs.AI',
   'technology', ARRAY['ai_technology','software_technology']),
  ('technology_ai_products',
   'Emerging AI tools and automation products',
   'https://news.google.com/rss/search?q=%28AI+agent+OR+agentic+AI+OR+open+source+AI+OR+AI+automation+OR+new+AI+tool%29&hl=en-US&gl=US&ceid=US:en',
   'technology', ARRAY['ai_technology','software_technology','market_demand']),
  ('technology_software',
   'Software engineering research',
   'https://export.arxiv.org/rss/cs.SE',
   'technology', ARRAY['software_technology','operations']),
  ('technology_hacker_news',
   'Hacker News technology feed',
   'https://hnrss.org/frontpage',
   'technology', ARRAY['ai_technology','software_technology','market_demand']),
  ('regulation_eu_digital',
   'EU digital, AI and data regulation',
   'https://news.google.com/rss/search?q=site%3Aec.europa.eu+OR+site%3Aeur-lex.europa.eu+OR+site%3Aedpb.europa.eu+%28AI+Act+OR+GDPR+OR+digital+regulation+OR+cybersecurity%29&hl=en&gl=US&ceid=US:en',
   'regulation', ARRAY['regulation','privacy','cybersecurity','legal_compliance']),
  ('regulation_hungary',
   'Hungarian regulation and NAIH',
   'https://news.google.com/rss/search?q=%28Hungary+OR+Hungarian%29+%28NAIH+OR+data+protection+OR+AI+regulation+OR+cybersecurity+law%29&hl=en&gl=HU&ceid=HU:en',
   'regulation', ARRAY['regulation','privacy','cybersecurity','legal_compliance']),
  ('regulation_eu_ai',
   'EU AI Act implementation and guidance',
   'https://news.google.com/rss/search?q=%28EU+AI+Act+OR+European+AI+Office+OR+AI+Act+compliance%29&hl=en&gl=US&ceid=US:en',
   'regulation', ARRAY['regulation','ai_technology','legal_compliance']),
  ('regulation_sectoral',
   'Cross-industry EU and Hungarian regulation',
   'https://news.google.com/rss/search?q=%28EU+OR+Hungary+OR+European+Union%29+%28financial+regulation+OR+healthcare+regulation+OR+cybersecurity+OR+environmental+law+OR+digital+markets%29&hl=en&gl=US&ceid=US:en',
   'regulation', ARRAY['regulation','privacy','cybersecurity','legal_compliance'])
ON CONFLICT (source_key) DO UPDATE SET
  display_name = EXCLUDED.display_name,
  feed_url = EXCLUDED.feed_url,
  source_kind = EXCLUDED.source_kind,
  topic_tags = EXCLUDED.topic_tags,
  updated_at = now();

COMMENT ON TABLE public.market_intelligence_signals IS
  'Deduplicated, source-linked public RSS items. These are leads for analysis, not verified market facts.';
COMMENT ON TABLE public.market_intelligence_runs IS
  'Operational history for the scheduled, read-only external market intelligence collector.';

COMMIT;
