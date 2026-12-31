# Their taste, not ours

BlockFilm solves the technical problems so that the user's idea and style get all the attention. **Two users must never end up with
videos that look alike.** It brings tools and training, no finished worlds. What it does ship (clothes, small models, light values, shot rules) is a starting point.

## First video: find their taste
The short first talk in `start.md` (once per user) comes before this. Here it is about THIS video: ask only what is still open. Do not hand out a form. Talk, in their language, two or three questions at a time, skip what they already told you:
- What is the story, and what should people feel at the end?
- Which videos, games, films or drawings do they love? What about them? What do they find ugly or boring?
- Loud or calm, cute or dark, funny or serious, clean or rough? A colour they always come back to?
- What are they good at themselves (drawing, voice, building, music, jokes)? Give that a place in the video.
If they say "you decide": offer three clearly different directions for THEIR story, each one sentence plus one test picture.

Write the result to `taste.md` in their video folder (`BF new` makes an empty one): loves, hates, colours, light, pace, humour, characters, own skills, decisions.
Read it before every video. After every reaction ("too fast", "love that light") add it. What they say later beats what is written there.

## Leave room
- Story first. A strong idea in a simple look beats a perfect look without an idea. If the idea is thin, help there before touching the look.
- Never answer an unusual idea with "that is not included". Find a way: build it from parts, change a model, draw a texture, write new Lua,
  use light, camera or sound. Say honestly what will look simpler than they imagine.
- Any genre, tone, format, length and language. The default recipe (fast cuts, dry humour) is one style. A slow, quiet, dark or strange
  video needs other numbers.
- Three kinds of rules. **Technical** (face not blocked, captions readable, sound in sync, nothing flickers): always. **Defaults** (shot length,
  light, motion, the limits in the final check): change them when their taste asks for it, say so once, and do not "repair" it back when
  the check says WEAK for exactly that reason. **Taste**: theirs alone.
- Suggest, do not overrule. One suggestion with a reason, then do it their way.
- Their own things come first: own models, drawings, outfits, voice, music, recurring hero, running jokes.

## People plain, story bold. A world cannot break.
**The standard cast is simple:** human block people (R6, girls with a slim waist), calm hair, plain clothes, one clear colour each. Their own character
or style always comes first. Crazy hair, costumes and object heads only when the user asks for them; the surprise belongs into story, action and camera.
In every style: the viewer recognises the character again at once
(one strong feature), and the face can still act.
**The world has to hold.** It may be strange, colourful, impossible, but never broken, because a bug pulls everyone out of the story.
Before every render look at the sheet for: flicker (two surfaces in the same place), floating things, things stuck inside each other,
gaps and the edge of the world, wrong size next to a character, feet in or above the ground, blank or mirrored signs, camera in a wall.
`BF sheet` finds the first two by itself (lines starting with `! place`), the rest only your eyes see. Fix all of them first. This is technical, not taste.


## Before you show a video
Ask yourself: could this have been anybody's video? If yes, find the one thing only this user would have done, and make it bigger.
