import collections, datetime, glob, importlib.util, os, random, shutil
import statistics, subprocess, tempfile, types, sys, re, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REAL_HOME = os.environ.get("HOME", "")      # for the one check that reads a real user file
os.environ["HOME"] = tempfile.mkdtemp()
sp = importlib.util.spec_from_file_location("y", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "yoru.py"))
m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
BUILTIN = dict(m.PAL)          # the Tokyo Night fallback, before any theme is applied
O = types.SimpleNamespace(scale=4, corner="br", margin=24, interval=300,
                          roam=180, cooldown=90, idle=300)
F = []; N = 0
def ck(n, ok, d=""):
    global N; N += 1
    print(("  PASS  " if ok else "  FAIL  ") + n + (("  " + str(d)) if d else ""))
    if not ok: F.append(n)


def quiet_idles(q):
    """Park every idle action a character has, so a check that is about
    something else never has a graze or a coffee happening through it."""
    q.next_idle = [1e9] * len(q.next_idle)
    return q

src = open(os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "yoru.py")).read()
# The public list of tips is generated. Edited by hand, or left behind by a
# changed tip, it is wrong in public; release.sh stops here if it is.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_sp = importlib.util.spec_from_file_location("make_tips", os.path.join(ROOT, "tools", "make-tips.py"))
make_tips = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(make_tips)
tips_page = make_tips.page(m)
ck("77 TIPS.md is what make-tips.py writes, every tip on it and none of his idle lines",
   open(os.path.join(ROOT, "TIPS.md")).read() == tips_page
   and all("| %s | %s |" % (make_tips.code(t[2]), make_tips.prose(t[3])) in tips_page for t in m.KNOWLEDGE)
   and not [s for s in m.CHATTER + m.LATE + m.POKES if make_tips.prose(s) in tips_page],
   "%d tips; run python3 tools/make-tips.py > TIPS.md if this fails" % len(m.KNOWLEDGE))
# One tip, one thing. What marks two squeezed together is a second sentence
# that hands over another Hyprland key for a different job. A key stays in the
# sentence only as the other half of the same action, and those are listed.
PAIRS = {"windows:Super + F", "windows:Super + L", "windows:Super + G", "windows:Super + Alt + Tab",
         "windows:Super + Minus", "windows:Super + Alt + Home", "windows:Super + Ctrl + Z",
         "windows:Super + /", "clipboard:Super + C", "toggles:Alt + Play", "apps:Super + Shift + Return"}
two_in_one = [m.tip_id(t) for t in m.KNOWLEDGE if t[0] in m.HYPR_TOPICS and t[0] != "grammar"
              and m.tip_id(t) not in PAIRS and re.search(
                  r"(?:^|[.!?] )(?:Super|Ctrl|Alt|Shift)(?: \+ [^ .]+)+ (?!prefix)[a-z]", t[3])]
taught = collections.Counter((t[0] if t[0] not in m.HYPR_TOPICS else "", t[2]) for t in m.KNOWLEDGE
                             if m.tip_id(t) != "btop:Super + T")       # the same key, said where it helps
says = [(("Telegram", "{ launch = 'telegram' })"), "Opens Telegram."),
        (("Home Assistant", '"omarchy-launch-or-focus-webapp x y"'), "Opens Home Assistant."),
        (("Gmail inbox", '{ webapp = "https://x" })'), "Opens your Gmail inbox."),
        (("File manager (cwd)", "{ launch = 'flea' })"), "Opens your file manager (cwd)."),
        (("Clipboard manager", '{ panel = "omarchy.clipboard" })'), "Opens your clipboard manager."),
        (("Toggle Yoru", '"pkill -USR1 x"'), "Toggle Yoru."),
        (("Toggle Yoru", """"pkill -USR1 -f 'python3 /home/x/yoru( |$)'" """), "Hides me. Press it again and I'm back."),
        (("Swap Yoru", """"pkill -USR2 -f 'python3 /home/x/yoru( |$)'" """),
         "Swaps me for someone else. Press it again and I'm back."),
        (("Update Omarchy", '"omarchy-launch-floating-terminal-with-presentation omarchy-update"'), "Update Omarchy."),
        (("Screenshot", '"omarchy-capture-screenshot"'), "One of your own keys: Screenshot."),
        (("Backup", ""), "One of your own keys: Backup."),
        (("Syncs my notes to the server now", '"sync.sh"'), "Syncs my notes to the server now.")]
with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False) as fh:
    fh.write('o.bind("SUPER + F1", "Backup", "b.sh") o.bind("SUPER + F2", "Zulip", { launch = "zulip" })\n'
             'o.bind(\n  "SUPER + F3",\n  "Zed",\n  { launch = "zed" }\n)\n'
             'o.bind("SUPER + F4", "Screenshot", "omarchy-capture-screenshot")\n'
             'o.bind("SUPER + F5", "Screenshot", "flameshot gui")\n')
one_line = [t[3] for t in m.own_bind_tips(fh.name)[0]]
os.unlink(fh.name)
said_wrong = [] if one_line == ["One of your own keys: Backup.", "Opens Zulip.", "Opens Zed.",
                                   "Screenshot. Pick a window or drag a region.", "One of your own keys: Screenshot."] else [one_line]
said_wrong += [(a[0], m.own_sentence(*a), b) for a, b in says if m.own_sentence(*a) != b]
ck("79 your own keys are said as sentences, and nothing is claimed the bind doesn't show", not said_wrong,
   "%d labels; wrong: %s" % (len(says), said_wrong or "none"))
heads = {m.heading(t) for t in m.KNOWLEDGE}
bare = [h for h in heads if len(h) < 2] + [t[2] for t in m.KNOWLEDGE if t[0] in m.APP_NAMES and m.heading(t) == t[2]
        and re.match(r"(?:.$|Tab|Ctrl|Alt|Shift|Super|Prefix|Space|Backspace|\\?)(?: |$)", t[2])]
newcomer = [k for k in m.FIRST_HOUR if re.search(r"tmux|Herdr|tiling|migration|prefix|fzf|TUI",
            next(t[3] for t in m.KNOWLEDGE if m.tip_id(t) == k))]
ck("80 a newcomer can follow: an app's key names the app, and the first hour has no jargon",
   not bare and not newcomer and {"Neovim: Space E", "tmux: Ctrl + Space, then z", "Terminal: tdl c", "Terminal: type n", "Files: Space",
                                 "Omarchy menu: Install > Package", "~/.bashrc", "lazygit: press ?"} <= heads,
   "unnamed: %s; jargon: %s" % (bare or "none", newcomer or "none"))
# Three readers. New: the first hour, then the everyday tips, then the rest.
# Someone with the basics, by time or by keys of their own: everyday, then the
# first hour for what they missed, then the rest. Any doubt means new.
def reader(settled):
    q = m.Pet(types.SimpleNamespace(**dict(vars(O), settled=settled)), m.KNOWLEDGE)
    q.seen = set(); q.known = set(); q.shown = q.passes = 0
    return q
def draws(q, n): return [m.tip_id(q.pick()) for _ in range(n)]
n1, n2 = len(m.FIRST_HOUR), len(m.EVERYDAY)
newbie = draws(reader(False), n1 + n2 + 1)
old_hand = reader(True); settled_slow = not old_hand.basics_open()
hand = draws(old_hand, n1 + n2)
marks = tempfile.mkdtemp(); day = time.time()
def aged(days):
    for i, d in enumerate(days):
        f = os.path.join(marks, "%d.sh" % i); open(f, "w").close(); os.utime(f, (day - d * 86400,) * 2)
    return m.omarchy_days(marks)
empty = m.omarchy_days(marks)
fresh_days, old_days = aged([3, 1]), aged([40, 1])
shutil.rmtree(marks); gone = m.omarchy_days(marks)
mine = [("yours", None, "Super + F%d" % i, "Opens it.") for i in range(1, 4)]
judged = (not m.knows_basics([], fresh_days) and m.knows_basics([], old_days)
          and not m.knows_basics([], gone) and not m.knows_basics([], empty)
          and m.knows_basics(mine, None) and not m.knows_basics(mine[:2], fresh_days))
ck("81 new: first hour, everyday, rest; with the basics: everyday, first hour, rest; any doubt means new",
   not m.EVERYDAY & m.FUNDAMENTAL and m.EVERYDAY <= {m.tip_id(t) for t in m.KNOWLEDGE}
   and newbie[:n1] == list(m.FIRST_HOUR) and set(newbie[n1:n1 + n2]) == m.EVERYDAY
   and newbie[-1] not in m.EVERYDAY | m.FUNDAMENTAL
   and set(hand[:n2]) == m.EVERYDAY and set(hand[n2:-1]) == m.FUNDAMENTAL - {m.FIRST_HOUR[0]}
   and settled_slow and judged and empty is None and gone is None,
   "%d first, %d everyday, %d after; basics at %d days or %d own keys; judged %s" % (
       n1, n2, len(m.KNOWLEDGE) - n1 - n2, m.SETTLED_DAYS, m.SETTLED_KEYS, judged))
ck("78 no tip is two tips, and no key has two tips", not two_in_one and max(taught.values()) == 1
   and PAIRS <= {m.tip_id(t) for t in m.KNOWLEDGE},
   "two in one: %s; twice: %s" % (two_in_one or "none", [k for k, c in taught.items() if c > 1] or "none"))
ck("1 hide toggle", "SIGUSR1" in src and "--start-hidden" in src)
ck("2 verification", "HYPR_TOPICS" in src and "--verify-report" in src)
# Ranges, not exact counts: an exact triple fails every time a line is added,
# which tells you nothing. What matters is that all three sets are populated.
ck("3 voice", len(m.CHATTER) >= 12 and len(m.LATE) >= 3 and len(m.POKES) >= 4
   and set(m.ONLY) <= set(m.CHATTER + m.LATE + m.POKES),
   "%d chatter, %d late, %d pokes" % (len(m.CHATTER), len(m.LATE), len(m.POKES)))
# The drawings. Every frame the code can ask for is in the sheets and every
# frame in the sheets is one the code can ask for, so nothing is missing and
# nothing is shipped that is never seen. With Pillow there, the block is also
# checked against the PNGs it was packed from.
STAG_FRAMES = ["stand"] + ["%s%d" % (g, i) for g in ("walk", "trot") for i in range(1, m.GAIT_FRAMES + 1)] \
    + list(m.STAG_GRAZE) + list(m.STAG_LIE) + ["lie5"] + list(m.STAG_ROAR)
DANE_FRAMES = list(m.DANE_VIEWS) + list(m.COFFEE_PATH) + list(m.BEARD_PATH) + list(m.DANE_SNOOZE) + ["snooze6"]
try:
    import PIL
    packed = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "pack-sprites.py"), "--check"],
                            capture_output=True).returncode == 0
except ImportError:
    packed = None
ck("4 every frame asked for is packed, and no other; the pack matches art/",
   sorted(STAG_FRAMES) == sorted(m.unpack("yoru")) and sorted(DANE_FRAMES) == sorted(m.unpack("dane"))
   and packed is not False,
   "%d stag, %d Dane; art/ %s" % (len(STAG_FRAMES), len(DANE_FRAMES),
                                  "matches" if packed else "not compared, no Pillow" if packed is None else "DIFFERS"))
ck("5 atomic writes", "os.replace" in src)
ck("6 debug flag", "--debug" in src)
ck("7 topics intact", len({t[0] for t in m.KNOWLEDGE}) >= 27,
   len({t[0] for t in m.KNOWLEDGE}))
ck("8 no duplicate ids", not [x for x, c in collections.Counter(
   m.tip_id(t) for t in m.KNOWLEDGE).items() if c > 1])
ck("9 nothing condescending", not [b for b in
   [x for _, _, _, x in m.KNOWLEDGE] + m.CHATTER + m.LATE + m.POKES
   if any(w in b.lower() for w in
   ["stupid", "idiot", "obviously", "noob", "dumb", "you should know"])])
p = m.Pet(O, m.KNOWLEDGE); p.seen = set(); p.known = set()
ck("10 full cycle no repeats",
   len({m.tip_id(p.pick()) for _ in range(len(m.KNOWLEDGE))}) == len(m.KNOWLEDGE))
ok = True
for (cls, full), want in {("foot", "foot nvim a.rb"): "neovim",
        ("foot", "foot lazygit"): "git",
        ("org.omarchy.agent", "org.omarchy.agent claude"): "agents"}.items():
    q = m.Pet(O, m.KNOWLEDGE)
    for _ in range(30):
        q.seen = set(); r = q.pick(cls=cls, context=full)
        if not r or r[0] != want: ok = False
ck("11 context routing", ok)
q = m.Pet(O, m.KNOWLEDGE)
ck("12 unknown app silent",
   all(q.pick(cls="steam", context="steam x") is None for _ in range(20)))
t = q.pick(); m.save_json(m.KNOWN, [m.tip_id(t)])
kept_out = m.Pet(O, m.KNOWLEDGE)
ck("13 tips retired in an older version stay retired", m.tip_id(t) in m.load_known()
   and m.tip_id(t) in kept_out.known)
ctx_pet = m.Pet(O, m.KNOWLEDGE); ctx_pet.seen = set(); ctx_pet.known = set(); ctx_said = []
while len(ctx_said) < 40:
    c = ctx_pet.pick(cls="foot", context="foot btop")
    if c is None: break
    ctx_said.append(m.tip_id(c))
ck("76 an app's tips are each said once a pass, then he leaves it alone",
   ctx_said and len(ctx_said) == len(set(ctx_said)) < 40, "%d for btop: %s" % (len(ctx_said), ctx_said))
pp = m.Pet(O, m.KNOWLEDGE); pp.shown = 0
def remarks(**kw):
    random.seed(7)
    return sum(pp.next_ambient(**kw)[1] in m.CHATTER + m.LATE for _ in range(4000)) / 4000.0
new_ = remarks(); asked = remarks(why="asked")
pp.shown = 10**6
ck("14 one line in twenty is a remark, new or old hand", abs(new_ - .05) < .012 and abs(remarks() - .05) < .012,
   "%.3f new, %.3f later" % (new_, remarks()))
ck("15 asked for a tip, he gives a tip", asked == 0, "%.3f remarks when asked" % asked)
# The manual's words are quoted, so they have to be the manual's words.
book = next((d for d in (os.path.join(r_, "manual") for r_ in (os.environ.get("OMARCHY_PATH", ""), "/usr/share/omarchy",
             os.path.expanduser("~/omarchy"))) if os.path.isdir(d)), None)
wrong_ = [s for s in m.SAID if not (s[0] == s[-1] == '"' and s in m.CHATTER)]
if book:
    words = "".join(open(f).read() for f in glob.glob(os.path.join(book, "[0-9]*.md"))).translate({95: None, 42: None})
    wrong_ += [s for s, h in m.SAID.items() if h.startswith("The manual") and s.strip('"').removeprefix("...").removesuffix("...") not in words]
ck("83 what he quotes is what was written, and the heading says by whom", not wrong_ and all(m.SAID.values()),
   "%d quotes, %s; wrong: %s" % (len(m.SAID), "held to " + book if book else "no manual here to hold them to", wrong_ or "none"))
