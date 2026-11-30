# The OpenLobs landing site

One static page. `index.html` carries the approved design (its own styles and motion, unchanged); `site.config.js` holds the two addresses; `assets/logo.svg` is the real OpenLobs mark; `media/` holds the real screenshots, close-ups and videos. No build step, no framework, nothing to install. `index.html` is the source of truth: edit it directly. It deploys on its own, separate from the app.

```bash
npx serve landing        # or: python3 -m http.server -d landing 8099
```

## What changed from the design you sent

The layout, colours, type, spacing, cards, rows, marquees, command palette, menu, FAQ and motion engine are the file you sent. What changed is what sits inside them:

| Your design | Now |
| --- | --- |
| Drawn mock-ups (hero reel, cards, panels) | Real screen recordings and close-ups cut from real screenshots of the app |
| Catalog, validation, compatibility, versions, benchmarks, deploy to Vercel or Telegram, Blender, FL Studio, language picker, "All services online" | Removed: the app does not have them |
| Text | Rewritten to what the app does, with early and new parts labelled |
| Logo | The real lobster mark |
| Footer links and social icons | Real links only (the app, the repository, privacy, terms) |

## Before you publish

Edit **`site.config.js`** (the only file with addresses in it):

| Setting | What it does |
| --- | --- |
| `appUrl` | Where the running app lives, for example `https://app.example.com`. While it is empty, the "Start free" and "Log in" buttons jump to the "Choose how you run OpenLobs" section. Privacy and Terms point at `appUrl/privacy` and `appUrl/terms`. |
| `github` | The repository address. Change it here if the repository is renamed. |

Host it anywhere that serves files: Cloud Storage with a load balancer, Firebase Hosting (a second site), Cloudflare Pages, GitHub Pages. Give `media/` long cache lifetimes.

## What is on the page

The wording is Richie's approved copy (the "Professional Landing Page Copy" document, 27 Nov 2026), used as written. If you change a sentence, change it in `index.html` directly; the page has no copy file of its own.

In order: hero (recording, "Watch the product tour", the specialists link) · four ways to get work done · the connected workspace (Chat, Workspaces, Notes, Agents and skills, Memory, Apps and MCP, Models, Powers, The Reef) · a specialist team (Research, Browser operation, Secure execution, App operations, Memory, Verification, Design, Automation, Documents and data, Software development) with the specialist trace and continuous improvement · idea to working project (project preview, GitHub-run code) · Windows Bridge · verified results · scheduling with safeguards · tools and environment (apps, MCP servers, models, voice) · how it works (three walkthroughs) · the platform in operation (tour) · starting agents and workflows (14 Reef agents) · The Reef · security and control · ways to run it · FAQ · who it is for · a note from the founder · final call to action · footer with the product disclosures.

**Nothing on the page is invented.** Early or new parts (the Bridge, The Reef, scheduling, your own keys, voice) say so in the footer disclosures. Prices are not stated, no licence is named, Pro plans are described as planned, and the free-plan credits are checked against the app's own defaults. `tests/landing.test.mts` guards this, plus missing files, alt text, image sizes and total weight.

## The media, and where it comes from

| Folder | What | In git? |
| --- | --- | --- |
| `media/shots/` | 42 full screenshots (light, dark, phone) as WebP | yes (about 4 MB) |
| `media/crops/` | Close-ups cut from those screenshots (`capture/crops.py`) and from the app's own screens for the workspace, notes, powers, specialist trace, GitHub run and project preview | yes (under 1.5 MB) |
| `assets/specialists/` | The ten specialist avatars | yes |
| `media/video/` | Sixteen web videos and their posters (eleven made on a sample account; five recorded for real, see below) | yes (about 23 MB) |
| `media/og.jpg` | Share image | yes |
| `media/master/`, `media/scenes/`, `media/raw/` | 1080p masters, edited scenes, raw recordings | no (large; rebuilt from `capture/`) |

### Disclosure

The app footage is the **real app, running on sample content**. A sample account stands in for sign-in, a scripted model supplies the words (so every take is identical), and an in-memory database holds the sample chats, tasks and agents. The pages, clicks, typing, streaming, tool trace, approvals and task checks are the app's own code. The walkthroughs (install, Bridge, Cloud Run deploy) are **illustrated** in a drawn code-editor window: the commands are the ones in the README and `docs/deploy.md`, and the terminal output follows the real tools' formats, but nothing there is a recording of a real machine, and the Cloud Run commands have not yet been run against a live project. The page's footer says the output "may be representative". The phone-to-computer sequence in the hero video is also an illustration. 
### Five recordings that are not scripted

