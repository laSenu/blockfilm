# Light and colour

**Filming in Blender?** Read this for the ideas and the order of work. The functions written as `BF.x` / Lua and the light table are for Studio; what there is in Blender stands in `blender.md`.

Light decides more about quality than the models. **Light first, then details.**

## Moods
`light="golden"` in a place or a shot: `day morning golden night inside inside_night`. They are starting values. Every video gets its own:
```lua
light = { base="golden", sun={16,17.2}, bright=3.4, amb=C(74,60,108), cc={.2,.14,C(255,240,226),0} }
```
| field | meaning | useful range |
|---|---|---|
| `sky` | day sunset night | must fit the sun |
| `sun={latitude,clock}` | direction. clock 6/18 = horizon, 12 = above. latitude turns it sideways | 15.5-17.3 for long shadows |
| `bright` | sun strength | day 3-4.5, dusk 2.5-4, night .3-.9 |
| `amb`, `out` | colour INSIDE the shade (closed / open sky) | bluish or violet, sum 200-400 |
| `top` | extra colour on what looks to the sun | (90,48,0) warm |
| `soft` | shadow edge | .1 hard summer, .4 soft, .9 cloudy |
| `atm={colour,decay,haze,glare,density}` | air | haze .3-2.2, density .12-.35. Too much = everything one colour |
| `cc={contrast,saturation,tint,brightness}` | grading | contrast .1-.25, saturation -.2 to .25 |
| `bloom={strength,size,threshold}` | glow | .4-.8, threshold above 1.2, otherwise faces glow |
| `rays`, `key`, `lamps` | sun rays, light on the face from the camera side, lamps on | rays 0-.1, key .2-1 |

## The order
time of day -> sun from the SIDE (30-70 degrees to the camera) -> shade colour -> air -> grading -> lamps -> rays. After each step one picture. Change one thing at a time.

## Rules that always help
- **Warm light, cool shade** (or the other way round). Grey shade looks like a default game. Never equal strength: one leads.
- **The face is the brightest or the most contrasty thing** of its picture. Squint: do you see who matters? If not: `key`, a lamp, a darker background, not more brightness overall.
- Light **behind** people (sun in front of the camera, a bit to the side) gives golden edges and depth. Light from behind the camera makes everything flat.
- Dark in front, light in the middle, pale far away. Or light doorway, dark room.
- A lamp needs a **visible reason** (bulb, window, fire, screen). Small ranges (10-26), several weak ones instead of one strong one. Near white walls weaker.
- **One colour mood per place**, the accent only once. Between scenes change it clearly, so that one feels time or fear passing.
- Darkness needs a second colour: black-blue with one warm window; not simply less light.
- **Time passes:** `BF.daylight(t,{{0,"day"},{4,"night"}})` in `live`, see `flex.md`. Own night moods keep the clock between 11 and 14 (the sky picture makes the night); a clock of 18-5 gives a black sky. No more than 3 hard light jumps per second.
- Parts named `Win` (windows from shape.py) glow when the mood has `lamps=true` and are hidden by day.
- Light can act: goes out on a word, a cloud passes (animate a lamp in `live`), a door opens and throws a strip, lightning = two frames bright.
