"""Four in a row, played through GitHub issues.

A visitor opens an issue called "drop 4". The workflow runs this file, which
drops an orange disc in column 4, lets the robot answer, redraws the board and
updates the README. No packages needed.

    python game/play.py move "drop 4" some-user    play one move
    python game/play.py draw                       redraw the current board
"""
import json, os, random, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "game", "state.json")
README = os.path.join(ROOT, "README.md")
ASSETS = os.path.join(ROOT, "assets")
COLS, ROWS, YOU, BOT = 7, 6, "o", "w"
REPO = "Leader437/Leader437"
DEPTH = 3  # how far the robot looks ahead. Higher is meaner.

LINES = [[(c + dc * i, r + dr * i) for i in range(4)]
         for c in range(COLS) for r in range(ROWS)
         for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1))
         if 0 <= c + dc * 3 < COLS and 0 <= r + dr * 3 < ROWS]


# ---- rules -------------------------------------------------------------
def at(b, c, r):
    return b[c][r] if r < len(b[c]) else ""

def winner(b):
    for line in LINES:
        a = at(b, *line[0])
        if a and all(at(b, c, r) == a for c, r in line):
            return a, line
    return None, []

def moves(b):
    return [c for c in (3, 2, 4, 1, 5, 0, 6) if len(b[c]) < ROWS]

def drop(b, c, who):
    return [col + who if i == c else col for i, col in enumerate(b)]

def score(b, me):
    foe, s = (YOU if me == BOT else BOT), 0
    for line in LINES:
        cells = [at(b, c, r) for c, r in line]
        mine, theirs = cells.count(me), cells.count(foe)
        if not theirs:
            s += (0, 1, 5, 25, 0)[mine]
        elif not mine:
            s -= (0, 1, 5, 25, 0)[theirs]
    return s

def search(b, me, depth, lo=-10**9, hi=10**9):
    if winner(b)[0]:
        return -10**6 - depth, None
    options = moves(b)
    if not options:
        return 0, None
    if not depth:
        return score(b, me), None
    best = options[0]
    foe = YOU if me == BOT else BOT
    for c in options:
        v = -search(drop(b, c, me), foe, depth - 1, -hi, -lo)[0]
        if v > lo:
            lo, best = v, c
        if lo >= hi:
            break
    return lo, best


# ---- one visitor's turn ------------------------------------------------
def fresh():
    b = [""] * COLS
    first = random.choice((2, 3, 4))
    return drop(b, first, BOT), [[first, 0]]

def play(state, title, user):
    """Returns the sentence that goes back to the visitor."""
    m = re.fullmatch(r"\s*drop\s+([1-7])\s*", title, re.I)
    if not m:
        return "I only understand titles like `drop 4`, with a number from 1 to 7."
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:\[bot\])?", user):
        return "I couldn't read that username."
    c = int(m.group(1)) - 1
    if state["over"]:
        state["board"], state["last"] = fresh()
        state["over"], state["line"] = "", []
    b = state["board"]
    if len(b[c]) >= ROWS:
        return f"Column {c + 1} is full. Try another one."
    b = drop(b, c, YOU)
    state["last"] = [[c, len(b[c]) - 1]]
    state["moves"] += 1
    state["players"] = ([[user, c + 1]] + state["players"])[:5]
    who, line = winner(b)
    reply = None
    if not who and moves(b):
        reply = search(b, BOT, DEPTH)[1]
        b = drop(b, reply, BOT)
        state["last"].append([reply, len(b[reply]) - 1])
        who, line = winner(b)
    state["board"], state["line"] = b, [list(p) for p in line]
    if who == YOU:
        state["over"] = "you"; state["won"] += 1
        return "Four in a row. You beat my robot. It says it was lag."
    if who == BOT:
        state["over"] = "bot"; state["lost"] += 1
        return f"The robot went for column {reply + 1} and got four in a row. The next drop starts a new game."
    if not moves(b):
        state["over"] = "draw"; state["drawn"] += 1
        return "The board is full and nobody won. The next drop starts a new game."
    return f"You took column {c + 1}, the robot took column {reply + 1}. Your turn again."


# ---- drawing -----------------------------------------------------------
INK, PAPER, ORANGE = "#1c1917", "#f5f5f4", "#ff6a2b"

