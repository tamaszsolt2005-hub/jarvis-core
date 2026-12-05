-- Prefer Hungarian-language search results for the Hungary-specific regulation feed.
BEGIN;

UPDATE public.market_intelligence_sources
SET feed_url = 'https://news.google.com/rss/search?q=%28Hungary+OR+Hungarian+OR+adatv%C3%A9delem+OR+NAIH%29+%28NAIH+OR+data+protection+OR+AI+regulation+OR+cybersecurity+law+OR+adatv%C3%A9delmi+hat%C3%B3s%C3%A1g%29&hl=hu&gl=HU&ceid=HU:hu',
    updated_at = now()
WHERE source_key = 'regulation_hungary';

COMMIT;
