# Ad video remixer

`python3 tools/remix.py SPEC.json` renders new localized ads into `v/<id>_<lang>.mp4`
(en, es, pt, id, ru, ar) and appends them to `queue.json`. Needs ffmpeg + Pillow (with raqm).
Fonts in `tools/fonts` are SIL OFL (Google Fonts).

Each video = hook segment (big card, pop-in, punch zoom) + 3-4 banner segments + the
localized end card from `A_pov_<lang>.mp4` (2.8 s, "YOUR TURN! / PLAY FREE on Google Play").

## Gameplay clips (`segments[].clip`, `from` = offset inside the window, `dur` seconds)

| clip | window (s) | what's on screen |
|---|---|---|
| day_pigeon | 4.85 | Daytime city, player pigeon dodging the robo eye, SPLAT hits |
| boss_storm | 4.80 | Night, Level 50 boss "Storm Machine", lasers, DIZZY rivals |
| endless_combo | 1.90 | Night endless mode, ZAP!/COMBO! popups |
| slowmo_day | 4.90 | Daytime slow-motion hits, SLOW-MO text at bottom |
| storm_night | 4.60 | Night storm, lightning, crosshair aiming at rivals |
| robo_eye_night | 4.30 | Night, robo eye laser blast, +30 points |
| fly_night | 2.50 | Night flight with a special bird, robo eye |
| fly_day | 2.38 | Daytime flight, hitting pedestrians |
| quests_day | 2.28 | Daytime gameplay |
| streak_night | 2.10 | Night gameplay, robo eye |

`from + dur` must stay inside the window length.

## Writing a concept that hooks and converts
- Segment 1 (hook, 1.5-2.0 s): stop the scroll in the first second. Max ~6 words on `main`,
  optional short `top`. Use curiosity / open loop ("WAIT FOR THE END", "THE BOSS IS COMING"),
  a challenge ("ONLY PROS SURVIVE THIS", "BET YOU CAN'T"), POV / relatable humor, or a direct
  question. The open loop must pay off in a later segment.
- Middle segments (1.8-2.6 s each): fast cuts, escalate (day -> boss -> laser -> combo),
  one short idea per banner.
- Last banner before the end card: call to action or comment bait ("RATE IT 1-10",
  "COMMENT YOUR SCORE", "TAG A FRIEND WHO'D LOSE").
- Total 9-12 s before the 2.8 s end card.
- Honest claims only: no made-up statistics, prizes, or features the game doesn't have.
- No emoji inside banners (fonts can't draw them). Emoji are fine in captions.
- Write natural, native phrasing per language (not word-for-word). Arabic text is not uppercased.
- Captions: follow the style of existing queue.json items for that language (hook line,
  "free on Google Play · link in bio" line, local hashtags; TikTok version is one line).
- Hashtags (since 23 Dec 2026): Instagram allows at most 5 hashtags per post, so every caption
  ends with exactly these 5 fixed tags (no #fyp/#viral/#reels/#explore spam on Instagram):
  - tr Instagram: `#birdiebombs #mobiloyun #androidoyun #oyunönerisi #komikvideolar`
  - tr TikTok:    `#birdiebombs #mobiloyun #oyunönerisi #komik #keşfet`
  - en Instagram: `#birdiebombs #mobilegames #androidgames #gamerecommendation #funnygames`
  - en TikTok:    `#birdiebombs #mobilegames #gamerecommendation #funny #fyp`
  - other languages: max 5 tags too (#birdiebombs + 4 niche local game/humor tags).
- Posting (since 23 Dec 2026): Instagram posts only tr + en (one each per day), TikTok only tr
  (one per day). Other languages are still rendered but not scheduled.
- Pick ideas not listed in `tools/concepts_used.json`, and add the new ones there.

## Turkish (tr)
`tr` is rendered too (Rubik font, Turkish-aware uppercase i->İ). Turkish is the account's home
audience and by far the best performer, so every new concept must include `tr`.

## What the numbers say (Buffer metrics, 30 Nov - 13 Dec 2026)
- Turkish posts got 5-10x the views of other languages on Instagram (A_pov_tr 1.1k, E_meme_tr 970).
- Average watch time is only 4-5 s of 15 s -> keep new ads ~7 s of gameplay + end card (~10 s).
- Best concepts: POV / relatable humor (A_pov, E_meme), birds (G_birds), satisfying (D).
  Weakest: daily wheel / rewards (H_rewards, ~20 views, <2.5 s watched) - don't repeat that angle.
- The one native-feeling, personal post got 21 shares: shareable/tag-a-friend angles beat feature lists.