p = m.Pet(O, m.KNOWLEDGE); p.seen = set(); now = 0.0; p.step(.033, now, 1920, 1080)
for _ in range(int(3 * 3600 / .033)): now += .033; p.step(.033, now, 1920, 1080)
ck("16 3h idle spends nothing", len(p.seen) == 0)
gz = []; hm = []; tp = []; bd = 0; tg = mg = 0; spd = set()
for seed in range(8):
    random.seed(seed); p = m.Pet(O, m.KNOWLEDGE); p.seen = set()
    p.passes = 0            # check 10 cycled the corpus in this HOME: state.json says passes=1
    now = 0.0; p.step(.033, now, 1920, 1080)
    c = collections.Counter(); md = collections.Counter(); n = 0
    for i in range(int(7200 / .033)):
        now += .033
        if i % int(60 / .033) == 0: p.saw_activity(now)
        b = p.text; p.step(.033, now, 1920, 1080)
        if p.text and not b: n += 1
        c["graze" if p.pose.startswith("graze") else p.pose] += 1; md[p.mode] += 1
        if p.trotting(): bd += 1
        if p.pose == m.STAG_GRAZE[-1] and b and p.text: tg += 1      # his head is on its way up
        if p.pose.startswith("graze") and p.mode != "home": mg += 1
        if p.mode in ("out", "back"): spd.add(round(p.speed))
    tot = sum(c.values()); gz.append(c["graze"] / tot)
    hm.append(md["home"] / tot); tp.append(n)
ck("17 tips per 2h", all(15 <= x <= 40 for x in tp), "%d-%d" % (min(tp), max(tp)))
ck("18 parked 90%+", all(x > 0.90 for x in hm),
   "%.0f-%.0f%%" % (100 * min(hm), 100 * max(hm)))
ck("19 grazes 5-25%", all(0.05 < x < 0.25 for x in gz),
   "%.1f-%.1f%%" % (100 * min(gz), 100 * max(gz)))
ck("20 no graze talking/walking", tg == 0 and mg == 0)
ck("21 both gaits", bd > 0 and any(x > 120 for x in spd)
   and any(x <= 120 for x in spd))
real = m.datetime.datetime
class D(datetime.datetime):
    @classmethod
    def now(cls): return cls(2026, 9, 14, 14, 0)
m.datetime.datetime = D; pd = m.Pet(O, m.KNOWLEDGE); pd.shown = 0
day = {x for h, x in (pd.next_ambient() for _ in range(4000)) if x in m.CHATTER + m.LATE}
class Nt(datetime.datetime):
    @classmethod
    def now(cls): return cls(2026, 9, 14, 2, 0)
m.datetime.datetime = Nt
night = {x for h, x in (pd.next_ambient() for _ in range(4000)) if x in m.CHATTER + m.LATE}
m.datetime.datetime = real
ck("22 late lines only at night",
   not (day & set(m.LATE)) and bool(night & set(m.LATE)))
m._load_gtk(); import cairo
d = os.path.join(os.environ["HOME"], ".local/state/omarchy/current/theme")
os.makedirs(d, exist_ok=True); m.THEME_COLORS = os.path.join(d, "colors.toml")
def lum(x): return 0.2126 * x[0] + 0.7152 * x[1] + 0.0722 * x[2]
bad = []; logo = []
themes = sorted(glob.glob("/usr/share/omarchy/themes/*/colors.toml"))
for f in themes:
    shutil.copy(f, m.THEME_COLORS); m.apply_theme()
    if abs(lum(m.PAL["b"]) - lum(m.OUTLINE)) < 0.25: bad.append(f.split("/")[-2])
    # The logo on the lid is the accent on grey, and an accent can be grey.
    logo.append((min(m._contrast(c, m.LID_GREY) for c in m.logo_bands(m.PAL["e"])), f.split("/")[-2]))
ck("23 every shipped theme legible", not bad and len(themes) > 0,
   "%d themes, bad: %s" % (len(themes), bad))
ck("48 every row of the laptop's logo stands off the lid in every theme",
   logo and min(logo)[0] >= m.LOGO_MIN - 0.001,
   "%d themes, tightest %s at %.2f" % ((len(logo),) + (min(logo)[1], min(logo)[0]) if logo else (0, "-", 0)))
os.remove(m.THEME_COLORS)
# No source at all: no resolver on PATH, no colors.toml. The built-in palette
# must stand untouched. PAL is mutated in place, so restore it first.
m.PAL.update(BUILTIN); m.THEME_COLORS = os.path.join(d, "does-not-exist.toml")
real_path = os.environ["PATH"]; os.environ["PATH"] = tempfile.mkdtemp()
r24 = m.apply_theme()
os.environ["PATH"] = real_path
ck("24 missing theme safe", r24 is False and m.PAL == BUILTIN,
   "returned %r, PAL %s" % (r24, "unchanged" if m.PAL == BUILTIN else "CHANGED"))
# Resolver only: omarchy-theme-color is back on PATH, colors.toml still absent,
# so a True here can only have come through the subprocess path. The palette is
# spoiled first, since a theme may well resolve to the built-in colours.
m.PAL.update(b=(1, 0, 1))
r27 = m.apply_theme() if shutil.which("omarchy-theme-color") else None
ck("27 resolver path exercised", r27 is True and m.PAL["b"] != (1, 0, 1),
   "returned %r, text colour %s" % (r27, "read" if m.PAL["b"] != (1, 0, 1) else "NOT read") if r27 is not None
   else "omarchy-theme-color not on PATH; nothing to exercise")
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 600); cr = cairo.Context(surf)
over = []
for t in m.KNOWLEDGE:
    k, x = m.heading(t), t[3]
    l = m.PangoCairo.create_layout(cr)
    l.set_font_description(m.Pango.FontDescription("monospace 10"))
    l.set_width(int(360 * m.Pango.SCALE)); l.set_wrap(m.Pango.WrapMode.WORD_CHAR)
    l.set_markup("<span>%s</span>\n%s" % (m.GLib.markup_escape_text(k),
                                          m.GLib.markup_escape_text(x)))
    if l.get_line_count() > 4: over.append((l.get_line_count(), k))
for line in m.CHATTER + m.LATE + m.POKES:
    l = m.PangoCairo.create_layout(cr)
    l.set_font_description(m.Pango.FontDescription("monospace 10"))
    l.set_width(int(360 * m.Pango.SCALE)); l.set_wrap(m.Pango.WrapMode.WORD_CHAR)
    l.set_text(line)
    if l.get_line_count() > 3: over.append((l.get_line_count(), line[:40]))
ck("25 everything fits the bubble", not over, over)
# Check 25 owns rendering: it measures Pango lines, so a 98-character tip that
# wraps to three lines still passes it. This one counts characters. 93 is not
# a rendering limit; it is the observed corpus maximum (Super + K has been 93
# since the first commit), and a line past it is a line nobody has read yet.
longest = max((len(x), x) for x in [t[3] for t in m.KNOWLEDGE] + m.CHATTER + m.LATE + m.POKES)
long_lines = [(len(x), x[:50]) for x in [t[3] for t in m.KNOWLEDGE] + m.CHATTER + m.LATE + m.POKES
              if len(x) > 93]
ck("28 nothing over 93 characters", not long_lines,
   "longest %d" % longest[0] if not long_lines else long_lines)
# Every frame of the stag, with every small motion he can have on it.
POSES = ("stand", "rest") + m.STAG_GRAZE + m.STAG_ROAR
def stag_frames():
    for pose in POSES:
        for e in (0, 1):
            for tl in (0, 1):
                for chew in (0, 1):
                    for doze in (0, 1):
                        for blink in (False, True):
                            yield (pose, e, tl, chew, doze, blink), m.pixels(0, blink, pose, e, tl, None, chew, doze)
    for i in range(len(m.STAG_LIE)):
        yield ("settle", i), m.pixels(0, False, "settle", settle=i)
    for g in ("walk", "trot"):
        for f in range(m.GAIT_FRAMES):
            for blink in (False, True):
                yield (g, f, blink), m.pixels(f, blink, "stand", gait=g)
