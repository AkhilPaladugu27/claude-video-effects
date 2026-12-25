<p align="center"><img src="assets/banner.jpg" alt="15 video effects for Claude Code"></p>

<p align="center"><b>One line in Claude Code. One clean effect on your talking-head video.</b><br>
No After Effects. No CapCut layers. No green screen.</p>

<p align="center">
<a href="https://instagram.com/aiwithakhilpaladugu"><img src="https://img.shields.io/badge/Instagram-@aiwithakhilpaladugu-E4405F?logo=instagram&logoColor=white" alt="Instagram"></a>
<img src="https://img.shields.io/badge/effects-15-C8FF28" alt="15 effects">
<img src="https://img.shields.io/badge/runs-on%20your%20computer-0E1012" alt="Runs on your computer">
<a href="LICENSE"><img src="https://img.shields.io/badge/reselling-not%20allowed-red" alt="No reselling"></a>
</p>

<p align="center"><a href="#install">Install</a> · <a href="#the-15-effects">Effects</a> · <a href="#your-own-words">Your own words</a> · <a href="#rules">Rules</a></p>

## How it works

1. Drop your video into Claude Code.
2. Type the effect and say when, for example `/behind-word at 2 seconds, the word FREE`.
3. Claude checks one frame, then saves a new video. Your original stays as it was.

## The 15 effects


### Behind you

Text and graphics go behind your head, so your face stays clear.

<table>
<tr>
<td align="center" valign="top" width="33%">
<img src="assets/effects/behind-word.gif" width="250" alt="behind-word"><br>
<b>1. behind-word</b><br>
<sub>A huge word rises behind your head</sub><br>
<code>/behind-word</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/magazine-cover.gif" width="250" alt="magazine-cover"><br>
<b>2. magazine-cover</b><br>
<sub>You become a magazine cover</sub><br>
<code>/magazine-cover</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/count-up.gif" width="250" alt="count-up"><br>
<b>3. count-up</b><br>
<sub>A giant number counts up</sub><br>
<code>/count-up</code>
</td>
</tr>
<tr>
<td align="center" valign="top" width="33%">
<img src="assets/effects/orbit.gif" width="250" alt="orbit"><br>
<b>4. orbit</b><br>
<sub>Words circle around you, behind and in front</sub><br>
<code>/orbit</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/clone-me.gif" width="250" alt="clone-me"><br>
<b>5. clone-me</b><br>
<sub>Two copies of you slide out</sub><br>
<code>/clone-me</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/pop-out.gif" width="250" alt="pop-out"><br>
<b>6. pop-out</b><br>
<sub>Your head breaks out of the frame</sub><br>
<code>/pop-out</code>
</td>
</tr>
</table>

### The room changes

The background reacts while you keep talking.

<table>
<tr>
<td align="center" valign="top" width="33%">
<img src="assets/effects/neon-outline.gif" width="250" alt="neon-outline"><br>
<b>7. neon-outline</b><br>
<sub>A glowing line draws around you</sub><br>
<code>/neon-outline</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/cutout-sticker.gif" width="250" alt="cutout-sticker"><br>
<b>8. cutout-sticker</b><br>
<sub>Black and white room, torn paper outline</sub><br>
<code>/cutout-sticker</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/spotlight.gif" width="250" alt="spotlight"><br>
<b>9. spotlight</b><br>
<sub>The lights go out, you stay lit</sub><br>
<code>/spotlight</code>
</td>
</tr>
</table>

### Cards, charts and layouts

For the part where you explain something.

