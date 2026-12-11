#!/usr/bin/env python3
"""
Edits the three real recordings (made on GitHub, see capture/github-films/) into scenes in the same style as the other videos:
the footage sits in the rounded, rim-lit card on the shared dark background, speeds up through the waits, pushes in on the
moment that matters, and gets a short caption only where it helps. Then assemble.py adds the sign-off and the soundtrack.

Nothing in the recordings is altered except speed, cuts and zoom.

    python3 landing/capture/edit-real.py project specialist windows      (no names = all)
    node landing/capture/stage.cjs tag                                   (once; the same sign-off card the other videos end on)
    python3 landing/capture/assemble.py --groove-from=0 project-build real_project tag
    python3 landing/capture/assemble.py --groove-from=0 specialist-work real_specialist tag
    python3 landing/capture/assemble.py --groove-from=0 bridge-install real_windows tag

Needs landing/media/raw/real-project.mp4, real-specialist.mp4, real-windows.mp4 (the raw recordings from the `landing-films` and
`windows-films` branches: project.mp4, specialist.mp4, bridge-install-raw.mp4). The card takes the recording's own shape
(the Windows desktop is 4:3, the app is 16:10), so nothing is stretched; its pieces come from stage/make_assets.py <w> <h>.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import edit as E


def build_cfg(src, card, segs, zoom, caps, prescale=False):
    """segs: [(name, src_start, src_end, speed)]; zoom: [(when, z, fx, fy)]; caps: [(from, to, text)].
    `when` is a second of the finished scene, or ('segment name', seconds into that segment)."""
    starts, t = {}, 0.0
    for name, a, b, sp in segs:
        starts[name] = t; t += (b - a) / sp
    total = t

    def at(w):
        if isinstance(w, tuple): return round(starts[w[0]] + w[1], 3)
        return w
    cfg = dict(src=src, card=card, segs=[(a, b, sp) for _, a, b, sp in segs],
               zoom=[(at(w), z, fx, fy) for w, z, fx, fy in zoom],
               caps=[(at(a), None if b is None else at(b), txt) for a, b, txt in caps])
    if prescale: cfg['prescale'] = True
    cfg['_starts'] = starts; cfg['_total'] = total
    return cfg


# ---- the app builds a project (16:10 recording) -------------------------------------------------------------------
PROJECT = build_cfg('real-project', (1474, 922), [
    ('home', 1.1, 2.5, 1.0),       # the empty home screen
    ('type', 2.5, 18.9, 3.4),      # the request typed
    ('send', 18.9, 20.5, 1.0),     # sent
    ('work', 20.5, 25.2, 3.0),     # the model starts writing
    ('files', 25.2, 28.4, 1.0),    # the files are created, the answer, the code
    ('prev', 47.4, 49.8, 1.0),     # the Preview tab, the page loads
    ('hold', 49.8, 55.0, 1.15),    # the live preview
], [
    (0.0, 1.0, .5, .5), (0.55, 1.55, .58, .47), (('send', 0.2), 1.55, .58, .47),
    (('send', 1.2), 1.0, .5, .5), (('files', 0.0), 1.0, .5, .5), (('files', 0.9), 1.3, .5, .38), (('files', 2.3), 1.3, .5, .38),
    (('prev', 0.0), 1.35, .7, .3), (('prev', 1.8), 1.25, .8, .5), (('hold', 4.5), 1.42, .84, .5),
], [
    (0.4, ('send', 0.0), 'Describe it in <b>one request</b>.'),
    (('files', 0.2), ('files', 3.1), '<b>Files</b> are written for you.'),
    (('prev', 1.5), None, 'A <b>live preview</b>.'),
])

# ---- a specialist researches (16:10 recording) --------------------------------------------------------------------
SPECIALIST = build_cfg('real-specialist', (1474, 922), [
    ('home', 1.1, 2.2, 1.0),
    ('type', 2.2, 11.6, 3.3),      # the request typed
    ('sent', 11.6, 13.6, 1.0),     # sent, and handed to Chameleon
    ('wait', 13.6, 16.6, 3.0),
    ('trace', 17.2, 22.4, 1.25),   # it thinks, then searches the web: the trace
    ('wait2', 22.4, 26.0, 3.0),
    ('stream', 26.0, 31.0, 1.4),   # the answer comes in
    ('answer', 31.0, 35.0, 1.0),   # the finished answer, prices and links
    ('steps', 48.2, 51.8, 1.0),    # "Chameleon finished" opened
], [
    (0.0, 1.0, .5, .5), (0.5, 1.5, .58, .46), (('sent', 0.3), 1.5, .58, .46), (('sent', 1.1), 1.0, .5, .5),
    (('wait', 0.1), 1.0, .5, .5), (('wait', 0.9), 1.7, .42, .1), (('trace', 0.0), 1.7, .42, .1), (('trace', 0.9), 2.0, .36, .26),
    (('wait2', 0.0), 2.0, .36, .26), (('wait2', 1.0), 1.0, .5, .5),
    (('stream', 0.0), 1.0, .5, .5), (('stream', 0.8), 1.28, .585, .42), (('answer', 0.0), 1.28, .585, .6), (('answer', 0.9), 1.28, .585, .68),
    (('answer', 3.0), 1.28, .585, .68), (('steps', 0.4), 1.28, .585, .26),
], [
    (0.4, ('sent', 0.5), 'Ask in <b>plain language</b>.'),
    (('trace', 0.2), ('trace', 1.8), 'Handed to <b>Chameleon</b>.'),
    (('trace', 1.9), ('wait2', 0.3), 'It <b>searches the web</b>.'),
    (('stream', 0.4), None, 'The answer comes back <b>with links</b>.'),
])

# ---- the Bridge installs on Windows (4:3 recording, 15 fps) ---------------------------------------------------------
WINDOWS = build_cfg('real-windows', (1230, 922), [
    ('desk', 3.4, 5.6, 1.4),       # the desktop, the installer opens
    ('page1', 5.6, 7.8, 1.0),      # where is OpenLobs, and the pairing code
    ('type', 21.0, 34.0, 2.2),     # the address and the code typed, Next
    ('perm', 34.0, 38.4, 1.3),     # what OpenLobs may do (nothing extra is ticked)
    ('ready', 53.0, 58.6, 1.6),    # Next, ready to install
    ('inst', 71.4, 78.4, 1.6),     # Install, the files copied
    ('copy', 78.4, 90.8, 9.0),     # (the copy finishes)
    ('fin', 90.8, 94.0, 1.4),      # Finish
    ('tray', 99.2, 107.2, 1.6),    # the tray icon and its menu
    ('start', 110.6, 114.8, 1.05), # the Start menu folder (once its list has loaded)
    ('status', 116.4, 123.4, 1.3), # the status in a terminal: paired
], [
    (0.0, 1.0, .5, .5), (('page1', 0.1), 1.0, .5, .5), (('page1', 1.4), 1.6, .5, .46),
    (('type', 0.4), 1.6, .5, .46), (('type', 1.6), 1.95, .45, .43), (('type', 4.4), 1.95, .45, .43), (('type', 5.3), 1.6, .5, .46),
    (('perm', 0.0), 1.6, .5, .46), (('perm', 0.8), 1.75, .5, .4), (('perm', 2.6), 1.75, .5, .4), (('ready', 0.2), 1.6, .5, .46),
    (('inst', 0.0), 1.6, .5, .46), (('inst', 2.0), 1.75, .5, .42), (('copy', 1.3), 1.75, .5, .42),
    (('fin', 0.0), 1.6, .5, .46), (('fin', 1.9), 1.6, .5, .46),
    (('tray', 0.6), 2.2, .72, .8), (('tray', 4.6), 2.2, .72, .8),
    (('start', 0.0), 1.25, .5, .5), (('start', 3.9), 1.25, .5, .5),
    (('status', 0.2), 1.35, .45, .3), (('status', 5.2), 1.35, .45, .3),
], [
    (('page1', 0.6), ('perm', -0.15), 'Enter the address and <b>one-time code</b>.'),
    (('perm', 0.1), ('ready', 0.0), '<b>You</b> choose what it may do.'),
    (('tray', 0.3), ('start', 0.0), 'It lives in the <b>system tray</b>.'),
    (('start', 0.2), ('status', 0.0), 'Controls in the <b>Start menu</b>.'),
    (('status', 0.3), None, '<b>Paired</b>, and ready.'),
], prescale=True)


# ---- the Morning brief automation: live data, an AI note, a person's approval, a post (16:10 recording) ---------------
AUTOMATION = build_cfg('real-automation', (1474, 922), [
    ('list', 2.0, 3.3, 1.0),       # the workflow in the list
    ('open', 3.3, 5.0, 1.0),       # opened, with the node library beside the canvas
    ('over', 5.0, 13.0, 4.0),      # the library is put away, the app lays the steps out: the whole flow
    ('zoom', 13.0, 21.0, 1.8),     # in on the flow with the wheel
    ('pan', 21.0, 33.5, 2.2),      # along it: the timer, the two data steps, the one that picks the numbers
    ('cfg', 33.5, 42.0, 2.0),      # one step opened: the formulas
    ('run', 42.0, 47.0, 1.4),      # back out, Test Run, Run
    ('wait', 47.0, 57.3, 4.0),     # it runs: real calls, a real model
    ('note', 57.3, 70.2, 1.35),    # the note and the log, waiting for approval
    ('ok', 70.2, 75.3, 1.5),       # a comment, Approve
    ('done', 75.3, 84.8, 1.3),     # approved, completed, the post
    ('after', 86.5, 95.0, 2.0),    # the canvas after the run: the branch that ran
    ('end', 95.0, 103.3, 2.2),     # along to the last step
    ('live', 103.3, 115.5, 2.2),   # Deploy
], [
    (0.0, 1.0, .5, .5), (('list', 0.6), 1.25, .3, .3), (('open', 0.0), 1.0, .5, .5),
    (('over', 0.0), 1.0, .5, .5), (('over', 1.2), 1.12, .5, .52), (('zoom', 0.0), 1.45, .5, .5),
    (('pan', 0.0), 1.45, .36, .52), (('pan', 4.0), 1.45, .56, .52), (('cfg', 0.0), 1.35, .66, .45), (('cfg', 3.8), 1.35, .66, .45),
    (('run', 0.0), 1.0, .5, .5), (('run', 2.0), 1.35, .5, .5), (('wait', 0.0), 1.3, .5, .55), (('wait', 1.8), 1.3, .5, .55),
    (('note', 0.0), 1.3, .5, .3), (('note', 2.2), 1.2, .5, .45), (('note', 5.5), 1.15, .5, .5), (('note', 9.0), 1.3, .5, .35),
    (('ok', 0.0), 1.3, .5, .4), (('ok', 3.2), 1.3, .5, .4),
    (('done', 0.0), 1.3, .5, .35), (('done', 2.6), 1.2, .5, .6),
    (('after', 0.0), 1.0, .5, .5), (('after', 1.2), 1.4, .55, .5), (('end', 0.0), 1.45, .62, .5), (('end', 3.6), 1.45, .74, .5),
    (('live', 0.0), 1.0, .5, .5), (('live', 1.4), 1.25, .78, .12), (('live', 5.0), 1.0, .5, .5),
], [
    (('over', 0.2), ('over', 1.8), 'Every step on <b>one canvas</b>.'),
    (('pan', 0.3), ('pan', 3.4), 'It reads <b>live data</b>.'),
    (('wait', 0.1), ('wait', 2.4), 'An <b>AI step</b> writes the note.'),
    (('note', 0.4), ('note', 4.4), 'It stops for <b>your approval</b>.'),
    (('done', 0.2), ('done', 3.4), 'Approved, then <b>posted</b>.'),
    (('after', 0.5), ('after', 3.8), 'Only the <b>branch that applies</b> runs.'),
    (('live', 2.4), ('live', 5.0), 'Deploy it and it <b>runs itself</b>.'),
])

# ---- The Reef: find an agent, add it, make a real deck with it, share your own and see a pasted key caught (16:10 recording) ---
REEF = build_cfg('real-reef', (1474, 922), [
    ('feed', 2.5, 11.3, 1.9),      # the feed: posts, a question with an accepted answer
    ('find', 11.3, 18.9, 2.0),     # Projects, search "deck"
    ('proj', 18.9, 27.2, 1.8),     # the project page: README, files, what it can use
    ('needs', 27.2, 31.3, 1.5),    # what it needs and can do, and the automatic check
    ('add', 31.3, 38.3, 1.5),      # Add to OpenLobs: the permissions list, Add to my agents
    ('agents', 38.3, 43.0, 1.5),   # it is in the person's agents; Chat
    ('type', 43.0, 57.7, 4.0),     # the request
    ('work', 57.7, 68.3, 3.0),     # it works, the file is made
    ('ans', 68.3, 80.0, 2.6),      # what it says
    ('open', 89.3, 97.1, 1.6),     # the file card, Open
    ('deck', 97.1, 111.0, 1.9),    # the deck beside the chat, slide by slide
    ('back', 111.0, 121.5, 2.2),   # back to The Reef, Share a project
    ('share', 121.5, 132.0, 2.2),  # the share form: the agent, its name, the README with a key pasted in
    ('block', 132.0, 138.0, 1.2),  # the check says no, and why
    ('fix', 138.0, 146.3, 1.7),    # the key taken out, shared
], [
    (0.0, 1.0, .5, .5), (('feed', 0.0), 1.12, .5, .45), (('feed', 3.0), 1.12, .5, .5), (('find', 0.0), 1.12, .5, .35), (('find', 2.0), 1.2, .42, .3),
    (('proj', 0.0), 1.12, .5, .4), (('proj', 3.5), 1.15, .5, .6), (('needs', 0.0), 1.2, .55, .4), (('needs', 2.5), 1.2, .55, .5),
    (('add', 0.0), 1.2, .5, .5), (('add', 2.0), 1.35, .5, .5), (('add', 4.4), 1.25, .9, .1), (('agents', 0.0), 1.1, .45, .4), (('agents', 2.0), 1.25, .3, .4),
    (('type', 0.0), 1.2, .5, .5), (('type', 3.0), 1.35, .5, .62), (('work', 0.0), 1.2, .5, .5), (('work', 2.0), 1.25, .5, .45), (('ans', 0.0), 1.15, .55, .5), (('ans', 3.5), 1.15, .55, .6),
    (('open', 0.0), 1.2, .4, .65), (('open', 3.0), 1.1, .6, .5), (('deck', 0.0), 1.35, .8, .3), (('deck', 6.5), 1.35, .8, .3),
    (('back', 0.0), 1.0, .5, .5), (('back', 3.0), 1.15, .5, .4), (('share', 0.0), 1.3, .62, .5), (('share', 3.5), 1.35, .62, .62),
    (('block', 0.0), 1.35, .62, .72), (('block', 4.0), 1.35, .62, .72), (('fix', 0.0), 1.25, .62, .6), (('fix', 3.5), 1.1, .55, .4),
], [
    (('feed', 0.3), ('feed', 3.4), 'People share <b>agents</b> that work.'),
    (('needs', 0.2), ('needs', 2.6), 'See what it can use <b>first</b>.'),
    (('add', 2.0), ('add', 4.4), 'One click to <b>add it</b>.'),
    (('work', 0.4), ('work', 3.2), 'Ask for real work. It makes the <b>file</b>.'),
    (('deck', 0.3), ('deck', 3.8), 'Open it beside the chat.'),
    (('block', 0.5), ('block', 4.4), 'A pasted key is <b>caught</b> first.'),
])

SCENES_REAL = {'real_reef': REEF, 'real_automation': AUTOMATION, 'real_project': PROJECT, 'real_specialist': SPECIALIST, 'real_windows': WINDOWS}
BY_SHORT = {'reef': 'real_reef', 'automation': 'real_automation', 'project': 'real_project', 'specialist': 'real_specialist', 'windows': 'real_windows'}

if __name__ == '__main__':
    names = [BY_SHORT.get(n, n) for n in sys.argv[1:]] or list(SCENES_REAL)
    caps = {}
    for n in names:
        for i, (t0, t1, txt) in enumerate(SCENES_REAL[n]['caps']): caps[f'{n}_{i}'] = txt
    json.dump(caps, open(f'{E.TMP}/captions.json', 'w'))
    E.run(['node', os.path.join(HERE, 'captions.cjs'), f'{E.TMP}/captions.json', f'{E.TMP}/caps'])
    for n in names:
        cfg = {k: v for k, v in SCENES_REAL[n].items() if not k.startswith('_')}
        print(n, 'timeline', round(SCENES_REAL[n]['_total'], 2), 's; segment starts', {k: round(v, 2) for k, v in SCENES_REAL[n]['_starts'].items()})
        E.build(n, cfg)
