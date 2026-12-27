"""Plays a few hundred games to make sure the rules hold and the robot can lose."""
import random
import play as g

random.seed(4)

def match(visitor):
    s = {"board": g.drop([""] * 7, 3, g.BOT), "last": [], "line": [], "over": "", "moves": 0,
         "won": 0, "lost": 0, "drawn": 0, "players": []}
    while not s["over"]:
        before = sum(map(len, s["board"]))
        g.play(s, f"drop {visitor(s['board']) + 1}", "someone")
        assert before < sum(map(len, s["board"])) <= 42
        assert all(len(c) <= 6 for c in s["board"])
    return s["over"]

lucky = [match(lambda b: random.choice(g.moves(b))) for _ in range(60)]
sharp = [match(lambda b: random.choice(g.moves(b)) if sum(map(len, b)) < 4 else g.search(b, g.YOU, 5)[1]) for _ in range(12)]
print("random visitor:", {k: lucky.count(k) for k in ("you", "bot", "draw")})
print("careful visitor:", {k: sharp.count(k) for k in ("you", "bot", "draw")})
assert sharp.count("you") > 0, "nobody can beat the robot"

s = g.load(); s.update(board=["owowow"] + [""] * 6, over="", line=[], players=[])
assert "full" in g.play(s, "drop 1", "someone")
for bad in ("drop 9", "drop 0", "drop 3; rm -rf /", "drop", "$(whoami)"):
    assert "only understand" in g.play(s, bad, "someone")
assert "username" in g.play(s, "drop 2", "a](http://x)")
assert s["players"] == []
print("all good")
