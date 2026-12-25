"""Deterministic film briefs for measured patterns. All shots refer to proposed tests."""
if __package__:
    from .product import category_for
else:
    from product import category_for

# Concrete creator constraints keep each format transferable between different apps.
# Phrases form a sentence after "Can I ...?" and "Show how to ...".
ACTIONS = {
    'spells': ('save the scene with a three-word spell', 'the scene and your three words', 'the spell and its real score'),
    'puzzle': ('solve today’s puzzle with one clue', 'the clue and two possible answers', 'the answer and the missing clue'),
    'games': ('beat a friend on my first try', 'both players at the same starting point', 'the result side by side'),
    'study': ('remember five facts after a one-minute review', 'five facts from a sample lesson', 'the recall test without notes'),
    'language': ('order breakfast in a new language', 'a café menu and one useful phrase', 'the full exchange with subtitles'),
    'fitness': ('fit a short workout into a coffee break', 'a timer and the first move', 'the elapsed time and completed moves'),
    'budget': ('spot a forgotten charge in a sample budget', 'a fictional month of spending', 'the overlooked line item'),
    'food': ('make dinner from three leftovers', 'three ingredients on the counter', 'the finished plate and any extras needed'),
    'video': ('turn a messy clip into a clean opening', 'the raw three-second clip', 'the edit beside the original'),
    'photo': ('rescue a backlit photo in one edit', 'a backlit portrait you own', 'the before and after at full size'),
    'productivity': ('turn a chaotic list into a workable morning', 'a sample list with competing deadlines', 'the first three priorities'),
    'code': ('fix a tiny bug before the timer ends', 'a failing test in a toy project', 'the test run after the change'),
    'travel': ('plan a day trip with only two stops', 'a destination and a time limit', 'the route and travel time'),
    'design': ('make a poster using just two colors', 'a blank canvas and two swatches', 'the final poster at phone size'),
    'sleep': ('build a wind-down routine in one minute', 'a bedtime and a one-minute timer', 'the routine and its first step'),
    'shopping': ('find a gift under a fixed budget', 'a price limit and a short wish list', 'the final pick and its price'),
    'career': ('tailor a résumé bullet to one role', 'a fictional résumé and a job listing', 'both drafts with the relevant change highlighted'),
    'reading': ('pick my next book from one sentence', 'three lines from your own book notes', 'the pick and the line that decided it'),
    'writing': ('trim a long email to two sentences', 'a fictional first draft', 'both versions with the word counts'),
    'music': ('build a playlist for a rainy commute', 'one mood and a time limit', 'the finished list and its total duration'),
    'habit': ('make a new habit take less than a minute', 'the habit and a stopwatch', 'the timer after one real attempt'),
    'social': ('find a group for a niche hobby', 'a hobby and a search field', 'a relevant public result with usernames hidden'),
    'business': ('turn a sample inquiry into a follow-up', 'a fictional inquiry', 'the drafted next step before sending'),
}

