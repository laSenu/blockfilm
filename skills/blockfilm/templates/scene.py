# The whole film for Blender. Times: seconds, or "L3" (line 3 starts), "L3.end", "L3:door" (the word door in line 3), each with +0.2 / -0.2
# x = right, y = up, z = towards the viewer. A person is 5.2 high. Everything it can do: references/blender.md
# This example only shows how the parts work together. Build your own places for your own story.
def street(P):
    put("Street"); part((900, 1, 900), (0, -7, 0), "#3b4468", r=0)
    for i in range(9):
        put(f"House{i % 3}", (-60 + i * 14.5, 0, -6)); put(f"House{(i + 1) % 3}", (60 - i * 14.5, 0, 38), 180)
    for i in range(-2, 3): put("StreetLamp", (i * 24 + 6, 0, 5), 90); lamp((i * 24 + 6, 10.4, 6.6), "#ffce8c", 4, .8)
    scatter(["TrashBin", "CardboardBox", "BushSmall"], 9, (-50, 50, -3.4, -2), 7, s=(.7, .9))
    # the showpiece: something bigger than the houses looks over the roof at the last line. It is hidden far below until then
    body = [part((17, 22, 12), (0, -90, 0), "#241d3f", "ball"), part((4, 7, 4), (0, -90, 0), "#241d3f", "cone"), part((4, 7, 4), (0, -90, 0), "#241d3f", "cone")]
    eyes = [part((4.4, 4.4, 2), (0, -90, 0), "#ffe278", "ball", glow=2.2, shadow=False) for _ in "ab"]; pupils = [part((.9, 3.2, .8), (0, -90, 0), "#15101f", "ball", shadow=False) for _ in "ab"]
    fingers = [part((1.5, 3.6, 1.7), (0, -90, 0), "#3a3060", r=.7) for _ in range(6)]
    def live(t):
        u = spring("L5", t, 3.4, 5); x, y = -15 + wob(t, .12) * .5, -14 + 43 * u; lid = 1 - .94 * max(0, 1 - abs(t - T("L5+1.3")) / .09)      # one blink, late: it is alive
        place(body[0], (x, y, -20)); [place(body[k], (x + s * 5.6, y + 10.5, -20), (0, 0, -s * 18)) for k, s in ((1, -1), (2, 1))]
        for i, s in enumerate((-1, 1)): place(eyes[i], (x + s * 3.5, y + 2.6, -14.2), (25, 0, 0), (1, lid, 1)); place(pupils[i], (x + s * 3.5 + .5 * ease("L5+0.5", "L5+0.8", t), y + 1.6, -13.1), (25, 0, 0), (1, lid, 1))
        for i, f in enumerate(fingers): g = spring(T("L5+0.7") + .07 * i, t, 9, 15); place(f, (x + (-9.2 if i < 3 else 5.6) + (i % 3) * 1.8, 24.2 + (i % 3 == 1) * .5 - 34 * (1 - g), -11.5), (28, 0, 0))
    P.live = live; return dict(corner=(-16, 2, 90), door=(-3, 2.4, 0))
def hall(P):
    room(P, 20, 14, wall="#8f8ab8", floor="#6d5248", trim="#5f5a8c", ceiling="#b4aed0", window=[-5.6], view="#26306a")      # the side towards the camera is open
    put("Door", (5, 0, -6.9)); put("Cupboard", (-1, 0, -6)); put("Rug", (1, .03, 0), tint="#be5054"); put("Plant", (-8.4, 0, -5)); board(2.4, 1.8, (-1, 6.8, -6.85), "KNOCK KNOCK", back="#f0e6d2")
    lamp((1, 8.6, 1), "#ffd6a0", 2.4, 1.2); part((2, .4, 2), (1, 10.3, 1), "#ffe9c4", "cyl", glow=5, shadow=False)
    return dict(door=(5, -4, 180))
film = dict(
    format="9:16",                       # or "16:9"
    music=[(0, "mystery"), ("L4.end", "none"), ("L5", "epic")],      # tropic | mystery | calm | epic | groove | none
    cast=dict(
        max=dict(type="boy", shirt="hoodie_yellow", pants="jeans", hair="messy", haircolor="brown", skin="warm"),
        zoe=dict(type="girl", shirt="sweater_blue", pants="jeans_dark", hair="long", haircolor="black", skin="light")),
    places=dict(street=(street, "night", "outside"), home=(hall, "inside_night", "room")),
    tail=1.4,
    shots=[
        dict(at=0, place="street", who=dict(max=[dict(pos="corner", to="door", by="L2", act="phone", hold=dict(model="Phone", text="12:01")), dict(at="L2+0.2", look="camera", hold="")]),
             cam=dict(fly=[dict(pos=(34, 30, 40), look=(-10, 8, -6), fov=44), dict(at="L1:door", pos=(12, 7, 20), look=(-8, 7, -6), roll=-7), dict(pos=(1, 4, 13), look="max", fov=40)])),
        dict(at="L2+0.1", cam=dict(size="close", on="max", angle=22, move="pull")),
        dict(at="L3-0.3", place="home", trans="whip", who=dict(max=[dict(pos=(-2.6, 1.4, 20), act="phone", hold="Phone"), dict(at="L4", act="shrug", hold="", face="brow")], zoe=dict(pos=(2, 1.2, -20), act="handsonhips")),
             cam=dict(size="medium", on=["max", "zoe"])),
        dict(at="L4", cam=dict(size="close", on="max", angle=20)),
        dict(at="L4.end", who=dict(max=dict(pos=(-2.6, 1.4, 20), face="worried", look="ahead"), zoe=[dict(pos=(2, 1.2, -20), look="ahead"), dict(at="L4.end+0.2", face="wow", act="shock")]),
             cam=dict(size="medium", on="zoe", angle=-15, move="push", amount=2), sounds=[("L4.end+0.15", "knock", 1.4)]),
        dict(at="L5-0.1", place="street", trans="zoom", cam=dict(fly=[dict(pos=(-6, 3, 24), look=(-14, 13, -10), fov=58), dict(pos=(-12, 2.4, 16), look=(-15, 21, -12), fov=74)]),
             sounds=[("L5+0.1", "roar", .7)], fx=lambda t, X: shake([("L5+0.1", 2)])),
    ])
