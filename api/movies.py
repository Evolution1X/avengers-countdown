# api/movies.py — single Python serverless function for Vercel.
# GET /api/movies           -> catalog + backdrops
# GET /api/movies?id=<id>   -> movie + countdown + cast
# GET /api/movies?debug=1   -> diagnostics

from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, urlopen
from datetime import datetime, timezone
import json
import os
import time

MOVIES = [
    # ── Upcoming / post-Doomsday ────────────────────────────────
    {
        'id': 'doomsday', 'section': 'upcoming',
        'title': 'Avengers: Doomsday',
        'bannerTitle': 'AVENGERS', 'bannerSub': 'DOOMSDAY',
        'subtitle': 'The Multiverse Saga Collides',
        'releaseDate': '2026-12-18T00:00:00.000Z',
        'badgeText': 'DEC 2026',
        'quote': 'Put aside your petty squabbles. The time has come.',
        'quoteBy': 'Thor',
        'tmdbId': 1003596, 'logoClass': '',
        'theme': ['#1a2a1f', '#0b130d', '#3a6b35'],
    },
    {
        'id': 'secret-wars', 'section': 'upcoming',
        'title': 'Avengers: Secret Wars',
        'bannerTitle': 'AVENGERS', 'bannerSub': 'SECRET WARS',
        'subtitle': 'The Multiverse Saga Concludes',
        'releaseDate': '2027-12-17T00:00:00.000Z',
        'badgeText': 'DEC 2027',
        'quote': 'There was nothing. Followed by everything. God Doom created the light… then there was the Earth.',
        'quoteBy': 'Reed Richards / Secret Wars #2',
        'tmdbId': 1003598, 'logoClass': 'secret-wars',
        'theme': ['#2b2108', '#0d0a03', '#7a5c13'],
    },
    {
        'id': 'spider-verse', 'section': 'upcoming',
        'title': 'Spider-Man: Beyond the Spider-Verse',
        'bannerTitle': 'SPIDER-MAN', 'bannerSub': 'BEYOND THE SPIDER-VERSE',
        'subtitle': 'The Spider-Verse Saga Continues',
        'releaseDate': '2027-06-18T00:00:00.000Z',
        'badgeText': 'JUNE 2027',
        'quote': "I have to save my dad. I don't belong here.",
        'quoteBy': 'Miles Morales',
        'tmdbId': 911916, 'logoClass': '',
        'theme': ['#4a1525', '#12060a', '#1f4d7a'],
    },
    {
        'id': 'xmen', 'section': 'upcoming',
        'title': 'X-Men',
        'bannerTitle': 'X-MEN', 'bannerSub': 'A NEW MUTANT SAGA',
        'subtitle': 'A New Mutant Saga Begins',
        'releaseDate': '2028-05-05T00:00:00.000Z',
        'badgeText': 'MAY 2028',
        'quote': 'To me, my X-Men.',
        'quoteBy': 'Cyclops',
        'tmdbId': None, 'logoClass': '',
        'theme': ['#4a4212', '#111005', '#204a78'],
    },
    {
        'id': 'ghost-rider', 'section': 'upcoming',
        'title': 'Ghost Rider',
        'bannerTitle': 'GHOST RIDER', 'bannerSub': 'SPIRIT OF VENGEANCE',
        'subtitle': 'The Spirit of Vengeance Rides',
        'releaseDate': '2028-07-28T00:00:00.000Z',
        'badgeText': 'JULY 2028',
        'quote': "I only kill asesinos who deserve it. It's vengeance, chica.",
        'quoteBy': 'Ghost Rider',
        'tmdbId': None, 'logoClass': '',
        'theme': ['#3a1206', '#0d0402', '#1c1c1c'],
    },
    {
        'id': 'black-panther-3', 'section': 'upcoming',
        'title': 'Black Panther 3',
        'bannerTitle': 'BLACK PANTHER', 'bannerSub': 'SEQUEL',
        'subtitle': 'The Legacy of Wakanda Continues',
        'releaseDate': '2028-12-15T00:00:00.000Z',
        'badgeText': 'DEC 2028',
        'quote': 'Wakanda forever.',
        'quoteBy': "T'Challa",
        'tmdbId': 1037199, 'logoClass': '',
        'theme': ['#2b1040', '#08030d', '#141c4a'],
    },
    {
        'id': 'nova', 'section': 'upcoming',
        'title': 'Nova',
        'bannerTitle': 'NOVA', 'bannerSub': 'THE HUMAN ROCKET',
        'subtitle': 'The Human Rocket Soars',
        'releaseDate': '2029-05-04T00:00:00.000Z',
        'badgeText': 'MAY 2029',
        'quote': 'Nobody touches the helmet.',
        'quoteBy': 'Nova',
        'tmdbId': None, 'logoClass': '',
        'theme': ['#0b346e', '#040d1c', '#7a1c1c'],
    },
    {
        'id': 'untitled-2029', 'section': 'upcoming',
        'title': 'Untitled Marvel Movie',
        'bannerTitle': 'MARVEL STUDIOS', 'bannerSub': 'UNTITLED',
        'subtitle': 'The Future of the MCU',
        'releaseDate': '2029-07-13T00:00:00.000Z',
        'badgeText': 'JULY 2029',
        'quote': 'The Avengers will return.',
        'quoteBy': 'Marvel Studios',
        'tmdbId': None, 'logoClass': '',
        'theme': ['#2a2a2e', '#09090b', '#5a1c1c'],
    },
    # ── Phase 4–5 classics (reference banner image) ────────────
    {
        'id': 'spider-man-ffh', 'section': 'classics',
        'title': 'Spider-Man: Far From Home',
        'bannerTitle': 'SPIDER-MAN', 'bannerSub': 'FAR FROM HOME',
        'subtitle': 'The Summer Blockbuster',
        'releaseDate': '2019-07-02T00:00:00.000Z',
        'badgeText': 'JULY 2019',
        'quote': "I'm just a friendly neighborhood Spider-Man.",
        'quoteBy': 'Peter Parker',
        'tmdbId': 429617, 'logoClass': '',
        'theme': ['#2b587a', '#0c1a26', '#b8371a'],
    },
    {
        'id': 'black-widow', 'section': 'classics',
        'title': 'Black Widow',
        'bannerTitle': 'BLACK WIDOW', 'bannerSub': '',
        'subtitle': 'Her Story. Her Legacy.',
        'releaseDate': '2021-07-09T00:00:00.000Z',
        'badgeText': '2020',
        'quote': "I've lived a lot of lives. But I'm done running from my past.",
        'quoteBy': 'Natasha Romanoff',
        'tmdbId': 497698, 'logoClass': '',
        'theme': ['#7a8e96', '#1e2426', '#3a1515'],
    },
    {
        'id': 'doctor-strange-2', 'section': 'classics',
        'title': 'Doctor Strange in the Multiverse of Madness',
        'bannerTitle': 'DOCTOR STRANGE', 'bannerSub': 'SEQUEL',
        'subtitle': 'In the Multiverse of Madness',
        'releaseDate': '2022-05-06T00:00:00.000Z',
        'badgeText': '2020',
        'quote': 'You break the rules and become a hero. I do it and I become the enemy.',
        'quoteBy': 'Wanda Maximoff',
        'tmdbId': 453395, 'logoClass': '',
        'theme': ['#101b36', '#050810', '#4a1420'],
    },
    {
        'id': 'eternals', 'section': 'classics',
        'title': 'Eternals',
        'bannerTitle': 'ETERNALS', 'bannerSub': '',
        'subtitle': 'When You Love Something, You Protect It.',
        'releaseDate': '2021-11-05T00:00:00.000Z',
        'badgeText': '2020',
        'quote': 'We have watched civilizations rise and fall. We loved them all.',
        'quoteBy': 'Sersi',
        'tmdbId': 524434, 'logoClass': '',
        'theme': ['#6e2612', '#160704', '#d4a017'],
    },
    {
        'id': 'black-panther-2', 'section': 'classics',
        'title': 'Black Panther: Wakanda Forever',
        'bannerTitle': 'BLACK PANTHER', 'bannerSub': 'SEQUEL',
        'subtitle': 'Wakanda Forever',
        'releaseDate': '2022-11-11T00:00:00.000Z',
        'badgeText': '2021',
        'quote': 'Show them who we are.',
        'quoteBy': 'Shuri',
        'tmdbId': 505642, 'logoClass': '',
        'theme': ['#0a225c', '#040b1a', '#2a1040'],
    },
    {
        'id': 'shang-chi', 'section': 'classics',
        'title': 'Shang-Chi and the Legend of the Ten Rings',
        'bannerTitle': 'SHANG-CHI', 'bannerSub': 'AND THE LEGEND OF THE TEN RINGS',
        'subtitle': 'Destiny Awaits',
        'releaseDate': '2021-09-03T00:00:00.000Z',
        'badgeText': 'UNCONFIRMED DATE',
        'quote': "You can't run from who you are.",
        'quoteBy': 'Shang-Chi',
        'tmdbId': 566525, 'logoClass': '',
        'theme': ['#6e1818', '#160404', '#b86b1c'],
    },
]

