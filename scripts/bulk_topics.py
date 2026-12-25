"""Stable, finite search queue for large scans. Keep short, specific terms first."""

DAILY = (
    'daily browser games', 'daily puzzle games', 'games like Wordle', 'daily web games',
    'daily game challenge', 'daily guessing games', 'browser game challenge',
    'daily games to play with friends', 'daily leaderboard games', 'one puzzle a day',
    'daily brain games', 'daily score challenge', 'daily logic puzzles', 'daily word games',
    'daily trivia games', 'daily speedrun games', 'daily challenge games online',
    'guess the answer game', 'daily mini games', 'daily game streak', 'daily game websites',
    'daily riddles game', 'daily quiz games', 'Wordle alternatives', 'daily map challenge',
    'daily puzzle websites', 'daily game routine', 'daily game speedrun', 'daily arcade games',
)
SPELLS = (
    'spell crafting games', 'invent a spell game', 'wizard browser game', 'spellcasting game',
    'magic puzzle games', 'AI wizard game', 'creative spell games', 'wizard duel game',
    'fantasy word games', 'magic combinations game', 'spell puzzle challenge',
    'AI adventure game', 'spell building game', 'magic browser games', 'spell guessing game',
    'fantasy puzzle games', 'magic duel challenge', 'text based magic game',
    'combine elements game', 'wizard game challenge', 'AI challenge game',
)
WEB = (
    'browser games', 'indie web games', 'free games no download', 'games to play in browser',
    'online games with friends', 'games to play when bored', 'hidden browser games',
    'one minute games', 'fun game websites', 'online puzzle games', 'no install games',
    'browser arcade games', 'mobile browser games', 'new indie browser games',
    'beat my score game', 'online party games', 'multiplayer browser games',
    'web game devlog', 'short online games', 'viral web games', 'browser game speedrun',
    'HTML5 games', 'online mini games', 'free web games', 'browser game recommendations',
    'play in your browser', 'one button games', 'instant play games', 'guessing game websites',
)
GAME_ANGLES = (
    'gameplay', 'challenge', 'I made', 'high score', 'first try', 'hidden gems',
    'recommendations', 'can you beat me', 'strategy', 'you should try', 'funny moments',
    'review', 'devlog', 'walkthrough', 'tips', 'speedrun', 'best', 'reaction',
    'new', 'play along', 'world record', 'hard mode', 'on mobile', 'free',
    'creator', 'multiplayer', 'winning streak', 'unexpected ending', 'playtest',
    'quick demo', 'tutorial', 'what would you do', 'first impressions', 'final round',
)
APP_ANGLES = (
    'demo', 'how to', 'tips', 'alternatives', 'review', 'tutorial', 'before and after',
    'for beginners', 'daily routine', 'comparison', 'mistakes', 'recommendations',
    'workflow', 'challenge', 'hidden features', 'first impressions', 'explained',
    'best', 'examples', 'time saving tricks', 'getting started', 'I built',
    'worth it', 'free', 'on mobile', 'quick guide', 'results', 'setup', 'case study',
    'what I use', 'expert tips', 'step by step', 'things I wish I knew', 'one month later',
)


def expand(queries, category):
    """Return up to 1,500 distinct topics in a reproducible order for checkpointing."""
    topics = {}

    def add(value):
        text = ' '.join(value.split()).lstrip('- ').strip()[:70].rstrip()
        if text and len(topics) < 1500:
            topics.setdefault(text.casefold(), text)

    if isinstance(queries, str):
        queries = [queries]
    for query in queries or ():
        if isinstance(query, str):
            add(query)
    seeds = list(topics.values())
    gaming = category in ('games', 'puzzle', 'spells')
    if gaming:
        from itertools import zip_longest
        groups = [DAILY, WEB]
        if category == 'spells':
            groups.insert(1, SPELLS)
            # Prioritize the niche that yielded repeat performers on both social sites.
            topics.clear()
            add(DAILY[0])
            for seed in seeds:
                add(seed)
        for group in zip_longest(*groups):
            for term in group:
                if term:
                    add(term)
    else:
        for context in ('apps', 'tools', 'ideas', 'methods', 'hacks', 'resources',
                        'guide', 'software', 'websites', 'strategies', 'routine',
                        'templates', 'services', 'techniques', 'solutions'):
            for seed in seeds:
                stem = seed.rsplit(' ', 1)[0] if seed.lower().endswith(
                    (' apps', ' tools', ' tips', ' alternatives', ' hacks')) else seed
                add(f'{stem} {context}')
    bases = list(topics.values())
    for angle in (GAME_ANGLES if gaming else APP_ANGLES):
        for base in bases:
            if len(topics) >= 1500:
                return list(topics.values())
            if angle.casefold() not in base.casefold():
                add(f'{angle} {base}' if angle in ('I made', 'I built', 'best', 'free',
                    'new', 'how to', 'can you beat me') else f'{base} {angle}')
    return list(topics.values())
