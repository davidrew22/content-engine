"""Read public product metadata and derive search terms without sending the URL to search providers."""
import http.client
import ipaddress
import json
import re
import socket
import time
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlsplit, urlunsplit


class UnsafeAddress(ValueError):
    """Invalid destinations must never fall through to manual topic search."""


def address(raw):
    raw = raw.strip()
    if '://' not in raw:
        raw = 'https://' + raw
    p = urlsplit(raw)
    if (p.scheme not in ('http', 'https') or not p.hostname or p.username is not None
            or p.port not in (None, 443 if p.scheme == 'https' else 80)
            or '\\' in raw or '%' in p.hostname or len(raw) > 1800 or re.search(r'[\x00-\x20\x7f]', raw)):
        raise UnsafeAddress('Use a public HTTP or HTTPS app URL.')
    try:
        host = p.hostname.encode('idna').decode('ascii').lower().rstrip('.')
    except UnicodeError as exc:
        raise UnsafeAddress('Use a public domain name.') from exc
    labels = host.split('.')
    if (len(host) > 253 or len(labels) < 2 or labels[-1] in ('local', 'localhost', 'internal', 'lan', 'home')
            or any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x) for x in labels)):
        raise UnsafeAddress('Use a public domain name.')
    if re.fullmatch(r'[\d.]+', host):
        try:
            direct = ipaddress.ip_address(host)
        except ValueError as exc:
            raise UnsafeAddress('Use a public domain name.') from exc
        check_public(direct)
    return urlunsplit((p.scheme, host, quote(p.path or '/', safe='/%:@-._~!$&()*+,;='),
                       quote(p.query, safe='%=&+/?;:,'), ''))


def check_public(ip):
    if (not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local
            or (ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo
                or ip in ipaddress.ip_network('64:ff9b::/96') or ip in ipaddress.ip_network('64:ff9b:1::/48')))):
        raise UnsafeAddress('Local and private network URLs are blocked.')


