# Saving Mr. Saymaz · Ulti points and the English League

Saving Mr. Saymaz uses the same English League protocol as SnowPax, Wordramp and solMaxima
(start, claim, pools, roster; League v11.7.0 or later). A stage won with good English adds Ulti
points to the student's **(grade, team)** pool. The League decides every point value, how long
points last and the daily limits; the game only says which win it claims. It never sends a points
value and holds no key or secret. This game's League id is **`savingsaymaz`**.

Ulti points are not spent in the game. The coins stay the game's own money for powers. The browser
keeps only the League's last reply (to show offline), the start tickets of stages in progress and an
outbox of wins waiting to be sent.

## Teams

The game's four element teams are the League's houses:

| Game crest | League team |
|---|---|
| Fire | `gryffindor` (Gryffindor) |
| Wind | `hufflepuff` (Hufflepuff) |
| Leaf | `slytherin` (Slytherin) |
| Water | `ravenclaw` (Ravenclaw) |

## Which wins are claimed

- **A stage won** (Mr. Saymaz rescued):
  - **Relaxed: at least 55%** of the stage's words or cards right the first time.
  - **Challenge: at least 65%** right the first time.
  - These are the same in all of Mr. Saymaz's games. Answers looked up elsewhere (the player left the game
    while the question was on screen, or the page was translated) are not first time.
- A stage has three parts and is claimed once, after Part 3. A lost part that is tried again keeps
  the stage's ticket, as does a part continued with an extra life. Starting a new stage drops the
  old ticket, and the new stage gets a new one.
- Below the rule, the results say why in one line, for example "Ulti points need 55% right first
  time (you got 52%). Try again for your team!".
- Replays count again; the League's daily limits decide how many.

## Configuration

The Vercel deploy has `config.js`:

```js
window.SAYMAZ_CONFIG = { ultiApi: 'https://mrsaymaz.netlify.app/api/ulti' };
```

It is not built into the game, so it can be edited on Vercel without a rebuild. With
`ultiApi: ''` (or no `config.js`, as in the Claude artifact) the copy is practice-only: no Ulti on
the team buttons, no "Who are you?", no Ulti lines and no network requests.

## Requests (all POST JSON, 8-second timeout)

- **Start**, when a stage begins: `{action:'start', game:'savingsaymaz', grade, team, arena, pace, unit, device, student?}`.
  `arena` is the stage: 0 Word Pairs, 1 Sentence Blocks, 2 Sentences. If the device was offline at
  the start, it asks again during the stage.
- **Claim**, only after a win that counts: `{action:'claim', ticket, device}`. A network error, a 5xx
  or `retry: true` keeps the win in an outbox, sent again when the game next opens. A 4xx refusal is
  final.
- **Pools**: `{action:'pools', grade}` when the start screen opens and when the lesson's grade
  changes; each team button shows its live Ulti for that grade.
- **Roster** ("Who are you?"): `{action:'roster', grade}`, when the picker opens. Only well-formed
  entries are kept (id, name, class of that grade, team). Names come from the League at play time;
  none are in the game's code. The last good list per grade is kept on the device.
- **Device**: a random 24-character id, made once per device.

## What students see

- **Who are you?** With the League on, the first Play on a device asks the student to tap their class
  and then their name (only the chosen team's names, in Turkish alphabetical order, two columns of big
  buttons), then "Are you Çağan Demir?" with "Your wins add Ulti to Grade 5 Gryffindor.". A grade
  with one class for that team goes straight to the names. "Not here? Show everyone" opens every grade
  and team; "Not on the list? Play without a name" plays as before and is remembered. A student who
  picks a name from another team plays for their own League team.
- **The pill** beside "Your team": "Çağan · 5-A  Change", or "Who are you?  Choose". Students sharing
  a tablet tap it to switch.
- **Team buttons** show each team's live Ulti for the lesson's grade.
- **After a win**: the stage-cleared screen and the results say "Sending your win to the English
  League…", then "+N Ulti for Grade 5 Gryffindor!" or one line for any other outcome (daily limits,
  offline, too fast, expired ticket).

## The League line

For the `games` section of the ULTI block in the Apps Script:

```
savingsaymaz: { points: { relaxed: [6, 8, 10], challenge: [9, 11, 13] }, deviceDailyWins: 4, minSeconds: 150 },
```

- **points**: one value per stage (Word Pairs, Sentence Blocks, Sentences). A stage is about 10
  minutes, like a SnowPax stage, so the values match SnowPax's; later stages ask for more English;
  Challenge is worth 3 more.
- **deviceDailyWins: 4**: four stage wins a day count on one device, about 40 minutes of play.
- **minSeconds: 150**: see "The shortest honest win" below.

## The shortest honest win

A scripted perfect player (every answer right the first time, every move made the instant the board
allowed it, no reading time) played each stage in the real game, timed from the start ticket to the
win:

| Stage | Pace | Start ticket to the win |
|---|---|---|
| Stage 1 · Word Pairs | Relaxed | 193 s |
| Stage 1 · Word Pairs | Challenge | 206 s |
| Stage 2 · Sentence Blocks | Relaxed | 495 s |
| Stage 3 · Sentences | Relaxed | 348 s |

Stage 1 is the shortest, so `minSeconds: 150` leaves a margin of about 40 seconds under the fastest
perfect win, while refusing anything faster than the game's own animations allow. A real student
also needs time to read the words and plan moves, so honest wins take much longer.

Nothing else on the League side needs to change; "Who are you?" uses the existing roster.