SW, SH = m.SPRITES["yoru"].w, m.SPRITES["yoru"].h
oob = [k for k, pts in stag_frames() if any(not (0 <= x < SW and 0 <= y < SH) for x, y, _ in pts)]
ck("26 the stag inside his canvas in every frame", not oob, oob[:2])
# A floating pixel is a rendering fault in any pose. Every pixel must have an
# 8-neighbor, and the animal must be one piece -- his breath apart, which is
# meant to leave him. And his hooves are on the last row in every frame, or he
# hovers.
def neighbors(p, pts):
    return [(p[0] + dx, p[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            if (dx or dy) and (p[0] + dx, p[1] + dy) in pts]
def components(pts):
    seen = set(); n = 0
    for p in pts:
        if p in seen: continue
        n += 1; stack = [p]; seen.add(p)
        while stack:
            for q in neighbors(stack.pop(), pts):
                if q not in seen: seen.add(q); stack.append(q)
    return n
lonely = []; multi = []; hover = []; combos = 0
for k, pts in stag_frames():
    combos += 1
    pset = {(x, y) for x, y, _ in pts}
    if k[0] == m.STAG_ROAR[-1]: pset -= set(m.STAG_PUFF[k[3]])
    lonely += [(k, p) for p in pset if not neighbors(p, pset)]
    if components(pset) > 1: multi.append(k)
    if max(y for _, y in pset) != SH - 1: hover.append(k)
ck("51 every frame of the stag one piece, no floating pixel, hooves on the ground", not lonely and not multi and not hover,
   "%d frames; floating %s; more than one piece %s; off the ground %s" % (
       combos, lonely[:3] or "none", multi[:3] or "none", hover[:3] or "none"))
# The gaits. Eight drawings to a stride, each one reached; the walk at an amble
# and the trot about twice the pace, each frame held long enough to be seen;
# and a planted hoof stays planted: what the ground passes in a frame is how
# far the drawing moves the hoof back in it.
def hoof_slip(g, step):
    """Median distance, in sprite pixels, the planted hooves move a frame."""
    def feet(f):
        xs = sorted(x for x, y, _ in m.pixels(f, False, "stand", gait=g) if y == SH - 1)
        runs = []
        for x in xs:
            if runs and x - runs[-1][-1] <= 1: runs[-1].append(x)
            else: runs.append([x])
        return [sum(r) / len(r) for r in runs]
    slips = []
    for f in range(m.GAIT_FRAMES):
        for a in feet(f):
            near = [a - b for b in feet((f + 1) % m.GAIT_FRAMES) if 0 < a - b < 2.2 * step]
            if near: slips.append(min(near, key=lambda d: abs(d - step)))
    return statistics.median(slips)
slip = {g: hoof_slip(g, s) for g, s in (("walk", m.WALK_STEP), ("trot", m.TROT_STEP))}
q = m.Pet(O, m.KNOWLEDGE); q.seen = set(); q.present_until = 1e9; q.next_talk = 1e9; quiet_idles(q)
q.step(.033, 0.0, 1920, 1080)
gaits = collections.Counter(); tails = set(); reached = collections.defaultdict(set); t = 0.0
random.seed(5)
for i in range(int(3600 / .033)):
    t += .033; q.step(.033, t, 1920, 1080)
    g = q.gait(); gaits[g] += 1; tails.add(q.tail_frame())
    if g: reached[g].add(q.frame())
ms_walk = [1000 * m.WALK_STEP * 2 / v for v in (30, 42)]; ms_trot = 1000 * m.TROT_STEP * 2 / m.TROT_SPEED
ck("52 he walks and sometimes trots, eight frames a stride, and his feet don't slide",
   gaits["walk"] > gaits["trot"] > 0 and all(len(reached[g]) == m.GAIT_FRAMES for g in ("walk", "trot"))
   and abs(slip["walk"] - m.WALK_STEP) <= 0.6 and abs(slip["trot"] - m.TROT_STEP) <= 1.2
   and 90 <= ms_walk[1] and ms_walk[0] <= 150 and 50 <= ms_trot <= 90 and tails == {0, 1},
   "1h: %d walk frames, %d trot; a frame %.0f-%.0fms walking, %.0fms trotting; hoof moves %.1f and %.1f px a frame, the ground %.1f and %.1f" % (
       gaits["walk"], gaits["trot"], ms_walk[1], ms_walk[0], ms_trot, slip["walk"], slip["trot"], m.WALK_STEP, m.TROT_STEP))
# His own colours. Change the theme and nothing on either of them changes but
# the glint in the stag's eye, his breath, and the logo on the laptop.
def under(accent, text, bg):
    keep = dict(m.PAL), m.OUTLINE
    m.PAL["e"], m.PAL["b"], m.OUTLINE = m.rgb(accent), m.rgb(text), m.rgb(bg)
    try:
        return ({k: {(x, y): c for x, y, c in p} for k, p in stag_frames()},
                {v: {(x, y): c for x, y, c in m.dane_pixels(0, False, view=v)} for v in m.DANE_VIEWS})
    finally:
        m.PAL.update(keep[0]); m.OUTLINE = keep[1]
one, two = under("7dcfff", "c0caf5", "1a1b26"), under("205ea6", "100f0f", "fffcf0")
glints = {len([q for q in one[0][k] if one[0][k][q] != two[0][k][q] and q not in m.STAG_PUFF[0] + m.STAG_PUFF[1]])
          for k in one[0]}
lid = {(m.LOGO_AT[0] + x, m.LOGO_AT[1] + y) for y in range(4) for x in range(4)}
spill = [v for v in one[1] if {q for q in one[1][v] if one[1][v][q] != two[1][v][q]} - lid]
ck("56 both keep their own colours: a theme reaches the eye's glint, the breath and the laptop's logo, nothing else",
   glints == {0, 1} and not spill, "stag pixels that follow the theme: %s; Dane outside the logo: %s" % (sorted(glints), spill or "none"))
# Tips generated from the user's own bindings.lua replace the curated tip for
# a key the user rebound and add the rest. Afterwards no key may be covered
# twice and every id must be unique. Run against the real file when there is
# one, then against an empty one.
own_path = os.path.join(REAL_HOME, ".config/hypr/bindings.lua")
before = list(m.KNOWLEDGE)
own, replaced = m.own_bind_tips(own_path) if os.path.exists(own_path) else ([], {})
active = [t for t in m.KNOWLEDGE if m.tip_id(t) not in replaced] + own
# The curated set deliberately covers a few keys twice for different windows
# (Super + T for btop, Space for nautilus); what must not happen is an own tip
# sharing a key with any curated tip that is still active, or with another
# own tip.
curated_keys = {(p[0], k) for t in active if t[0] != "yours"
                for p in [m.parse_keys(t[2])] if p for k in p[1]}
own_keys = [m._own_key(t[2]) for t in own]
twice = [m._own_label(t[2]) for t in own if m._own_key(t[2]) in curated_keys] + \
        [k for k, c in collections.Counter(own_keys).items() if c > 1]
ids = [m.tip_id(t) for t in active]
empty_dir = tempfile.mkdtemp(); empty_lua = os.path.join(empty_dir, "bindings.lua")
open(empty_lua, "w").write('-- nothing here\nhl.unbind("SUPER + SHIFT + B")\n')
empty, empty_replaced = m.own_bind_tips(empty_lua)
ck("29 own-bind tips replace, never duplicate", not twice and len(ids) == len(set(ids))
   and own == own[:m.OWN_CAP] and not empty and not empty_replaced and m.KNOWLEDGE == before
   and all(r in {m.tip_id(t) for t in m.KNOWLEDGE} for r in replaced),
   "%d own, %d curated replaced (%s); keys covered twice %s; empty file -> %d" % (
       len(own), len(replaced), ", ".join(sorted(replaced)) or "none", twice, len(empty)))
# A key that is bound but does something else now is as wrong as an unbound
# one. Moved by a release, by the user anywhere, or named only in the sentence:
# withheld. Labels translated wholesale, or absent, withhold nothing. o.rebind
# is read like o.bind, and a rebind that keeps Omarchy's label keeps its tip.
stock_binds = {}
for combo, label in m.STOCK.items():
    *mods, key = combo.split("+")
    stock_binds[(frozenset(mods), key)] = label
paper = (frozenset({"SUPER", "CTRL"}), "W")
clean = m.changed_tips(m.KNOWLEDGE, stock_binds)
moved = m.changed_tips(m.KNOWLEDGE, stock_binds | {paper: "Network"})
other = m.changed_tips(m.KNOWLEDGE, {k: "x " + v for k, v in stock_binds.items()})
blank = m.changed_tips(m.KNOWLEDGE, {k: "" for k in stock_binds})
re_lua = os.path.join(empty_dir, "rebind.lua")
open(re_lua, "w").write('o.rebind("SUPER + SHIFT + N", "My editor", "x")\n'
                        'o.rebind("SUPER + CTRL + RETURN", "Herdr", "y")\n')
re_own, re_replaced = m.own_bind_tips(re_lua)
ck("74 a bound key that changed meaning is withheld; translated or missing labels withhold nothing; o.rebind is read, and keeping Omarchy's label keeps the tip",
   not clean and set(moved) == {"style:Super + Ctrl + W"} and not other and not blank
   and [t[3] for t in re_own] == ["One of your own keys: My editor."] and set(re_replaced) == {"apps:Super + Shift + N"},
   "%d labels; stock %s; moved %s; translated %s; blank %s; rebind %s" % (
       len(m.STOCK), clean or "clean", sorted(moved), other or "clean", blank or "clean", sorted(re_replaced)))
# The fundamentals tier. Fresh state: the first picks are all fundamentals,
# then the pool opens. Context ignores the tier. A user who has seen most of
# the corpus gets exactly the old draw. --no-basics gets it from the start.
def fresh_pet(**kw):
    q = m.Pet(types.SimpleNamespace(**dict(vars(O), **kw)), m.KNOWLEDGE)
    q.seen = set(); q.known = set(); q.shown = 0
    return q
ids_all = {m.tip_id(t) for t in m.KNOWLEDGE}
fund_ok = m.FUNDAMENTAL <= ids_all
q = fresh_pet(); q.passes = 0; nf = len(m.FUNDAMENTAL)
first = [m.tip_id(q.pick()) for _ in range(nf)]
tier_first = first == list(m.FIRST_HOUR)                   # each exactly once, in order
later = {m.tip_id(q.pick()) for _ in range(60)}
opened = bool(later - m.FUNDAMENTAL)                        # pool opened up
q = fresh_pet(); q.known = {sorted(m.FUNDAMENTAL)[0]}       # retiring one doesn't hold it open
retired_ok = len({m.tip_id(q.pick()) for _ in range(nf - 1)}) == nf - 1 and \
             m.tip_id(q.pick()) not in m.FUNDAMENTAL
q = fresh_pet()
ctx = q.pick(cls="foot", context="foot nvim a.rb")            # context wins over the tier
context_ok = ctx is not None and ctx[0] == "neovim"
q = fresh_pet(); q.shown = 150
q.seen = ids_all - {"agents:omarchy crash mute", "tmux:tsl [count] [command]"}
veteran = {m.tip_id(q.pick()) for _ in range(2)}
veteran_ok = veteran == {"agents:omarchy crash mute", "tmux:tsl [count] [command]"}
q = fresh_pet(); q.passes = 0                                 # a first terminal gets a first-timer's tips
term = [m.tip_id(q.pick(cls="foot", context="foot bash")) for _ in range(5)]
app_ok = term == list(m.APP_FIRST[:5]) and set(m.APP_FIRST) <= ids_all
skip = any(m.tip_id(fresh_pet(no_basics=True).pick()) not in m.FUNDAMENTAL for _ in range(40))
ck("30 fundamentals first, then everything", fund_ok and tier_first and opened
   and retired_ok and context_ok and app_ok and veteran_ok and skip,
   "%d fundamentals; first %d picks: %s; then %d others seen; context %s; first terminal %s; veteran %s; --no-basics %s"
   % (nf, nf, "all fundamentals" if tier_first else first, len(later - m.FUNDAMENTAL),
      "wins" if context_ok else "LOST", "starts simple" if app_ok else term, "unchanged" if veteran_ok else veteran,
      "skips" if skip else "STILL GATED"))
# A monitor is unplugged mid-run: the compositor moves the surface to a
# smaller output and step() starts receiving the new size. He must end up
# inside it — position, home and the input region alike — and a walk must
# not carry him off the bottom.
q = m.Pet(O, m.KNOWLEDGE); q.place(1920, 1054)
q.home_x = q.home_y = None
q.x, q.y = 1920 - q.w - 4, 1054 - q.h - 4          # dragged to the far corner
q.home_x, q.home_y = q.x, q.y
q.step(.033, 1.0, 1920, 1054)
q.step(.033, 1.033, 1280, 774)                       # the surface shrank
def inside(w, h): return (4 <= q.x <= w - q.w - 4 and 4 <= q.y <= h - q.h
                          and 4 <= q.home_x <= w - q.w - 4 and 4 <= q.home_y <= h - q.h)
migrated = inside(1280, 774)
region = (int(q.x), int(q.y), int(q.w), int(q.h)); landed = (q.x, q.y, q.home_x, q.home_y)
region_ok = region[0] >= 0 and region[1] >= 0 and region[0] + region[2] <= 1280 and region[1] + region[3] <= 774
# The roam gap: a stranded y used to survive a walk. Force a walk at the new
# size from an off-surface y and check he is on it while walking.
q.y = q.home_y = 900; q.next_roam = 0; q.pause = 0; q.mode = "home"
for i in range(12): q.step(.033, 2.0 + i * .033, 1280, 774)   # he is away, so up off the ground first
walk_ok = q.mode == "out" and 4 <= q.y <= 774 - q.h
# And the reverse: a bigger surface changes nothing he can see.
q2 = m.Pet(O, m.KNOWLEDGE); q2.place(1280, 774); q2.step(.033, 1.0, 1280, 774)
was = (q2.x, q2.y); q2.step(.033, 1.033, 1920, 1054)
grow_ok = (q2.x, q2.y) == was
ck("31 migration to a smaller surface keeps him reachable", migrated and region_ok and walk_ok and grow_ok,
   "after 1920x1054 -> 1280x774: at (%d,%d), home (%d,%d), region %s; walk from y=900 -> y=%d; grow %s"
   % (landed + (region, q.y, "unchanged" if grow_ok else "MOVED")))
# The package check. Every mapped id is a real tip and every package name is
# shaped like one; a fake installed set withholds exactly the tips of the
# packages it lacks; an unknowable set (pacman missing or failing) withholds
# nothing. The live query is exercised too, once, so a broken pacman call
# shows up here rather than as a silent no-op on every machine.
ids_all = {m.tip_id(t) for t in m.KNOWLEDGE}
mapped = [tid for tids in m.NEEDS.values() for tid in tids]
map_ok = all(tid in ids_all for tid in mapped) and len(mapped) == len(set(mapped)) \
    and all(re.fullmatch(r"[a-z0-9][a-z0-9.+_-]*", pkg) for pkg in m.NEEDS)
have = set(m.NEEDS) - {"ghostty", "cliamp"}
gone = m.missing_package_tips(have)
expect = set(m.NEEDS["ghostty"]) | set(m.NEEDS["cliamp"])
fake_ok = set(gone) == expect and all(v.endswith("not installed") for v in gone.values())
open_ok = m.missing_package_tips(None) == {} and m.missing_package_tips(set(m.NEEDS)) == {}
live = m.installed_packages()
live_ok = live is None or (len(live) > 100 and "pacman" in live)
ck("32 missing software withholds only its own tips", map_ok and fake_ok and open_ok and live_ok,
   "%d tips over %d packages; fake set -> %d withheld as expected; pacman unavailable -> 0; live query: %s"
   % (len(mapped), len(m.NEEDS), len(gone),
      "%d packages" % len(live) if live else "unavailable (fails open)"))
# --monitor lives in autostart.lua, and a laptop boots undocked: an unknown
# connector must warn, name what is connected, and fall through to the
# compositor's choice — never exit. Pure resolver, so no display needed.
import io, contextlib
fake = [("eDP-1", "obj-edp"), ("DP-8", "obj-dp8")]
err = io.StringIO()
with contextlib.redirect_stderr(err):
    hit = m.resolve_monitor("DP-8", fake)
    miss = m.resolve_monitor("DP-99", fake)
    none = m.resolve_monitor("DP-99", [])
warned = err.getvalue()
resolver_src = src.split("def resolve_monitor")[1].split("def draw_sprite")[0]
ck("33 unknown --monitor never stops him", hit == "obj-dp8" and miss is None and none is None
   and "DP-99" in warned and "eDP-1" in warned and "DP-8" in warned and "none" in warned
   and "sys.exit" not in resolver_src and ".quit(" not in resolver_src,
   "known -> pinned; unknown -> None with warning naming %s" % ", ".join(c for c, _ in fake))
# --still: parked for a simulated hour with everything else running — no
# walk, no bound, no graze, never off "home"; blinks still happen and a
# tip still lands.
q = m.Pet(types.SimpleNamespace(**dict(vars(O), still=True, interval=120)), m.KNOWLEDGE)
q.seen = set(); q.saw_activity(0); q.present_until = 1e9
q.step(.033, 0.0, 1920, 1080); x0, y0 = q.x, q.y
moved = poses = modes = 0; blinks = spoke = 0; now = 0.0
for i in range(int(3600 / .033)):
    now += .033; was_b = q.blink > 0; q.step(.033, now, 1920, 1080)
    if (q.x, q.y) != (x0, y0): moved += 1
    if q.pose != "stand": poses += 1
    if q.mode != "home": modes += 1
    if q.blink > 0 and not was_b: blinks += 1
    if q.text: spoke += 1
ck("34 --still never moves", moved == 0 and poses == 0 and modes == 0 and blinks > 100 and spoke > 0,
   "1h: moved %d frames, grazed %d, left home %d, blinked %d times, spoke %s"
   % (moved, poses, modes, blinks, "yes" if spoke else "NO"))
# Redraw-on-change: the key is stable across a static stretch and changes
# on every frame of a walk, so skipping equal keys cannot drop motion.
q = m.Pet(O, m.KNOWLEDGE); q.seen = set(); q.next_talk = q.next_roam = 1e9; quiet_idles(q)
q.blink = q.ear = q.tail = 0; q.next_blink = q.next_ear = q.next_tail = 1e9
for i in range(30): q.step(.033, i * .033, 1920, 1080)      # he is away here: let him lie down first
q.chews_left = 0; q.chew = False; q.next_chew = 1e9         # ...and hold his jaw too
k = q.render_key(); static = all(
    (q.step(.033, 1 + i * .033, 1920, 1080) or q.render_key()) == k for i in range(300))
q.next_roam = 0; t = 20.0                            # the walk starts once he is
while q.mode == "home" and t < 22:                   # up off the ground...
    t += .033; q.step(.033, t, 1920, 1080)
q.target = q.home_x - 400; q.speed = 60             # ...with a random target and
keys = []                                            # gait; pin both, or a short
                                                     # draw arrives and pauses
for i in range(60):
    t += .033; q.step(.033, t, 1920, 1080); keys.append(q.render_key())
walking = q.mode in ("out", "back") and len(set(keys)) > 40
ck("35 redraw key: still when still, moving when moving", static and walking,
   "300 static frames -> 1 key; 60 walking frames -> %d keys" % len(set(keys)))
# Hidden does no work: with GTK loaded but no window, the app's scheduler
# can still be driven. stop() must leave no sources and tick must not run.
m._load_gtk()
app = m.build_app(types.SimpleNamespace(**dict(vars(O), no_theme=False, no_context=False, quiet=False,
                                                start_hidden=False, layer="overlay", monitor=None, topics="")),
                  m.KNOWLEDGE)
ticks = {"n": 0}
app.tick = lambda: (ticks.__setitem__("n", ticks["n"] + 1) or True)
app.poll_context = lambda: (ticks.__setitem__("n", ticks["n"] + 1) or False)
app.poll_theme = lambda: (ticks.__setitem__("n", ticks["n"] + 1) or False)
app.start(); started = set(app._sources)
app.stop(); after_stop = dict(app._sources); ticks["n"] = 0     # start() polls context once, by design
ctx = m.GLib.MainContext.default(); end = time.monotonic() + 0.4
while time.monotonic() < end: ctx.iteration(False); time.sleep(0.01)
ck("36 hidden does no work", "tick" in started and after_stop == {} and ticks["n"] == 0,
   "sources while shown %s; after stop %s; callbacks in 0.4s hidden: %d" % (sorted(started), after_stop, ticks["n"]))
# Snooze must show. Through the real two-finger handler on the app above:
# he answers standing, lies down once the line has cleared, and the render
# key moves on the change so the frame is actually drawn; the second click
# stands him up and he stays up while someone is there. Hidden he is never
# stepped, so the pose he is in when hidden is the pose he is shown in.
def run_pet(q, secs, start, dt=.033):
    now = start
    for _ in range(int(secs / dt)):
        now += dt; q.step(dt, now, 1920, 1080)
    return now
mid = types.SimpleNamespace(get_current_button=lambda: 3)
q = app.pet; q.current = None; app._twoed = -1.0; q.seen = set(); q.present_until = 1e9; q.next_talk = q.next_roam = 1e9; quiet_idles(q)
m.visible = True
base = m.GLib.get_monotonic_time() / 1e6          # on_click reads the real clock, so
t = run_pet(q, 2, base); k0 = q.render_key()      # the simulated one starts there too
app.on_click(mid, 1, 0, 0); snoozed = q.snoozing(t)
q.step(.033, t + .033, 1920, 1080); said_standing = q.pose == "stand" and bool(q.text)
t = run_pet(q, 4, t); lay = q.pose == "rest" and not q.text; k1 = q.render_key()
t = run_pet(q, 60, t); stayed = q.pose == "rest"
app.on_tap(t); woke = not q.snoozing(t)
q.step(.033, t + .033, 1920, 1080); up = q.pose == "settle"; k2 = q.render_key()
t = run_pet(q, 60, t); stayed_up = q.pose == "stand"
ck("43 two fingers with no tip up lies him down; one tap stands him up", snoozed and said_standing and lay and stayed
   and woke and up and stayed_up and k0 != k1 and k1 != k2 and k0[4] != k1[4],
   "click -> snoozed %s, answers standing %s, lying after the line %s, still lying at 60s %s; "
   "click -> awake %s, rising next frame %s, standing at 60s %s; key moved %s" % (
       snoozed, said_standing, lay, stayed, woke, up, stayed_up, k0 != k1 and k1 != k2))
# One finger for more, two for less, whatever is on screen. A tap is always a
# tip, a double tap one tap, a fifth quick one a poke. Two fingers is always
# the hour's quiet, tip up or not, and a mouse wheel the same; either gesture
# wakes him. Nothing a finger can do is permanent: no tip is ever lost.
kept_pet, keep_save = dict(vars(q)), m.save_json      # every field back afterwards
m.save_json = lambda *a, **k: None
q.known = set(); q.seen = set(); q.snooze_until = 0.0; q.current = None; app._taps = []
app._tapped = app._twoed = -1.0; g = t + 100; tapped = []
for _ in range(4):
    app.on_tap(g); tapped.append(bool(q.current) and q.text == q.current[3]); g += 2
shown_tip = q.current; app.on_tap(g - 2 + .1); double_ok = q.current is shown_tip
app.on_tap(g); poked = q.text in m.POKES and q.current is None
g += 20; app.on_tap(g); app.on_two(g + 1); quiet_tip = q.snoozing(g + 1)
app.on_two(g + 1.1); double_two = q.snoozing(g + 1.1)
app.on_tap(g + 3); tap_wakes = not q.snoozing(g + 3)
q.text = None; app.on_two(g + 5); quiet_bare = q.snoozing(g + 5)
app.on_two(g + 7); two_wakes = not q.snoozing(g + 7); none_lost = not q.known
app._twoed = -1.0; app.on_click(types.SimpleNamespace(get_current_button=lambda: 2), 1, 0, 0)
wheel = q.snooze_until > 0
vars(q).clear(); vars(q).update(kept_pet); m.save_json = keep_save
ck("75 one finger is always a tip, two always the hour's quiet, either wakes him, a mouse wheel is the same as two; no gesture is permanent",
   all(tapped) and double_ok and poked and quiet_tip and double_two and tap_wakes and quiet_bare
   and two_wakes and none_lost and wheel,
   "taps %s; double %s; fifth is a poke %s; quiet with a tip up %s, without %s; double two %s; tap wakes %s; two wakes %s; none lost %s; wheel %s" % (
       tapped, double_ok, poked, quiet_tip, quiet_bare, double_two, tap_wakes, two_wakes, none_lost, wheel))
# Being away shows the same way: parked and quiet, he lies down when presence
# lapses -- not before -- and the first sign of activity stands him up on the
# next frame. --still gets the pose too: it is not movement.
def away_pet(**kw):
    q = fresh_pet(**kw); q.next_talk = q.next_roam = 1e9; quiet_idles(q)
    q.saw_activity(0.0); q.step(.033, 0.0, 1920, 1080); return q
q = away_pet(); t = run_pet(q, 290, 0.0); early = q.pose
t = run_pet(q, 20, t); lapsed = q.pose; k_away = q.render_key()
q.saw_activity(t); q.step(.033, t + .033, 1920, 1080); rising = q.pose; k_back = q.render_key()
t = run_pet(q, 1.0, t); back = q.pose
s = away_pet(still=True); t = run_pet(s, 310, 0.0); still_rests = s.pose
s.saw_activity(t); run_pet(s, 1.0, t); still_up = s.pose
ck("44 away lies him down; activity stands him up", early == "stand" and lapsed == "rest" and rising == "settle"
   and back == "stand" and k_away != k_back and still_rests == "rest" and still_up == "stand",
   "at 290s %s, at 310s %s, one frame after activity %s, a second after %s; --still: %s then %s" % (
       early, lapsed, rising, back, still_rests, still_up))
# Two hours lying down with everything else running, twice: snoozed with
# someone present, and away with nobody there. Both: lying most of the time,
# never while speaking or walking, never a snap between standing and lying,
# and lying he blinks, his ear moves (bedded deer's ears never stop) and he
# chews. Snoozed, no walk at all -- he was told to be quiet for an hour.
# Away, he gets up to walk and lies back down: nobody told him to stop.
# Right-click tips arrive either way, so speech happens in both runs.
def lie_for_2h(seed, **state):
    random.seed(seed); q = fresh_pet(); q.next_talk = 1e9
    for k, v in state.items(): setattr(q, k, v)
    q.step(.033, 0.0, 1920, 1080); now = 0.0
    c = collections.Counter(); bad = collections.Counter()
    n = dict(blinks=0, ears=0, tails=0, walks=0, chews=0, dozing=0, ears_dozing=0)
    was = dict(b=False, e=False, t=False, c=0)
    for i in range(int(7200 / .033)):
        now += .033
        if i % int(600 / .033) == 0:
            head, text = q.next_ambient(why="asked"); q.say(head, text, 9.0, now)
        mode = q.mode; pose = q.pose; q.step(.033, now, 1920, 1080)
        if {pose, q.pose} == {"stand", "rest"} or (q.pose == "rest" and pose not in ("settle", "rest")): bad["snapped"] += 1
        c[q.pose] += 1
        if q.pose == "rest" and q.text: bad["speaking"] += 1
        if q.pose == "rest" and q.mode != "home": bad["walking"] += 1
        if q.pose.startswith("graze"): bad["grazing"] += 1
        if q.chew and q.pose != "rest": bad["chewing up"] += 1
        if q.doze and q.pose != "rest": bad["eye shut up"] += 1
        if q.doze and q.chew: bad["chewing asleep"] += 1
        if q.doze and q.blink > 0 and not was["b"]: bad["blinking asleep"] += 1
        if q.doze: n["dozing"] += 1
        if q.doze and q.ear > 0 and not was["e"]: n["ears_dozing"] += 1
        if mode == "home" and q.mode == "out":
            n["walks"] += 1
            if q.pose == "rest": bad["walked lying"] += 1
        if q.pose == "rest":
            if q.blink > 0 and not was["b"]: n["blinks"] += 1
            if q.ear > 0 and not was["e"]: n["ears"] += 1
            if q.tail > 0 and not was["t"]: n["tails"] += 1
            if q.chew == 1 and was["c"] != 1: n["chews"] += 1
        was = dict(b=q.blink > 0, e=q.ear > 0, t=q.tail > 0, c=q.chew)
    n["dozing"] = n["dozing"] / max(1, c["rest"])
    return c["rest"] / sum(c.values()), c["settle"], bad, n
share, settles, bad, n = lie_for_2h(3, snooze_until=1e9, present_until=1e9)
ck("45 snoozed 2h: lies 80%+, no walk, never speaking, blinks, ear moves, chews, dozes, never snaps",
   share > 0.80 and not bad and n["walks"] == 0 and n["blinks"] > 100 and n["ears"] > 200
   and n["tails"] > 10 and n["chews"] > 200 and settles > 0 and 0.3 < n["dozing"] < 0.8 and n["ears_dozing"] > 50,
   "lying %.0f%%, %d settle frames; %s; %d walks; lying: %d blinks, %d ear, %d tail, %d chews, eye shut %.0f%% (%d ear moves shut)" % (
       100 * share, settles, dict(bad) or "clean", n["walks"], n["blinks"], n["ears"], n["tails"], n["chews"],
       100 * n["dozing"], n["ears_dozing"]))
share, settles, bad, n = lie_for_2h(4, snooze_until=0.0, present_until=0.0)
ck("46 away 2h: lies 80%+, gets up to walk and lies back down, never snaps",
   share > 0.80 and not bad and n["walks"] > 0 and n["blinks"] > 100 and n["ears"] > 200 and settles > 0,
   "lying %.0f%%, %d settle frames; %s; %d walks; lying: %d blinks, %d ear, %d tail, %d chews" % (
       100 * share, settles, dict(bad) or "clean", n["walks"], n["blinks"], n["ears"], n["tails"], n["chews"]))
# Going down and getting up run the same four frames, one way and the other,
# each held SETTLE_SECS, and every one of them changes the render key, so they
# all reach the screen. A word from a resting deer and a walk from one both get
# up through it too.
def hold(q, t, dt=.033):
    """Step until the pose is neither settle nor what it was; return the
    settle frames seen and the poses passed through."""
    seen = []; start = q.pose; keys = {q.render_key()}
    for _ in range(90):
        t += dt; q.step(dt, t, 1920, 1080); seen.append(q.pose); keys.add(q.render_key())
        if q.pose not in (start, "settle"): break
    via = [p for i, p in enumerate(seen) if i == 0 or p != seen[i - 1]]
    hold.keys = len(keys)                     # start, each settle frame, end
    return seen.count("settle"), [p for p in via if p != start], t
q = fresh_pet(); q.present_until = 1e9; q.next_talk = q.next_roam = 1e9; quiet_idles(q)
t = run_pet(q, 1, 0.0)
q.snooze_until = 1e9
down, via_down, t = hold(q, t); keys_down = hold.keys
q.snooze_until = 0.0
up, via_up, t = hold(q, t); keys_up = hold.keys
q.snooze_until = 1e9; t = run_pet(q, 1, t); lying = q.pose == "rest"
q.say(None, "a word", 3.0, t); word, via_word, t = hold(q, t)
q.head = q.text = None; q.pause = 0; t = run_pet(q, 1, t); lying2 = q.pose == "rest"
q.snooze_until = 0.0; q.present_until = 0.0        # away, not snoozed: a walk may fire
q.next_roam = 0; walk, via_walk, t = hold(q, t)
t = run_pet(q, 0.1, t); walked = q.mode == "out" and q.pose == "stand"
lie_n = m.SPRITES["yoru"].settle; lie_f = [int(lie_n * m.SETTLE_SECS / .033), int(lie_n * (m.SETTLE_SECS / .033 + 1.5)) + 1]
held_ok = all(lie_f[0] <= n <= lie_f[1] for n in (down, up, word, walk))
ck("47 lying down and getting up play every frame both ways; a word and a walk get up through it",
   held_ok and via_down == ["settle", "rest"] and via_up == ["settle", "stand"]
   and lying and via_word == ["settle", "stand"] and lying2
   and via_walk == ["settle", "stand"] and walked and keys_down >= lie_n + 2 and keys_up >= lie_n + 2,
   "down: %d ticks via %s, %d drawings; up: %d via %s, %d drawings; word: %d via %s; walk: %d via %s then %s" % (
       down, via_down, keys_down, up, via_up, keys_up, word, via_word, walk, via_walk,
       "walking" if walked else "NOT walking"))
# Cud. Lying down and awake, the chin moves between two places at about a
# whitetail's rate -- 78-93 a minute, jittered chew to chew so it is
# never on a beat -- in short bouts of 8-14 with 10-20s still between them;
# standing, it never moves; and every move changes the render key, or it
# never draws. The regularity is what the check is against: a fixed period
# read as a loading indicator.
q = fresh_pet(); q.present_until = 1e9; q.snooze_until = 1e9; q.next_talk = q.next_roam = 1e9
t = run_pet(q, 2, 0.0); assert q.pose == "rest"
q.next_doze = 1e9                                    # awake throughout: the cud rhythm alone (50 has the doze)
quiet_idles(q)                                      # and no graze as the standing minute ends
chews = []; changes = 0; k = q.render_key(); was = q.chew; gaps = []; last = None; mid_bout = q.chews_left > 0
for i in range(int(600 / .033)):
    t += .033; q.step(.033, t, 1920, 1080)
    if q.render_key() != k: changes += 1; k = q.render_key()
    if q.chew == 1 and was != 1:
        chews.append(t)
        if last is not None: gaps.append(t - last)
        last = t
    was = q.chew
bouts = [1]                                          # chews split into bouts by the stills between
for g in gaps:
    if g >= 2: bouts.append(1)
    else: bouts[-1] += 1
bouts = bouts[1:-1] if mid_bout else bouts[:-1]      # neither a bout joined partway nor one cut off
inbout = [g for g in gaps if g < 2]; pauses = [g for g in gaps if g >= 2]
rate = 60 / statistics.mean(inbout) if inbout else 0
jitter = statistics.pstdev(inbout) if len(inbout) > 1 else 0
q.snooze_until = 0.0; t = run_pet(q, 1, t); standing_chews = 0
for i in range(int(60 / .033)):
    t += .033; q.step(.033, t, 1920, 1080); standing_chews += q.chew
# The jaw drops a row at the muzzle, and the throat behind it stays put.
shut, open_ = ({(x, y): c for x, y, c in m.pixels(0, False, "rest", chew=c)} for c in (0, 1))
jaw = {q for q in set(shut) | set(open_) if shut.get(q) != open_.get(q)}
ck("49 cud: short jittered bouts near the real rate, long stills, only lying down, every move drawn, and only the jaw moves",
   jaw and min(x for x, _ in jaw) >= 36 and len({y for _, y in jaw}) == 2 and 60 <= rate <= 100 and jitter >= 0.05 and len(pauses) >= 10 and all(9 <= p <= 22 for p in pauses)
   and bouts and all(8 <= b <= 14 for b in bouts) and changes >= 2 * len(chews) - 2
   and standing_chews == 0 and q.pose == "stand",
   "jaw moves %d px; 10 min lying: %d chews at %.0f/min (sd %.2fs), %d bouts of %d-%d chews, %d stills of %.0f-%.0fs, %d key changes; standing 1 min: %d chews" % (
       len(jaw), len(chews), rate, jitter, len(bouts), min(bouts) if bouts else 0, max(bouts) if bouts else 0, len(pauses),
       min(pauses) if pauses else 0, max(pauses) if pauses else 0, changes, standing_chews))
# The doze cycle, on Adams' numbers: he beds alert, then dozes 30s to a few
# minutes, wakes briefly, dozes again, for as long as he is down. Eye shut
# means no cud and no blink; the ear goes on regardless; and off the bed the
# eye is open on the very frame he starts to rise.
q = fresh_pet(); q.present_until = 1e9; q.snooze_until = 1e9; q.next_talk = q.next_roam = 1e9
t = run_pet(q, 2, 0.0); assert q.pose == "rest"
first_shut = None; bouts = []; alerts = []; start = t; was = q.doze; ear_shut = 0; was_e = False
chews_shut = blinks_shut = 0; was_b = False
for i in range(int(3600 / .033)):
    t += .033; q.step(.033, t, 1920, 1080)
    if q.doze != was:
        (bouts if was else alerts).append(t - start); start = t
        if first_shut is None and q.doze: first_shut = t - 2.0
    if q.doze:
        if q.ear > 0 and not was_e: ear_shut += 1
        if q.chew: chews_shut += 1
        if q.blink > 0 and not was_b: blinks_shut += 1
    was, was_e, was_b = q.doze, q.ear > 0, q.blink > 0
alerts = alerts[1:]                                   # the first "alert" is the bedding-down one
q.snooze_until = 0.0; t = run_pet(q, 0.034, t); rises_open = q.pose == "settle" and not q.doze
shut_share = sum(bouts) / 3600
ck("50 doze cycle: beds alert, dozes 30s-3min, wakes 15-60s, no cud or blink shut, ear moves, eye opens as he rises",
   first_shut is not None and 25 <= first_shut <= 125 and len(bouts) >= 8
   and all(29 <= b <= 181 for b in bouts) and all(14 <= a <= 61 for a in alerts)
   and chews_shut == 0 and blinks_shut == 0 and ear_shut > 20 and rises_open and 0.3 < shut_share < 0.85,
   "first shut after %ss; %d dozes of %.0f-%.0fs, %d alerts of %.0f-%.0fs, eye shut %.0f%% of the hour; "
   "shut: %d chews, %d blinks, %d ear moves; rising: eye %s" % (
       "%.0f" % first_shut if first_shut is not None else "never", len(bouts), min(bouts) if bouts else 0,
       max(bouts) if bouts else 0, len(alerts), min(alerts) if alerts else 0, max(alerts) if alerts else 0,
       100 * shut_share, chews_shut, blinks_shut, ear_shut, "open" if rises_open else "SHUT"))
# Trips go into the open -- away from the nearer edge, the way he does not
# face when parked -- as
# far as that side holds, never shorter than two strides. From the default
# corner (24px from the right edge) every trip goes inward and none is a
# shuffle; from the middle they all go the one way `open` happens to point; parked
# with no room on the open side he skips the roam rather than take two steps.
def trips(home_x, n=60, width=1920):
    q = m.Pet(O, m.KNOWLEDGE); q.seen = set(); q.present_until = 1e9; q.next_talk = 1e9; quiet_idles(q)
    q.place(width, 1080); q.home_x = q.x = home_x; q.step(.033, 0.0, width, 1080)
    out = []; t = 0.0
    for _ in range(n):
        q.next_roam = 0; q.pause = 0; q.mode = "home"; q.pose = "stand"
        q.step(.033, t, width, 1080); t += .033
        if q.mode != "out": out.append(0); continue
        out.append(q.target - q.home_x); q.mode = "home"
    return out
mt = m.Pet(O, m.KNOWLEDGE).min_trip()
DW = m.SPRITES["yoru"].w * O.scale
corner = trips(1920 - DW - 24); middle = trips(912)
corner_ok = all(d <= -mt for d in corner)
middle_ok = all(abs(d) >= mt for d in middle) and len({d > 0 for d in middle}) == 1
# a surface too narrow for a trip either side: nothing but skips
narrow = trips(4 + int(mt) - 1, width=DW + 8 + 2 * (int(mt) - 1))
ck("53 trips fit the room and are never a shuffle", abs(mt - 2 * m.GAIT_FRAMES * m.WALK_STEP * O.scale) < 1e-6 and corner_ok and middle_ok and all(d == 0 for d in narrow),
   "minimum %.0fpx; corner: %d trips, all inward, %.0f-%.0fpx; middle: %d right %d left (one way, into the open), shortest %.0fpx; no room: %d of %d skipped" % (
       mt, len(corner), min(abs(d) for d in corner), max(abs(d) for d in corner),
       sum(d > 0 for d in middle), sum(d < 0 for d in middle), min(abs(d) for d in middle),
       sum(d == 0 for d in narrow), len(narrow)))
# Facing falls out of the nearer left or right edge: from every corner he
# faces it -- into the corner, back to the room, which is what reads as
# turned away -- a drag across the midline turns him, a monitor change that
# puts the other edge nearer turns him, and within a body width of
# equidistant he keeps the way he last faced. Speaking turns him toward the
# middle of the screen. He walks the other way, into the open.
def parked(**kw):
    q = m.Pet(types.SimpleNamespace(**dict(vars(O), **kw)), m.KNOWLEDGE); q.seen = set()
    q.present_until = 1e9; q.next_talk = q.next_roam = 1e9; quiet_idles(q)
    q.place(1920, 1080); q.step(.033, 0.0, 1920, 1080); return q
faces = {c: parked(corner=c).dir for c in ("br", "tr", "bl", "tl")}
corners_ok = faces == dict(br=1, tr=1, bl=-1, tl=-1)
q = parked(corner="br"); q.home_x = q.x = 200; q.face_open(1920); q.step(.033, 1.0, 1920, 1080); dragged = q.dir
q.say(None, "hi", 3.0, 1.0); q.step(.033, 1.033, 1920, 1080); spoke = q.dir
q.head = q.text = None; q.pause = 0; q.step(.033, 1.066, 1920, 1080); quiet = q.dir
c = parked(corner="br"); center = (1920 - c.w) / 2
c.home_x = c.x = center - 200; c.face_open(1920); before = c.dir            # clearly left of center: faces right
c.home_x = c.x = center + 30; c.face_open(1920); c.step(.033, 2.0, 1920, 1080); small = c.dir   # 30px past center: keeps it
c.home_x = c.x = center + 200; c.face_open(1920); c.step(.033, 2.033, 1920, 1080); big = c.dir  # a body past: turns
r = parked(corner="br"); r.home_x = r.x = 700; r.face_open(1920); r.step(.033, 3.0, 1920, 1080); wide = r.dir   # 696 left, 1120 right
r.step(.033, 3.033, 1000, 1080); shrunk = r.dir                                                  # now 696 left, 200 right
walks = parked(corner="br"); walks.next_roam = 0; walks.step(.033, 4.0, 1920, 1080); walks.step(.033, 4.033, 1920, 1080)
walk_dir = walks.dir if walks.mode == "out" else 0
ck("54 he faces the near edge: into the corner from every corner, after a drag, after a refit; no flip on a small drag; speaks inward; walks out",
   corners_ok and dragged == -1 and spoke == 1 and quiet == -1 and before == -1 and small == -1 and big == 1
   and wide == -1 and shrunk == 1 and walk_dir == -1,
   "corners %s; dragged to x=200 -> %d, speaking %d, quiet again %d; center-200 -> %d, +30 past center -> %d, +200 -> %d; "
   "x=700 on 1920 -> %d, surface to 1000 -> %d; from br he walks %s" % (
       faces, dragged, spoke, quiet, before, small, big, wide, shrunk, {-1: "left, into the room", 1: "RIGHT", 0: "NOT AT ALL"}[walk_dir]))
# The bottom of the surface is the ground. From br and bl his last row -- the
# hooves' row -- sits on the surface's bottom edge; --margin is the side gap
# only. The top corners keep the margin below the bar. A saved (dragged) spot
# is the user's and is left where it is, shelf or not; and the clamps let a
# drag reach the ground too.
def placed(corner, margin=24):
    q = m.Pet(types.SimpleNamespace(**dict(vars(O), corner=corner, margin=margin)), m.KNOWLEDGE)
    q.place(1920, 1080); return q
g = {c: (placed(c).home_x, placed(c).home_y) for c in ("br", "bl", "tr", "tl")}
w, h = placed("br").w, placed("br").h
ground_ok = g["br"] == (1920 - w - 24, 1080 - h) and g["bl"] == (24, 1080 - h)
top_ok = g["tr"] == (1920 - w - 24, 24) and g["tl"] == (24, 24)
side_ok = placed("br", 60).home_x == 1920 - w - 60 and placed("br", 60).home_y == 1080 - h
m.save_json(m.STATE, dict(m.read_state(), x=500, y=700, h=h)); kept = placed("br"); saved_ok = (kept.home_x, kept.home_y) == (500, 700)
# A spot saved by another character, or by a version when he was 96 tall, is
# where his feet were: they stay on the ground though he is not that tall now.
st = m.read_state(); st.pop("h"); m.save_json(m.STATE, dict(st, x=500, y=1080 - 96)); feet = placed("br"); saved_ok = saved_ok and feet.home_y + feet.h == 1080
st = m.read_state(); st.pop("x", None); st.pop("y", None); m.save_json(m.STATE, st)
d = placed("br"); d.home_y = d.y = 5000; d.clamp_home(1920, 1080); drag_ok = d.home_y == 1080 - h
ck("55 the bottom of the screen is the ground", ground_ok and top_ok and side_ok and saved_ok and drag_ok,
   "br %s bl %s (bottom row on the edge); tr %s tl %s (margin below the bar); --margin 60 -> x %d, y %d; "
   "saved spot kept %s; a drag clamps to the ground %s" % (
       g["br"], g["bl"], g["tr"], g["tl"], placed("br", 60).home_x, placed("br", 60).home_y, saved_ok, drag_ok))
# Cadence. Two speeds and a decay, all from tools/exhaust.py. A fresh user at
# the default has every fundamental inside roughly a hundred minutes of
# presence (300 s, ~20 utterances, one a remark); after that the gap between
# utterances averages --interval; an explicit --interval under 300 wins in
# both phases; --quiet and --no-basics behave; and the base doubles per
# completed pass, capped, so he slows down but never stops.
def sim_utterances(p, hours, until=None):
    """Drive the real step() at 1 s ticks with someone present. Returns the
    utterance times (s) and the presence time at which `until` first held."""
    times = []; hit = None; now = 0.0
    p.saw_activity(0.0); p.step(1.0, now, 1920, 1080)
    for sec in range(int(hours * 3600)):
        now += 1.0
        if sec % 60 == 0: p.saw_activity(now)
        was = p.text; p.step(1.0, now, 1920, 1080)
        if p.text and not was: times.append(now)
        if hit is None and until is not None and until(p): hit = now
    return times, hit
def cad_pet(**kw):
    q = fresh_pet(**kw); q.passes = 0; return q
q = cad_pet(interval=900)
_, t16 = sim_utterances(q, 4, until=lambda p: not p.basics_open())
basics_ok = t16 is not None and 45 * 60 <= t16 <= 150 * 60
q = cad_pet(interval=900); q.seen = set(m.FUNDAMENTAL)     # tier already closed
t, _ = sim_utterances(q, 12)
gaps = [b - a for a, b in zip(t, t[1:])]
rate_ok = gaps and abs(statistics.mean(gaps) - 900) / 900 < 0.15
fast = cad_pet(interval=60)
fast_ok = fast.cadence() == 60 and (fast.seen.update(m.FUNDAMENTAL) or fast.cadence() == 60)
quiet_ok = cad_pet(interval=900, quiet=True).cadence() >= 1e8
nb = cad_pet(interval=900, no_basics=True); nb_ok = nb.cadence() == 900 and not nb.basics_open()
sup_pet = cad_pet(interval=900); sup_pet.seen = set(m.FUNDAMENTAL) - {"cli:omarchy update"}
m.suppressed["cli:omarchy update"] = "test"; sup_ok = not sup_pet.basics_open(); m.suppressed.clear()
dec = cad_pet(interval=900); dec.seen = set(m.FUNDAMENTAL); curve = []
for dec.passes in (0, 1, 2, 3, 10): curve.append(dec.cadence())
decay_ok = curve == [900, 1800, 3600, 3600, 3600]
# a real pass end bumps the counter through mark_seen and lands in state.json
w = cad_pet(interval=900); w.seen = {m.tip_id(t) for t in m.KNOWLEDGE[1:]}
w.mark_seen(m.KNOWLEDGE[0]); passes_ok = w.passes == 1 and m.read_state().get("passes") == 1 and not w.seen
second = cad_pet(interval=900); second.passes = 1; second_ok = not second.basics_open() and second.cadence() == 1800
ck("37 fundamentals clear in ~100 min at the default", basics_ok,
   "all %d after %s min" % (len(m.FUNDAMENTAL), t16 // 60 if t16 else "never"))
ck("38 after the basics, utterances average --interval", rate_ok,
   "%d gaps, mean %.0fs for --interval 900" % (len(gaps), statistics.mean(gaps) if gaps else 0))
ck("39 explicit low --interval wins; --quiet and --no-basics hold; a withheld fundamental can't hold the tier",
   fast_ok and quiet_ok and nb_ok and sup_ok,
   "60 -> %s both phases; quiet %s; no-basics %s; suppressed %s" % (fast_ok, quiet_ok, nb_ok, sup_ok))
ck("40 cadence doubles per pass and caps", decay_ok and passes_ok and second_ok,
   "passes 0,1,2,3,10 -> %s; pass end -> passes=%d in state.json, seen cleared %s; pass 2 is never the tutorial" % (
       curve, w.passes, not w.seen))
# --no-theme, after a full start. A real do_activate() on a NON_UNIQUE
# application (so GTK does not forward it to a deer already running) with
# start_hidden, so the surface it maps draws nothing and takes no input.
# The palette must be the built-in one and the theme must never have been
# read; and the binding re-check, which has nothing to do with themes, must
# still be scheduled, still call refresh_suppressed, and still throttle to
# 30 s when nobody is there.
from gi.repository import Gio
m.PAL.update(BUILTIN); m.visible = False
calls = {"apply": 0, "read": 0, "refresh": 0}
real_apply, real_read, real_refresh = m.apply_theme, m.read_theme, m.refresh_suppressed
m.apply_theme = lambda: (calls.__setitem__("apply", calls["apply"] + 1) or real_apply())
m.read_theme = lambda: (calls.__setitem__("read", calls["read"] + 1) or real_read())
m.refresh_suppressed = lambda tips: (calls.__setitem__("refresh", calls["refresh"] + 1) or real_refresh(tips))
# the real one keeps its state on itself, read through the module global --
# which is now this wrapper; a compositor with no binds would find it bare
m.refresh_suppressed.blind = False
nt = m.build_app(types.SimpleNamespace(**dict(vars(O), no_theme=True, no_context=True, quiet=True,
                                               start_hidden=True, layer="overlay", monitor=None, topics="")),
                 m.KNOWLEDGE)
nt.set_flags(Gio.ApplicationFlags.NON_UNIQUE); nt.register()
sched = []; orig_schedule = nt._schedule
nt._schedule = lambda name, fn, secs: (sched.append((name, secs)), orig_schedule(name, fn, secs))[1]
nt.do_activate(); nt.start()
ctx = m.GLib.MainContext.default(); end = time.monotonic() + 0.3
while time.monotonic() < end: ctx.iteration(False); time.sleep(0.01)
started_nt = sorted(nt._sources)
ck("41 --no-theme never reads the theme, palette stays built in",
   not nt.get_is_remote() and m.PAL == BUILTIN and calls["apply"] == 0 and calls["read"] == 0
   and "theme" not in started_nt,
   "after do_activate+start: PAL %s, apply_theme %d, read_theme %d, sources %s"
   % ("unchanged" if m.PAL == BUILTIN else "CHANGED", calls["apply"], calls["read"], started_nt))
now = m.GLib.get_monotonic_time() / 1e6
nt.pet.saw_activity(now); sched.clear(); nt._sources.pop("binds", None); before = calls["refresh"]
nt.poll_binds(); here = list(sched)
nt.pet.present_until = 0.0; sched.clear(); nt._sources.pop("binds", None)
nt.poll_binds(); away = list(sched)
ck("42 binding re-check runs on its own source under --no-theme, and throttles away",
   "binds" in started_nt and calls["refresh"] - before == 2 and here == [("binds", 4)] and away == [("binds", 30)],
   "scheduled at start %s; poll_binds -> refresh_suppressed +%d; rescheduled %s present, %s away"
   % (started_nt, calls["refresh"] - before, here, away))
nt.stop(); nt.win.destroy()
m.apply_theme, m.read_theme, m.refresh_suppressed = real_apply, real_read, real_refresh
# ---------------------------------------------------------- characters ----
# Two characters, one Pet. Each is data the Pet reads -- canvas, scale,
# views, gaits, walk step, a pixels() with the deer's signature -- and
# every sprite check below runs per character from that data, never from
# a number written into the check.
chars = dict(m.SPRITES)
ck("57 two characters, the deer the default, each with a canvas, a scale, a roam and a mirror of its own",
   set(chars) >= {"yoru", "dane"} and m.DEFAULT_SPRITE == "yoru"
   and all(callable(c.pixels) and c.w > 0 and c.h > 0 and c.scale > 0 for c in chars.values())
   and (chars["yoru"].w, chars["yoru"].h, chars["yoru"].scale, chars["yoru"].roams, chars["yoru"].mirrors)
   == (52, 46, 2, True, True)
   and chars["yoru"].gaits == ("walk", "trot") and not chars["yoru"].views
   and not chars["dane"].roams and not chars["dane"].mirrors and chars["dane"].gaits == ()
   and chars["dane"].turn == m.DANE_TURN and m.DANE_TURN[0] == "work" and m.DANE_TURN[-2:] == ("closed", "speak")
   and not chars["dane"].tics
   and "flip = pet.dir < 0 and ch.mirrors" in src
   # every character's idle actions are its own data: a held pose, a path
   # into it whose last frame is that pose, a cadence and a duration
   and all(a.path and a.path[-1] == a.pose and a.every[0] < a.every[1]
           and a.secs[0] < a.secs[1] and a.every[0] > a.secs[1]
           for c in chars.values() for a in c.idles)
   and [a.pose for a in chars["yoru"].idles] == ["graze5", "roar3"]
   and [a.pose for a in chars["dane"].idles] == ["coffee7", "beard5"],
   {n: "%dx%d @%dx %s %s %s; idle %s" % (
       c.w, c.h, c.scale, "roams " + "/".join(c.gaits) if c.roams else "stays",
       "mirrors" if c.mirrors else "fixed",
       "%d views" % len(c.turn) if c.turn else "one view",
       ", ".join("%s every %d-%ds for %.1f-%.1fs over %d frames"
                 % (a.pose, a.every[0], a.every[1], a.secs[0], a.secs[1], len(a.path))
                 for a in c.idles)) for n, c in chars.items()})
# The Dane's scene, in every frame: inside its canvas, on the ground, one piece.
c = chars["dane"]
DANE_POSES = ("stand", "morph", "rest") + m.COFFEE_PATH + m.BEARD_PATH
def dane_frames():
    for view in c.turn:
        for blink in (False, True):
            yield (view, "stand", blink, 0), m.dane_pixels(0, blink, "stand", view=view)
    for pose in DANE_POSES[1:]:
        for blink in (False, True):
            for chew in (0, 1):
                yield ("work", pose, blink, chew), m.dane_pixels(0, blink, pose, chew=chew, view="work")
    for i in range(c.settle):
        yield ("closed", "settle", False, i), m.dane_pixels(0, False, "settle", settle=i, view="closed")
oob = [k for k, pts in dane_frames() if any(not (0 <= x < c.w and 0 <= y < c.h) for x, y, _ in pts)]
grounded = all(max(y for _, y, _ in pts) == c.h - 1 for _, pts in dane_frames())
ck("58 The Dane's scene inside his %dx%d canvas in every view and frame, the desk on its last row" % (c.w, c.h),
   not oob and grounded, "%s out of bounds; on the ground line: %s" % (oob[:3] or "none", grounded))
lonely = []; multi = []
for k, pts in dane_frames():
    pset = {(x, y) for x, y, _ in pts}
    lonely += [(k, p) for p in pset if not neighbors(p, pset)]
    n = components(pset)
    if n > 1: multi.append((k, n))
ck("59 The Dane's scene one piece, no floating pixel, in every view and frame",
   not lonely and not multi, "floating %s; pieces %s" % (lonely[:2] or "none", multi[:3] or "none"))
# What must not move. Each clip was drawn on its own and redrew the desk, so
# the desk and his legs are locked to one drawing in every frame, and his head
# is while the lid comes down, or it flickers. And the eyes: on the screen
# while he works and while he shuts it, up at you only to speak. That is the
# turn-away, and it is the one rule here with research behind it.
DESK = 31
def at(pts, lo, hi): return {(x, y): col for x, y, col in pts if lo <= y < hi}
frames_ = dict(dane_frames())
desk_ref = at(frames_[("work", "stand", False, 0)], DESK, c.h)
desk_bad = [k for k, pts in frames_.items() if at(pts, DESK, c.h) != desk_ref]
head_ref = at(frames_[("work", "stand", False, 0)], 0, 20)
head_bad = [v for v in c.turn[:-1] if at(frames_[(v, "stand", False, 0)], 0, 20) != head_ref]
def gaze(pts):
    iris = sorted((x, y) for x, y, col in pts if col == m.DANE_IRIS)
    return len(iris), {y for _, y in iris}, sum(col == m.DANE_WHITE and y < 14 for _, y, col in pts)
down_ok = all(gaze(frames_[(v, "stand", False, 0)]) == (2, {12}, 0) for v in c.turn[:-1])
up_ok = gaze(frames_[("speak", "stand", False, 0)]) == (2, {11}, 2)
blink_ok = all(gaze(pts)[0] == 0 for k, pts in frames_.items() if k[2])
ck("60 the desk and his legs never move, nor his head while the lid closes; eyes on the screen until he speaks; a blink shuts them in every frame",
   not desk_bad and not head_bad and down_ok and up_ok and blink_ok,
   "desk differs in %s; head in %s; down %s, up to speak %s, blink %s" % (desk_bad[:3] or "none", head_bad or "none", down_ok, up_ok, blink_ok))
# Legible in every shipped theme. Their colours are fixed, so a black shirt on
# a black desktop has no edge; what matters is that enough of the outline does.
# Every edge pixel against the background, at 1.4 or better.
def edge_share(pts):
    pset = {(x, y) for x, y, _ in pts}
    edge = [col for x, y, col in pts if len(neighbors((x, y), pset)) < 8]
    inner = [col for _, _, col in pts]
    return sum(m._contrast(col, m.OUTLINE) >= 1.4 for col in inner) / len(inner)
share_ = []
m.THEME_COLORS = os.path.join(os.environ["HOME"], ".local/state/omarchy/current/theme/colors.toml")  # check 24 pointed it at nothing
for f in themes:
    shutil.copy(f, m.THEME_COLORS); m.apply_theme(); name = f.split("/")[-2]
    for who, pts in (("stag", m.pixels(0, False)), ("Dane", m.dane_pixels(0, False))):
        share_.append((edge_share(pts), who, name))
os.remove(m.THEME_COLORS); m.PAL.update(BUILTIN); m.apply_theme()
ck("61 both legible in every shipped theme: most of each stands off the background", themes and min(share_)[0] >= 0.5,
   "%d themes; least is the %s in %s, %d%% of him at 1.4 or better" % ((len(themes),) + min(share_)[1:] + (min(share_)[0] * 100,)))
# The swap. SIGUSR2 is installed beside SIGUSR1 and calls request_swap,
# which the running app has hooked to its Pet: on a real activated app,
# the character changes with no restart, through the settle frame, at the
# same spot facing the same way, and state.json remembers it -- so the
# next start, with no flag, is the same character. --sprite sets and saves.
ck("62 swap signal wired", "SIGUSR2" in src and "request_swap" in src and "--swap" in src
   and "_on_swap.append" in src)
sw = m.build_app(types.SimpleNamespace(**dict(vars(O), scale=None, no_theme=True, no_context=True, quiet=True,
                                               start_hidden=False, layer="overlay", monitor=None,
                                               topics="", sprite="yoru")), m.KNOWLEDGE)
sw.set_application_id("dev.local.yoru.audit")     # nt above still holds the real id
sw.set_flags(Gio.ApplicationFlags.NON_UNIQUE); sw.register()
m.visible = True; m._on_swap.clear(); sw.do_activate()
sw.pet.place(1920, 1080); sw.pet.present_until = 1e9
sw.pet.seen = {"a-tip", "another"}              # tips he has already spent
# the spot is where he looks like he is: x plus where that character's
# weight sits across its canvas. The two canvases are 96 and 112 wide and
# their weight is not in the same place in either, so holding x is what
# moves him, not what keeps him still.
def spot(q):
    return round(q.x + q.middle_of(q.character), 1)
was = (sw.pet.character.name, spot(sw.pet), sw.pet.y + sw.pet.h, sw.pet.dir, sw.pet.snooze_until, sw.pet.px)
was_home, was_seen = (round(sw.pet.home_x + sw.pet.middle_of(sw.pet.character), 1),
                      sw.pet.home_y + sw.pet.h), set(sw.pet.seen)
m.request_swap()                                # exactly what the signal calls
seen_poses = []; keys = {sw.pet.render_key()[-1]}; morph_keys = []
for _ in range(120):                            # the change, then the laptop opening
    sw.tick(); seen_poses.append(sw.pet.pose); keys.add(sw.pet.render_key()[-1])
    if sw.pet.pose == "morph":
        morph_keys.append(sw.pet.render_key())
    time.sleep(0.02)
    if sw.pet.character.name != was[0] and sw.pet.view == sw.pet.character.turn[0]:
        break
now_ = (sw.pet.character.name, spot(sw.pet), sw.pet.y + sw.pet.h, sw.pet.dir, sw.pet.snooze_until, sw.pet.px)
kept = ((round(sw.pet.home_x + sw.pet.middle_of(sw.pet.character), 1),
         sw.pet.home_y + sw.pet.h) == was_home and set(sw.pet.seen) == was_seen)
saved = m.read_state().get("sprite")
again = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite=m.sprite_choice(None))), m.KNOWLEDGE)
flagged = m.sprite_choice("yoru"); flagged_saved = m.read_state().get("sprite")
ck("63 the swap turns one character into the other in a running app: his weight stays where it was, his feet stay on the ground, he faces the same way; the snooze, the home and the tips he has spent come through it; it persists",
   was[0] == "yoru" and now_[0] == "dane" and now_[1:5] == was[1:5] and (was[5], now_[5]) == (2, 2)
   and "morph" in seen_poses and "settle" not in seen_poses and seen_poses[-1] == "stand"
   and keys == {"yoru", "yoru>dane", "dane"} and kept and saved == "dane"
   and len(morph_keys) == len(set(morph_keys))
   and again.character.name == "dane" and flagged == "yoru" and flagged_saved == "yoru",
   "%s @%dx -> %s @%dx over %d frames; poses %s; x and ground line kept %s; snooze, home and seen kept %s; render keys %s, all %d frames of it distinct %s; state.json %r; next start %s; --sprite yoru -> %s saved %r" % (
       was[0], was[5], now_[0], now_[5], len(seen_poses),
       "".join("~" if p == "morph" else "." for p in seen_poses),
       now_[1:5] == was[1:5], kept, sorted(keys), len(morph_keys),
       len(morph_keys) == len(set(morph_keys)), saved, again.character.name, flagged, flagged_saved))
# Canvas and scale follow the character. A taller stand-in swapped in
# keeps the feet on the ground line: the bottom edge stays, the top
# rises, and w/h and the input region come from the new canvas at the
# new scale. --scale overrides every character's own.
tall = m.Character("tall", "Tall", m.dane_pixels, (48, 64), 3, ("walk",), 4.4, (0.5, 0.7), views=m.DANE_VIEWS)
m.SPRITES["tall"] = tall
try:
    p = sw.pet; bottom = p.y + p.h; hb = p.home_y + p.h
    p.request_swap("tall"); p.pose = "stand"
    for _ in range(240):                               # the laptop folds, then the change
        sw.tick(); time.sleep(0.02)
        if p.character.name == "tall": break
    grew = (p.character.name == "tall" and p.px == 3 and p.h == 64 * 3 and p.y + p.h == bottom
            and p.home_y + p.h == hb)
    p.request_swap("dane")
    for _ in range(240):
        sw.tick(); time.sleep(0.02)
        if p.character.name == "dane": break
    back = p.character.name == "dane" and p.px == 2 and p.y + p.h == bottom
finally:
    del m.SPRITES["tall"]
    st = m.read_state(); st["sprite"] = "yoru"; m.save_json(m.STATE, st)
forced = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=3, sprite="dane")), m.KNOWLEDGE)
forced_deer = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=3, sprite="yoru")), m.KNOWLEDGE)
ck("64 canvas and scale are the character's: a 48x64 @3x stand-in keeps his feet on the ground line; --scale overrides both",
   grew and back and forced.px == 3 and forced.w == chars["dane"].w * 3 and forced_deer.px == 3 and forced_deer.w == chars["yoru"].w * 3,
   "grew %s, back %s; --scale 3: dane %dpx wide, deer %dpx" % (grew, back, forced.w, forced_deer.w))
