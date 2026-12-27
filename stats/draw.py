"""Draws assets/stats.svg and assets/stats-phone.svg from public GitHub numbers.
Runs once a day in .github/workflows/stats.yml. If GitHub can't be read, the last pictures stay."""
import collections, datetime, json, os, re, urllib.request

USER = "Leader437"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")
INK, PAPER, ORANGE, LIT, MUTE = "#1c1917", "#f5f5f4", "#f54900", "#ff6a2b", "#a8a29e"
SHADES = [ORANGE, PAPER, "#ffab85", "#8a8480", "#5c5652"]
DOT = 5  # contributions per dot
LETTERS = json.load(open(os.path.join(HERE, "letters.json"), encoding="utf8"))
MONTHS = "January February March April May June July August September October November December".split()


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-stats"})
    if url.startswith("https://api.github.com") and os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    return urllib.request.urlopen(req, timeout=30).read().decode("utf8")


def read():
    joined = json.loads(get(f"https://api.github.com/users/{USER}"))["created_at"][:7]
    today = datetime.date.today()
    months = collections.OrderedDict()
    y, m = int(joined[:4]), int(joined[5:])
    while (y, m) <= (today.year, today.month):
        months[f"{y}-{m:02}"] = 0
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    for year in range(int(joined[:4]), today.year + 1):
        page = get(f"https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31")
        days = {i: d for d, i in re.findall(r'data-date="([\d-]+)"[^>]*?id="([^"]+)"', page)}
        tips = re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>\s*([\d,]+|No) contribution', page)
        if len(days) < 300 or len(tips) < 300:
            raise SystemExit(f"GitHub's page for {year} looks different, keeping the last picture")
        for i, n in tips:
            if days.get(i, "")[:7] in months and n != "No":
                months[days[i][:7]] += int(n.replace(",", ""))
    repos, page = [], 1
    while True:
        part = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}"))
        repos += part
        if len(part) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"] and r["name"] != USER]
    langs = collections.Counter("CSS" if r["language"] == "SCSS" else r["language"] for r in own if r["language"])
    return months, len(own), langs


def text(x, y, size, words, fill=PAPER, anchor="start", tight=-0.02):
    """y is the top of the line."""
    k = size / 100
    words = [c for c in words if c in LETTERS]
    width = sum(LETTERS[c][0] * k + tight * size for c in words)
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = ""
    for c in words:
        w, d = LETTERS[c]
        if d:
            out += f'<path transform="translate({x:.1f} {y:.1f}) scale({k:g})" d="{d}"/>'
        x += w * k + tight * size
    return f'<g fill="{fill}">{out}</g>', width


def skyline(months, x, base, width, size, label):
    keys = list(months)
    pitch = width / len(keys)
    step = min(pitch, 16.5)
    best = max(keys, key=lambda k: months[k])
    body = ""
    for i, k in enumerate(keys):
        cx = x + (i + 0.5) * pitch
        n = -(-months[k] // DOT)
        dots = "".join(f"M{cx:.1f} {base - j * step:.1f}h0" for j in range(max(n, 1)))
        colour = "#57534e" if not n else LIT if k == best else PAPER
        body += (f'<path class="up" style="animation-delay:{i * 0.05:.2f}s" stroke="{colour}" '
                 f'stroke-width="{step * (0.74 if n else 0.4):.1f}" d="{dots}"/>')
    out = f'<g fill="none" stroke-linecap="round">{body}</g>'
    for i, k in enumerate(keys):
        if k.endswith("-01") or i == 0:
            out += text(x + i * pitch, base + step * 0.9, label, k[:4], MUTE)[0]
    i = keys.index(best)
    top = base - (-(-months[best] // DOT) - 1) * step
    words = f"{MONTHS[int(best[5:]) - 1]} {best[:4]}: {months[best]}"
    left = i < len(keys) * 0.6
    out += text(x + (i + (1.5 if left else -0.5)) * pitch, top - label * 0.75, label, words, LIT, "start" if left else "end")[0]
    return out


def languages(langs, x, y, width, cols, size, row):
    top = langs.most_common(5)
    total = sum(langs.values())
    count = 48 if cols > 3 else 30
    pitch = width / count
    share, at, out = [round(count * n / total) for _, n in top], 0, ""
    for (name, n), s, c in zip(top, share, SHADES):
        s = max(1, min(s, count - at))
        out += (f'<path class="up" style="animation-delay:{at * 0.03:.2f}s" fill="none" stroke="{c}" stroke-linecap="round" '
                f'stroke-width="{pitch * 0.72:.1f}" d="{"".join(f"M{x + (at + j + .5) * pitch:.1f} {y}h0" for j in range(s))}"/>')
        at += s
    for i, ((name, n), c) in enumerate(zip(top, SHADES)):
        cx, cy = x + (i % cols) * width / cols, y + pitch + (i // cols) * row
        out += f'<circle cx="{cx + size * .35:.1f}" cy="{cy + size * .65:.1f}" r="{size * .34:.1f}" fill="{c}"/>'
        out += text(cx + size, cy, size, f"{name} {round(100 * n / total)}%")[0]
    return out


def save(name, w, h, body, label):
    css = (".up{animation:up .7s cubic-bezier(.16,1,.3,1) both}@keyframes up{from{opacity:0;transform:translateY(24px)}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    grid = "".join(f"M{x}.5 0V{h}" for x in range(36, w, 72)) + "".join(f"M0 {y}.5H{w}" for y in range(18, h, 72))
    with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf8", newline="\n") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
                f'<style>{css}</style><rect width="{w}" height="{h}" rx="20" fill="{INK}"/>'
                f'<path stroke="{PAPER}" stroke-opacity=".05" d="{grid}"/>{body}</svg>\n')


def draw(months, repos, langs):
    total = f"{sum(months.values()):,}"
    since = f"contributions since {MONTHS[int(next(iter(months))[5:]) - 1]} {next(iter(months))[:4]}"
    label = f"{total} {since}. {repos} public projects. Languages by project: " + ", ".join(f"{k} {v}" for k, v in langs.most_common(5))
    save("stats", 1280, 640,
         text(44, 20, 190, total, PAPER, tight=-0.045)[0] + text(52, 256, 28, since, MUTE)[0]
         + text(52, 330, 72, str(repos), PAPER, tight=-0.04)[0] + text(52, 420, 28, "public projects", MUTE)[0]
         + skyline(months, 470, 420, 766, 1, 22) + languages(langs, 48, 540, 1184, 5, 26, 0), label)
    save("stats-phone", 720, 1080,
         text(34, 10, 200, total, PAPER, tight=-0.045)[0] + text(42, 254, 34, since, MUTE)[0]
         + skyline(months, 40, 660, 640, 1, 30)
         + text(40, 720, 76, str(repos), PAPER, tight=-0.04)[0]
         + text(40 + text(0, 0, 76, str(repos), tight=-0.04)[1] + 18, 755, 34, "public projects", MUTE)[0]
         + languages(langs, 40, 880, 640, 2, 34, 54), label)


if __name__ == "__main__":
    draw(*read())
    print("drawn")
