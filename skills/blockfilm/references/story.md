# Story

## Shape that works in 25-60 seconds
1. **Hook, 0-3 s:** an impossible rule said as if it were normal, or a disaster in one sentence. "In this town, nobody opens the door after midnight." / "I accidentally adopted four hundred ducks."
2. **One person and what they want.** One name. One sentence.
3. **It gets worse, twice.** Each step bigger or stranger than the last, with numbers and things you can see.
4. **Turn:** a detail from the beginning comes back with a new meaning.
5. **Last line short.** Stop on the strongest picture. No moral, no summary. An open question or a loop back to the first line is good.

## Shape for 8-20 seconds
One joke, four to six short lines: **picture that raises a question** (someone sits in a parcel) -> **the reason, said dryly** -> **a second person makes it worse with one fact** -> **last line or picture that turns it**. No introduction, no names that are not needed, one place.

## Lines
- 70-90 words for 30 s. 3.5-4.5 words per second is lively, not rushed.
- One picture per sentence. If you cannot film a sentence, rewrite it ("he felt weird" -> "his shadow waved first").
- Exact beats vague: "four hundred and twelve ducks", not "many ducks".
- Dialogue: people interrupt, answer with two words, say the wrong thing. No explaining to the viewer.
- Teenager test: would a 16-year-old send this to a friend? Cut cute words, cut exclamation marks, cut "suddenly".
- Write numbers and times as words, the voice reads them better.
- Silence is a joke too: `(pause 0.7)` before the punchline.

## Check before you show it
Read only the first line: do you want the second? Read only the last: is it a surprise that still makes sense? Delete the sentence nobody would miss.

## story.txt
```
NARRATOR: off-screen voice
max: a cast name from scene.lua, lower case
(pause 0.6)                      silence before the next line (normal gap 0.16 s)
@voice max = am_puck 1.1         computer voice and speed for a speaker
# comment
```
Own recordings: `voice/1.mp3`, `voice/2.mp3` ... one file per line. They are never overwritten, silence at the ends is cut off by itself.
Computer voices (English): am_michael am_puck am_onyx am_fenrir am_echo · af_heart af_nova af_bella af_sky · bm_george bm_fable · bf_emma bf_lily
