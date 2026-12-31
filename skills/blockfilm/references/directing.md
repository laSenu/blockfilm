# Directing

**Every video has a showpiece** (`flex.md`): at least one moment that nobody expects from a Roblox video. Plan it first.

## Shots: one sentence, one picture
| moment | camera |
|---|---|
| first picture | hero in `medium` or `full`, angle 20-35, something already happening |
| new place | `wide` or a free flight of 1.5-2.5 s, a person in it for scale, then closer |
| dialogue | speaker `medium` or `close`, other person next; two-shot `on={"a","b"}` at the start and whenever both matter |
| reaction | `close` on the one who does NOT speak. Often funnier than the line |
| object matters | hold it to the camera, or `size="close", on={x,y,z}`, at least 1 s readable |
| punchline | hard cut to `close` on the last word, or stay `wide` and let it happen small in the background |
| power, danger | from below (`height=-2`); small and lonely: from above (`height=5`, `wide`) |
| walking and talking | `full` or `medium`, angle 30: the camera follows |

## Cutting
- 1.2-3 s per shot, dialogue 1-2.5 s. After three quick cuts a longer shot feels luxurious.
- Every cut changes size **and** angle (by 30 degrees or more). Same side of the line between two people: if A looks right, B looks left.
- Cut **on** the action (hand reaches, head turns, box lands) or on a stressed word, not in the pause after it. Reactions start 0.1-0.2 s before the end of the line that causes them (`at="L4.end-0.15"`).
- J-cut: the next picture may come 0.2-0.3 s before the next line. It hides the join and gives flow.
- `whip` only for a jump in place or time, at most two or three per short. `flash` once at most. Most cuts are plain.
- A big reveal: cover it (door, box, somebody in front, black), stop the music, then the LARGEST picture is simply there. Riser before, boom on it.

## Liveliness: the difference between a slideshow and a film
- Start scenes in the middle of a job: `work`, `hold`, `phone`, carrying a box (`act="hold"` with `to`). People talk while they do something.
- Give the listener a small action on a word: `{at="L3:ducks", act="facepalm"}`. One gesture per sentence and person is enough.
- Somebody always moves: walk in, sit down, turn round, put something down. In towns and schools add one or two quiet extras in the background (`cast` people with walk, phone, work; no waving at the camera).
- Something changes visibly through the film: a pile grows, the light goes from day to golden to night, the room gets messier. First and last picture must look different.
- Dry humour: the absurd thing drops in, the hero looks at it (0.4 s), then at the camera or on with the job. No jumping, no cheering.
- Small joys: a mug lands exactly on the word, a note swings in, a light goes on. One per sentence, always with its sound.
- A contact needs three things: movement into it, a sound on the frame, something that reacts (shake, bounce, dust with `BF.burst`).

- **Movement is never even:** wind-up, fast action, overshoot, settle (`BF.whip`, `BF.spring`, `BF.ease`). Curves instead of straight lines. Heavy things are slow. Look first, then the hand.
- **Not one slow push after another.** Some shots stand still, some follow, one flies (`cam={fly={...}}`). Every move starts on a word and arrives.

## Light and colour
- Choose light for the feeling: day = normal, morning = hope, golden = big feelings, night = secret or danger, inside_night = cosy or alone.
- Warm against cool gives depth: warm windows, lamps or a fire in a blue night; the hero warm in front of cool walls.
- Sun from the side or slightly from behind people, shade bluish or violet, never grey. More: `light.md`.
- One leading colour per place, one signal colour for what matters. Do not use every colour everywhere.
- Turn the camera until something is close in front, the person in the middle and something far behind.

## 9:16 and 16:9
- 9:16: people fill the height, two people stand close (3-4.5 studs apart), heads in the upper half, captions at 71 %.
- 16:9: wide compositions, more place in the picture, cuts a little slower, two-shots carry dialogue.

## Sound
- Voice first. Effects on every visible contact, music only as a floor. Silence before the punchline is the strongest effect you have.
- Do not put an effect on every word. If everything pops, nothing pops.