<table>
<tr>
<td align="center" valign="top" width="33%">
<img src="assets/effects/float-cards.gif" width="250" alt="float-cards"><br>
<b>10. float-cards</b><br>
<sub>Glass cards pop in around you</sub><br>
<code>/float-cards</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/glass-chart.gif" width="250" alt="glass-chart"><br>
<b>11. glass-chart</b><br>
<sub>A chart grows under your chin</sub><br>
<code>/glass-chart</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/tick-list.gif" width="250" alt="tick-list"><br>
<b>12. tick-list</b><br>
<sub>A checklist ticks off</sub><br>
<code>/tick-list</code>
</td>
</tr>
<tr>
<td align="center" valign="top" width="33%">
<img src="assets/effects/split-screen.gif" width="250" alt="split-screen"><br>
<b>13. split-screen</b><br>
<sub>A headline drops in and you move down</sub><br>
<code>/split-screen</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/glow-card.gif" width="250" alt="glow-card"><br>
<b>14. glow-card</b><br>
<sub>You shrink into a glowing card</sub><br>
<code>/glow-card</code>
</td>
<td align="center" valign="top" width="33%">
<img src="assets/effects/comment-type.gif" width="250" alt="comment-type"><br>
<b>15. comment-type</b><br>
<sub>A comment box types your keyword</sub><br>
<code>/comment-type</code>
</td>
</tr>
</table>

## Install

You need [Claude Code](https://claude.com/claude-code), Python 3.10 or newer and `ffmpeg`.

Windows (PowerShell), run both lines:

```powershell
git clone https://github.com/AkhilPaladugu27/claude-video-effects "$HOME\.claude\video-effects"
python "$HOME\.claude\video-effects\scripts\setup.py"
```

Mac or Linux:

```bash
git clone https://github.com/AkhilPaladugu27/claude-video-effects ~/.claude/video-effects
python3 ~/.claude/video-effects/scripts/setup.py
```

Restart Claude Code. Each effect is now its own command: type `/` and the effect name, for example `/orbit`.

The setup installs the Python packages, downloads the person cut-out model (about 170 MB) and adds 15 commands. If you already have a skill with the same name, it is left as it is.

## Your own words

Say it in plain English and Claude fills it in. These are the parts each effect takes.

| Effect | What you can change |
| --- | --- |
| `behind-word` | The big word and a small line above it |
| `magazine-cover` | Title and three cover lines |
| `count-up` | The number and its label |
| `orbit` | The words that circle you |
| `clone-me`, `pop-out`, `cutout-sticker`, `spotlight` | One label |
| `neon-outline` | No words |
| `float-cards` | Up to four cards, a big value and a small line on each |
| `glass-chart` | Title, names and numbers |
| `tick-list` | Title and up to four steps |
| `split-screen`, `glow-card` | A small line and a big line |
| `comment-type` | Your keyword and the line under it |

```
/glass-chart at 10 seconds: Cost per month, Tool A 22, Tool B 11, This one 0
/tick-list for 5 seconds: Setup, Install, Add voice, Publish
```

## Get the best result

- Shoot vertical, face the camera, and leave some space above your head.
- Keep each effect short: 2 to 4 seconds (10 at most).
- Write the on-screen text in English letters. The fonts have no Telugu or Hindi letters.
- The cut-out runs on your CPU, so one effect takes a minute or more.
- Watch it before you post. Edges near hair, hands or a mic can be rough.
- The text in the previews is example text. Use your own real numbers.

## Rules

You **can**:

- Use these effects in your own videos, including paid client and brand work.
- Change the code for your own edits.

You **cannot**:

- Sell these effects, or a changed copy of them.
- Put them inside a paid product, course, template pack, plugin or app.
- Re-upload this repo as your own.
- Use the preview pictures of Akhil anywhere else.

The full terms are in [LICENSE](LICENSE). Want to use them in something you sell? Message me on [Instagram](https://instagram.com/aiwithakhilpaladugu).

## Credits

Face finder: [YuNet](https://github.com/opencv/opencv_zoo) (MIT). Person cut-out: [U²-Net](https://github.com/xuebinqin/U-2-Net) (Apache 2.0), model file from the [rembg](https://github.com/danielgatis/rembg) releases. Fonts: Anton, Archivo Black and Instrument Serif (SIL OFL, licences in `fonts/`). These keep their own licences.

---

<h3 align="center">New effects and AI video tricks on Instagram</h3>
<p align="center"><a href="https://instagram.com/aiwithakhilpaladugu"><b>Follow @aiwithakhilpaladugu</b></a><br>
If these helped you, give the repo a star.</p>
