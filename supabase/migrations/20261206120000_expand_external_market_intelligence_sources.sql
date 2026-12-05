-- Expand the initial public feed catalog across vertical SaaS markets and sectoral regulation.
BEGIN;

INSERT INTO public.market_intelligence_sources
  (source_key, display_name, feed_url, source_kind, topic_tags)
VALUES
  ('market_news_industries',
   'Cross-industry software and SaaS demand',
   'https://news.google.com/rss/search?q=%28healthcare+OR+finance+OR+manufacturing+OR+logistics+OR+construction+OR+education+OR+retail+OR+hospitality+OR+real+estate+OR+legal+OR+agriculture+OR+energy%29+%28software+OR+automation+OR+digital+transformation+OR+AI%29&hl=en-US&gl=US&ceid=US:en',
   'market_news', ARRAY['market_demand','operations','software_technology']),
  ('technology_ai_products',
   'Emerging AI tools and automation products',
   'https://news.google.com/rss/search?q=%28AI+agent+OR+agentic+AI+OR+open+source+AI+OR+AI+automation+OR+new+AI+tool%29&hl=en-US&gl=US&ceid=US:en',
   'technology', ARRAY['ai_technology','software_technology','market_demand']),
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

COMMIT;
