#!/usr/bin/env python3
"""Actualiza las secciones dinámicas del README del perfil.

Rellena el bloque entre <!-- RECENT_START --> y <!-- RECENT_END --> con los
repos públicos con actividad reciente y sus últimos releases, y genera
assets/stats.svg (repos, estrellas, seguidores y lenguajes) para no depender
de servicios externos que se caen. Solo cambia la
fecha de actualización si el contenido cambió, para no generar commits vacíos.
"""
import datetime as dt
import json
import os
import re
import urllib.request

USER = os.environ.get("GH_USER", "Adriyache32")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = "README.md"
STATS_SVG = "assets/stats.svg"

LANG_COLORS = {
    "Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "Java": "#b07219", "Kotlin": "#A97BFF", "HTML": "#e34c26", "CSS": "#663399",
    "Shell": "#89e051", "QML": "#44a51c", "C++": "#f34b7d",
}


def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}")
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def latest_release(repo):
    try:
        rel = api(f"/repos/{USER}/{repo}/releases/latest")
        return f"[{rel['tag_name']}]({rel['html_url']})"
    except Exception:
        return "—"


def own_repos():
    repos = api(f"/users/{USER}/repos?per_page=100&sort=pushed")
    return [r for r in repos if not r["fork"]]


def build_block(all_repos):
    repos = [r for r in all_repos if not r["archived"]
             and r["name"].lower() not in {USER.lower(), ".github"}]
    rows = ["| Repo | Último push | ⭐ | Último release |", "|---|---|---|---|"]
    for r in repos[:6]:
        pushed = r["pushed_at"][:10]
        rows.append(f"| [{r['name']}]({r['html_url']}) | {pushed} | "
                    f"{r['stargazers_count']} | {latest_release(r['name'])} |")
    return "\n".join(rows)


def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def build_stats_svg(repos):
    user = api(f"/users/{USER}")
    stars = sum(r["stargazers_count"] for r in repos)
    langs = {}
    for r in repos:
        try:
            for lang, size in api(f"/repos/{USER}/{r['name']}/languages").items():
                langs[lang] = langs.get(lang, 0) + size
        except Exception:
            pass
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]

    w, h = 720, 170
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" role="img" aria-label="Estadísticas de {esc(USER)}">',
           f'<rect width="{w}" height="{h}" rx="12" fill="#1a1b26"/>',
           '<style>text{font-family:system-ui,-apple-system,Segoe UI,sans-serif;fill:#c0caf5}'
           '.n{font-size:30px;font-weight:700;fill:#bb9af7}.l{font-size:13px;fill:#a9b1d6}'
           '.t{font-size:15px;font-weight:600;fill:#7aa2f7}</style>',
           '<text x="24" y="34" class="t">Estadísticas</text>']
    stats = [(len(repos), "repos propios"), (stars, "estrellas"),
             (user.get("followers", 0), "seguidores")]
    for i, (num, label) in enumerate(stats):
        x = 24 + i * 110
        out.append(f'<text x="{x}" y="92" class="n">{num}</text>')
        out.append(f'<text x="{x}" y="114" class="l">{label}</text>')
    out.append('<text x="380" y="34" class="t">Lenguajes más usados</text>')
    x0, bw = 380, 316
    x = x0
    for lang, size in top:
        seg = bw * size / total
        out.append(f'<rect x="{x:.1f}" y="48" width="{seg:.1f}" height="10" '
                   f'fill="{LANG_COLORS.get(lang, "#565f89")}"/>')
        x += seg
    for i, (lang, size) in enumerate(top):
        cx = x0 + (i % 2) * 160
        cy = 84 + (i // 2) * 28
        out.append(f'<circle cx="{cx + 6}" cy="{cy - 4}" r="6" '
                   f'fill="{LANG_COLORS.get(lang, "#565f89")}"/>')
        out.append(f'<text x="{cx + 18}" y="{cy}" class="l">{esc(lang)} '
                   f'{100 * size / total:.1f}%</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def write_if_changed(path, content):
    try:
        if open(path, encoding="utf-8").read() == content:
            return False
    except FileNotFoundError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(content)
    return True


def main():
    repos = own_repos()
    if write_if_changed(STATS_SVG, build_stats_svg(repos)):
        print("stats.svg actualizado")
    text = open(README, encoding="utf-8").read()
    new = re.sub(r"(<!-- RECENT_START -->).*?(<!-- RECENT_END -->)",
                 lambda m: m.group(1) + "\n" + build_block(repos) + "\n" + m.group(2),
                 text, flags=re.S)
    if new != text:
        today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        new = re.sub(r"Última actualización: .*", f"Última actualización: {today}", new)
        open(README, "w", encoding="utf-8").write(new)
        print("README actualizado")
    else:
        print("Sin cambios")


if __name__ == "__main__":
    main()
