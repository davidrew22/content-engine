"""Visual annotations for reviewed posts and measured timing prompts for other clips."""
import base64
import io
import statistics

# Observations refer to the public visual version inspected in December 2026.
# Each shot in the right column is an original production suggestion.
NOTES = {}


def note(vid, duration, title, summary, hook, beats, plan, test):
    NOTES[vid]=(duration,dict(title=title,summary=summary,hook=hook,test=test,
        beats=[dict(t=t,observed=ob,shoot=shoot) for t,ob,shoot in beats],
        plan=[dict(time=t,shot=text) for t,text in plan]))


note('Dg5osAQKPpS',20.2,'Let viewers guess the spell',
     'The input is the hook. A drawing fills in before the spell is named. A second, much faster example rewards viewers who learned the rule. A wide gameplay strip sits between a question above and a blurred fill below.',
     'Can three words save this scene?',
     [(0,'A question and a small reference image sit above the gameplay. A faint zigzag is visible immediately.',
       'Open on one readable scene. Put the question above it and three empty word slots below.'),
      (1.267,'A bright gold trace starts filling the outline, segment by segment. The question stays fixed.',
       'Reveal one typed word at a time. Keep the last slot empty long enough to guess.'),
      (5.767,'The completed shape fills more of the frame before the label changes.',
       'Enlarge the input box and let viewers finish the phrase mentally.'),
      (6.5,'The shape glows white. A short gold label replaces the question.',
       'Reveal the last word in gold. Submit the real spell.'),
      (8.767,'Light streaks converge. A white flash around 10.73 s expands into a large blast.',
       'Use a close crop of the actual score reveal. Keep it legible instead of adding a fake effect.'),
      (14.1,'A new hourglass-like symbol appears. A different environment is visible by 15 s.',
       'Cut straight to another scene without repeating the instructions.'),
      (16.3,'A short escalation caption introduces a second burst of distant impacts.',
       'Show the second result and invite a better three-word answer.')],
     [('0–1.3s','Freeze on a clear scene. Show three blanks and the hook.'),
      ('1.3–6.5s','Type two words slowly. Hold the final blank for two seconds.'),
      ('6.5–8.8s','Finish the phrase. For a threatening creature, try “Summon its mother.”'),
      ('8.8–14.1s','Submit. Punch in on the real result, then hold the score for two seconds.'),
      ('14.1–20.2s','Show a second three-word attempt at double speed. End with “What would you cast?” and scorcery.io.')],
     'Compare three blanks against a fully visible spell in frame one. Measure comments containing spells per 1,000 views.')


note('DhF7iqHT0el',36.2,'Interrupt the introduction',
     'A recurring character anchors a fast demo. The sudden monochrome close-up comes before the gameplay. Short centered captions use yellow emphasis, and the browser invitation arrives near the end.',
     'I made a wizard game. One problem. You have to invent every spell.',
     [(0,'A yellow character in a blue hat fills the center. Short captions appear above it.',
       'Use your own face or a Scorcery character in a locked portrait crop. Start mid-introduction.'),
      (1.533,'The edit jumps to an extreme black-and-white close-up with one word at a time.',
       'Cut in tight for 0.8 s. Use two words, “No spellbook.”'),
      (2.333,'Color and the original framing return. Additional characters appear near 4.9 s.',
       'Return to the original framing, then show the blank input field.'),
      (6.533,'A crowded action scene displaces the quiet character shot. The title appears by 8.53 s.',
       'Cut to your busiest scene. Name Scorcery only after the viewer sees the problem.'),
      (12.133,'A large hand icon sets up a physical gag. The character returns at 13.77 s.',
       'Use a ridiculous entry as the gag. Cut to your reaction.'),
      (15.267,'Several contrasting abilities appear in succession. A single survival condition follows at 20.57 s.',
       'Show three real entries in fast succession, then state the single score target.'),
      (24.167,'A platform, a slot machine and a launch sequence form a second visual demonstration.',
       'Show two players tackling the same daily prompt differently. Use their actual results.'),
      (30.633,'The original character returns. A play card appears by 31.83 s, then the site address stays on screen.',
       'Return to the opener with a browser recording. Keep scorcery.io visible for the last four seconds.')],
     [('0–1.5s','Face to camera. Start “I made a wizard game…”'),
      ('1.5–2.3s','Monochrome punch-in. “No spellbook.”'),
      ('2.3–6.5s','Back to color. Show an empty spell field and a danger the viewer understands.'),
      ('6.5–12s','Type your first idea. Show the game name and how it scores the attempt.'),
      ('12–15.3s','Cut to a strange phrase and your reaction.'),
      ('15.3–24.2s','Use three quick scene crops and one rule. Six scenes, 600 possible points.'),
      ('24.2–30.6s','Compare your answer with a friend’s answer to the same scene.'),
      ('30.6–36.2s','Return to the opening portrait, show the site and challenge viewers to beat the total.')],
     'Test a shorter cut that goes straight from the close-up to the spell. Compare game starts per 1,000 views.')