# The Dane never roams: a character with roams=False stays home for the
# hour, so the walk, the bound and the trips are the deer's alone; the
# deer's pace still resolves to the 46-72 px/s he always had.
random.seed(3)
q = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite="dane")), m.KNOWLEDGE)
q.seen = set(); q.present_until = 1e9; q.next_talk = 1e9; q.step(.033, 0.0, 1920, 1080)
modes = collections.Counter(); t = 0.0; moved = 0
for i in range(int(3600 / .033)):
    t += .033; q.step(.033, t, 1920, 1080); modes[q.mode] += 1
    if q.moving() or q.gait(): moved += 1
deer = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite="yoru")), m.KNOWLEDGE)
random.seed(1); deer_speeds = [deer.walk_speed() for _ in range(200)]
ck("65 The Dane never roams -- home all hour, no gait, no trip; the stag ambles at 30-42 px a second",
   modes["home"] == sum(modes.values()) and moved == 0 and q.x == q.home_x
   and 30 - 1e-6 <= min(deer_speeds) and max(deer_speeds) <= 42 + 1e-6,
   "1h: modes %s, moving frames %d; deer %.0f-%.0f px/s" % (dict(modes), moved, min(deer_speeds), max(deer_speeds)))
# The turn, as motion rather than as a list of drawings. Speaking walks
# him along his turn path and back when the bubble clears; the render key
# moves on each change, so every step of the fold is a frame that is
# actually drawn, and each one is held long enough to be seen -- which is
# the thing a sheet of stills cannot tell you and the reason these are
# measured in milliseconds here. The deer has no views and no tic and is
# drawn from the side whatever the Pet says: draw_sprite passes them only
# to a character that declares them.
DT = .033
def run_views(q, secs, t0=0.0):
    """Every view he holds, with how long he holds it, in milliseconds."""
    out = [[q.view, 0]]
    t = t0
    for _ in range(int(secs / DT)):
        t += DT; q.step(DT, t, 1920, 1080)
        if q.view != out[-1][0]: out.append([q.view, 0])
        out[-1][1] += DT * 1000
    return out, t
q = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite="dane")), m.KNOWLEDGE)
q.present_until = 1e9; q.next_talk = 1e9; quiet_idles(q); q.step(DT, 0.0, 1920, 1080)
keys = [q.render_key()]; t = 0.0
q.say("x", "hello", 2.0, 0.0)
held = [[q.view, 0.0]]
for _ in range(int(4.0 / DT)):
    t += DT; q.step(DT, t, 1920, 1080)
    if q.view != held[-1][0]:
        held.append([q.view, 0.0]); keys.append(q.render_key())
    held[-1][1] += DT * 1000
seq = [v for v, _ in held]
# the frames he passes through, which are the ones TURN_SECS times. Not
# the two ends, where he simply stays, and not the front one, which is
# held for as long as the bubble is up.
mid = [ms for v, ms in held[1:-1] if v != chars["dane"].turn[-1]]
want_ms = m.TURN_SECS * 1000
# working, for a minute: the render key moves only for the blink
moves = collections.Counter(); last = q.render_key()
for i in range(int(60 / DT)):
    t += DT; q.step(DT, t, 1920, 1080); key = q.render_key()
    if key != last:
        moves[tuple(i for i, (x, y) in enumerate(zip(key, last)) if x != y)] += 1
    last = key
blink_i = 5                                                 # render_key(): ..., pose, blink, ...
ck("66 speaking folds the laptop down a frame at a time and back, every frame of it drawn and held a TURN_SECS; working, nothing moves but the blink",
   seq == list(c.turn) + list(c.turn[-2::-1])
   and all(a != b for a, b in zip(keys, keys[1:]))
   and all(abs(ms - want_ms) <= 40 for ms in mid)
   and moves and set(moves) == {(blink_i,)} and "tic" not in chars["dane"].tics,
   "states %s; held %s (TURN_SECS is %.0fms); every step a new render key %s; a working minute: key moved %d times, fields %s" % (
       " -> ".join(seq), ", ".join("%.0fms" % ms for ms in mid), want_ms,
       all(a != b for a, b in zip(keys, keys[1:])),
       sum(moves.values()), sorted(set(moves)) or "none"))
