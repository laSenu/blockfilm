# BlockFilm for Roblox Studio

**Tell Claude a story. Get a finished Roblox video.**

BlockFilm is a skill for [Claude Code](https://claude.com/claude-code). It films inside Roblox Studio: worlds, characters that act and talk,
a camera that finds the faces by itself, light, sound, music and captions, then checks the result. You bring the idea and decide what is good.

![worlds](docs/worlds.jpg)
*Pictures from two shorts. Every house, tree, tower and vehicle was modelled by Claude for that story. (The man at the bus stop wears clothes and hair from the Premium wardrobe.)*

## What is inside
Not finished scenes, but **training and tools for Claude**. Every world is built for your story, so no two videos look alike.
- **Worlds:** a clear way from the first idea to a place with depth, light and life, plus tools for nature, rows of houses, rooms, crowds, fire, piles.
- **Own 3D models:** Claude models houses, creatures, vehicles, trees and landscapes by itself. No Blender, no uploads to Roblox. 90 small models are there to fill in.
- **A showpiece in every video:** at least one moment nobody expects, with tools for creatures you can ride, camera flights, slow motion and debris.
- **Characters:** classic blocks: boy, girl, kid with 19 expressive cartoon faces each, 28 actions, hats and glasses, lip sync, blinking, looking at whoever speaks.
- **Camera:** close to epic, push, orbit, follow, free flights. It moves by itself when something stands in the way.
- **Sound:** 30+ effects, footsteps, ambience and five music styles, all made by code, so there is nothing to license.
- **9:16 and 16:9**, one-word captions, loudness for YouTube and TikTok, automatic check for broken things.

## You need
Windows or Mac · Roblox Studio · Claude Code · Python 3.10+ with `pip install numpy pillow scipy` · ffmpeg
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
1. Open Roblox Studio with a new Baseplate.
2. Assistant window > ... > MCP Servers > switch on "Studio as MCP server".
3. Say to Claude: *"Set up BlockFilm and make a 20 second short: in this town, nobody opens the door after midnight."*

Use your own voice (one recording per line) or let Claude install free computer voices (about 700 MB).
Filming takes about one second per frame: a 30 second short needs around 15 minutes. Your own Studio world is put aside meanwhile and comes back afterwards.

<details><summary>For Claude: how to install this for the user</summary>

Run the two commands above. Then check `python --version` (3.10+), `pip install numpy pillow scipy` and `ffmpeg -version`;
offer to install what is missing (Windows: `winget install Gyan.FFmpeg`, Mac: `brew install ffmpeg`). Tell the user to open Roblox Studio with a Baseplate and switch on
"Studio as MCP server" (Assistant window > ... > MCP Servers), then to start a new chat and tell their story.
</details>

## Want more?
BlockFilm Premium goes into full depth: camera, cutting and rhythm, movement, light recipes and colour scripts, sound, art styles, outfits, a self-check with marks
and a measurement of every finished video, plus a wardrobe with 100+ hairstyles and 140+ faces, more light moods and 11 filters. The link is in the video description.

## Licence
Code, models, faces, skies and sounds: MIT, use them in any video, also paid ones. Font Nunito: SIL Open Font License.
Hair and layered clothes are loaded live from the Roblox catalog and belong to their creators.

BlockFilm is an independent project. It is not affiliated with, endorsed or sponsored by Roblox Corporation or Anthropic.
