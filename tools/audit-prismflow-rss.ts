import fs from 'node:fs/promises';
import { RSSAdapter } from '../vendor/prismflow-agent/src/plugins/builtin/adapters/rss/RSSAdapter.js';

const known: Record<string, string[]> = {
  'OpenAI News': ['https://openai.com/news/rss.xml'],
  'Anthropic News': ['https://www.anthropic.com/rss.xml'],
  'Anthropic Engineering': ['https://www.anthropic.com/rss.xml'],
  'Google AI Blog': ['https://blog.google/technology/ai/rss/'],
  'Microsoft AI': ['https://blogs.microsoft.com/feed/'],
  'GitHub Changelog': ['https://github.blog/changelog/feed/'],
  'Hugging Face': ['https://huggingface.co/blog/feed.xml'],
  'Android Developers': ['https://android-developers.googleblog.com/feeds/posts/default'],
  'TechCrunch AI': ['https://techcrunch.com/category/artificial-intelligence/feed/'],
  'VentureBeat AI': ['https://venturebeat.com/category/ai/feed/'],
  'Latent.Space': ['https://www.latent.space/feed'],
  'Simon Willison': ['https://simonwillison.net/atom/everything/'],
  'Import AI': ['https://importai.substack.com/feed'],
  'Stratechery': ['https://stratechery.com/feed/'],
  'SemiAnalysis': ['https://www.semianalysis.com/feed'],
  'Analytics India Magazine': ['https://analyticsindiamag.com/feed/'],
  '量子位': ['https://www.qbitai.com/feed'],
  'SegmentFault': ['https://segmentfault.com/feeds'],
  '开源中国': ['https://www.oschina.net/news/rss'],
};

function feedLinks(pageUrl: string, sourceHtml: string): string[] {
  const tags = sourceHtml.match(/<link\b[^>]*>/gi) || [];
  const links: string[] = [];
  for (const tag of tags) {
    if (!/(application\/(rss|atom)\+xml|alternate)/i.test(tag)) continue;
    const match = tag.match(/href=["']([^"']+)["']/i);
    if (!match) continue;
    try { links.push(new URL(match[1], pageUrl).toString()); } catch {}
  }
  return links;
}

async function discover(source: any): Promise<string[]> {
  const found = [...(known[source.name] || [])];
  try {
    const response = await fetch(source.url, {
      headers: {'User-Agent':'Mozilla/5.0 Chrome/138 Safari/537.36','Accept':'text/html,application/xhtml+xml'}
    });
    if (response.ok) found.push(...feedLinks(response.url, await response.text()));
  } catch {}
  if (source.rss) {
    const base = source.url.replace(/\/+$/, '');
    found.push(`${base}/feed`, `${base}/feed/`, `${base}/rss`, `${base}/rss.xml`, `${base}/feed.xml`, `${base}/atom.xml`);
  }
  return [...new Set(found)];
}

async function inspect(source: any) {
  const candidates = await discover(source);
  const errors: any[] = [];
  for (const url of candidates) {
    const adapter = new RSSAdapter(source.name, source.type, {rssUrl:url, limit:20});
    try {
      const raw = await adapter.fetch({rssUrl:url, limit:20});
      const rows = adapter.transform(raw, {category:source.type});
      if (rows.length > 0 && rows.some((x:any)=>x.title && x.url)) {
        return {name:source.name,type:source.type,status:'success',feed_url:url,count:rows.length,latest:rows[0]?.published_date,candidates_tested:errors.length+1};
      }
      errors.push({url,error:'empty feed'});
    } catch (error:any) {
      errors.push({url,error:String(error.message || error).slice(0,160)});
    }
  }
  return {name:source.name,type:source.type,status:'failed',candidates_tested:candidates.length,errors:errors.slice(0,4)};
}

async function main() {
  const catalog=JSON.parse(await fs.readFile(process.argv[2] || 'config/source-catalog.v1.json','utf8'));
  const rows:any[]=[];
  const batchSize=8;
  for (let i=0;i<catalog.sources.length;i+=batchSize) {
    rows.push(...await Promise.all(catalog.sources.slice(i,i+batchSize).map(inspect)));
  }
  const success=rows.filter(x=>x.status==='success');
  const analysisNames=new Set(catalog.sources.slice(10).map((x:any)=>x.name));
  console.log(JSON.stringify({
    summary:{total:rows.length,success:success.length,failed:rows.length-success.length,analysis_success:success.filter(x=>analysisNames.has(x.name)).length},
    sources:rows
  },null,2));
}

main().catch(error=>{console.error(error);process.exitCode=1});
