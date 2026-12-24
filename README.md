# Split Count

Daily physics-simulation Shorts for YouTube, TikTok and Instagram.

## Layout
- `generator/` – Python scripts that render the videos (numpy + Pillow + ffmpeg)
  - `battle_royale.py` battle-royale (`STEER=.. EAT=.. python3 generator/battle_royale.py OUT SEED BITE TAKE0 [--long]`)
  - `escape_rings.py` escape the spinning rings (`GAP=45 python3 generator/escape_rings.py OUT SEED [--long] [--dry]`)
  - `crown_survival.py` crown survival / lava arc (`python3 generator/crown_survival.py OUT SEED N GROW [--dry]`; seed search via --dry)
  - `sound_barrier.py` speeds up every bounce until Mach 1 (`V0=10 RATE=1.25 python3 generator/sound_barrier.py OUT SEED [--long] [--dry]`; long: `PXA=750 PXB=600 V0=5 RATE=1.045 … --long`)
  - `floor_smash.py` every bounce cracks the floor, 10 floors of stronger materials (`G=4000 HOP=300 HPS=1,1,2,... python3 generator/floor_smash.py OUT SEED [--long] [--dry]`)
  - `battle_royale_2.py` PART 2: 24 country balls (`Z0=3 ZR=22 RMIN=170 python3 generator/battle_royale_2.py OUT SEED 0.06 50`; long: `Z0=25 ZR=2.6 RMIN=200 … OUT 61 0.025 20 --long`; seed search via --dry)
  - `wall_trap.py` every bounce leaves a wall, free space shrinks until trapped (`SPEED=300 python3 generator/wall_trap.py OUT 1 [--dry]`; long: `LIFE=3.5 SPEED=300 … OUT 30 --long`, walls vanish after LIFE s)
  - `plinko.py` plinko race: N balls through a peg board into 7 colored cups, sweeping dropper keeps it close (`python3 generator/plinko.py OUT SEED [--long] [--dry]`; seed search via --dry: margin + last lead flip)
  - `split_race.py` Split PART 2 country race: clones keep their country, first to TARGET wins (`P=0.55 COOL=0.3 python3 generator/split_race.py OUT SEED 1000`; long: `P=0.13 … --long`; seed search via --dry)
  - `team_royale.py` team battle royale: 4 teams × 6 balls, teammates don't eat each other, last team wins (`Z0=3 ZR=22 RMIN=170 python3 generator/team_royale.py OUT SEED 0.06 50`; long: `Z0=30 ZR=4 RMIN=160 BASE=260 … OUT 28 0.02 15 --long`; seed search via --dry)
  - `world_cup.py` World Cup knockout: 16 country balls, 1v1 matches in mini-arenas, R16 → QF → SF → final (`python3 generator/world_cup.py OUT SEED [--long] [--dry]`; defaults tuned: short seed 13, long seed 18; seed search via --dry: final flips)
  - `grow_race.py` grow race: every wall hit = bigger, squeezed balls pop, last color fills the circle (`GROW=10 python3 generator/grow_race.py OUT SEED [--dry]`; seed 11 → 11.6 s)
  - `color_flip.py` color flip: red vs blue, the hitter flips the other ball's color, first to all 20 (`python3 generator/color_flip.py OUT SEED [--dry]`; seed 11 → 10.2 s)
  - `escape_gap.py` escape the gap: 6 country balls, spinning circle with one gap, first one out wins (`GAP=22 python3 generator/escape_gap.py OUT SEED [--dry]`; seed 41 → 10.3 s)
  - `hot_potato.py` hot potato: 8 country balls, every touch passes the bomb, boom every FUSE s, last one wins (`FUSE=1.3 python3 generator/hot_potato.py OUT SEED [--dry]`; seed 30 → 11.6 s)
  - `rising_lava.py` rising lava: 6 country balls, lava rises, touch = pop, last above wins (`SPEED=230 V0=18 ACC=7 LY0=1240 python3 generator/rising_lava.py OUT SEED [--dry]`; seed 95 → 9.0 s)
  - `hp_battle.py` HP battle: 6 color balls, 10 HP each, every wall hit = -1 HP, 0 HP = pop, last color wins (`SPEED=760 HP=10 python3 generator/hp_battle.py OUT SEED [--dry]`; seed 24 → 9.8 s)
  - `tug_of_war.py` tug of war: 40 RED vs 40 BLUE push one sliding wall (run-up × own-space power), crushed side pops (`K=0.01 FB=1.5 python3 generator/tug_of_war.py OUT SEED [--dry]`; seed 74 → 9.7 s)
  - `split_sim.py` short version · `split_long.py` TikTok long version (`python3 generator/split_long.py OUT.mp4 0.165`)
