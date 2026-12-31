# Trouble

In Blender most words are the same (`frm=` instead of `from=`); special cases: end of `blender.md`.

| what you see | what to do |
|---|---|
| something is not installed | `BF setup` shows it, ask the user once, then `BF setup --install` |
| installer needs a click or a password | tell the user what the window asks for; wait; `BF setup` again |
| Blender not found though it is there | `BLENDER` = path of the program as environment variable, or `"blender": "path"` in `~/.blockfilm/config.json` |
| "No open place found" | open a place in Studio; Assistant window > ... > MCP Servers > Studio as MCP server on |
| "Several places are open" | `--studio NAME` on every command |
| setup says models do not load | Studio was updated or a second version runs: run `BF setup` again, it copies the files into the Studio that is running |
| white pictures | Studio is minimised: restore the window, it may stay behind others |
| Studio says it is out of date | the user must close all Studio windows, install the update, open the place again, then `BF setup` |
| BLOCKED shot | other angle, move the person 2-3 studs away from walls and trees, size="close", or cam from/look |
| camera moved by itself and you do not like it | set your own angle that is free, or `lock=true` |
| person floats or sinks | hills need `P.ground=function(x,z)` with the same formula as the ground model; flat steps are found by themselves up to knee height, higher ones need `y=`: `{3,-20,y=2.4,face=0}` |
| rider slides off the thing he rides | `pos=function(t)` must ask the thing at the same moment (`Q.spot(...)`), and the thing must be moved in `P.live` |
| "models: ..." error | the message names file and line in models/; profile of `lathe` from bottom to top, at least 3 points for a plate |
| own model black or dirty | `Model(name, ao=0)` for ground, smaller `ao=` for small things |
| picture burned out | sun straight in the camera on water or white: turn it, take away `shine`, lower `bright` or bloom |
| sits beside the chair | the sitting point is the middle of the seat: move pos, check with `BF sheet TIME` |
| thing in the hand looks odd | `hold={"Mug", cf=A(0,90,0), y=.1, s=.8}` |
| hair or clothes missing | Roblox did not answer in time (needs internet): run the command again |
| a word is not found | the word must be written as in story.txt; look at the list `BF voice` prints |
| "only 3/9 words recognised" | recording too quiet or not the text: listen to that line |
| face too dark | `key=1.5` in the shot, or turn the person towards the light |
| picture too bright | light option with `base=` and lower `bright` |
| a big flat ground turns white in the sun | `BF.part(...,{mat=Enum.Material.Grass})` or Sand, not the smooth standard |
| Studio got slow | `BF close`, then go on |

Everything that belongs to BlockFilm in Studio: Workspace.BlockFilm, ServerStorage.BlockFilm_Stash (the user's own world while filming), effects in Lighting named BF_*. If something stopped halfway, `BF close` cleans up.
