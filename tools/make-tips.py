#!/usr/bin/env python3
"""Write TIPS.md, every tip as a page, from the tips in yoru.py.

    python3 tools/make-tips.py > TIPS.md       # the public page
    python3 tools/make-tips.py --all           # plus what he says between tips

Never edit TIPS.md by hand. Change the tip in yoru.py and run this; the audit
fails while the two differ, and release.sh stops on a failed audit. The page
leaves his idle lines out: they are better heard from him.
"""
import importlib.util
import os
import sys

OMARCHY = "4.6.3"       # the release the tips were last checked against
here = os.path.dirname(os.path.abspath(__file__))

TITLES = [
    ("grammar", "How the keys are laid out"), ("windows", "Windows"),
    ("workspaces", "Workspaces"), ("apps", "Opening apps"),
    ("panels", "Panels"), ("notifications", "Notifications"),
    ("capture", "Screenshots and recording"), ("clipboard", "Clipboard"),
    ("toggles", "Toggles"), ("reminders", "Reminders"), ("emoji", "Emoji and symbols"),
    ("style", "Themes and looks"), ("setup", "Setup and installing"),
    ("config", "Config files"), ("updates", "Updates and snapshots"),
    ("fixes", "When something is wrong"), ("cli", "The omarchy command"),
    ("shell", "Shell tools"), ("terminal", "Terminal"), ("ghostty", "Ghostty"),
    ("tmux", "tmux"), ("herdr", "Herdr"), ("agents", "Coding agents"),
    ("neovim", "Neovim"), ("git", "Git"), ("docker", "Docker"), ("btop", "btop"),
    ("files", "Files"), ("browser", "Browser"),
]


def load():
    spec = importlib.util.spec_from_file_location("yoru", os.path.join(here, "..", "yoru.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def code(s):
    s = s.replace("|", "\\|")
    return "`` %s ``" % s if "`" in s else "`%s`" % s


def prose(s):
    for a, b in (("\\", "\\\\"), ("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"),
                 ("|", "\\|"), ("*", "\\*"), ("_", "\\_"), ("`", "\\`")):
        s = s.replace(a, b)
    return s


def table(tips):
    return ["| | |", "|---|---|"] + ["| %s | %s |" % (code(t[2]), prose(t[3])) for t in tips] + [""]


def page(m, everything=False):
    titles = dict(TITLES)
    missing = {t[0] for t in m.KNOWLEDGE} - set(titles)
    if missing:
        raise SystemExit("make-tips.py: no title for topic(s) %s" % ", ".join(sorted(missing)))
    out = ["# Everything Yoru knows", "",
           "All %d of his tips, checked against Omarchy %s." % (len(m.KNOWLEDGE), OMARCHY), "",
           "This page describes Omarchy as it ships. Yoru himself reads your own key",
           "bindings and what you have installed, and keeps quiet about anything that isn't",
           "true on your machine, so he may tell you fewer of these, or your version of one.", "",
           "Found one that's wrong? Please open an issue. This file is written by",
           "`tools/make-tips.py` from the tips in `yoru.py`, so that is the place to fix it.", "",
           "## Start with these", "",
           "The %d he tells a newcomer first, in this order. They are in their own sections below, too." % len(m.FUNDAMENTAL), ""]
    out += table(sorted((t for t in m.KNOWLEDGE if m.tip_id(t) in m.FUNDAMENTAL),
                        key=lambda t: m.FIRST_HOUR.index(m.tip_id(t))))
    for topic, title in TITLES:
        tips = [t for t in m.KNOWLEDGE if t[0] == topic]
        if tips:
            out += ["## " + title, ""] + table(tips)
    if everything:
        who = {"yoru": " *(the deer only)*", "dane": " *(The Dane only)*"}
        for title, lines in (("Between tips", m.CHATTER), ("Late at night, 11 pm to 5 am", m.LATE),
                             ("When you keep poking him", m.POKES)):
            out += ["## " + title, ""]
            out += ["- " + ("%s: " % m.SAID[s] if s in m.SAID else "") + prose(s) + who.get(m.ONLY.get(s), "") for s in lines] + [""]
    return "\n".join(out).rstrip("\n") + "\n"


if __name__ == "__main__":
    sys.stdout.write(page(load(), "--all" in sys.argv[1:]))
