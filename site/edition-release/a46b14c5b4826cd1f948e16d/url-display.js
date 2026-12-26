/** Display only. Never fetch external URLs or rewrite stored citations. */
export const isRawUrlText = s => /^https?:\/\/\S+$/i.test(String(s || '').trim());
const decode = s => { try { return decodeURIComponent(s) } catch { return s } };
const clean = s => decode(s).replace(/[_-]+/g, ' ').replace(/\s+/g, ' ').trim();
const upper = s => s.replace(/^[a-z]/, c => c.toUpperCase());
export function formatUrlMeta(raw, depth = 0) {
  let u;
  const fallback = {title:'External source',host:'',shortLabel:'External source',pathHint:'',isArchive:false};
  try { u = new URL(raw) } catch { return fallback }
  if (!/^https?:$/.test(u.protocol)) return fallback;
  const host = u.hostname.replace(/^www\./i,''), path = u.pathname;
  const parts = path.split('/').filter(Boolean), leaf = parts.at(-1) || '';
  let title = host, shortLabel = host, isArchive = false;
  const archive = path.match(/^\/web\/(\d{4})\d*[^/]*\/(https?:\/\/.+)$/i);
  const post = path.match(/^\/(q|questions|a|answers)\/(\d+)(?:\/([^/]+))?/);
  if (host === 'web.archive.org' && archive && depth < 3) {
    const inner = formatUrlMeta(archive[2]+u.search+u.hash, depth+1);
    title = inner.title+' (Archived '+archive[1]+')';
    shortLabel = host+' · '+inner.host; isArchive = true;
  } else if (host.endsWith('.wikipedia.org') && path.startsWith('/wiki/')) {
    const slug = decode(path.slice(6)).replaceAll('_',' ');
    title = 'Wikipedia: '+slug+(u.hash?' — '+decode(u.hash.slice(1)).replaceAll('_',' '):'');
    shortLabel = 'Wikipedia · '+slug;
  } else if (post && ['math.stackexchange.com','mathoverflow.net'].includes(host)) {
    const name = host === 'mathoverflow.net' ? 'MathOverflow' : 'Math StackExchange';
    const type = post[1][0]==='a'?'Answer':'Question';
    const slug = post[3] && !/^\d+$/.test(post[3]) && clean(post[3]);
    title = name+(slug && host==='mathoverflow.net'?': ':' · ')+(slug?upper(slug):type+' #'+post[2]);
    shortLabel = host+' · '+post[1][0]+'/'+post[2];
  } else if (host==='github.com' && parts.length>=2) {
    const repo = parts.slice(0,2).join('/');
    title = repo+' ('+(parts.length>2?clean(parts.slice(2).join(' ')):'GitHub')+')';
    shortLabel = host+'/'+repo;
  } else if (/\.pdf$/i.test(leaf)) {
    const stem = decode(leaf.slice(0,-4));
    title = upper(stem.includes('_') ? stem.replace(/_+/g,' ') : clean(stem))+' (PDF)';
    shortLabel = host+' · PDF';
  } else if (/^(?:(?:web|blog)\.)?evanchen\.cc$/.test(host)) {
    title = 'Evan Chen · '+(upper(clean(leaf))||'Home');
  } else if (['artofproblemsolving.com','aops.com'].includes(host)) {
    title = 'AoPS · '+(clean(leaf)||'Community'); shortLabel='AoPS';
  } else if (leaf.length>=2 && !/^index\.html?$/i.test(leaf)) {
    title = upper(clean(leaf))+' · '+host;
  }
  return {title,shortLabel,host,pathHint:clean(leaf),isArchive};
}
export function displaySource(e={}) {
  const href = e.url || (isRawUrlText(e.title)?e.title:'');
  const m = formatUrlMeta(href);
  return {title:e.title && !isRawUrlText(e.title)?e.title:m.title,
    host:m.host,shortBadge:m.shortLabel,href,isDead:e.accessKind==='dead_in_source'};
}
export function sourceExcerpt(text,entry) {
  const norm = v => String(v||'').replace(/\s+/g,' ').trim();
  const t = norm(text);
  if (!t || t===norm(entry.url) || t===norm(entry.title)) return '';
  return t.replace(/https?:\/\/[^\s<>]+/g, s=>formatUrlMeta(s).shortLabel);
}
export function formatProse(root) {
  for(const a of root.querySelectorAll('a[href^="http"]')) {
    const url = a.getAttribute('href');
    if (!isRawUrlText(a.textContent) || a.closest('code,pre,math') && !a.classList.contains('uri')) continue;
    const m = formatUrlMeta(url);
    if(!m.host || ['127.0.0.1','localhost'].includes(m.host)) continue;
    a.target='_blank'; a.rel='noopener noreferrer'; a.title=url;
    a.setAttribute('aria-label',m.title+' ('+m.host+', opens in new tab)');
    a.classList.add('nr-uri-chip');
    const span=document.createElement('span'); span.className='nr-uri-label';
    span.textContent=m.shortLabel; a.replaceChildren(span);
  }
}