# The idle actions, watched rather than listed. Each is a path of frames in and
# the same path back out, IDLE_STEP each, with the last held for as long as the
# action lasts. Every frame of it is a different render key, or a step of it is
# never drawn.
DTI = .033
def play(act, secs=8.0, sprite="dane"):
    """Force one idle action and report the poses he holds, in order,
    with how long each is held in milliseconds."""
    random.seed(5)
    p = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite=sprite)), m.KNOWLEDGE)
    p.seen = set(); p.place(1920, 1080); p.present_until = 1e9
    p.next_talk = p.next_roam = 1e9; quiet_idles(p)
    p.step(DTI, 0.0, 1920, 1080)
    p.next_idle[[a.pose for a in p.character.idles].index(act)] = 0.0
    out = [[p.pose, 0.0, p.render_key()]]; t = 0.0
    for _ in range(int(secs / DTI)):
        t += DTI; p.step(DTI, t, 1920, 1080)
        if p.pose != out[-1][0]: out.append([p.pose, 0.0, p.render_key()])
        out[-1][1] += DTI * 1000
    return p, out
bad = []; report = []
real_when = m.SPRITES["yoru"].idles[1].when, m.SPRITES["yoru"].idles[1].bouts
m.SPRITES["yoru"].idles[1].when, m.SPRITES["yoru"].idles[1].bouts = None, (1,)
for ch_name, act in (("yoru", "graze5"), ("yoru", "roar3"), ("dane", "coffee7"), ("dane", "beard5")):
    p, held = play(act, secs=14.0, sprite=ch_name)
    a = next(x for x in p.character.idles if x.pose == act)
    poses = [h[0] for h in held]
    want = ["stand"] + list(a.path) + list(reversed(a.path[:-1])) + ["stand"]
    if poses != want:
        bad.append((act, "poses %s, wanted %s" % (poses, want)))
    steps = [ms for pose, ms, _ in held[1:-1] if pose != act]
    if any(abs(ms - m.IDLE_STEP * 1000) > 40 for ms in steps):
        bad.append((act, "path frames held %s, wanted %.0fms" % (steps, m.IDLE_STEP * 1000)))
    on = next(ms for pose, ms, _ in held if pose == act)
    if not (a.secs[0] * 1000 - 60 <= on <= a.secs[1] * 1000 + 60):
        bad.append((act, "held %.0fms, wanted %.1f-%.1fs" % (on, *a.secs)))
    # adjacent, not unique: he passes through "reach" twice, once on the
    # way out and once on the way back, and those two are the same drawing
    keys = [h[2] for h in held]
    if any(a == b for a, b in zip(keys, keys[1:])):
        bad.append((act, "a frame of the path is never drawn"))
    report.append("%s: %s, path frames %s, held %.0fms"
                  % (act, "-".join(poses), ", ".join("%.0fms" % x for x in steps) or "none", on))