note('DhDGceVTKR6',7.5,'Make one number the suspense',
     'A single overhead view carries the full clip. A fixed question and oversized moving number make progress readable. The reference score appears only after the attempt settles.',
     'How many points can ONE word earn?',
     [(0,'The sofa is already moving. The large white counter reads 96.26% beneath a question.',
       'Start mid-action with the spell field focused. Put the question in the upper third.'),
      (1.767,'As the sofa rotates around a corner the counter is down to 69.84%.',
       'Type a single surprising word. Keep the scene visible.'),
      (3.5,'The bend is nearly complete. The number has slowed to 53.01%.',
       'Submit and give the viewer a moment to predict the result.'),
      (5.767,'The counter settles at 48.89%. It turns gold by 6 s.',
       'Hold the real score. Highlight it once, without inventing an animated count.'),
      (6.267,'A bottom strip compares the result with a 59.6% best. Both numbers remain through the end.',
       'Add a real comparison or a simple invitation to beat it. Keep the URL visible.')],
     [('0–1.7s','Locked vertical crop, no intro. Keep the question above the gameplay.'),
      ('1.7–3.5s','Type one word that fits the scene. Try “Hibernate” for a charging beast.'),
      ('3.5–5.8s','Submit. Trim only dead loading time.'),
      ('5.8–6.3s','Highlight the real score in gold.'),
      ('6.3–7.5s','Bottom strip reads “Beat it in one word · scorcery.io”. Loop directly to the scene.')],
     'Compare one word with three words on different daily scenes. Track completed runs per 1,000 views.')


note('X4QcZu3fA0w',9,'Build a puzzle that resets',
     'Low-resolution storyboard timing is approximate. Separate public preview stills show a numbered grid, a circled guess, a mascot and a red X. The exact instant of the X cannot be established from those stills.',
     'Which word ruins this spell?',
     [(0,'The puzzle board is already visible at the start.',
       'Start on the real game scene and an unsubmitted three-word spell.'),
      (.18,'A diagonal pointer moves up the right side of the grid.',
       'Slide the cursor across the three words. Leave them legible.'),
      (2.97,'The pointer moves back across the board toward the left.',
       'Return to the least obvious word. Pause before selecting it.'),
      (4.59,'A dark round graphic appears at lower left. The larger preview stills identify a mascot and speech bubble.',
       'Show your proposed change in a small corner callout, clearly labeled as your guess.'),
      (8.64,'The board is plain again, closely matching the opening.',
       'Cut back to the same scene and unedited phrase for the loop.')],
     [('0–2.9s','Show one scene, the question and the proposed phrase.'),
      ('2.9–4.6s','Highlight a suspect word. Hold for guesses.'),
      ('4.6–8.6s','Replace it, submit and show the actual score. Label it as your attempt.'),
      ('8.6–9s','Return to the exact opening frame.')],
     'Compare an immediate reset with an end card. Measure replays and spell suggestions per 1,000 views.')