- `videos/` – finished videos, named `YYYY-MM-DD_<idea>_<LANG>.mp4`
- `assets/` – profile picture, banner, watermark

## Strategy (goal: revenue)
- **TikTok first.** Creator Rewards (Germany): 10k followers, 100k views / 30 days, personal account, videos **> 1 minute**.
  → Every day: a short version (8–25 s) for YouTube Shorts + Instagram Reels, and a **long version (61–75 s)** for TikTok.
- **YouTube:** first milestone 500 subs + 3M Shorts views / 90 days (fan funding); ads need 1,000 subs + 20M Shorts views / 90 days from 1 Feb 2027.
- **Every day a genuinely new rule/idea** – no near-duplicates (YouTube "inauthentic content" policy).
- **Double down on winners:** if a video clearly outperforms, make a sequel/"part 2" within 1–2 days.

### Winning formula (from data, 2026-12-03 – applies to every idea)
Channel views per day: 22 Nov 9.2k (split 2000) · 23 Nov 20.4k (battle royale) · 24 Nov 3.4k · 25 Nov 1.8k · 26 Nov 0.6k · 27 Nov 0.4k · 28 Nov 0.1k · 29 Nov 1.4k (sound barrier). ~80 % of all views came from the first two videos.
1. **Viewer picks a side or a number.** Winners let people bet: a color/country to root for, or a number to guess (2000, 10,000, seconds). "One ball + one rule" ideas (snake, walls, floors) stayed at 0.1–1.8k.
2. **Hook in the first second:** the goal + the question on screen at 0:00 (e.g. "PART 2: 24 COUNTRIES", "How fast to 2000?").
3. **A debatable moment:** something people can argue about ("it's a bug", "unfair", close finish) → comments → a comment-driven follow-up.
4. **Rotate the two winning families** – battle royale (colors/countries/teams, elimination) and split/multiply count-up – with at least 2 of every 3 days from these families (each time with a genuinely new twist: new teams, new rule, new arena – never a re-render).
5. **Short version 15–22 s, result in the last 2–4 s**, then a short outro (loop-friendly). Long version: final duel / decision between 0:55 and 1:05.
6. Every 3rd day may be a wildcard (new rule), but it must still satisfy 1–3.
- **Weekly review (Mondays):** pull Metricool analytics, compare platforms and ideas, adjust.

## Daily flow
1. Pick an idea together, approve it.
2. Render the video (1080×1920, 30 fps, with sound).
3. Commit it to `videos/` and push to `main`.
4. Schedule via Metricool using the raw URL:
   `https://raw.githubusercontent.com/splitcountvideos-arch/splitcount/main/videos/<file>.mp4`
   Times (Europe/Berlin): YouTube 18:00 · TikTok 19:00 · Instagram 20:00