m.SPRITES["yoru"].idles[1].when, m.SPRITES["yoru"].idles[1].bouts = real_when
ck("67 the graze, the roar, the coffee and the hand on the beard go in and come back out a frame at a time, each frame drawn and timed",
   not bad, "%s; wrong: %s" % ("; ".join(report), bad or "none"))
# The roar. Only in the rut, at the ends of the day: late September through
# October. A bout is one to five, the head coming down the path between them and
# never all the way to standing. Poked five times he roars once whatever the
# month, after his line and never over a bubble.
when_ok = [m.rutting(datetime.datetime(2026, *d)) for d in ((9, 19, 7), (9, 20, 7), (10, 31, 18), (11, 1, 7), (10, 10, 13))] == [False, True, True, False, False]
def roar_pet():
    q = fresh_pet(); q.present_until = 1e9; q.next_talk = q.next_roam = 1e9; quiet_idles(q); q.step(DTI, 0.0, 1920, 1080); return q
q = roar_pet(); q.begin_idle(q.character.idles[1], 3); seen_ = [q.pose]; t = 0.0
for _ in range(int(14 / DTI)):
    t += DTI; q.step(DTI, t, 1920, 1080)
    if q.pose != seen_[-1]: seen_.append(q.pose)
bout_ok = seen_.count("roar3") == 3 and seen_.count("stand") == 2 and seen_[-1] == "stand"
q = roar_pet(); q.say(None, "line", 3.0, 0.0); q.request_roar(); over = 0; roared = 0; t = 0.0
for _ in range(int(9 / DTI)):
    t += DTI; q.step(DTI, t, 1920, 1080)
    if q.pose.startswith("roar"): roared += 1; over += bool(q.text)
still_pet = fresh_pet(still=True); still_pet.request_roar()
d_ = m.Pet(types.SimpleNamespace(**dict(vars(O), sprite="dane")), m.KNOWLEDGE); d_.request_roar()
ck("82 he roars only in the rut at dawn and dusk, in bouts; poked, he roars once, after his line; --still and The Dane never do",
   when_ok and bout_ok and roared and not over and not still_pet.roar_due and not d_.roar_due
   and set(m.ROARS) == {1, 2, 3, 4, 5} and sum(n <= 2 for n in m.ROARS) * 2 >= len(m.ROARS),
   "season %s; a bout of three: %s; poked: %d roar frames, %d over a bubble" % (when_ok, "-".join(seen_), roared, over))
# How often. Each action has a clock of its own and that is the whole of
# what makes one rarer than another, so this measures them over four
# hours rather than trusting the numbers in the table. What it is really
# checking is the share: he is at a desk working, and stillness at work
# reads as focus. A man who reaches for his coffee every thirty seconds
# reads as a screensaver.
HOURS, DTL = 4, 0.1
random.seed(17)
p = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite="dane")), m.KNOWLEDGE)
p.seen = set(); p.place(1920, 1080); p.present_until = 1e9; p.next_talk = 1e9
p.step(DTL, 0.0, 1920, 1080)
runs = [[None, 0.0]]; t = 0.0; busy = 0; overlap = 0
for _ in range(int(HOURS * 3600 / DTL)):
    t += DTL; p.step(DTL, t, 1920, 1080)
    p.present_until = t + 1e6
    act = p.idle.pose if p.idle else None
    if act != runs[-1][0]: runs.append([act, 0.0])
    runs[-1][1] += DTL
    if p.pose != "stand": busy += 1
bouts = collections.Counter(a for a, _ in runs if a)
share = busy * DTL / (HOURS * 3600)
# and nothing starts while he is speaking, snoozed, or the chair is empty
quiet = {}
for name, setup in (("snoozed", lambda q: setattr(q, "snooze_until", 1e9)),
                    ("away", lambda q: setattr(q, "present_until", 0.0)),
                    ("--still", lambda q: setattr(q, "still", True))):
    random.seed(23)
    q = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite="dane")), m.KNOWLEDGE)
    q.seen = set(); q.place(1920, 1080); q.next_talk = 1e9; q.present_until = 1e9
    setup(q)
    started = 0; tq = 0.0
    for _ in range(int(3600 / DTL)):
        tq += DTL; q.step(DTL, tq, 1920, 1080)
        if name != "away": q.present_until = tq + 1e6
        if q.idle is not None: started += 1
    quiet[name] = started
# a word mid-sip puts the mug back on the desk a frame at a time
p2, held2 = play("coffee7", secs=1.6)
p2.say("x", "hello", 2.0, 1.2)
back = [p2.pose]; t2 = 1.2
for _ in range(int(2.0 / DTI)):
    t2 += DTI; p2.step(DTI, t2, 1920, 1080)
    if p2.pose != back[-1]: back.append(p2.pose)
path = list(m.COFFEE_PATH)
want_back = path[path.index(back[0])::-1] + ["stand"] if back[0] in path else None
spoke_up = [b for b in back if b in path[1:]] and back[-1] == "stand"
ck("68 how often: the beard stroke is the rarer of the two, both are minutes apart, and he is working for almost all of it; nothing starts while he speaks, sleeps or the chair is empty; a word mid-sip puts the mug back rather than vanishing it",
   bouts["beard5"] * 2 < bouts["coffee7"] and 20 <= bouts["coffee7"] <= 110 and 4 <= bouts["beard5"] <= 30
   and share < 0.05 and not any(quiet.values()) and back == want_back,
   "%dh: %d coffees, %d beard strokes, idle %.1f%% of the time; held off while %s; interrupted sip goes %s"
   % (HOURS, bouts["coffee7"], bouts["beard5"], share * 100,
      ", ".join("%s (%d)" % (k, v) for k, v in quiet.items()), "-".join(back)))
# Head down, as motion. The laptop is shut before the head moves and the head
# is up before it opens.
random.seed(29)
p = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite="dane")), m.KNOWLEDGE)
p.seen = set(); p.place(1920, 1080); p.present_until = 1e9; p.next_talk = 1e9; quiet_idles(p)
p.step(DTI, 0.0, 1920, 1080)
down = [[(p.pose, p.view), 0.0, p.render_key()]]; t = 0.0
for i in range(int(8.0 / DTI)):
    t += DTI
    if i == 2: p.snooze_until = t + 4.0
    p.step(DTI, t, 1920, 1080)
    if (p.pose, p.view) != down[-1][0]:
        down.append([(p.pose, p.view), 0.0, p.render_key()])
    down[-1][1] += DTI * 1000
steps = [(pose, view, ms) for (pose, view), ms, _ in down]
want = [("stand", v) for v in c.turn[:-1]] + [("settle", "closed"), ("rest", "closed"), ("settle", "closed")] \
    + [("stand", v) for v in c.turn[-2::-1]]
settles = [ms for pose, _, ms in steps if pose == "settle"]; full = c.settle * c.settle_secs * 1000
ck("69 his head goes down behind a laptop that is already shut: the lid first, a frame at a time, then his head, and the same in reverse coming up",
   [s[:2] for s in steps] == want and len(settles) == 2 and all(full - 40 <= ms <= full * 1.35 for ms in settles),
   "%d steps, in order %s; head down %s over %d frames" % (len(steps), [s[:2] for s in steps] == want,
                                                         ", ".join("%.0fms" % x for x in settles), c.settle))
# The logo. Omarchy's, on the back of the lid, four rows of it with the lid up
# and fewer as it tips, and gone with the lid down -- never floating over his
# shirt. Centred: as far from one side of the lid as from the other.
rows_ = {}
for v in c.turn:
    off = {(x, y): col for x, y, col in m.unpack("dane")[v]}
    on = {(x, y): col for x, y, col in m.dane_pixels(0, False, view=v)}
    rows_[v] = len({y for q, col in on.items() for y in [q[1]] if off.get(q) != col and 21 <= y < 31})
counts = [rows_[v] for v in c.turn]
grey = [x for x, y, col in m.unpack("dane")["work"] if y == m.LOGO_AT[1] and col == m.LID_GREY]
left = min(x for x in grey if x > 15) - 1                       # its lit edge is a column of its own
centred = m.LOGO_AT[0] - left == max(x for x in grey if x < 36) - (m.LOGO_AT[0] + 3)
both_ = all(m.dane_pixels(0, False, p_) != m.painted(m.unpack("dane")[p_], {"iris": m.DANE_IRIS, "white": m.DANE_WHITE})
            for p_ in m.COFFEE_PATH + m.BEARD_PATH)
ck("70 the logo is on the lid, centred, tips away with it and is gone when it is shut",
   counts == [4, 4, 4, 3, 2, 0, 0, 0, 0] and centred and both_,
   "rows of it by view %s; centred %s; there through the coffee and the beard %s" % (counts, centred, both_))
# The transformation, measured. The swap is the one moment the user is watching
# for -- it is the whole feedback for a keypress -- so this is about what
# it costs and what survives it rather than about what it looks like; the
# looking was done with tools/render-demo.py --acts swap.
DTS = .033
def one_swap(start, snoozed=False, secs=4.0):
    """Drive a Pet through a swap, recording what would actually be drawn
    on every frame of it."""
    random.seed(4)
    q = m.Pet(types.SimpleNamespace(**dict(vars(O), scale=None, sprite=start)), m.KNOWLEDGE)
    q.seen = {"a-tip"}; q.place(1920, 1080); q.present_until = 1e9; q.next_talk = 1e9
    quiet_idles(q)
    t = 0.0
    q.step(DTS, t, 1920, 1080)
    if snoozed:
        q.snooze_until = 1e9
    before = (round(q.x + q.middle_of(q.character), 1), q.dir, q.y + q.h,
              round(q.home_x + q.middle_of(q.character), 1), set(q.seen), q.snooze_until)
    q.request_swap()
    rows = []
    for _ in range(int(secs / DTS)):
        t += DTS; q.step(DTS, t, 1920, 1080)
        mix = None
        if q.pose == "morph":
            drawn = m.morph_points(q)
            whole = [{c for v in (ch.views or (None,)) for _, _, c in
                      ch.pixels(0, False, "stand", **({"view": v} if v else {}))}
                     for ch in (q.character, q.morph)]
            light = set(m.spirit_tones())
            share = [sum(1 for c, theirs in drawn.values() if theirs == who and c not in light)
                     / float(len(m.sprite_pixels(q, ch)))
                     for who, ch in ((False, q.character), (True, q.morph))]
            lit = [[at for at, (c, theirs) in drawn.items() if theirs == who and c in light]
                   for who in (False, True)]
            mix = (share[0], share[1], {c for c, _ in drawn.values()},
                   whole[0] | whole[1] | light, lit, drawn)
        rows.append((q.pose, q.view, q.character, q.morph, mix, q.render_key(),
                     q.x + q.middle_of(q.character), q.x))
    after = (round(q.x + q.middle_of(q.character), 1), q.dir, q.y + q.h,
             round(q.home_x + q.middle_of(q.character), 1), set(q.seen), q.snooze_until)
    return q, before, after, rows

