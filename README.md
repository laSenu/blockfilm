# BlockFilm for Roblox Studio and Blender

**Tell Claude a story. Get a finished Roblox video.**

BlockFilm is a skill for [Claude Code](https://claude.com/claude-code). It films inside **Roblox Studio or Blender**, whatever you like better: worlds, characters that act and talk,
a camera that finds the faces by itself, light, sound, music and captions, then checks the result. You bring the idea and decide what is good.

![worlds](docs/worlds.jpg)
*Pictures from two shorts. Every house, tree, tower and vehicle was modelled by Claude for that story. (The man at the bus stop wears clothes and hair from the Premium wardrobe.)*

![blender](docs/blender.jpg)
*Filmed in Blender with the same skill. (The slow motion with the flying cake is from Premium.)*

## What is inside
Not finished scenes, but **training and tools for Claude**. Every world is built for your story, so no two videos look alike.
- **Worlds:** a clear way from the first idea to a place with depth, light and life, plus tools for nature, rows of houses, rooms, crowds, fire, piles.
- **Own 3D models:** Claude models houses, creatures, vehicles, trees and landscapes by itself. No uploads to Roblox. 90 small models are there to fill in.
- **A showpiece in every video:** at least one moment nobody expects, with tools for creatures you can ride, camera flights, slow motion and debris.
- **Characters:** classic blocks: boy, girl, kid with 19 expressive cartoon faces each, 28 actions, hats and glasses, lip sync, blinking, looking at whoever speaks.
- **Camera:** close to epic, push, orbit, follow, free flights. It moves by itself when something stands in the way.
- **Roblox Studio or Blender:** the same way of working in both. Blender also gives you a normal `.blend`: every shot a camera, every cut a marker, everything keyed, so you can go on by hand. Claude can film in your own `.blend` too.
- **Sound:** 30+ effects, footsteps, ambience and five music styles, all made by code, so there is nothing to license.
- **9:16 and 16:9**, one-word captions, loudness for YouTube and TikTok, automatic check for broken things.

## You need
Windows or Mac · Claude Code · Roblox Studio **or** Blender 4.2+ · Python 3.10+ · ffmpeg. **Claude checks what is missing and installs it for you after you say yes.**
(tested on Windows; Mac is not tested yet)

## Install
**The easy way:** copy the link of this page, paste it into Claude Code and write: *"install this skill"*. Claude does the rest.

**By hand:**
```
claude plugin marketplace add laSenu/blockfilm
claude plugin install blockfilm@blockfilm
```
Then start a new chat, so Claude sees the skill.

## First video
Say to Claude: *"Make a 20 second short with BlockFilm: in this town, nobody opens the door after midnight."* Add *"in Blender"* if you want it there.

Claude looks at your computer first and tells you if something is missing. For Roblox Studio you do two clicks yourself: open a new Baseplate, then Assistant window > ... > MCP Servers > "Studio as MCP server" on.

Use your own voice (one recording per line) or let Claude install free computer voices (about 700 MB).
Filming takes up to one second per frame: a 30 second short needs around 5 to 15 minutes. Your own Studio world is put aside meanwhile and comes back afterwards.

<details><summary>For Claude: how to install this for the user</summary>

Run the two commands above. Then run `scripts/bf.py setup` of the installed skill: it lists what is there and what is missing. Tell the user casually what is missing and what it is for,
ask "shall I install all of this right now?" and only after their yes run `bf.py setup --install` (add `--voice` for the free voices, `--engine studio|blender|both` if neither program is there).
No Python yet: offer that first (Windows: `winget install -e --id Python.Python.3.12`, Mac: `brew install python`).
For Roblox Studio: tell the user to open a Baseplate and switch on "Studio as MCP server" (Assistant window > ... > MCP Servers). Then: start a new chat and tell the story.
</details>

## Want more?
BlockFilm Premium goes into full depth, in Roblox Studio and in Blender: camera with dolly zoom, crane, chase, slow motion and focus pulls, cutting and rhythm, movement, light recipes and colour scripts, sound, art styles, outfits, a self-check with marks
and a measurement of every finished video, plus a wardrobe with 100+ hairstyles and 140+ faces, more light moods and 11 filters. The link is in the video description.

## Licence
Code, models, faces, skies and sounds: MIT, use them in any video, also paid ones. Font Nunito: SIL Open Font License.
Hair and layered clothes are loaded live from the Roblox catalog and belong to their creators.

## Disclaimer
BlockFilm is a tool, not a promise. It helps Claude make Roblox animations, but every result is different. What you get depends on your story, your prompts, your feedback, your Claude version and plan, and your computer.

- No guaranteed results. I do not promise perfect videos, views, viral hits, subscribers or income. My videos and screenshots are examples, not a guarantee.
- AI makes mistakes. Check what Claude does before you allow it, back up your projects, and look at every video before you publish it.
- You are responsible for what you make and publish, and for following the rules of Roblox, YouTube, TikTok, Anthropic and any other service you use.
- Other services can change. If Claude, Roblox Studio or Blender change something, parts of BlockFilm may stop working. I cannot promise updates or support.
- Provided "as is", without warranty. As far as the law allows, I am not liable for damage, lost data, lost income, or problems with your accounts that come from using BlockFilm.
- Your legal rights stay. Nothing here limits rights you have by law, for example as a consumer, or liability that cannot be excluded by law.

BlockFilm is an independent project. It is not affiliated with, endorsed or sponsored by Roblox Corporation or Anthropic.