TMDB = 'https://api.themoviedb.org/3'
IMG_BACKDROP = 'https://image.tmdb.org/t/p/w780'
IMG_POSTER   = 'https://image.tmdb.org/t/p/w500'
IMG_PROFILE  = 'https://image.tmdb.org/t/p/w185'

CACHE = {}
TTL   = 24 * 3600   # 24h per warm lambda


def has_tmdb():
    return bool(os.environ.get('TMDB_TOKEN') or os.environ.get('TMDB_API_KEY'))


def tmdb_get(path, params=None):
    q = {'language': 'en-US'}
    if params:
        q.update(params)

    headers = {'Accept': 'application/json'}
    token = os.environ.get('TMDB_TOKEN')
    key   = os.environ.get('TMDB_API_KEY')
    if token:
        headers['Authorization'] = f'Bearer {token}'
    elif key:
        q['api_key'] = key

    qs = urlencode({k: v for k, v in q.items() if v is not None})
    req = Request(f'{TMDB}{path}?{qs}', headers=headers, method='GET')
    with urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode('utf-8'))


def cached(key, fn):
    hit = CACHE.get(key)
    if hit and hit['exp'] > time.time():
        return hit['value']
    value = fn()
    CACHE[key] = {'exp': time.time() + TTL, 'value': value}
    return value


