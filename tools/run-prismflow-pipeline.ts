import fs from 'node:fs/promises';
import path from 'node:path';
import { RSSAdapter } from '../vendor/prismflow-agent/src/plugins/builtin/adapters/rss/RSSAdapter.js';
import { GitHubTrendingAdapter } from '../vendor/prismflow-agent/src/plugins/builtin/adapters/github/GitHubTrendingAdapter.js';

async function main() {
const configPath = path.resolve(process.argv[2] || 'runtime/history/runs/2026-W30/run-config.json');
const runConfig = JSON.parse(await fs.readFile(configPath, 'utf8'));
const sourceConfigPath = path.resolve(runConfig.collection.source_catalog || 'config/sources.json');
const sourceConfig = JSON.parse(await fs.readFile(sourceConfigPath, 'utf8'));
const health: any[] = [];
const rssRows: any[] = [];

await Promise.all(sourceConfig.feeds.filter((x: any) => x.enabled).map(async (feed: any) => {
  const adapter = new RSSAdapter(feed.name, feed.category, { rssUrl: feed.url, limit: 100 });
  const started = Date.now();
  try {
    const raw = await adapter.fetch({ rssUrl: feed.url, limit: 100 });
    const rows = adapter.transform(raw, { category: feed.category }).map((row: any) => ({ ...row, source: feed.name, source_role: feed.category }));
    rssRows.push(...rows);
    health.push({ source: feed.name, url: feed.url, adapter: 'RSSAdapter', status: 'success', count: rows.length, duration_ms: Date.now() - started, error: null });
  } catch (error: any) {
    health.push({ source: feed.name, url: feed.url, adapter: 'RSSAdapter', status: 'failed', count: 0, duration_ms: Date.now() - started, error: error.message });
  }
}));

const discoveryRows: any[] = [];
if (sourceConfig.non_rss_discovery.some((x: any) => x.name === 'GitHub Trending' && x.enabled)) {
  const started = Date.now();
  try {
    const adapter = new GitHubTrendingAdapter('GitHub Trending', 'github_trending', { since: 'weekly' });
    const raw = await adapter.fetch({ apiUrl: 'https://github.com/trending', since: 'weekly' });
    const rows = adapter.transform(raw, { category: 'github_trending' });
    discoveryRows.push(...rows);
    health.push({ source: 'GitHub Trending', url: 'https://github.com/trending', adapter: 'GitHubTrendingAdapter', status: 'success', count: rows.length, duration_ms: Date.now() - started, error: null });
  } catch (error: any) {
    health.push({ source: 'GitHub Trending', url: 'https://github.com/trending', adapter: 'GitHubTrendingAdapter', status: 'failed', count: 0, duration_ms: Date.now() - started, error: error.message });
  }
}

const payload = {
  meta: {
    collected_at: new Date().toISOString(),
    pipeline: 'PrismFlowAgent RSSAdapter + GitHubTrendingAdapter',
    upstream: 'justlovemaki/PrismFlowAgent',
    source_catalog: sourceConfigPath,
    source_health: health.sort((a, b) => a.source.localeCompare(b.source)),
  },
  data: { rss: rssRows, discovery: discoveryRows },
};
const output = path.resolve(path.dirname(configPath), 'raw_news.json');
await fs.writeFile(output, JSON.stringify(payload, null, 2), 'utf8');
console.log(JSON.stringify({ output, rss: rssRows.length, discovery: discoveryRows.length, success: health.filter(x => x.status === 'success').length, failed: health.filter(x => x.status === 'failed').length }));
}

main().catch(error => { console.error(error); process.exitCode = 1; });