## Video log
| Date | Idea | Languages |
|---|---|---|
| 2026-11-22 | Ball splits on every wall hit – how fast to 2000? | EN, DE, TR |
| 2026-11-22 | (v2: texts moved out of the bottom UI zone) TikTok long: 16.5% split chance – 10,000 before 1 minute? (67 s, missed: 63.4 s) | EN |
| 2026-11-23 | Battle royale: 12 colored balls, bigger eats smaller, zone shrinks – short 17 s (LIME wins) | EN |
| 2026-11-23 | TikTok long: battle royale, 65.5 s, final duel decided at 1:01 (PURPLE wins) – `generator/battle_royale.py` | EN |
| 2026-11-24 | Escape 15 spinning rings – short 18 s (gap 100°, seed 25, escaped 15.07 s) | EN |
| 2026-11-24 | Comment-driven: 'No-cheating version' (1 split per real bounce, 0.6 s cooldown) + MVP crown – short 20 s, 2000 in 16.6 s (was 6.1 s) – `generator/split_fair.py` | EN |
| 2026-11-24 | TikTok long: no-cheating to 10,000 (4.0 s cooldown) – 68 s, reached 64.5 s | EN |
| 2026-11-24 | TikTok long: escape 15 rings before 1:00? 64 s, last ring from 0:52, escaped 59.70 s (gap 45°, seed 25) – `generator/escape_rings.py` | EN |
| 2026-11-25 | Comment-driven: 'Can the crown survive?' 60 balls, growing+spinning red lava arc pops balls – short 23 s, crown loses the final duel (#2 at 18.7 s, seed 333) – `generator/crown_survival.py` | EN |
| 2026-11-25 | TikTok long: crown survival, 80 balls, 69 s, final duel from 1:00, crown WINS at 65.4 s (seed 721, grow 180) | EN |
| 2026-11-26 | [simple] Snake ball: touching its own tail = game over, tail grows each bounce – short 19 s, dies at 16.2 s (G=400 GROW=90 seed 7) – `generator/tail_snake.py` | EN |
| 2026-11-26 | [simple] TikTok long: snake ball, can it survive 1:00? 65 s, 24 close calls, dies at 1:00.87 (GROW=30 seed 7) | EN |
| 2026-11-29 | [simple] Sound barrier: ball gets 25% faster every bounce – Mach 1 (1,235 km/h) at 16.1 s, 22 bounces – short 19 s – `generator/sound_barrier.py` | EN |
| 2026-11-29 | [simple] TikTok long: 4.5% faster per bounce, sound barrier before 1:00? 64 s, Mach 1 at 59.2 s (126 bounces, V0=5 PXA=750 PXB=600 seed 2) | EN |
| 2026-11-30 | [simple] Floor smash: every bounce cracks the floor, 10 floors (glass → diamond) – short 17 s, all 10 in 13.3 s, 22 bounces (G=4000 HOP=300 HPS=1,1,2,2,2,2,3,3,3,3 seed 1) – `generator/floor_smash.py` (Marley pick) | EN |
| 2026-11-30 | [simple] TikTok long: floor smash, 10 floors before 1:00? 64 s, diamond breaks at 59.53 s, 65 bounces (G=2600 HOP=320 HPS=3,4,5,6,6,7,8,9,10,12 seed 9) (Marley pick) | EN |
| 2026-12-01 | [complex] Wall paint war: 8 country balls paint the circle wall on every bounce – short 20.5 s (17 s game), TUR wins 26.9% vs GER 24.4%, lead flip at 16.8 s (seed 4) – `generator/wall_paint.py` (Marley pick) | EN |
| 2026-12-01 | [complex] TikTok long: wall paint, who owns most wall at 1:00? 65 s, IND 20.7% vs JPN 20.0%, last lead flip 59.7 s (seed 4) (Marley pick) | EN |
| 2026-12-02 | [simple] Wall trap: every bounce leaves a wall – trapped at 13.97 s, 20 walls – short 17 s (SPEED=300 seed 1) – `generator/wall_trap.py` (Marley pick) | EN |
| 2026-12-02 | [simple] TikTok long: wall trap, walls vanish after 3.5 s – free until 1:00? 68 s, 2 escapes, survives 1:00, trapped at 63.47 s (LIFE=3.5 SPEED=300 seed 30) (Marley pick) | EN |
| 2026-12-03 | Plinko race: 700 balls, 7 cups – short 19 s, YELLOW wins by 2, 16 lead changes (seed 14) – `generator/plinko.py` (Marley pick) | EN |
| 2026-12-03 | TikTok long: plinko, 3,000 balls – 67 s, 30 lead changes, last flip at 1:01.2, RED wins by 1 (seed 5) (Marley pick) | EN |
| 2026-12-04 | Battle Royale PART 2: 24 country balls, bigger eats smaller, zone closes – short 21.7 s, NGA beats IND, final duel 13.2→17.6 s (Z0=3 ZR=22 RMIN=170 seed 7 BITE .06 TAKE0 50) – `generator/battle_royale_2.py` (sequel of top performer, strategy revision; made 3 Dec) | EN |
| 2026-12-04 | TikTok long: Battle Royale PART 2, 69.5 s, top 5 at 0:29, final duel from 0:57, IND beats USA at 1:05.5 (Z0=25 ZR=2.6 RMIN=200 seed 61 BITE .025 TAKE0 20) | EN |
| 2026-12-05 | Split PART 2: 8 country balls, every split keeps its country – first to 1,000 – short 21.7 s, GER 1,000 vs BRA 994, last lead flip 17.8 s (P=0.55 COOL=0.3 seed 3) – `generator/split_race.py` (otomatik seçim) | EN |
| 2026-12-05 | TikTok long: split country race to 1,000, 70.8 s, 13 lead changes, GER beats TUR 1,000–959 at 1:05.8, last flip 1:03.1 (P=0.13 seed 29) (otomatik seçim) | EN |
| 2026-12-06 | Team Battle Royale: 4 teams × 6 balls, last team wins – short 21.6 s, GREEN wins with 1 ball left at 17.5 s, 14 lead changes (Z0=3 ZR=22 RMIN=170 seed 7 BITE .06 TAKE0 50) – `generator/team_royale.py` (otomatik seçim) | EN |
| 2026-12-06 | TikTok long: Team Battle Royale, 68.7 s, last RED ball vs BLUE team from 0:35, RED comeback wins at 1:04.7 (Z0=30 ZR=4 RMIN=160 BASE=260 seed 28 BITE .02 TAKE0 15) (otomatik seçim) | EN |
| 2026-12-07 | World Cup Battle Royale: 16 country balls, 1v1 knockout in mini-arenas – short 21.5 s, final POR vs ARG (7 lead flips), POR wins the cup at 17.9 s (seed 13) – `generator/world_cup.py` (otomatik seçim) | EN |
| 2026-12-07 | TikTok long: World Cup knockout, 67.3 s, final FRA vs BRA from 0:42 with 10 lead flips, FRA wins at 1:03.7 (seed 18) (otomatik seçim) | EN |
| 2026-12-08 | Grow race: 6 color balls, every wall hit = bigger, squeezed balls POP, last color fills the circle – short 11.6 s (loop ending), PURPLE wins, 4 lead flips, pops 7.8–9.2 s (GROW=10 seed 11) – `generator/grow_race.py` (Marley pick) | EN |
| 2026-12-09 | Color flip: 10 RED vs 10 BLUE, the ball that hits flips the other's color – who takes all 20? – short 10.2 s (loop ending), tied 10–10 late, 3 lead flips, RED takes all at 8.2 s (seed 11) – `generator/color_flip.py` (otomatik seçim) | EN |
| 2026-12-10 | Black hole: 6 color balls, a growing black hole in the middle eats every ball it touches – which color survives? – short 11.2 s (loop ending), final duel YELLOW vs ORANGE 5.4→9.2 s, YELLOW survives (SPEED=560 BH0=40 TGROW=18 GROW=12 seed 15) – `generator/black_hole.py` (Marley pick) | EN |
| 2026-12-11 | Escape the gap: 6 country balls in a circle with one spinning gap – which country escapes first? – short 10.3 s (loop ending), USA escapes at 8.2 s (GAP=22 seed 41) – `generator/escape_gap.py` (Marley pick) | EN |
| 2026-12-12 | Hot potato: 8 country balls, every touch passes the BOMB, boom every 1.3 s – which country survives? – short 11.6 s (loop ending), 14 passes, final duel BRA vs GER, BRA survives at 9.6 s (FUSE=1.3 seed 30) – `generator/hot_potato.py` (otomatik seçim; Marley later picked the same idea) | EN |
| 2026-12-13 | HP battle: 6 color balls, 10 HP each, every wall hit = -1 HP – which color survives last? – short 9.8 s (loop ending), 6 lead flips, final duel PURPLE vs GREEN both at 1 HP, PURPLE survives at 7.8 s (seed 24) – `generator/hp_battle.py` (otomatik seçim) | EN |
| 2026-12-14 | Rising lava: 6 country balls bounce, lava rises from the bottom – which country survives longest? – short 9.0 s (loop ending), pops at 0.9/1.9/3.7/5.6 s, final duel IND vs TUR, IND survives at 6.8 s (SPEED=230 V0=18 ACC=7 LY0=1240 seed 95) – `generator/rising_lava.py` (otomatik seçim) | EN |
| 2026-12-15 | Tug of war: 40 RED vs 40 BLUE balls push a sliding wall – which side gets crushed? – short 9.7 s (loop ending), 16 lead flips, back at 50% after 4 s, RED crushed at 7.8 s, BLUE wins (K=0.01 FB=1.5 seed 74) – `generator/tug_of_war.py` (otomatik seçim) | EN |
| 2026-12-16 | Gift catch (Christmas): 6 color balls, gifts fall from the top – first color to 10 gifts wins – short 10.8 s (loop ending), 6 lead flips, PURPLE 10 vs ORANGE 9, last flip at the win 8.8 s (RATE=4.8 seed 30) – `generator/gift_catch.py` (Marley pick, 12-15 idea #3) | EN |
| 2026-12-17 | Laser sweep: 8 country balls, a spinning laser fires every second, touch = pop – which country survives? – short 10.6 s (loop ending), one pop per shot, final duel IND vs USA, IND survives at 8.6 s (P=1.0 OMEGA=1.2 ACC=0.2 seed 56) – `generator/laser_sweep.py` (Marley pick, 12-17 idea #1) | EN |

## Layout rule (safe zone)
Platform UI (username, caption, buttons) covers roughly the bottom 25 % and the right edge of the screen.
Keep all text and the main action between y ≈ 150 and y ≈ 1500 (of 1920). Circle: center y 900, radius 400.

## Idea queue from comments (propose these first)
When a comment sparks an idea, add it here; the daily idea session offers the top item as one of its 3 ideas and removes it once made.
- [done 2026-11-24] 'It's a bug' → no-cheating version (split_fair.py)
- [done 2026-11-25] MVP ball crown → follow one 'hero' ball through a whole video (crown_survival.py)
- [done 2026-12-04] Sequel of the top performer: Battle Royale PART 2 – 24 countries (battle_royale_2.py)
- [done 2026-12-05] Sequel of split 2000 (top performer #2): new twist, e.g. "Split PART 2: every split ball gets a country/color – which color reaches 1,000 first?" or "2000 → 10,000 with 2 balls racing"
- [done 2026-12-06] Battle royale variant: teams (4 teams × 6 balls) – which TEAM survives? (comment your team)

## Current strategy
See `state/strategy_log.md` → "Current strategy" (updated by the Sunday review). Daily/fallback tasks must follow it.

## Learnings (keep updated)
Living notes on what works. Update after every weekly review and every comment session.
- Comments: prefer short, playful replies that ask a follow-up question ("What should we simulate next?") – questions keep threads alive.
- 2026-11-23 (week 1 review): only 1 video live (22 Nov); TikTok 0 views after ~1 day, YouTube no data yet, Instagram post failed (account verification). Metricool analytics lag 1–2 days → judge a video only after ≥48 h. Fix IG verification before counting IG.
- 2026-11-24: First comments came on YouTube. A 'this is a bug' comment started a 5-reply debate → debates drive engagement. Idea queued: 'no-cheating' version (wall-hit cooldown so sliding balls don't split every frame).
- Tech: replying in YouTube Studio via the built-in browser – typing doesn't reach the textarea; use find('Yanıt ekleyin') → form_input on the textbox, then click the 'Yanıtla' button that follows 'İptal'.
- 2026-11-24: TikTok shows 0 views on API-posted videos (new account posted via scheduler from day 1 → likely flagged). Warm-up until 2026-12-01: Marley uses TikTok normally 10–15 min/day; TikTok posts go out with autoPublish=false (Metricool push → Marley posts in the TikTok app, optionally adds a trending sound at low volume). Re-evaluate on 2026-12-02.
- (ended) EXPERIMENT 2026-11-26 → 2026-12-02 (simple vs complex): alternate days. Even dates (26, 28, 30, 2) = SIMPLE (one rule, one question, few objects); odd dates (27, 29, 1) = COMPLEX (many colors/teams, elimination, countries, multi-stage). All 3 daily ideas must match that day's type. Tag each Video log row with [simple]/[complex]. Monday review compares avg views, avg watch time and comments per type and decides the direction.
- 2026-11-30 (week 2 review): Metricool still shows ~0 data – TikTok 0 views on all posts (incl. hand-posted warm-up ones so far), YouTube per-video views not reported, Instagram disconnected since 25 Nov (Reels fail). Not enough data to decide simple vs complex yet; keep experiment to 2 Dec. Action: reconnect Instagram in Metricool; verify YouTube views directly in Studio.
- 2026-12-02: TikTok warm-up check – Metricool still shows 0 views on every TikTok post (hand-posted ones included) → keep autoPublish=false for TikTok; re-check at the Monday review.
- 2026-12-03 (strategy revision): simple-vs-complex experiment inconclusive (one winner each type). What matters is whether viewers can **pick a side or guess a number** → see "Winning formula" under Strategy. The two winners (split 2000, 12-color battle royale) never got a sequel – fixed: Battle Royale PART 2 (24 countries) made on 3 Dec, scheduled 4 Dec. Metricool doesn't report per-video YouTube views (YTVV/YTVP empty) → weekly review uses daily channel views (YTEV02) mapped to that day's video, and Studio numbers when the desktop browser is available.
- 2026-12-03: TikTok still 0 views on every post after 10+ days (also hand-posted) → not a warm-up problem; Marley to check the TikTok account itself (restrictions/violations, account type) before more effort goes into TikTok. Keep autoPublish=false until then.
- 2026-12-07 (week 3 review): YouTube daily views flat at 1.2–1.4k (29 Nov–2 Dec), 3 Dec 0.2k, BR PART 2 (4 Dec) week best at 1.8k – sequels of winners do better than one-ball ideas but far from the 9–20k originals → keep winning formula, push stronger hooks/new arenas. TikTok + Instagram still no data in Metricool (TikTok 0 views, IG disconnected) → YouTube is the only measurable channel.
- 2026-12-07: A viewer called our long, polished reply a "chatgpt ahh response" → replies must be SHORT (≤ 8 words), lowercase-casual, slang ok, one emoji, no em dashes, no explanations. Viewers comment their color/country pick → always ask them to pick for the next one.
- 2026-12-07 stats (YouTube Studio): first short (9 s, single rule) 30.3k views/12 comments = outlier; all others 17–23 s sit at ~0.9–1.45k (snake 272 = flop). Simple-rule days avg ~1.37k vs complex ~1.07k → keep SIMPLE, and test 8–12 s shorts (loops/replays likely drove the 30k). TikTok: only the 2 API posts exist (0 views); notification-mode posts were never actually published in the app → TikTok effectively inactive since 23 Nov.
- 2026-12-17: Metricool Free = 20 posts/month → 14–17 Dec posts failed ("account limit"). Manual fallback that works: in the Claude desktop built-in browser (YouTube Studio, logged in) open /videos/upload?d=ud, then JS: fetch raw GitHub mp4 → File → DataTransfer → set the upload input's files + dispatch 'change'; fill #textbox (title, description) via execCommand insertText; click 'Hayır, çocuklara özel değil'; #next-button ×3; radio PUBLIC; #done-button. Needs Marley's computer on. Gift-catch (16 Dec) published this way → https://youtube.com/shorts/sjJNpRmSMtU. Backlog scheduled in Studio ('Planlayın', 18:00): lava 19 Dec (Gr18vDLkU9U), tug-of-war 21 Dec (N9y6SEEwGw8), laser 23 Dec (qVNwrZNa1-o). Scheduling in Studio means the PC only needs to be on at upload time.
- 2026-12-21: teaser week so far – lava teaser 1.4k, lava answer 1.3k, tug teaser 1.06k, tug answer 0.9k (day 1); 0 comments on all → teaser format didn't raise comments or views vs ~1k baseline yet. Re-check after 25 Dec.
- (add findings here: which ideas/hooks/lengths performed best, which reply styles got likes/replies)

## Comment reply log
`state/reply_log.md` – date, platform, video, comment, our reply, reaction (likes/replies) a few days later.

| 2026-12-18…25 | TEASER WEEK (Marley's pick, idea 1 "guess, answer tomorrow"): teaser days freeze before the final with "STOP! Who wins? Answer tomorrow 18:00" (`generator/teaser.py SRC OUT T`), next day = full video. All 8 scheduled in YouTube Studio at 18:00: 18 lava teaser, 19 lava, 20 tug teaser, 21 tug, 22 laser teaser, 23 laser, 24 hot-potato-2 teaser, 25 hot-potato-2 (seed 33, ARG wins). Studio upload tip: set title/description only after going Geri→Ayrıntılar (initial textboxes get overwritten); date = real click in calendar. | EN |
| 2026-12-24 | Week plan 26 Dec–1 Jan (teaser week got 1.3–1.43k each vs ~1.05k before → keep teaser/answer pairs): 26 wall-paint teaser (cut 8.4 s, TUR 29% with 0.6 s left) / 27 wall paint 9 s game, AUS steals it in the last 0.4 s (seed 2, `wall_paint.py OUT 2 9`, 12.5 s) · 28 plinko teaser (cut 9.3 s) / 29 plinko 300 balls, RED by 2, last flip 9.7 s (N=300 RATE=45 seed 10, 13.3 s) · 30 race-to-2027 teaser (cut 9.95 s, ARG 1,445 vs USA 1,432) / 31 New Year race: 8 countries split to 2,027, USA wins (TITLE=… P=1.0 COOL=0.1 seed 3, 14 s) · 1 Jan split to 2027 "HAPPY 2027!" (remake of the 30k first video, MAX=2027, 8.2 s). All scheduled in YouTube Studio 18:00. | EN |