bad = []; report = []
for start, other in (("yoru", "dane"), ("dane", "yoru")):
    q, before, after, rows = one_swap(start)
    mo = [i for i, r in enumerate(rows) if r[0] == "morph"]
    if not mo:
        bad.append((start, "never changed")); continue
    held = len(mo) * DTS
    if abs(held - m.MORPH_SECS) > DTS * 1.5:
        bad.append((start, "the change ran %.2fs, not %.2f" % (held, m.MORPH_SECS)))
    if mo != list(range(mo[0], mo[-1] + 1)):
        bad.append((start, "something interrupted the change"))
    # door to door: the ask, the laptop, the change, the laptop again
    done = next((i for i, r in enumerate(rows)
                 if r[2].name == other and (not r[2].turn or r[1] == r[2].turn[0])), None)
    door = (done + 1) * DTS if done is not None else 99.0
    if door > 3.2:
        bad.append((start, "the whole swap took %.2fs" % door))
    # every frame of it is a frame that gets drawn
    keys = [rows[i][5] for i in mo]
    if any(x == y for x, y in zip(keys, keys[1:])):
        bad.append((start, "a frame of it is never drawn"))
    # he changes as himself: the laptop shut, the deer standing
    if rows[mo[0]][2].turn and rows[mo[0]][1] != rows[mo[0]][2].turn[-2]:
        bad.append((start, "his laptop was not shut: %s" % rows[mo[0]][1]))
    if any(rows[i][0] != "morph" for i in range(mo[0], mo[-1] + 1)):
        bad.append((start, "he was not only changing"))
    # The story, in order: him, lit eyes and nothing else; the other stands
    # behind him as light while he is still himself; both are light; then the
    # other is real and he is gone.
    def at(p):
        return rows[mo[min(len(mo) - 1, int(p * len(mo)))]][4]
    first, behind, both, last = at(0.05), at(0.36), at(0.58), rows[mo[-1]][4]
    if not (first[0] > 0.97 and first[1] == 0 and first[4][0] and not first[4][1]):
        bad.append((start, "it does not start with his eyes: %.2f/%.2f" % first[:2]))
    if not (behind[0] > 0.95 and behind[1] == 0 and len(behind[4][1]) > 250):
        bad.append((start, "no spirit behind him: %.2f, %d of it" % (behind[0], len(behind[4][1]))))
    if not (both[0] < 0.05 and both[1] == 0 and both[4][0] and both[4][1]):
        bad.append((start, "they are not both light: %.2f/%.2f" % both[:2]))
    if not (last[0] == 0 and last[1] > 0.97):
        bad.append((start, "it does not finish on the other: %.2f/%.2f" % last[:2]))
    # the spirit stands above him and comes down to the ground he is on
    tops = [max(up for _, up in d[4][1]) for d in (behind, both)]
    if not tops[0] > tops[1] + 4 or min(up for (_, up), (_, t) in last[5].items() if t) != 0:
        bad.append((start, "it did not come down to him: %s" % tops))
    # nothing is blended: every colour is one of theirs or one of the four
    # shades of the accent, and the two are drawn at one pixel size
    if any(not (rows[i][4][2] <= rows[i][4][3]) for i in mo):
        bad.append((start, "a colour appeared that is neither theirs nor the light"))
    if len({q.px_of(c) for c in m.SPRITES.values()}) != 1:
        bad.append((start, "they are not drawn at one pixel size"))
    # It never stalls: after the eyes light, every frame differs from the one
    # before, up to the last, and it starts and ends on the very drawings that
    # stand either side of it.
    shots = [{at: c for at, (c, _) in rows[i][4][5].items()} for i in mo]
    still = [n for n in range(3, len(shots) - 1) if shots[n] == shots[n + 1]]
    if still:
        bad.append((start, "it stalls at frames %s" % still))
    stands = {(x, c_.h - 1 - y): col for c_ in (m.SPRITES[other],)
              for x, y, col in c_.pixels(0, False, "stand", **({"view": c_.own_view("closed")} if c_.views else {}))}
    off = int((m.SPRITES[start].middle() - m.SPRITES[other].middle()))
    ends = {(x - off, up): c for (x, up), c in shots[-1].items()}
    if sum(ends.get(k) != stands.get(k) for k in set(ends) | set(stands)) > 30:
        bad.append((start, "its last frame is not him standing"))
    if any(r_[7] != int(r_[7]) for r_ in rows):
        bad.append((start, "he was left between two pixels"))
    if before[:4] != after[:4] or before[4] != after[4]:
        bad.append((start, "something was lost: %s -> %s" % (before, after)))
    # And he does not slide. Anchoring the two canvases by their left edges
    # walked the visible mass ten pixels sideways every swap, in whichever
    # direction the wider one lay.
    seen_x = [r[6] for r in rows]
    wander = max(seen_x) - min(seen_x)
    net = seen_x[-1] - seen_x[0]
    if wander > 0 or net:
        bad.append((start, "he slid: net %+.1f px, wander %.1f" % (net, wander)))
    report.append("%s->%s %d frames/%.2fs, door to door %.2fs, %d pixels of spirit, "
                  "moved %+.1f px"
                  % (start, other, len(mo), held, door, len(behind[4][1]), net))
# and snoozed he still changes: he stands up for it and lies back down
qs, before_s, after_s, rows_s = one_swap("dane", snoozed=True, secs=6.0)
slept = [r[0] for r in rows_s]
snoozed_ok = (before_s[5] == after_s[5] == 1e9 and "morph" in slept
              and slept[-1] == "rest" and qs.character.name == "yoru")
if not snoozed_ok:
    bad.append(("snoozed", "%s, ended %s as %s" % ("morph" in slept, slept[-1], qs.character.name)))
ck("71 the swap: his eyes light, the other rises behind him as light, he turns to light and lifts away, colour fills the other; under two seconds of it, every frame drawn, no colour that is not theirs or the accent's, one ground line and he never slides; nothing lost; snoozed, he stands up to change and lies back down",
   not bad,
   "%s; snoozed: he changed %s and ended %s" % ("; ".join(report) or "nothing ran",
                                                snoozed_ok, slept[-1] if slept else "?")
   + ("; WRONG: %s" % (bad[:3],) if bad else ""))
sw.stop(); sw.win.destroy()
# The three places a user is told what to put in their Hyprland config:
# install.sh, which writes it; yoru.install, which prints it because a
# package must not write it; and the README's by-hand block, for anyone who
# wants to see each step. They are three copies of the same two lines and
# they drift -- the swap key was added to the first and the third and
# stayed out of the second for a release, so everyone who installed through
# pacman was never told Super + Ctrl + Shift + Y existed, which for a
# keybinding is the same as it not existing. This is the check that would
# have caught it, and it will catch the next one.
#
# The path is allowed to differ and has to: ~/.local/bin/yoru from the
# script, /usr/bin/yoru from the package, a spelled-out home in the README.
# The key, the label and the signal are not allowed to.
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def shipped(name):
    """The file with its shell escaping undone, and install.sh's $bin
    expanded to the path it holds -- otherwise the one copy that is written
    by a script rather than printed looks like it names no binary at all."""
    text = open(os.path.join(root, name)).read().replace('\\"', '"').replace("\\$", "$")
    var = re.search(r'^bin="([^"]+)"', text, re.M)
    return text.replace("$bin", var.group(1)) if var else text
BIND = re.compile(r'''o\.bind\("([^"]+)",\s*"([^"]+)",\s*"pkill -(\S+) -f '([^']+)'"\)''')
LAUNCH = re.compile(r'o\.launch_on_start\("([^"]+)"\)')
inst, pkg, doc = shipped("install.sh"), shipped("yoru.install"), shipped("README.md")
# post_install is the one that has to be complete; post_upgrade may mention
# a subset, and does -- it tells people upgrading about the new key only.
pkg_install, _, pkg_upgrade = pkg.partition("post_upgrade()")
# the README's by-hand block is the fenced lua that has binds in it
doc_block = next((b for b in re.findall(r"```lua\n(.*?)```", doc, re.S) if "o.bind(" in b), "")
doc_launch = next((b for b in re.findall(r"```lua\n(.*?)```", doc, re.S) if "launch_on_start" in b), "")
where = {"install.sh": inst, "yoru.install (post_install)": pkg_install,
         "README by-hand block": doc_block}
binds = {k: BIND.findall(v) for k, v in where.items()}
keys = {k: {(b[0], b[1], b[2]) for b in v} for k, v in binds.items()}
agreed = set.intersection(*keys.values()) if all(keys.values()) else set()
drift = {k: sorted(v ^ agreed) for k, v in keys.items() if v != agreed}
# every pattern keeps the boundary that stops pkill reaching an editor with
# the file open, and names a yoru binary
loose = [(k, b[3]) for k, v in binds.items() for b in v
         if not b[3].endswith("( |$)") or "yoru" not in b[3]]
# the launch line is the same story and drifts the same way
launched = {k: bool(LAUNCH.search(v)) for k, v in
            (("install.sh", inst), ("yoru.install", pkg_install),
             ("README", doc_launch))}
# and a signal nobody handles is as useless as a key nobody is told about
handled = set(re.findall(r"signal\.SIG(\w+)", src)) & {"USR1", "USR2", "USR3"}
signalled = {b[2].lstrip("-") for v in binds.values() for b in v}
extra = sorted(signalled - handled) + sorted(handled - signalled)
ck("72 install.sh, yoru.install and the README's by-hand block tell you to bind the same keys to the same signals, every pattern keeps its word boundary, and every signal is one he handles",
   not drift and not loose and all(launched.values()) and not extra and len(agreed) >= 2,
   "%d bindings agreed on (%s); drift %s; patterns without the boundary %s; launch line present %s; signals bound %s, handled %s" % (
       len(agreed), ", ".join("%s->%s" % (k[0], k[2]) for k in sorted(agreed)) or "none",
       drift or "none", loose or "none",
       ", ".join(k for k, v in launched.items() if v) or "nowhere",
       sorted(signalled) or "none", sorted(handled)))
# The input region. --start-hidden mapped a layer surface anchored to all
# four edges and never set a region on it, because only tick() did and a
# hidden deer does not tick: the compositor's default is the whole surface,
# so every click on the desktop went to a deer nobody could see. Toggling
# hidden after a normal start was fine, which is why it went unnoticed.
# Recorded at the surface, on real apps that really map: every region any
# surface of his is given, with whether he was drawn at that moment. The
# rule is one line -- nothing drawn, nothing caught -- and it has to hold
# from the first commit, which is why the first region must land before
# the surface is mapped, not on the first frame after.
from gi.repository import Gdk as _Gdk
real_set_region = _Gdk.Surface.set_input_region
regions = []                    # (app, mapped, drawn, rect or None)
building = [None]               # the app under test; only its own surface counts
def recording(surface, region):
    a = building[0]
    if a is not None and getattr(a, "win", None) is not None and a.win.get_surface() == surface:
        e = region.get_extents()
        regions.append((a, surface.get_mapped(), m.visible and a.pet.placed,
                        None if region.is_empty() else (e.x, e.y, e.width, e.height)))
    return real_set_region(surface, region)
_Gdk.Surface.set_input_region = recording
def spin(secs):
    loop, end = m.GLib.MainContext.default(), time.monotonic() + secs
    while time.monotonic() < end: loop.iteration(False); time.sleep(0.01)
def region_app(hidden, name):
    a = m.build_app(types.SimpleNamespace(**dict(vars(O), scale=None, no_theme=True, no_context=True,
                    quiet=True, start_hidden=hidden, layer="overlay", monitor=None, topics="",
                    sprite="yoru")), m.KNOWLEDGE)
    a.set_application_id("dev.local.yoru.audit." + name)
    a.set_flags(Gio.ApplicationFlags.NON_UNIQUE); a.register()
    m.visible = not hidden; m._on_visibility.clear(); m._on_swap.clear()
    building[0] = a
    a.do_activate(); spin(0.6)
    a.pet.present_until = 1e9; a.pet.next_roam = 1e9   # he stands still while we look
    return a
def last(a): return next((r[3] for r in reversed(regions) if r[0] is a), "never set")
def first(a): return next((r for r in regions if r[0] is a), None)
rg = []
# started hidden: set before it maps, empty, and stays empty
hs = region_app(True, "hidden")
f = first(hs)
if f is None or f[1]:
    rg.append("started hidden: first region %s" % ("never set -- the whole surface takes input" if f is None
                                                  else "only after the surface mapped"))
if last(hs) is not None:
    rg.append("started hidden: region %s" % (last(hs),))
# shown, it follows him -- and moves when he does
m.toggle_visible(); spin(0.6)
if last(hs) != hs.pet.bounds():
    rg.append("shown after a hidden start: region %s, he is at %s" % (last(hs), hs.pet.bounds()))
hs.pet.x -= 120; hs.pet.home_x = hs.pet.x; spin(0.3)
if last(hs) != hs.pet.bounds():
    rg.append("moved: region %s, he is at %s" % (last(hs), hs.pet.bounds()))
followed = last(hs)
# hidden again, and a resize while hidden does not hand the default back
m.toggle_visible(); spin(0.3)
if last(hs) is not None:
    rg.append("hidden again: region %s" % (last(hs),))
hs.win.get_surface().emit("layout", 1, 1); spin(0.1)
if last(hs) is not None:
    rg.append("resized while hidden: region %s" % (last(hs),))
hs.stop(); hs.win.destroy()
# a normal start: nothing before he is placed, then him
vs = region_app(False, "shown")
f = first(vs)
if f is None or f[1] or f[3] is not None:
    rg.append("normal start: first region %s" % (f and (f[1], f[3]),))
if last(vs) != vs.pet.bounds():
    rg.append("normal start: region %s, he is at %s" % (last(vs), vs.pet.bounds()))
vs.stop(); vs.win.destroy()
# and at no moment, on either, a region while nothing of him was drawn
caught = [(r[0] is hs and "hidden-start" or "normal", r[3]) for r in regions
          if not r[2] and r[3] is not None]
_Gdk.Surface.set_input_region = real_set_region
building[0] = None; m.visible = True
ck("73 started hidden, the input region is empty from before the first commit; shown, it is his bounds and follows him; hidden again or resized while hidden, empty; and no surface of his is ever given a region while nothing of him is drawn",
   not rg and not caught and len(regions) >= 6,
   "%d regions set across a hidden and a normal start; followed him to %s" % (len(regions), followed)
   + ("; WRONG: %s" % (rg[:3],) if rg else "") + ("; caught clicks undrawn: %s" % (caught[:3],) if caught else ""))
print("\n%d/%d  FAILURES: %s" % (N - len(F), N, F or "none"))