def draw(state, w, h, rad):
    b, last = state["board"], [tuple(p) for p in state["last"]]
    line = {tuple(p) for p in state["line"]}
    cw, top = w / COLS, 26
    rh = (h - top * 2) / ROWS
    X = lambda c: round(cw * (c + .5), 1)
    Y = lambda r: round(h - top - rh * (r + .5), 1)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
         '<style>.d{animation:d .75s cubic-bezier(.5,0,.75,.6) both}.e{animation-delay:1.1s}'
         f'@keyframes d{{0%{{transform:translateY(-{h}px)}}70%{{transform:none}}82%{{transform:translateY(-14px)}}100%{{transform:none}}}}'
         '.r{animation:r 1.6s ease-in-out infinite}@keyframes r{50%{stroke-opacity:.15}}'
         '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>'
         f'<clipPath id="c"><rect width="{w}" height="{h}" rx="20"/></clipPath><g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{INK}"/>']
    for c in range(1, COLS):
        o.append(f'<path d="M{round(cw * c, 1)} 0V{h}" stroke="{PAPER}" stroke-opacity=".07"/>')
    # an empty hole is a ring of small dots, like the rest of the page
    for c in range(COLS):
        for r in range(len(b[c]), ROWS):
            o.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="{rad - 4}" fill="none" stroke="{PAPER}" stroke-opacity=".3" stroke-width="3.4" stroke-linecap="round" stroke-dasharray="0 {round(2 * 3.14159265 * (rad - 4) / 24, 3)}"/>')
    for c in range(COLS):
        for r in range(len(b[c])):
            k = last.index((c, r)) if (c, r) in last else -1
            cls = "" if k < 0 else ' class="d"' if k == 0 else ' class="d e"'
            fill, rim = (ORANGE, INK) if b[c][r] == YOU else (PAPER, INK)
            ring = f'<circle class="r" cx="{X(c)}" cy="{Y(r)}" r="{rad * .5}" fill="none" stroke="{INK}" stroke-width="7"/>' if (c, r) in line else ""
            o.append(f'<g{cls}><circle cx="{X(c)}" cy="{Y(r)}" r="{rad}" fill="{fill}"/>'
                     f'<circle cx="{X(c)}" cy="{Y(r)}" r="{rad - 6}" fill="none" stroke="{rim}" stroke-opacity=".25" stroke-width="1.5"/>{ring}</g>')
    o.append("</g></svg>")
    return "".join(o)

def words(state):
    b = state["board"]
    rows = []
    for r in reversed(range(ROWS)):
        rows.append(" ".join({YOU: "orange", BOT: "white"}.get(at(b, c, r), "empty") for c in range(COLS)))
    return "Game board, top row first: " + "; ".join(rows)

def face(state):
    if state["over"]:
        return {"you": "robot-lost", "bot": "robot-won", "draw": "robot-draw"}[state["over"]]
    return "robot-%d" % (state["moves"] % 4)

SAYS = {"robot-0": "I went first. Your move.", "robot-1": "Bold. Wrong, but bold.",
        "robot-2": "I saw that coming.", "robot-3": "Fine. Good move.",
        "robot-won": "Too easy. Next.", "robot-lost": "That was lag.", "robot-draw": "Let’s call it even."}

def section(state):
    n, f = state["moves"], face(state)
    pic = lambda name, alt, width: (f'<picture><source media="(max-width: 600px)" srcset="assets/{name}-phone.svg">'
                                    f'<img src="assets/{name}.svg" width="{width}" alt="{alt}"></picture>')
    keys = "".join(
        f'<a href="https://github.com/{REPO}/issues/new?title=drop%20{i}&amp;body=Just%20press%20Create.%20The%20robot%20does%20the%20rest.">'
        + pic(f"drop-{i}", f"Drop in column {i}", "14.2%") + "</a>" for i in range(1, COLS + 1))
    end = {"": "", "you": "**A visitor won that one.** The next drop starts a new game. ",
           "bot": "**The robot won that one.** The next drop starts a new game. ",
           "draw": "**Nobody won that one.** The next drop starts a new game. "}[state["over"]]
    s = [f"<p>{pic(f, 'My robot says: ' + SAYS[f], '100%')}</p>",
         f'<p align="center">{keys}<br>{pic(f"board-{n}", words(state), "100%")}</p>',
         f'{end}**Visitors {state["won"]}, robot {state["lost"]}**' + (f', draws {state["drawn"]}' if state["drawn"] else "") + "."]
    if state["players"]:
        s.append("Last to play: " + ", ".join(f"[{u}](https://github.com/{u.replace('[bot]', '')}) (column {c})" for u, c in state["players"]) + ".")
    else:
        s.append("Nobody has played yet. You could be the first name here.")
    return "\n\n".join(s)

def write(state):
    n = state["moves"]
    for name in os.listdir(ASSETS):  # keep the last few, someone may still be looking at them
        m = re.fullmatch(r"board-(\d+)(?:-phone)?\.svg", name)
        if m and not n - 3 <= int(m.group(1)) <= n:
            os.remove(os.path.join(ASSETS, name))
    for suffix, w, h, rad in (("", 1280, 620, 41), ("-phone", 720, 660, 43)):
        with open(os.path.join(ASSETS, f"board-{n}{suffix}.svg"), "w", encoding="utf8", newline="\n") as f:
            f.write(draw(state, w, h, rad))
    with open(README, encoding="utf8") as f:
        text = f.read()
    a, z = "<!-- game -->", "<!-- /game -->"
    head, rest = text.split(a, 1)
    text = head + a + "\n" + section(state) + "\n" + z + rest.split(z, 1)[1]
    with open(README, "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    with open(STATE, "w", encoding="utf8", newline="\n") as f:
        json.dump(state, f, indent=1)

def load():
    try:
        with open(STATE, encoding="utf8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"board": drop([""] * COLS, 3, BOT), "last": [[3, 0]], "line": [], "over": "",
                "moves": 0, "won": 0, "lost": 0, "drawn": 0, "players": []}

if __name__ == "__main__":
    state = load()
    if sys.argv[1:2] == ["move"]:
        print(play(state, sys.argv[2], sys.argv[3]))
    write(state)