def resolve_id(movie):
    if movie['tmdbId']:
        return movie['tmdbId']
    def _search():
        year = movie['releaseDate'][:4]
        d = tmdb_get('/search/movie', {'query': movie['title'], 'year': year})
        results = d.get('results') or []
        return results[0]['id'] if results else None
    return cached(f"s:{movie['id']}", _search)


def backdrops(movie):
    if not has_tmdb():
        return {'backdropUrl': None, 'posterUrl': None}
    try:
        tid = resolve_id(movie)
        if not tid:
            return {'backdropUrl': None, 'posterUrl': None}
        d = cached(f"m:{tid}", lambda: tmdb_get(f'/movie/{tid}'))
        return {
            'backdropUrl': IMG_BACKDROP + d['backdrop_path'] if d.get('backdrop_path') else None,
            'posterUrl':   IMG_POSTER   + d['poster_path']   if d.get('poster_path')   else None,
        }
    except Exception:
        return {'backdropUrl': None, 'posterUrl': None}


def cast(movie):
    if not has_tmdb():
        return []
    try:
        tid = resolve_id(movie)
        if not tid:
            return []
        d = cached(f"c:{tid}", lambda: tmdb_get(f'/movie/{tid}/credits'))
        out = []
        for p in (d.get('cast') or [])[:40]:
            out.append({
                'name':       p.get('name', ''),
                'character':  p.get('character') or 'Unknown Role',
                'profileUrl': IMG_PROFILE + p['profile_path'] if p.get('profile_path') else None,
            })
        return out
    except Exception:
        return []


def countdown(iso):
    now_ms    = datetime.now(timezone.utc).timestamp() * 1000
    target_ms = datetime.fromisoformat(iso.replace('Z', '+00:00')).timestamp() * 1000
    diff = target_ms - now_ms
    if diff <= 0:
        return {'released': True, 'totalMs': 0, 'days': 0, 'hours': 0, 'minutes': 0, 'seconds': 0}
    return {
        'released': False,
        'totalMs': int(diff),
        'days':    int(diff // 86400000),
        'hours':   int((diff // 3600000) % 24),
        'minutes': int((diff // 60000) % 60),
        'seconds': int((diff // 1000) % 60),
    }


def utc_now_iso():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


class handler(BaseHTTPRequestHandler):
    def _json(self, status, body, extra=None):
        payload = json.dumps(body).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Length', str(len(payload)))
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(payload)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        try:
            parsed = urlparse(self.path)
            q = parse_qs(parsed.query)

            # Health / debug
            if 'debug' in q:
                self._json(200, {
                    'ok': True,
                    'tmdbConfigured': has_tmdb(),
                    'movieCount': len(MOVIES),
                    'time': utc_now_iso(),
                    'path': self.path,
                    'envKeys': [k for k in ('TMDB_API_KEY', 'TMDB_TOKEN') if os.environ.get(k)],
                })
                return

            movie_id = (q.get('id') or [None])[0]
            now_iso = utc_now_iso()

            # Detail: /api/movies?id=doomsday
            if movie_id:
                movie = next((m for m in MOVIES if m['id'] == movie_id), None)
                if not movie:
                    self._json(404, {'error': f'Movie not found: {movie_id}'})
                    return
                bd = backdrops(movie)
                c  = cast(movie)
                self._json(200, {
                    'serverTime': now_iso,
                    'movie': {**movie, **bd},
                    'countdown': countdown(movie['releaseDate']),
                    'backdropUrl': bd['backdropUrl'],
                    'posterUrl':   bd['posterUrl'],
                    'cast': c,
                    'tmdb': {'configured': has_tmdb()},
                }, {'Cache-Control': 'no-store'})
                return

            # Catalog: /api/movies
            movies = []
            for m in MOVIES:
                bd = backdrops(m)
                movies.append({**m, **bd})
            self._json(200, {
                'serverTime': now_iso,
                'movies': movies,
            }, {'Cache-Control': 'public, s-maxage=300, stale-while-revalidate=3600'})

        except Exception as e:
            self._json(500, {'error': 'Server error', 'message': str(e)})