def public_ip(host):
    addresses = [ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    if not addresses:
        raise UnsafeAddress('No public destination found.')
    for ip in addresses:
        check_public(ip)
    return str(sorted(addresses, key=lambda x: x.version)[0])


def page(url):
    deadline = time.monotonic() + 25
    for _ in range(5):
        p = urlsplit(address(url))
        ip = public_ip(p.hostname)
        conn = (http.client.HTTPSConnection if p.scheme == 'https' else http.client.HTTPConnection)(p.hostname, timeout=9)
        # Validate every redirect and pin the validated IP. TLS checks the original hostname.
        conn._create_connection = lambda dst, timeout, *args: socket.create_connection((ip, dst[1]), timeout)
        try:
            conn.request('GET', p.path + ('?' + p.query if p.query else ''), headers={
                'User-Agent': 'FormatScout/1.0', 'Accept': 'text/html', 'Accept-Language': 'en-US,en;q=0.7'})
            r = conn.getresponse()
            if r.status in (301, 302, 303, 307, 308) and r.getheader('Location'):
                url = urljoin(p.geturl(), r.getheader('Location'))
                continue
            if r.status != 200 or 'html' not in r.getheader('Content-Type', '').lower():
                raise OSError('Could not read a public HTML page.')
            chunks = bytearray()
            while len(chunks) < 800000:
                if time.monotonic() > deadline:
                    raise TimeoutError()
                chunk = r.read1(min(65536, 800000-len(chunks)))
                if not chunk:
                    break
                chunks.extend(chunk)
            return chunks.decode('utf-8', 'replace')
        finally:
            conn.close()
    raise ValueError('Too many redirects.')


class Meta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.data = {}
        self.field = ''
        self.schema = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('title', 'h1', 'p'):
            self.field = tag
        if tag == 'script':
            self.schema = (a.get('type') or '').lower() == 'application/ld+json'
        if tag == 'meta':
            key = (a.get('name') or a.get('property') or '').lower()
            if key in ('description', 'og:description', 'og:title', 'og:site_name', 'twitter:title', 'twitter:description'):
                self.data[key] = (a.get('content') or '')[:1200]

    def handle_endtag(self, tag):
        if tag == self.field:
            self.field = ''
        if tag == 'script':
            self.schema = False

    def handle_data(self, s):
        if self.schema:
            try:
                raw = json.loads(s)
            except (ValueError, RecursionError):
                return
            records = raw if isinstance(raw, list) else [raw]
            if isinstance(raw, dict) and isinstance(raw.get('@graph'), list):
                records = raw['@graph']
            for entry in records:
                if isinstance(entry, dict) and entry.get('@type') in ('SoftwareApplication', 'MobileApplication', 'WebApplication', 'VideoGame'):
                    for key in ('name', 'description', 'applicationCategory', 'genre'):
                        if isinstance(entry.get(key), str):
                            self.data.setdefault('app:' + key, entry[key][:1200])
        elif self.field:
            self.data[self.field] = (self.data.get(self.field, '') + ' ' + s).strip()[:1000]


# Direct competitors, audience intent and an adjacent format. Specific intent precedes
# broad labels so that educational games and recipe videos don't swamp niche searches.
TOPICS = [
    ('spells', r'wizard game|invent.{0,25}spells|spellcasting|fantasy duels', ['browser games', 'daily game challenge', 'wizard game']),
    ('language', r'language learning|learn (?:a |new |a new )?(?:language|spanish|french|japanese|german|english|korean|chinese|italian)|vocabulary practice', ['language learning apps', 'speaking challenge', 'vocabulary tips']),
    ('food', r'recipes?|cook(?:ing)?|meal plan(?:ner|ning)?', ['recipe apps', 'what to cook with leftovers', 'meal prep challenge']),
    ('study', r'study(?:ing)?|flash ?cards?|homework|exam prep|student productivity|class notes', ['study apps', 'study hacks', 'student productivity']),
    ('budget', r'budget(?:s|ing)?|personal finance|save money|spending tracker|expense tracker', ['budgeting apps', 'money saving hacks', 'expense tracker']),
    ('fitness', r'workouts?|gym|fitness|running coach|run tracker|strength training|exercise', ['fitness apps', 'workout challenge', 'gym progress']),
    ('sleep', r'sleep|meditation|mindfulness|wind down', ['sleep apps', 'bedtime routine', 'guided meditation']),
    ('travel', r'itinerar(?:ies|y)|travel|trips?|flights?|hotel search', ['travel planning apps', 'weekend itinerary', 'travel hacks']),
    ('habit', r'habit(?:s| tracker)?|daily routine|streak tracker', ['habit tracker', 'daily routine apps', '30 day challenge']),
    ('video', r'video edit\w*|short.form video|content creat\w*|captions|edit videos', ['video editing apps', 'content creator tools', 'editing tutorial']),
    ('photo', r'photo edit\w*|edit photos|retouch\w*|image enhance\w*|camera filters?', ['photo editing apps', 'photo before and after', 'phone photography']),
    ('design', r'graphic design|design tools?|logo maker|design templates?|poster maker|design app', ['design apps', 'poster design', 'design makeover']),
    ('career', r'r[ée]sum[ée]s?|job search|cover letters?|job applications?', ['resume builder', 'resume makeover', 'job search tips']),
    ('code', r'coding|developer tools?|programming|write code|code editor|software development', ['developer tools', 'coding workflow', 'coding tips']),
    ('writing', r'writing assistant|grammar|copywriting|email assistant|write better|rewrite', ['writing apps', 'writing tips', 'email makeover']),
    ('reading', r'audiobooks?|e.books?|book track\w*|reading list|read books', ['reading apps', 'book recommendations', 'reading challenge']),
    ('productivity', r'productivity|to.do list|note[ -]taking|task(?:s| management)?|calendar|organize (?:your|my) day', ['productivity apps', 'organize my day', 'workflow tips']),
    ('music', r'playlists?|stream music|listen to music', ['music discovery apps', 'playlist challenge', 'music recommendations']),
    ('shopping', r'coupons?|shopping|price comparison|cashback', ['shopping apps', 'budget finds', 'price comparison']),
    ('social', r'social network|meet people|make friends|find friends', ['social apps', 'finding friends', 'community apps']),
    ('business', r'crm|sales pipeline|lead management|sales follow.up', ['CRM tools', 'sales workflow', 'small business tips']),
    ('puzzle', r'wordle|puzzles?|trivia|brain teasers?', ['daily puzzle games', 'guess the answer', 'browser games']),
    ('games', r'games?|multiplayer|gaming|gameapplication', ['browser games', 'indie game demo', 'gaming challenge']),
]


def category_for(text):
    return next((key for key, pat, _ in TOPICS if re.search(r'\b(?:' + pat + r')\b', text, re.I)), 'other')


def clean(text):
    return ' '.join(text.replace('\u200e', '').replace('\u200f', '').split())


def simple_action(desc):
    """Retain short, concrete tasks from unusual products, e.g. 'identify local birds'."""
    match = re.match(
        r'(identify|scan|track|organize|find|build|plan|make|translate|convert|compare|'
        r'create|edit|record|design|locate|sort|clean|grow|name|explore|learn|train|'
        r'publish|practice|manage|measure|predict|book|schedule|discover|search for|recognize)\s+'
        r"([\w '\u2019-]+)", desc, re.I)
    if not match:
        return ''
    obj = re.split(r'\s+(?:with|using|and|from|on|for|in|by|to)\s+', match[2], maxsplit=1,
                   flags=re.I)[0].strip()
    if not obj or len(obj.split()) > 6 or len(obj) > 45:
        return ''
    obj = re.sub(r'^your\b', 'my', obj, flags=re.I)
    return f'{match[1].lower()} {obj}'


def describe(url, topic='', html=None):
    url = address(url)
    parser = Meta()
    queries = list(dict.fromkeys(clean(q).lstrip('-').strip()[:70] for q in topic.split(',')))
    queries = [q for q in queries if q][:3]
    try:
        parser.feed(page(url) if html is None else html)
    except (OSError, http.client.HTTPException) as exc:
        if not queries:
            raise ValueError('Could not read this page. Add a search topic to continue.') from exc
    d = parser.data
    title = clean(d.get('app:name') or d.get('og:title') or d.get('twitter:title') or
                  d.get('title') or d.get('h1') or d.get('og:site_name') or urlsplit(url).hostname)
    if re.match(r'just a moment|checking your browser|access denied|attention required|'
                r'please enable javascript|security check|403 forbidden|verify you are human', title, re.I):
        if not queries:
            raise ValueError('The site requires a browser. Add search topics in Scan settings.')
        title = urlsplit(url).hostname
        d = {}
    title = re.sub(r'\s*(?:[-–—|]\s*)?(?:on the app store|apps? on google play|app store)$', '', title, flags=re.I) or title
    name = re.split(r'\s+[–—-]\s+|[|™]|:\s+', title)[0].strip()[:58] or urlsplit(url).hostname
    desc = clean(d.get('app:description') or d.get('description') or d.get('og:description') or
                 d.get('twitter:description') or d.get('p', ''))[:350]
    text = clean(' '.join((title, d.get('title', ''), desc, d.get('h1', ''), d.get('app:genre', ''),
                           d.get('app:applicationCategory', '')))).lower()
    category = category_for(text)
    if category == 'other' and queries:
        category = category_for(' '.join(queries))
    if not queries:
        queries = next((phrases.copy() for key, _, phrases in TOPICS if key == category), [])
    if not queries:
        # Extract human-readable topic words only. Never include the URL query string.
        words = re.findall(r'[^\W\d_]{3,}', text)
        skip = set(('this that your best free with tools from have will what into they their help about apps make '
                    'users home find sign welcome online every using store download google apple android iphone the '
                    'app and for you our get all use more web can now start access today one are that new easy just '
                    'with com platform site page browser javascript please enable available instantly easily').split())
        terms = [w for w, _ in Counter(w for w in words if w not in skip and w not in name.lower().split()).most_common(3)]
        if not terms:
            raise ValueError('This site has too little public information. Add search topics in Scan settings.')
        queries = [' '.join(terms[:2]) + ' apps', ' '.join(terms) + ' tips', name + ' alternatives']
    return dict(name=name, description=desc, category=category, action=simple_action(desc),
                queries=list(dict.fromkeys(q.lstrip('-')[:70] for q in queries)))
