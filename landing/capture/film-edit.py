#!/usr/bin/env python3
"""
Cuts the three long recordings (made on GitHub, see capture/github-films/) into the short videos on the page.

Only speed and cuts are applied: waits are sped up or removed, nothing on screen is altered or added.

    python3 landing/capture/film-edit.py <raw-dir> windows|project|specialist ...

<raw-dir> holds what the recording runs saved (project.mp4, specialist.mp4, notes.json, bridge-install-raw.mp4).
Output goes to landing/media/video/<name>.mp4 and <name>.webp (the poster).
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../media/video')

def run(*a):
    subprocess.run(a, check=True)

def cut(src, segs, dst, width, crf, fps=30):
    """segs: [(start, end, speed)] of the source, in order -> one H.264 file."""
    parts, tags = [], []
    for i, (a, b, sp) in enumerate(segs):
        parts.append(f"[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{sp}[v{i}]")
        tags.append(f"[v{i}]")
    fc = ';'.join(parts) + f";{''.join(tags)}concat=n={len(segs)}:v=1:a=0,fps={fps},scale={width}:-2:flags=lanczos,format=yuv420p[o]"
    run('ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-filter_complex', fc, '-map', '[o]', '-an', '-c:v', 'libx264',
        '-preset', 'slow', '-crf', str(crf), '-movflags', '+faststart', dst)

def poster(src_video, t, dst, width):
    run('ffmpeg', '-y', '-loglevel', 'error', '-ss', str(t), '-i', src_video, '-frames:v', '1', '-vf', f'scale={width}:-2:flags=lanczos', '-c:v', 'libwebp', '-quality', '80', dst)

def windows(raw):
    segs = [(2.5, 5.5, 1.0),     # the desktop; the installer is opened
            (5.5, 8.0, 1.0),     # the first page: where is OpenLobs, and the pairing code
            (8.0, 21.5, 8.0),    # (waiting)
            (21.5, 34.0, 1.25),  # the address and code typed, Next
            (34.0, 38.0, 1.0),   # what the Bridge may do (nothing extra is ticked)
            (38.0, 55.0, 6.0),   # (waiting)
            (55.0, 59.0, 1.0),   # ready to install
            (59.0, 71.5, 8.0),   # (waiting)
            (71.5, 78.5, 1.0),   # Install, and the files being copied
            (78.5, 91.0, 6.0),   # (waiting on the last page)
            (91.0, 95.0, 1.0),   # Finish
            (95.0, 99.0, 2.0),
            (99.0, 107.0, 1.4),  # the tray icon and its menu
            (107.0, 115.0, 1.2), # the Start menu folder
            (115.0, 124.0, 1.0)] # the status in a terminal: paired
    dst = os.path.join(OUT, 'bridge-install.mp4')
    cut(os.path.join(raw, 'bridge-install-raw.mp4'), segs, dst, 1024, 27, fps=30)
    poster(os.path.join(raw, 'bridge-install-raw.mp4'), 33.5, os.path.join(OUT, 'bridge-install.webp'), 1024)

def project(raw):
    n = json.load(open(os.path.join(raw, 'notes.json')))['scenes']['project']; m = n['marks']
    segs = project_segments(m)
    cut(os.path.join(raw, 'project.mp4'), segs, os.path.join(OUT, 'project-build.mp4'), 1440, 28)
    poster(os.path.join(raw, 'project.mp4'), m['preview'] + 2.5, os.path.join(OUT, 'project-build.webp'), 1440)

def project_segments(m):
    s, p, a, v, c, e = m['sent'], m.get('pane-open', m['sent'] + 20), m['answer-done'], m['preview'], m['code'], m['end']
    return [(m['start'] - 0.4, s + 1.5, 1.6),   # the request typed and sent
            (s + 1.5, p, 4.0),                  # (the model working)
            (p, a, 2.0),                        # the files appear
            (a, v, 1.0),                        # settled, then the Preview tab
            (v, c, 1.4),                        # the live preview, scrolled
            (c, e, 1.0)]                        # the code

def specialist(raw):
    n = json.load(open(os.path.join(raw, 'notes.json')))['scenes']['specialist']; m = n['marks']
    segs = specialist_segments(m)
    cut(os.path.join(raw, 'specialist.mp4'), segs, os.path.join(OUT, 'specialist-work.mp4'), 1440, 28)
    poster(os.path.join(raw, 'specialist.mp4'), m['steps-open'] + 0.5, os.path.join(OUT, 'specialist-work.webp'), 1440)

def specialist_segments(m):
    s, h, a, o, e = m['sent'], m['handed-to-chameleon'], m['answer-done'], m['steps-open'], m['end']
    return [(m['start'] - 0.4, s + 1.0, 1.5),   # the request typed and sent
            (s + 1.0, h, 1.0),                  # handed to Chameleon
            (h, a, 2.2),                        # the specialist working
            (a, o, 1.0),                        # its steps opened
            (o, e, 1.0)]

if __name__ == '__main__':
    raw = sys.argv[1]
    for name in sys.argv[2:]:
        {'windows': windows, 'project': project, 'specialist': specialist}[name](raw)