Five videos on the page are real recordings, made on GitHub's machines with `capture/github-films/` (not part of the page, kept for the record):

| Video | What it is | What is sample or stand-in |
| --- | --- | --- |
| `project-build` | The app building a one-page bakery site from one request, then its live preview, then the code | A real Gemini model (the key is a repository secret). Sign-in is the sign-in emulator on a sample account. The model's wording and code differ from run to run; the take shown is the first that built a project whose preview rendered. |
| `specialist-work` | A research request handed to the Chameleon specialist; its web search shows in the activity trace; the answer comes back | A real Gemini model on the same sample account. The prices in the answer are what the model found, and were **not** checked by us. A take where the model answered without searching was thrown away, because it claimed to have checked sites it had not. |
| `bridge-install` | The real Windows installer of the Bridge, run on a Windows Server test machine: the pairing page, what you allow, install, the Start menu folder, the tray icon, the status window showing it paired | It pairs with a **stand-in OpenLobs server** (`tests/helpers/bridgeTestServer.mts`), not the real app, and the machine shows a "Test Mode" mark. |
| `automation-run` | A ready-made workflow opened from the list, shown on the canvas and run: a timer, three exchange rates and Accra's forecast read from public services, an AI step that writes a morning note, a step that stops for approval, an approved note posted, the workflow deployed | A real Gemini model (3.5 Flash) on the sample account. The rates and the forecast are live data at the time of recording. The last step posts to a public test address (`postman-echo.com`), not to a connected app. The note's wording differs from run to run. The History panel is not shown: its slide-over did not render in the recording, so the film ends on the deploy message. The workflow was saved to the sample account by the recording script before filming, so it is not built by hand on camera; its name and the bakery are sample content. |
| `reef-tour` | The Reef: the feed, the Deck Builder project and what it needs, adding it to your agents, asking it for a six-slide deck and opening the file beside the chat, then sharing a project and seeing a pasted key caught | The Deck Builder is a real starting agent. The people, posts and the question in the feed are sample content made for the recording. A real Gemini model (3.5 Flash) made the deck from one request; its first attempt at the file failed and it retried, and the failed row is visible in the chat (the deck tool wants a layout on every slide, and models sometimes leave it out). The deck is plain because that is what the model made. The key in the share form is an example (`example-key-…`). Flipping slides in the pane needs the fix in pull request #107 (a click on a thumbnail used to clear the selection), which the recording was made with. |

Only speed, cuts and zoom were applied to the recordings themselves; nothing on screen was altered or added. They are edited the same way as the other videos (`capture/edit-real.py` and `capture/assemble.py`): the footage sits in the rim-lit card on the shared background, waits are sped up or cut, a few captions say what to look at (new wording, flagged in the pull request), and the same synthesized soundtrack and sign-off card close each one. `windows-film.yml` and `landing-films.yml` are the throwaway workflows that ran the recordings; they do not belong in `.github/workflows` of the app.

### Rebuilding it (`capture/`)

The capture rig runs the app's real server routes in-process with a fake Firestore, so no accounts or keys are needed.

```bash
CAPTURE_PORT=3000 npx tsx landing/capture/server.mts   # the app on sample content (wait ~45 s, then open every page once)
node landing/capture/shots.cjs                        # screenshots -> media/shots
node landing/capture/film.cjs                         # scripted recordings -> media/raw
node landing/capture/stage.cjs intro montage outro tag remote vs_install vs_bridge vs_deploy tut_keys   # motion scenes
python3 landing/capture/edit.py <scene names>         # edit footage into scenes (zoom, speed, captions, transitions)
python3 landing/capture/assemble.py ad-main intro chat_ad approval_ad tasks_ad workflow_ad agents reef_ad computers integrations montage outro
# or everything in order: landing/capture/build_all.sh
```

Needs Node 22, Playwright (Chromium), ffmpeg, Python 3 with numpy, scipy and Pillow. The soundtrack (`capture/music.py`) is synthesized from scratch, 120 bpm, so every cut lands on a beat.

### Swapping in your own recordings

Keep the file names. Replace `media/video/<name>.mp4` (and `<name>.webp` for the poster) and the page picks them up. `tutorial-bridge.mp4` is still the drawn walkthrough; the real Windows installer recording is `bridge-install.mp4`.
