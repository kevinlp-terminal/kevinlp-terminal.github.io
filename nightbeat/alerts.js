// Official Notify NYC messages: straight from the city's feed when the browser is allowed to, otherwise the copy saved by GitHub.
const FEED = 'https://feeds.everbridge.net/feeds/453003085617722/rss/rss.xml';
// refreshed about every 30 minutes by GitHub, on its own branch
const SAVED = 'https://raw.githubusercontent.com/kevinlp-terminal/kevinlp-terminal.github.io/nightbeat-data/alerts.json';
let direct = true;
function parseFeed(xml) {
  const doc = new DOMParser().parseFromString(xml, 'text/xml');
  if (doc.querySelector('parsererror') || !doc.querySelector('channel')) throw Error('feed');
  const get = (n, t) => n.querySelector(t)?.textContent.trim() || '';
  return [...doc.querySelectorAll('item')].map(n => {
    const title = get(n, 'title').replace(/^Notify NYC\s*-?\s*/, ''), tag = title.match(/\(([^()]*)\)\s*$/);
    return { title, text: get(n, 'description').split(/\s*To view this message in American Sign Language/)[0], time: new Date(get(n, 'pubDate')).toISOString(),
      lang: (get(n, 'author').match(/\[(.+?)\]/) || [0, 'English'])[1], boros: ['MN', 'BX', 'BK', 'QN', 'SI'].filter(b => tag && RegExp('\\b' + b + '\\b').test(tag[1])) };
  });
}
async function loadAlerts() {
  let out = null;
  if (direct) try {
    const r = await fetch(FEED, { cache: 'no-store' });
    if (!r.ok) throw Error('feed');
    out = { updated: new Date().toISOString(), items: parseFeed(await r.text()) };
  } catch (e) { direct = false; }
  if (!out) try {
    const r = await fetch(SAVED, { cache: 'no-cache' });
    if (!r.ok) throw Error('saved');
    out = await r.json();
  } catch (e) {}
  if (!out) { const r = await fetch('data/alerts.json', { cache: 'no-cache' }); if (!r.ok) throw Error('alerts'); out = await r.json(); }
  out.items = out.items.filter(x => Date.now() - Date.parse(x.time) < 3 * 864e5).sort((a, b) => b.time.localeCompare(a.time));
  return out;
}
