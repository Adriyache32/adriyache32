#!/usr/bin/env python3
"""Actualiza las secciones dinámicas del README del perfil.

Rellena el bloque entre <!-- RECENT_START --> y <!-- RECENT_END --> con los
repos públicos con actividad reciente y sus últimos releases. Solo cambia la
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


def build_block():
    repos = api(f"/users/{USER}/repos?per_page=100&sort=pushed")
    repos = [r for r in repos if not r["fork"] and not r["archived"]
             and r["name"].lower() not in {USER.lower(), ".github"}]
    rows = ["| Repo | Último push | ⭐ | Último release |", "|---|---|---|---|"]
    for r in repos[:6]:
        pushed = r["pushed_at"][:10]
        rows.append(f"| [{r['name']}]({r['html_url']}) | {pushed} | "
                    f"{r['stargazers_count']} | {latest_release(r['name'])} |")
    return "\n".join(rows)


def main():
    text = open(README, encoding="utf-8").read()
    new = re.sub(r"(<!-- RECENT_START -->).*?(<!-- RECENT_END -->)",
                 lambda m: m.group(1) + "\n" + build_block() + "\n" + m.group(2),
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