note('AbpXxCNDA3s',63,'Show the reasoning, then the miss',
     'Approximate storyboard timing. A face occupies the top third and a map fills the rest. Small white captions with occasional red emphasis bridge the split. Repeated guesses build context for a late reaction.',
     'I was one scene away from beating my friend.',
     [(0,'The facecam stays fixed while the globe comes into view below it.',
       'Keep your face in the upper third and the scoring UI below. Set a real target.'),
      (4,'The first highlighted country appears with a feedback scale.',
       'Show how one submission changes your running total.'),
      (9,'Further guesses alternate between entry field, map and warmer or colder feedback.',
       'Cut between actual entries from distinct scenes. Keep the total in the same position.'),
      (22,'The map holds for several seconds while the captions keep changing.',
       'Pause before the hardest choice. Let viewers read the scene and propose a spell.'),
      (35,'More names appear in the input field and the map fills with previous guesses.',
       'Show the remaining points needed with one scene left.'),
      (53,'A colder result is followed by a facepalm around 54 s.',
       'Hold a real reaction to the decisive score, even if the attempt fails.'),
      (59,'The final country is entered. Green feedback and a large label appear around 60 s.',
       'Reveal the final total and the friend’s total together.')],
     [('0–3s','Show the target and your face above the game.'),
      ('3–8s','Compress the first five scenes to one second each. Keep each result visible.'),
      ('8–13s','Stop on the last scene and show how many points you need.'),
      ('13–18s','Type the spell. Hold on your real reaction and the score together.'),
      ('18–22s','Compare the totals. Ask for a one-word improvement. Use this hook only for a real close result.')],
     'This is a compressed 22-second adaptation. Test it against a slower reasoning cut using average watch time and game starts.')


def review(vid,data):
    if vid in NOTES and abs(data['duration']-NOTES[vid][0])<.4:
        return NOTES[vid][1]
    return timing_review(data)


def timing_review(data):
    """Generate measurement-only notes for unreviewed clips. No inferred scene labels."""
    from PIL import Image,ImageChops,ImageStat
    duration=data['duration']
    values=data.get('series',[])
    previews=data['method']=='storyboard'
    if not values:
        last=None
        values=[]
        for s in data['samples']:
            im=Image.open(io.BytesIO(base64.b64decode(s['thumb'].partition(',')[2]))).convert('L').resize((40,64))
            change=ImageStat.Stat(ImageChops.difference(last,im)).mean[0]/255 if last else 0
            values.append((s['t'],change))
            last=im
    median=statistics.median(d for _,d in values)
    strong=[]
    spacing=max(.45,duration*.09)
    for t,d in sorted(values,key=lambda v:-v[1]):
        if len(strong)>=5 or d<max(.045,median*2.5):
            break
        if spacing<t<duration-spacing and all(abs(t-x)>spacing for x,_ in strong):
            strong.append((t,d))
    strong.sort()
    beats=[dict(t=0,observed='First available visual sample.',shoot='Open on the scene and the empty spell field.')]
    for i,(t,d) in enumerate(strong):
        beats.append(dict(t=t,observed=f'Brightness difference of {d:.1%} from the preceding sample. Check for a cut, motion or flash.',
                          shoot='Switch to the real result.' if i==len(strong)-1 else 'Use this beat to change the crop or reveal a word.'))
    edit=[0]+[t for t,_ in strong]+[duration]
    shots=['Show the problem and ask what to cast.']+['Type the next part of the spell.']*max(0,len(strong)-1)
    if strong:
        shots.append('Hold the actual score and invite a better answer.')
    else:
        shots[0]='Keep one crop. Type the spell, submit it and hold on the real score.'
    return dict(title='Suggested pacing from visual changes',
                summary=('Preview-based estimates. ' if previews else 'Measured across decoded frames. ')+
                'This automated pass uses brightness changes. It does not identify dialogue, objects or definite edits.',
                beats=beats,hook='What would you cast here?',
                plan=[dict(time=f'{a:.2f}–{b:.2f}s',shot=s) for a,b,s in zip(edit,edit[1:],shots)],
                test='Try this timing against a single uninterrupted recording. Compare game starts per 1,000 views.')