def idea(job, pattern):
    """Create an original hook, reproducible shots and a test based on available evidence."""
    name = str(job.get('name') or 'this app').strip()[:45]
    topic = job.get('category') or category_for(' '.join([name, job.get('description', ''), *job.get('queries', [])]))
    action, start, result = ACTIONS.get(topic, (job.get('action') or 'finish a real task in under a minute',
                                                'a specific task and its starting screen',
                                                'the actual result and time spent'))
    fmt = pattern['name']
    opening = f'Show {start}.'
    end = f'Reveal {result}.'
    proof = f'Record the deciding step in {name}.'
    metric = 'Compare app starts per 1,000 views after 48 hours.'
    if fmt in ('Result tutorial', 'Recipe grid with result label'):
        hook = f'Here’s my attempt to {action} in {name}.'
        steps = [f'Preview {result}.', f'Rewind to {start}.', 'Number the key taps and hold on the outcome.']
        metric = 'Compare saves per 1,000 views against a straight walkthrough.'
    elif fmt in ('Rated app or site discovery', 'Device footage with rating text'):
        hook = f'Would I keep {name} on my home screen?'
        steps = ['Frame the app on a real device. Name one test.', f'Try to {action}.', 'Rate the experience and show one trade-off.']
    elif fmt == 'Browser access':
        hook = f'How far can I get with {name} from a single link?'
        steps = ['Start at the public link on a clean device.', 'Show any download or login steps honestly.', end]
    elif fmt in ('Feature update', 'Feature reveal', 'Launch', 'Mobile launch'):
        hook = f'Which part of {name} actually helps me {action}?'
        steps = [opening, 'Zoom in on one feature as you use it.', end]
    elif fmt in ('World with one strange rule', 'Character story with captions'):
        hook = 'In this kingdom, every spell must rhyme.' if topic == 'spells' else f'What if I only got one tap in {name}?'
        steps = ['Put the invented rule in the first caption.', f'Act it out using {name}.', 'Show the consequence. Invite a harder rule.']
    elif fmt in ('Shared daily premise', 'Daily challenge', 'Daily score challenge', 'Overhead gameplay with emphasized captions'):
        hook = 'Six scenes today. Which spell would you try first?' if topic == 'spells' else f'Today’s challenge: can you {action}?'
        steps = [opening, 'Give viewers two seconds to choose before your move.', end]
        metric = 'Compare completed challenges per 1,000 views across three days.'
    elif fmt in ('Play invitation', 'Play along', 'Game pitch'):
        hook = f'Your turn first. Can you {action}?'
        steps = [opening, 'Freeze the screen and ask for a prediction.', f'Show your attempt and where to try {name}.']
        metric = 'Track viewer attempts per 1,000 views or use answer comments as a proxy.'
    elif fmt in ('Spell reveal', 'Curiosity'):
        hook = 'What if my spell turns the threat into a tour guide?' if topic == 'spells' else f'Can I {action} by skipping the obvious step?'
        steps = [opening, 'Hide the outcome while showing the unusual choice.', end]
        metric = 'Compare completion rates with a version that opens on the result.'
    elif fmt in ('Build challenge', 'Build story', 'Speedrun'):
        hook = f'Can I {action} in 30 seconds?'
        steps = ['Start a visible clock on the first frame.', proof, 'Stop the clock on the result, even if time runs out.']
        metric = 'Compare watch-through rates with an untimed version.'
    elif fmt == 'Group results':
        hook = 'Three players. One scene. Which spell do you think won?' if topic == 'spells' else f'Who got the best result in {name}?'
        steps = [opening, 'Show three consenting players’ real attempts together. Hide their scores.', 'Reveal the winner and invite the viewer to try.']
        metric = 'Compare game starts per 1,000 views against a single-player recap at the same post age.'
    elif fmt == 'Leaderboard recap':
        hook = f'Two friends tried to {action}. Who wins?'
        steps = ['Define how to win before showing the attempts.', 'Alternate between the two consenting players.', 'Reveal both results and invite a rematch.']
    elif fmt in ('Comparison', 'Experiment'):
        hook = f'Can I {action} faster with {name} or by hand?'
        steps = [opening, 'Run both methods with the same input and clock.', 'Show both outcomes, including any mistakes.']
    elif fmt in ('Discovery list', 'Ranked picks', 'Stacked game cards'):
        hook = f'Three ways to {action}. Which would you keep?'
        steps = ['Name one judging criterion.', f'Stack three short demos, including {name}.', 'Rank them on that criterion and show the evidence.']
    elif fmt in ('Reaction or POV', 'Minimal game screen'):
        hook = f'POV: you get one chance to {action}.'
        steps = [opening, 'Keep the attempt full screen. Leave in the hesitation.', end]
    elif fmt == 'Recurring series':
        hook = f'Day one of testing {name}. Can I {action}?'
        steps = [opening, proof, 'Show the outcome and ask for tomorrow’s constraint.']
    else:
        hook = f'Can I {action} with {name}?'
        steps = [opening, proof, end]
    if pattern.get('evidence') == 'Explore' and not pattern.get('hits'):
        metric = 'Run one pilot against your usual format. Compare app starts per 1,000 views.'
    return dict(hook=hook, steps=steps, metric=metric)
