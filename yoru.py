#!/usr/bin/env python3
"""
yoru — a Clippy for Omarchy, minus the reasons everyone hated Clippy.

A pixel stag parks in a corner of your screen and tells you things about
Omarchy 4 (Quattro). Every tip was checked against the installed release
under /usr/share/omarchy, not the manual. He knows the desktop, the CLI, the coding
agents, the shell tools, tmux, Herdr, Foot, Neovim, lazygit, lazydocker,
btop, the file manager, browsers and updates — and he notices which of
those you are in.

Where he sits
    Bottom right by default, 24px off each edge. Drag him anywhere with the
    left mouse button and he stays there; the spot is saved to
    ~/.config/yoru/state.json and survives a reboot. He lives on one
    monitor: the focused one when he starts, or --monitor DP-1 to choose
    (falls back to the focused one if that output isn't connected).

What he does
    Ambient  — a tip or a remark every fifteen minutes, every five until
                 the nineteen first-hour tips are done, and slower on each
                 pass through the corpus. Never a tip twice until he's run out.
    Contextual — when you focus a new app he offers something for that app,
                 at most twice per app per day, never inside the cooldown.
    On demand  — tap him for a tip. Two fingers (or a right click) quiets him
                 for an hour; a tap wakes him.

Deps (Arch / Omarchy)
    sudo pacman -S --needed python-gobject gtk4 gtk4-layer-shell python-cairo

Run
    python3 yoru.py
    python3 yoru.py --corner bl --scale 3 --interval 240 --topics nvim,tmux
    python3 yoru.py --ask screenshot        # search his knowledge, print, exit
    python3 yoru.py --list                  # everything he knows
    python3 yoru.py --debug 2>yoru.log      # why he did what he did

Your own tips
    ~/.config/yoru/tips.txt — one per line, "Super + Y | what it does".
    Lines with no pipe become idle remarks. Every o.bind in your
    ~/.config/hypr/bindings.lua with a description becomes a tip as well:
    "Telegram" is said as "Opens Telegram." If you rebound a stock key, yours
    replaces his tip for it (--no-own to stop that).
"""

import argparse
import base64
import colorsys
import datetime
import json
import math
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import zlib

VERSION = "1.3.1"

CONFIG = os.path.expanduser("~/.config/yoru")
STATE = os.path.join(CONFIG, "state.json")
SEEN = os.path.join(CONFIG, "seen.json")
KNOWN = os.path.join(CONFIG, "known.json")
USER_TIPS = os.path.join(CONFIG, "tips.txt")
OWN_BINDS = os.path.expanduser("~/.config/hypr/bindings.lua")
OWN_CAP = 25

# --debug. Every decision he makes goes to stderr with a timestamp, so a
# stranger's "he said the wrong thing" arrives with the why attached. The
# message is only formatted once the flag has been checked, so an argument
# list costs nothing when it's off; anything dearer than that sits behind
# its own `if DEBUG:`.
DEBUG = False


def debug(msg, *args):
    if DEBUG:
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print("yoru %s %s" % (stamp, msg % args if args else msg),
              file=sys.stderr, flush=True)

# Hidden is not dead. SIGUSR1 flips this and the process carries on stepping,
# so his spot, his snooze and what he has and hasn't said all survive a
# "get out of the way for a minute". Compare pkill, which would reset all
# of it and replay the intro.
visible = True
_on_visibility = []             # the running app's reaction, if any


def toggle_visible(*_):
    global visible
    visible = not visible
    debug("visible: %s (SIGUSR1)", "shown" if visible else "hidden")
    for fn in _on_visibility:
        fn(visible)
    return True                 # keep the signal watch installed

# --------------------------------------------------------------- sprites ----
# Both characters are drawings now, not code: pixel art made for them, cut from
# the PNGs in art/, cleaned and packed here by tools/pack-sprites.py so this
# stays one file. Every frame of a character shares one canvas and one ground
# line. A colour is a fixed one, or a role that is worked out as he is drawn:
# the eyes, which blink.
SHEETS = {
    "yoru": dict(
        size=(52, 46),
        colours=(
            "000000 050101 170402 38150a 5f2610 7f4222 a55b2d ac7a53 cda076 dcb79b eye "
            "glint "
        ).split(),
        frames=(
            "stand walk1 walk2 walk3 walk4 walk5 walk6 walk7 walk8 trot1 trot2 trot3 "
            "trot4 trot5 trot6 trot7 trot8 graze1 graze2 graze3 graze4 graze5 lie1 lie2 "
            "lie3 lie4 lie5 roar1 roar2 roar3 "
        ).split(),
        data=(
            "eNrtnYm65CYOhT0SAnsm7/+8g8RisEGAu6v6JnElX9JL6XqH30fiaNt+22cvf71PhdBR/manqc0Y/mr6+bjj"
            "OMT4GDqsfN9vA3aYijHxZ6O1PmZiO3bf6cC0Y2afifEbOlKM/zXHTJw73PfDHwkf0sG7xkc4saX9cBxjOQan"
            "YjZ07uBtmQN36wjm7gUkf4n8+fOnDiZDNgQAt1tEmg7xl4bIb8v/B+ZvVH9Ijpy1dimIrPNXyh/PthLk3P/+"
            "8pvD6RB/jv0Zd24lyEoQf47ZQ7J8DvzH+YOauajGUNiEP3HGX6heCBUfa/054w05S/1jsbwP6SPfjdvpx7jb"
            "J+yc37dejPNXrhnk/7TzGNhjt+GnNoJ6MXva+zpGgnAlxhGfiN6IuJNpxvCWUL0d+Ut7cc4khrZBjPFD2+6f"
            "mLBZjoDBbe8PF9FJlEkh6n1GEmIMysfwwfv/qSGWQojBPFSBjwR9K86cIRtwjFEPB/1dgOBD4BxAOEY9AzxO"
            "VN8JMagPS8DnroyhDY0eg9s1hjcMEzHl8YxiINxVxYZmYuRv4RqDEzHnt0KMtiGwYT4/vyVHqN876dLkkQz5"
            "HlAGNv7uf65/CbAyG7xclbgKCq6CSa6CgqvgO1wFH+QqeM5V+EO5Cr7GVZC4Cv7tXAUPuAoecBX8YK6C73AV"
            "vFz127kKfpmrwM5xFZQx/vrDgKugRpevcRU84CqY5yrEKmaNq2RvByfhCVfBv4mr4GdyFaxwFRRcBTNcBU+4"
            "imHMZq6Cl6ternq5asxV9kdyFdbMR1NcZSuushmraBvEZK4KV3PEVbbkKpNDlBg+Q1ZAKmAV7xn6XysbEsQT"
            "RoL0WO8yB1MXX3jHCIXe4MSqMF71NgT+qP08b4pZO8QoCAcBq0x+GsHFuaCPCIIUjG/bPQZAw52CICA9NVoM"
            "XGPSgXXPdYopjmcUAzYiUj5tSa8tfsx9uKxRDNIzo0BSJKR8YsGep2BESIDXwxhPPXns+wpU/RYWo4+ymN0z"
            "lEyy2A6Bxex0DCYW8xPXNsdVuztZzEyymJ8m9kcs5s8dLeUONw7ik2yCxgVTk70fefjKmMBVMM1VkcVggcXI"
            "v67QEosxuvg3alrCKvBcRfsii/FssR+4xGKCSKssZilNsLitctUsi51c5Ue/Y+Z0+wkucJUnrFkWm+KqG4uN"
            "uarBYiOuarJYoBE7YrHrhuwEV135TeOqBNLpsttTeureAv4xKWOoiBlylR88a3ob61WJxQR/rICLqgqdGpe/"
            "i+V0sWqBNIIxP8gEFnOBQ1jr6gfx4disg6Hdw83vsakPFcyTJwz48SYDQvd1jsHKh+RkVp57tr4GVytAUAJy"
            "FxFqpQnKkaYbw1PZeSmgGtF6O3eJqcam3obkeIrtTMQAWSUGm2dbvg4n8dXXsT3qhC+VVDUxnMl3zp/3k7Hq"
            "D2lc7mMaFz7QuNwDjcudGhd+XONyzGLPNC5Y0Lgg1GTBisbFs7XdLaxqXDDOS3Q0rqWg72tc8EDjmjwkejWu"
            "aY2rhqQYNKivctXWosbVHTUiFlUqV2Ax0+cqKo+8ZLHBTZx50s6BlZ83w1XhN5EC3/QYK5KVv7AushgrT3qq"
            "icGKAcx/TEBXXeMKI7NHCThTfNs4hjWQjFUp7aTH+HGJCsqKw7WepfS0YeGS3bqUT7UQoYixQ6qKMZSVoHPI"
            "gNF2YgxQMUmZyZhyZAKr7xtUitd45/zfZbEKtrmYhlY1EBQVrerHMdYTrtqrdPnfnqtcwVVukquw4CrjZrnK"
            "XbkKZ7nqzB1OCSLg7IPcIfBw7zfwQ7nKrucO4Zdq3X8aV03lDktGmuOqipHsFFfdEGnMVQ1GGnFVZiRqcBWu"
            "8Y7OVaYZo+UOC0ayN40LNNFVTpepucqLStoNiSEm5wGHGpfkyPxlNJxxDCrZMHcodONj/OPsHzNkXjI4fEZZ"
            "prKia/n/SB2UrnDJnsF5zf3cfTCL6STGOUBb0st/hzHg736/R3SOBP+FwUTPMSAMlweqiZgAaieLWNjG26kg"
            "JMWYqZi4jxa26RhJSlImrMkYLMB1dA4wF0sVepIZ3AfQvJ/UG64tfn2Yqv6I9gQ/S3t6UF+Fv6O+ipbrq2Ba"
            "e7KH+5r25BYZCVJ9FXy6vur72pP904z0ak+2mzw0I65aqa8yXe2JxtrTSn0VlqBop+rWg/Tkvxagl2bq1n1M"
            "qLAKmUCygatGWGVi9k8SgHxXGBiGCIoVitc+yGpHRirzZbYoqujFANQPflatFNy5xmygDx4hoXWLGSPSKT61"
            "0me9JJhbiElcU93D6OwCvYXrZUf3DUZeOymWDI7uguuG+AaCySKpcpnA5HxQjn5fUKrcD9ae0IfYcB4XuMrl"
            "l4AHXOWecJVoT25ae6KsPc3oSF5i91xFmaumtad1rkIegBfr1p9oT/C1uvUfz1UyZe4fq1vHOa7alrkqhgS4"
            "civ1VStc9aC+yh7N+ipde+qw2KBu3bb2TuUqa2xnQaDGVfUiwmJB4MCVhGMiV4V84ACSUoE810olGhuhmIAi"
            "BajiiileEegGIRxj4fKQwoDEjK3Lg4B3U53s/UvFJQYHYMUx9oJiBlWw8vvhd+1CSL6KnbQY//fmSlVep9Eo"
            "SUjCXGJAJauQG7t8AUElxZhPM3AlIOgfEISsL95i1J0DuJZIRanKwHCWgmpDMMFJ1Rd+bI3Vu4bwT64hfJIH"
            "NEt5wGWNCz+vcb31VX97jYu+onFZReNa4io30Lis7VLfSOOie1n9aA1hsYgwpQItDLKALq4h9N81Ka03XhAY"
            "ErsRxuzMIkJK3gw2FLwjjZ3oeEJMH2SuGldxFfci1zQ5fdSVVYTVdOqZYRxzQRd/8Oj2oTnDFU1Qf6b9Ed+o"
            "qiq0ap+DRswg9XPVt9Zjcg2UHmOfxFRwnUQv62YcrGpCIl2D6yUCfzZYuW1Z5LKPkoezplcmgBXY+ZgarCZi"
            "/AOa6wAXkof7BazcnH8VrS4IZFMYKVynKHJNmonKtjjG2pUCKzYThQUlicdSGVtXwIoiWD0yE4UlcwYGHj89"
            "4/YArPCjYMUUIhLXHFhRSEydYIVDRoriRjTs7IGVzVJVWtsXZ/7+NGz7jNRbYt/NA4pP0mIeUNO4nG3KSLJA"
            "7nP+VQmQnFK3Hp0J8tJRKjyvNj3G6yiFz0JIHaL+rLBpQiiZOy2vANSbXiwQfFE0x4hY5eULbW0fiWuCGCBA"
            "GAeOUIReek019gwullebaprAIFY4M0iuICUyel5MUvR1mmTVngndk2ZZtMPyVS6sVeyPU8GboYpBEZf9P/13"
            "XkhlUrVZA6LuklVuKHhgaRcUG66gEjN040qyVeGbpRqSXQ0sxjFZrSvSgbSiU/0NVgT+CRijj8IYfQHG/DBn"
            "f0Mll5sJcnw89gGM2VUY8yWrrHLtazBm+G36AYzZr8GYewRjbgXGHji7s9XEAozFbN0CjJHJXKXAWA1imQ4U"
            "lYt/6F7ZLJS5LehglSJYNWNcR3qiGKMu7aO7z0KPeHoxgQNNZ2RqVVe5ALKoZ/TuMaSUrYcYY4OKVGCV8rRJ"
            "jH/VCaBM5wpCNibALrxwiGGvlZ23J9YMyAjU0bkgbEUYiqHdivLKPjCyOrAVE+StwuKzVqqgEyNm6+lwWRHD"
            "bRRT+7NDnTNsxngaMOXiR7hmHpuIhFsdg1XWFzvowry6zXsmQIhB6MRAz70KTrK85G6gqzpVUDU2kyJYhaot"
            "3YJQLPFcB6R/HFQ95Krj61xF8zH4gKvoe1xFT7jKLnOVDVyFyyKXMz+bq74gcj3jqkWRa8hVGY/O31qdq3gd"
            "fgKkKHERJc3HUourKkZKYJWFG2q9qdPhlrnKp9r2TkqvF7PbaBF1gaQY07s20AKrdOb0avJrTOBS3Vcq5vSK"
            "6ipnSK+UYi/R/eKZ0HkOODEfrkTwBaWCq7qSkFg4EMtVssRPyqassJtRYjDUYp0SueNFZMEZFHpelYxIWNS5"
            "5+Vn1N1QgQf82wOKmrCOD5MrfTmhJjHoxlS26RUVtVcf8vGcl8FcbzBsyHYeyBGu+tam+wzwIrnqDMA2DDK1"
            "9WhjfoLW7rXsSquHsrVgD3HTSUzVmoAeQBX+86Dqe1x1rHMVPeAqKvUq+mdxlX256jFXuT/NVTmZV4TYAVcJ"
            "6RzHweU0NilQmatsk6uy/BT+Z3NVlmtylTcDcm27zm4nQrI5C0iTjBQcH9zNjMrGAquu0YTrbEjJ6gG1YsJW"
            "zbbN01ioyTLbIIZq3Yr6YM3g4qLNAl+ZdA5Y40Klgol3nw07eZzKLKZ4N/mYQEnBOwFtTh0qptkeEQpIil6i"
            "qHelEVmomIcDWI1iHJbNZVzqm6LkQqGqjodUWaX5V/nRqFx0YFN1HSrbQV4XCudWUk7bKC5M/gSc7uJl+atC"
            "GOcCO86CFmejb+JV9q+5fKnrEVU87Td+6tqPQl8F621IX8ppHqlX8OYBP6dXPeSqrFfRZ/OA+8tVr141r1fV"
            "6tMEV50F5W5PJlY6V20RWgqucmOu2qkjPrW5iqugXYNdIvR17jVL1IKk6AlPoGfb7jF9l88OWAXo2dbBigar"
            "7vasoCWVS7vXgnzkf2qBvHJlhyv1WF3YI1kJJSnl1Bh0LopkFavjrV7njU54LL8Hsx+xriX42b6+31FWbhjV"
            "CZ5L46tTxEKXagIR6qSgXqxYZxA7MafmgtGTVY2JdBuDKA1s2rLDs7YMcv2Y7kzg/46qxXch36paRJ2ZxjpR"
            "qPcHLI5sAqkGkhKsxzxDKrNtLyMt5fTsYq0UPcjp7b9aK4XzhetSK5UL16fOXS5cD4yE04y0Z0ayK4Xr+K8v"
            "XH/ASG69cN0uFq7zanM3LFyvitYpaT583rqF6xu1q6XabE2yViyh2D3X1twtZ5tF6Dmv2S58SvVEZ6l3wUjd"
            "xwBdJ8j/uy2wWIIk3f++GWMGHWauihUpuyYGAELLwT093wOmlzxE1oxMsGknyCVWDlXH7JBbpHDXI4Y85znG"
            "tVfboiQC85MSqFENQnvCRJ6AjVXx5fTPTDcXSBH+VEzmMWAQRUcw4fjksrO5RwqHmnMGQV3lztKSNwgC1Uv1"
            "UhqPwVJVbTF2aTaz4ZpEI4iJa+kz2dBs67SSwVCpwe9pXohmLeZ7RVa/mp6zu33LyWcNrKpyclgsJ18xTeCg"
            "I67tc0vm6c8Qyf7L1/a5XzBN2J+YJhzHxCEZkxb3sTw4MaZGz6Z5AyuZvKu6JyXNks1Eb/XkPUQKMFahWChi"
            "sn2saleuh8J6sw1YrLGM0Iy4ykybJsS67aJOKiX1SHuqoeVAagbm6RTOHEXXhAg8MOigntxEz8yu/xEqWSGk"
            "fs2IcYGf3vOSTc0xFKOnP5BI3ZsAQky6GilJNVjKb/B8IHPbm4kYuBLQIIaVulsDGzWGieDctZRyQ6vHsD54"
            "azqs+u7zFU+WjttZKK67WhRFXCe4wJSvDSyoW7noEFZjYo9swHWg+lqR1d+jnvyTYEUVWNEkWB3XLsprYMWm"
            "Tx8FK3ajYtMJcP8k0wS7DFbuK2BFXwErmjBNuDRRzsRgZ8BqE2g5a51hyFWUs0xJ41IdrCqFK3NVt6PeyVV7"
            "VehtO3VPUlBvm6v7yHVj7NHnqg69+GfKuLYZFY256h4zrq+yN6sFHNzCTtKAUrkeg3UNOuhivsRKsCp3JIRt"
            "2IiQEBNY4fgZkO+UxcwQ8nqD7qq1rCn8M7Bcd5dXSqYxPQiit9YFHUcx4i1RuGvxtQHtLATZLLKRGKqGs6Gy"
            "GBQxsnTR3Js9t92oUiKwXB04Dupx04xVVvVSACpStechUAWxVR3qH1qzvv1031JzVDHzpHgcGa22NXutbcG3"
            "9EgKM833L0zf85PWPmfSfkpwnv/mYqT8i/IpmGSK4CFf9POZE6U9yVreDC/ccW5W4fFTBJvKumm4NHFyAFqA"
            "S14Fx5qQWXiAIbXzWWI+KZuxBJMen5IJhKBwEYztq1yq/M5w2RdDbh6fooq0C7e7S/tOwcfMWnzyd414bF6B"
            "NFlRNfJsqfTruDZAsY56uTkKWaQ7kLZjZBPsWbq3V9R0vBkU+1Efldf2VesBndOUwbAlEzvSFJlgs+kxxEVS"
            "yb8q1KDjpseQ+ETJgkAjUDJ4AqQwLJtRiRfVqOo4+mKZXJckMUPD0so3AUIMjiw+K0CaiBFqKLOlLDnp6ang"
            "CYXVQkIY1COlGAPzMUlyoqWYu4MVDNSkFHN+K8So3Z1TI+z8LTlCvVYqq4dQCn366yL8B/4FZgvv50d/jvUQ"
            "OtYp9qALa86Ar//WIT+fZ615J/1jjUg9JyaK5WXTc9ol3OrmZorZjmNbjGEg3YPcyUb8syIkB9m8cnofuIJG"
            "gYa4a1soz8OrJC0z9V7WV4Ul+bxG33LumRef1ZfVdswPeFyVppR0s/a2DZ8F2TLXzPjXYEO3Cvlm1+XwGy5H"
            "YfnuNnD7Qoa9h2IO2v1f2jEna+1+P66j99EWuHJC8H9/tWoa02JAu9fpw2BtcUBLG4KAVcGs06ZFCC72sgmb"
            "bYtVhlsv8xU1p8Qn2b12jGAVJKwKKpTUT8X9aCUeWc4TF1CMP+Goy6/huF0huebCVactKFZNXW6bwURiBVZx"
            "SdYQq7Y1rAoKTtWvbohVQataw6qTxcx8zI2rMGTclrgKxlm6G1fJWXm56v28n/fzR2XVyY87Ks//WVXVHHsu"
            "cRouIDyiqkr9zpxnR5qzkY2v+HGKqlqZVyUYKxiWO3NeCME1O/2VDHujisRVV3ShPUPsLRGUGOlasg5ZVL3n"
            "P3oxHORSDN6WENxL413gRK5iEh6F7TgaXHVHMWkF5avKOSYq4Jd8nu9A706bhbAd7uQStFvC41pLLT+VL4y1"
            "p8c7IxUjPHDeHu9cZcTk02SHdlkeAJFhoZFM4oS5hED0vGK5khsnmm4/QoHErD3J6hoEiMsXDtfobSXJp5Kr"
            "/DR+SKUC8Pn439HYUGiWXNKATVIaOxscf7ViAlZVLOai/AaxLO4+rQcL8+KHuZORqJ1GheziXv4JnEzSGAwS"
            "7pgOV8HRyI4BbBpXNZnk5ar3837ezytCqr4MVxFSafR3riLcannKdbOApcjFaakzgX5JUrWygGzO4Zmv1429"
            "LVfxxI1p8dmN+dg5fW/IVZ7fbI/5ujFeFEnn4cp8R8zkXWI8jPpEeqzIgptuCdQ+Hm9N4EIjm4ZuGbiKuavi"
            "KmAzemLSaUidqYHyhau4tIgFpb0ldWLIrHpnpTNz6GT9vzfsAO7A4OnnsqxJ0qTCSMxVLFfJWQAGZsfFoCJ1"
            "0l2uMidXeeDmLUvht0dz4Lr8ej4OXGUKrpLUoRyQTe15LtPrjatCjC85sM50kK/DVV7jC2tLOjEXrooYIvvH"
            "yNdHlwZX8V7+pcUUeweJq6BbBKdwFXRjFK7i1xi3ylVe6Gwmk5NG2eSqDi7d//jlqvfzft7Phz8trtpWuYo2"
            "vUquzVUqi/W4isr1L3W5d5er/Oq5vVj/MmYkH7OnFufTLOYzmkfut+Hn+xmuEhZLWHXPOze5igoWk3kLprjK"
            "nx1n6155Q65iFmN8bZYs37nKBq6SFDIcLRYzd65K8ptPAIZODxcWu3IVBe9+wyAkKWRJWVYsdtermJF40yQs"
            "5unq1mgncRXVXMVQLnnX0Cp6Tq/CVAK3wFUoUpo/3UtcNWaxogY8cVWfxRSuUlisz1V9FlO4qsdiql7VVN9G"
            "etWLWB+tWq9ez828r/v5ro0z6w5R1jfSar+ctL6Rx3dc9XVHngKeeWvtM4VFe+E/Orm+kYPKPoRT9VXIlfTc"
            "h9ArAv79cfJx8COr41wTrCwi9A+4lJWsLFbkkSS8Bm9LJehGjCPW1ipaWd8IC9jkBusbrwVWaSbur2+0VGX0"
            "rv3rWq+b3bJ1Jxmy47Aw0Xf5bEBsoOk/2rBZyBYQndum2UM5ObTjSt/lsCGY67tc+mzBaJVeqls/VzdqTw3e"
            "69aNbgoaYyyn5rLJgqGRjTW5UIQu9VXio8G1U2pFua3q1sW96kCjeY0LWRksWiKH6Ro1f/Jr3Tpvyuo1Sbe6"
            "9byg38B83TovNcBNj7nWrUfrLMXA6V63HmJUl89b3Tr3lCnsFraZunVpYAiat9S9bl0sEFQP1jtXRXuHbSUP"
            "OGH+cOeq9/N+/k4Qe+yfNek4nNK4qmMQS22RYsakgyEWpiC2LHRfh1hwkxCL7Gq+aqIPyUR/X4BYDuIwwwax"
            "0xDrh7s9muhD1wv9qoyBE/ezHsQmjDrKMOmwZtoQ6yvGL/YKkSZA6t1bu+YXENx1MZt955sQm1u9uGu3HMeQ"
            "2IRYu9N9QSBZRwrE2n0jV9ssuKsJ/a043OW+PHQ6Wri6mba9xZzuo7XTq5Q/Ia+jbNBfDDI1LUptekjo2BZe"
            "BgPZC1qykNQzVzKxeWHGxGQggnrvaVnPmEU7tj21hlRzChuL6LkQK+6V1U3A+cbComGhnF4YwaUrl02yEubN"
            "PgZLHIOfQ/0nfgEyHPpC5dra1dfWjVu++Ld3PAvkLbvUD1/92MErOnsCp82nzKW4ZXfYHU4bm/n2MwBDF675"
            "Jjjv5/28n3+A1vnQyy3WkuOC1pncNsDOOnQ86WFpPHzgqtbJy7rWtU7HWqdjKWsNE3fROhkTpzu2utxraX4A"
            "594pzBSKcHljS96AMYrW6Sj3YCw0Xw+kPS+37HMaOwyZEMiCTUfrPHVBSlxlXe5p1MREsg1vezKJl9qYeIYU"
            "9fsmA1xL67SZq0o+NDUmNtQ77HEoe2cgl8+NfVtTjHHC/b0SHpt2KbqEhV/pxi4mMFveK0mjuoE/A7Nh2YyT"
            "er01y+NhYXc/e2n7C4Rm8LjICgYpk4sK7NCkZudD8Tokn6NgRrzP9OzjlKTcw4yzvI52qtGf7I+kaPkROCZN"
            "5KH8vHPd+3lx5wHu7F+0rl3GHfMV3MFfwB16gDt2EXe4F3PGnfkmX2YZd4JTgFVxp9WkBcxiahfCHLxmXSvW"
            "miup3WfWtSTT3cC61uRcsEkZYSW1W3m9csUZWaOqYpcu11mJi02fPe/sB/VD6KbZef3JdHSL9I3TDz+1Z+ox"
            "gq3WE9SA1Yw5HXRrGTIGdd39G9qj3n6bmcWUfS9Ndt1XPckw736GPhrlkLfARX71Z84heyWKzPCh9EqtdJbc"
            "o5ZoBh7qkNg/kA5KLeEx8o4IH7H/MKE5hCysWOWqF6zez6sIfUsRiu7+PxuRzEcVIZOq3+wSIrkHiFR0315H"
            "JLOASDa6+68i0nLbpC8hUrAlXXT3J+omDrW6puzuDzM2tIbm3P0Tt0lOb6ptkl+i4B1dA77lrKjaNukGcLkl"
            "AKohbA12ISyr0cs9UZuCTLfQrtXmO2ACKFe8zs4Kxoo21tnMcVC5hLRsv929bXLrgYiW2SRYaZu0R6szDuFM"
            "LYuvyZuu2/dLPNLiwkyGMQjtJX19hNY36ZRVIQpW3EVUB6uKpr4PVpOz3PZglquXF8HUAGJ3qXxYKanxV8u/"
            "DRx93512Hy3vHRlr9RzKQpl9PN7YPVmgO6kLH5fV8GudxLgtLpWB8ZjIPpA7ndbkOJPEMLyewncHjPUxk2M8"
            "cD043+wWF6YFznvIULQwzfm+DQYxDKuwz08locXZwe97kzMQIfc1CZPWPr2DIn4fww6y1w5zMQcw3ZHd2jRp"
            "Tdetx+nH8rp/N+m3nkQBbZ6r+i4nv3U/L0y0+qv91rVXYacUrnftumy3CN305oWmg5UmIPRq0NUOyu0YJ1My"
            "zdWtlzVgSuubqm69mhwn69azMyjpDuWxbl3GHFsYrk/XrWOyX9f5qKpbTy6feivKS926rNQz6uHc69bRHUOP"
            "9mvdeohZ81vn1Z2v3/rrX/V5Eru+4S8LGzj3Wha80fZtou1lhW8hUFbSshCwj2NwC+YxXN7MSDVGOPa9O0zK"
            "KbOojuP988PtkVgMD7/8Y4JIZVj089HGU4IBZ6dW23mgZGbxHQW9foA4K6y68Ka5x1KMqWJFkPXKIZsudcFz"
            "bcz9kCLfFkg6Ju3JTXi/PULFwDQqxtXtbuEBzNPl9CJCe748zm4oN1G2XMbjpsDKudTZBfojSgVWZU9BpUqo"
            "BquJGAWsejHBqaizuk8Hq2bQAKxaNEbbUozaHrDTyWbQdjmB1bU9IA3bAwbv9NzKcABJEBvZYCjLMkkWGKl6"
            "F7Dy9yaN2vZZQR7csm8C0BCsOCTXh7NNO+pgFQQTg5V9Oo5g7NIfR9wMdBjjual638XgmqDGXNcQwhB4jCsb"
            "NE/F9LhKj2lz1UzMy1W/h6qeGEY7sxwDk2L3XkpjEjRBSHukqlDfx4/IKP9jGcVCbsrbicgqmWHOyFOVx6pw"
            "l4PY+G40FIV4lw5hMedvP8YqmlmVsUsih1GM2Fl5pncLstXNwR//VgyxMf3o7hOqStJGWIU1gTsgvjXitBwQ"
            "aZYpMNhVH9KSBGY7pXPn2YhIs1jlh0STEGk+yXJqT0tcxXxA0xvKp5vY7GZb4SpS74Q/y1X9WvI+VzmFq6jL"
            "VbTOVea3cpX5jVxl5rkqVhatcZWV1Nzv5ypz5yoacJV5yFW4yFX027jKfIirzMtVn+Oq/wNXd75F"
        )),
    "dane": dict(
        size=(56, 47),
        colours=(
            "000000 010001 0b0202 131315 161a26 240a03 252629 2a3346 3c3f42 401b0a 402d1e "
            "5a2c15 696a6e 6e3c21 82868d 854f2e 9c6852 bdc0c2 c18b71 e0e3e3 eeb586 ffffff "
            "iris white "
        ).split(),
        frames=(
            "work closed speak lid1 lid2 lid3 lid4 lid5 lid6 coffee1 coffee2 coffee3 "
            "coffee4 coffee5 coffee6 coffee7 beard1 beard2 beard3 beard4 beard5 snooze1 "
            "snooze2 snooze3 snooze4 snooze5 snooze6 "
        ).split(),
        data=(
            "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"
        )),
}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# Fallback palette (Tokyo Night) — replaced at runtime by the live Omarchy theme.
PAL = {
    "b": rgb("c0caf5"),   # the bubble's line and text, and his breath
    "e": rgb("7dcfff"),   # accent: the glint in the stag's eye, The Dane's laptop
}
OUTLINE = rgb("16161e")
BUBBLE_BG = rgb("1a1b26")
ACCENT_HEX = "#7dcfff"

THEME_COLORS = os.path.expanduser("~/.local/state/omarchy/current/theme/colors.toml")
THEME_NAME = os.path.expanduser("~/.local/state/omarchy/current/theme.name")


def _blend(a, b, t):
    """Mix two rgb triples; t=0 is all a."""
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def _lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def read_theme():
    """The live palette, via Omarchy's own resolver when it's available.

    `omarchy theme color --all` applies the same alias/fallback cascade the
    themed templates use, so we get exactly what every other app gets. If the
    binary isn't there we parse colors.toml ourselves; if that's missing too
    the built-in palette stands.
    """
    out = {}
    try:
        # omarchy-theme-color is marked hidden in the CLI, so call the
        # binary directly and only then try the subcommand form. It prints
        # "key<TAB>value" per line.
        for cmd in (["omarchy-theme-color", "--all"],
                    ["omarchy", "theme", "color", "--all"]):
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            if r.returncode == 0 and "\t" in r.stdout:
                for line in r.stdout.splitlines():
                    if "\t" in line:
                        k, v = line.split("\t", 1)
                        out[k.strip()] = v.strip()
                break
    except Exception:
        pass
    if not out:
        try:
            for line in open(THEME_COLORS):
                line = line.split("#", 1)[0] if line.strip().startswith("#") else line
                if "=" not in line:
                    continue
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"\'')
        except OSError:
            return None
    return out or None


def apply_theme():
    """Take the bubble, the halo and the accent from the current theme. The two
    of them keep their own colours."""
    global OUTLINE, BUBBLE_BG, ACCENT_HEX
    t = read_theme()
    if not t:
        return False

    def col(key, *fallbacks):
        for k in (key,) + fallbacks:
            v = t.get(k, "")
            if isinstance(v, str) and v.startswith("#") and len(v) in (4, 7):
                try:
                    return rgb(v if len(v) == 7 else
                               "#" + "".join(c * 2 for c in v[1:]))
                except ValueError:
                    continue
        return None

    bg = col("background") or rgb("16161e")
    fg = col("foreground") or rgb("c0caf5")
    accent = col("accent", "cyan", "blue") or rgb("7dcfff")

    lum = _lum

    away = (1, 1, 1) if lum(bg) < 0.5 else (0, 0, 0)

    # Some themes set accent == foreground (kanagawa), which would lose the
    # heading in the bubble. Judge on hue as well as brightness, so a
    # vivid blue accent that merely matches the text's luminance still counts.
    def visible(c):
        if c is None:
            return False
        spread = max(abs(c[i] - fg[i]) for i in range(3))
        return abs(lum(c) - lum(fg)) >= 0.10 or spread >= 0.22

    if not visible(accent):
        for key in ("cyan", "blue", "red", "orange", "magenta", "green"):
            alt = col(key)
            if visible(alt):
                accent = alt
                break
        else:
            accent = _blend(fg, away, 0.55)

    PAL["b"] = fg
    PAL["e"] = accent
    OUTLINE = bg
    BUBBLE_BG = col("dark_background", "background") or bg
    ACCENT_HEX = "#%02x%02x%02x" % tuple(round(c * 255) for c in accent)
    return True


def _theme_label():
    """The theme's name, for --debug only."""
    try:
        with open(THEME_NAME) as fh:
            return fh.read().strip() or "?"
    except OSError:
        return "?"


def theme_stamp():
    """Cheap change-detector for the active theme."""
    try:
        return (os.path.getmtime(THEME_COLORS), os.path.getmtime(THEME_NAME))
    except OSError:
        try:
            return (os.path.getmtime(THEME_COLORS),)
        except OSError:
            return None


def unpack(name):
    """{frame: [(x, y, colour or role)]} for a character, decoded once."""
    hit = _frames.get(name)
    if hit is None:
        sheet = SHEETS[name]
        w, h = sheet["size"]
        raw = zlib.decompress(base64.b64decode(sheet["data"]))
        ink = [None] + [c if c in ROLES else rgb(c) for c in sheet["colours"]]
        hit = {}
        for n, frame in enumerate(sheet["frames"]):
            cells = raw[n * w * h:(n + 1) * w * h]
            hit[frame] = [(i % w, i // w, ink[v]) for i, v in enumerate(cells) if v]
        _frames[name] = hit
    return hit


_frames = {}
# Colours decided as he is drawn. Everything else in a sheet is a fixed one.
ROLES = ("eye", "glint", "iris", "white")


def painted(points, roles, patch=None):
    """A frame with its roles filled in and, over it, a patch: {(x, y): colour,
    or None for nothing there}. A patch is how an ear or a jaw moves without a
    frame of its own."""
    if patch:
        points = [q for q in points if (q[0], q[1]) not in patch]
        points += [(x, y, c) for (x, y), c in patch.items() if c is not None]
    return [(x, y, roles[c] if c in roles else c) for x, y, c in points]


# ---------------------------------------------------------------- the stag ----
# A red deer stag, in his own colours whatever the theme. He walks at an amble,
# trots about one trip in five, grazes, lies down when you are away, and in the
# rut he roars. He was a hand-plotted whitetail, 24 pixels square, until 1.3.0.
#
# The walk and the trot are eight frames to a stride. A step is how far the
# ground passes in one frame, in sprite pixels, measured from the planted
# hooves: any other number and his feet slide.
GAIT_FRAMES = 8
WALK_STEP, TROT_STEP = 2.1, 4.2
TROT_SPEED = 130.0            # screen pixels a second; about 65 ms a frame at 2x
# The shortest trip worth taking, in strides. A deer that stops after his first
# one reads as a hesitation, not a trip.
MIN_TRIP_STRIDES = 2
# Lying down and getting up run through the same frames, one way or the other.
SETTLE_SECS = 0.14
STAG_LIE = ("lie1", "lie2", "lie3", "lie4")           # then "lie5", held
STAG_GRAZE = ("graze1", "graze2", "graze3", "graze4", "graze5")
STAG_ROAR = ("roar1", "roar2", "roar3")
IDLE_STEP = 0.14              # a frame on the way into an idle action, or out

WAG_SECS = 0.6                # a swish of the tail: two swings
WAG_BEAT = 0.15

# Cud. A bedded deer chews, and it is the motion that keeps the pose from
# reading as a frozen frame. Each chew gets its own interval around the real
# mean, in short bouts with longer stillness between, because one pixel on a
# fixed beat is a blinking status light.
CHEW_STEP = (0.28, 0.50)      # jaw down or up: 0.56-1.0s a chew
CHEW_BOUT = (8, 14)           # chews per bout
CHEW_PAUSE = (10, 20)         # seconds between bouts
# Grazing, the head bobs as he tears at the grass.
NIBBLE = (0.35, 0.80)
# Dozing. Bedded deer sleep far less than they lie down (Woods), and when
# they do it is brief: "30 seconds to a few minutes of dozing, followed by
# a brief alert period, and then more dozing" (Adams, NDA). The head stays
# up; only the eye shuts. Cud is a waking activity, so eye open and chewing is
# alert, eye closed and still is dozing. The ears never stop either way.
DOZE_FIRST = (30, 120)
DOZE_FOR = (30, 180)
DOZE_ALERT = (15, 60)

# The roar. Red stags roar in the rut, from late September through October, most
# of all around dawn and dusk, in bouts of a few roars with the first one the
# longest. Out of season he keeps it to himself, unless he is poked.
RUT = ((9, 20), (10, 31))     # first and last day, (month, day)
RUT_HOURS = (5, 6, 7, 8, 17, 18, 19, 20, 21)
ROARS = (1, 1, 2, 2, 3, 4, 5)
ROAR_SECS = (1.0, 1.7)
PUFF_BEAT = (0.16, 0.24)


def rutting(when=None):
    when = when or datetime.datetime.now()
    return RUT[0] <= (when.month, when.day) <= RUT[1] and when.hour in RUT_HOURS


_COAT, _SHADE, _DARK = rgb("a55b2d"), rgb("7f4222"), rgb("38150a")
_LINE, _LIGHT = rgb("050101"), rgb("ac7a53")
# The patches, on the standing frame. The bedded head is the standing head
# twelve rows lower, so the ear serves both.
STAG_EAR = {(27, 13): None, (28, 13): None, (29, 13): None, (30, 13): _LINE, (28, 14): None,
            (29, 14): _LINE, (28, 15): _LINE, (29, 15): _SHADE, (30, 15): _COAT,
            (27, 16): _LINE, (28, 16): _SHADE, (29, 16): _COAT, (30, 16): _SHADE,
            (27, 17): _LINE, (28, 17): _LINE, (29, 17): _LINE}
STAG_TAIL = {(6, 27): _DARK, (6, 28): _SHADE, (7, 28): _LIGHT, (6, 29): _LIGHT, (7, 29): _SHADE,
             (6, 30): _DARK, (7, 30): _DARK}
STAG_BED = 12
STAG_BED_TAIL = {(5, 41): _SHADE, (5, 42): _LIGHT, (5, 43): _SHADE}
STAG_JAW = {(37, 32): _SHADE, (38, 32): _COAT, (39, 32): _COAT, (37, 33): _LINE, (38, 33): _LINE,
            (39, 33): _LINE, (40, 33): _LINE}
# His breath on a cold morning, in the theme's text colour: two shapes of it,
# leaving the open mouth.
STAG_PUFF = (((44, 14), (45, 13), (45, 14), (46, 13), (46, 14), (47, 13)),
             ((45, 13), (46, 12), (46, 13), (47, 11), (47, 12), (47, 13), (48, 12), (49, 11)))


def pixels(frame, blink, pose="stand", ear=0, tail=0, gait=None, chew=0, doze=0, settle=0):
    """One frame of the stag. `gait` is None parked, else "walk" or "trot";
    `settle` is how far down he is while the pose is "settle"; `chew` is the
    jaw lying down, the nibble grazing, and the breath in a roar."""
    sheet, patch = unpack("yoru"), {}
    name = pose
    if pose == "settle":
        name = STAG_LIE[min(settle, len(STAG_LIE) - 1)]
    elif pose == "rest":
        name = "lie5"
        if ear:
            patch.update({(x, y + STAG_BED): c for (x, y), c in STAG_EAR.items()})
        if tail:
            patch.update(STAG_BED_TAIL)
        if chew:
            patch.update(STAG_JAW)
    elif gait:
        name = "%s%d" % (gait, frame % GAIT_FRAMES + 1)
    elif pose == STAG_GRAZE[-1] and chew:
        name = STAG_GRAZE[-2]
    elif pose == STAG_ROAR[-1]:
        patch.update({q: _blend(PAL["b"], OUTLINE, 0.35) for q in STAG_PUFF[chew]})
    elif pose not in sheet:
        name = "stand"                  # mid-swap he stands
    if name == "stand":
        if ear:
            patch.update(STAG_EAR)
        if tail:
            patch.update(STAG_TAIL)
    lid = _SHADE if doze else _COAT
    shut = blink or doze
    return painted(sheet[name], {"eye": lid if shut else _LINE,
                                 "glint": lid if shut else PAL["e"]}, patch)


# ---------------------------------------------------------------- The Dane ----
# Named in honour of Omarchy's creator. Same tone as the deer: ordinary things
# done with total seriousness. He works at a desk, facing you, and does not
# roam: a man who wanders out and back reads as pacing.
#
# An agent that appears to watch the user is the thing to avoid (Swartz), and
# gaze is what signals watching. So while he works his eyes are down, on the
# screen. To speak he shuts the laptop and looks up at you: he stops what he is
# doing to address you. When the bubble clears he opens it and goes back.
DANE_LID = ("lid1", "lid2", "lid3", "lid4", "lid5", "lid6")
DANE_VIEWS = ("work",) + DANE_LID + ("closed", "speak")
DANE_TURN = DANE_VIEWS
TURN_SECS = 0.12              # a frame of the lid
DANE_SNOOZE = ("snooze1", "snooze2", "snooze3", "snooze4", "snooze5")   # then "snooze6"
COFFEE_PATH = tuple("coffee%d" % i for i in range(1, 8))
BEARD_PATH = tuple("beard%d" % i for i in range(1, 6))
_SKIN_LID = rgb("c18b71")
# A finger moving on the beard, over the last frame of BEARD_PATH.
DANE_STROKE = {(26, 15): rgb("eeb586"), (28, 15): rgb("c18b71")}
STROKE_BEAT = (0.22, 0.45)
DANE_IRIS, DANE_WHITE = rgb("00257d"), rgb("e0e3e3")

# The Omarchy logo on the back of the lid, four pixels square, centred on it. It
# takes the accent the way Omarchy's own logo does: five bands from light to
# dark (omarchy-theme-logo-colors), of which four rows show. As the lid tips
# over, the rows at the top of it go first.
LOGO = ("##.#", "#..#", "#..#", "####")
LOGO_AT = (26, 24)
LOGO_ROWS = {"work": 4, "lid1": 4, "lid2": 4, "lid3": 3, "lid4": 2}
LID_GREY = rgb("82868d")
LOGO_MIN = 1.35               # contrast with the lid, or the row disappears


def _contrast(a, b):
    la, lb = _lum(a) + 0.05, _lum(b) + 0.05
    return la / lb if la > lb else lb / la


def logo_bands(accent):
    """A colour for each row of the logo, from Omarchy's own curve, moved off
    the lid's grey where a theme's accent would melt into it."""
    h, l, sat = colorsys.rgb_to_hls(*accent)
    mid = max(0.45, min(0.72, l))
    lights = (min(0.92, mid + (1 - mid) * 0.62), min(0.84, mid + (1 - mid) * 0.30),
              mid, max(0.18, mid * 0.38))
    out = []
    for li, si in zip(lights, (sat, sat, sat, sat * 0.5)):
        c = colorsys.hls_to_rgb(h, li, si)
        away = (1, 1, 1) if _lum(c) >= _lum(LID_GREY) else (0, 0, 0)
        t = 0.0
        while _contrast(c, LID_GREY) < LOGO_MIN and t < 1.0:
            t += 0.05
            c = _blend(colorsys.hls_to_rgb(h, li, si), away, t)
        out.append(c)
    return out


def dane_pixels(frame, blink, pose="stand", ear=0, tail=0, gait=None, chew=0, doze=0,
                settle=0, view="work"):
    """One frame of The Dane: the deer's signature plus `view`, the state of
    the laptop. Ear, tail and gait are the deer's and do nothing here. `chew`
    is the finger moving on his beard."""
    sheet = unpack("dane")
    name, patch = pose, {}
    if pose == "settle":
        name = DANE_SNOOZE[min(settle, len(DANE_SNOOZE) - 1)]
    elif pose == "rest":
        name = "snooze6"
    elif pose == "morph":
        name = "closed"                 # he shuts the laptop before he changes
    elif pose not in sheet:
        name = view if view in sheet else "work"
    if pose == BEARD_PATH[-1] and chew:
        patch.update(DANE_STROKE)
    # His laptop is open and whole in both idle actions.
    rows = LOGO_ROWS.get(name, 4 if pose in COFFEE_PATH + BEARD_PATH else 0)
    for y, colour in enumerate(logo_bands(PAL["e"])[:rows]):
        for x, ch in enumerate(LOGO[y]):
            if ch == "#":
                patch[LOGO_AT[0] + x, LOGO_AT[1] + y] = colour
    return painted(sheet[name], {"iris": _SKIN_LID if blink else DANE_IRIS,
                                 "white": _SKIN_LID if blink else DANE_WHITE}, patch)


# ------------------------------------------------------------- the swap ----
# The deer is The Dane's spirit animal, and the swap should say so: not one
# sprite exchanged for another but one of them becoming the other.
#
# So it is told as one, and it takes its time. His eyes light up. The other
# rises behind him, made of light, over his shoulders, drawn outward from its
# own eye. It sinks into him and he turns to light as well; what is left of him
# lifts away in sparks. Then colour floods the other, again from the eye, and
# what was a spirit is standing there. Both ways are the same story.
#
# Nothing is ever blended or see-through: every pixel is one of his, one of the
# other's, or one of four shades of the theme's accent, which is what keeps it
# pixel art. The light is shaded by the drawing it stands for, or it would be a
# white blob with a stag's outline.
#
# It was a random dissolve until 1.3.1. That was made for drawings of two
# hundred big pixels; with a thousand small ones the middle of it was static.
MORPH_SECS = 1.7
# When each part starts and ends, as shares of it. They overlap, and each one
# lasts exactly as long as it has something left to draw: a part that ran out
# early left him frozen for a tenth of a second, and it showed.
SPIRIT_RISES = (0.06, 0.40)
SPIRIT_SINKS = (0.33, 0.68)
TURNS_TO_LIGHT = (0.38, 0.62)
LIFTS_AWAY = (0.56, 0.84)
BECOMES_REAL = (0.60, 1.00)
SPIRIT_LOOM = 17              # sprite pixels it stands above him


def morph_grain(x, y, salt=0):
    """A number in [0, 1) for a spot. A hash rather than a table: nothing to
    store, nothing to seed, and the same edge on every run."""
    h = (x * 0x1F1F1F1F ^ y * 0x2545F491 ^ (0x9E3779B9 + salt)) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 0x5BD1E995) & 0xFFFFFFFF
    return ((h ^ (h >> 15)) & 0xFFFF) / 65536.0


def spirit_tones():
    """The accent in four shades, from the edge of the background to white."""
    accent, dark = PAL["e"], _lum(OUTLINE) < 0.5
    return (_blend(accent, OUTLINE, 0.72), _blend(accent, OUTLINE, 0.48),
            _blend(accent, OUTLINE, 0.18), _blend(accent, (1, 1, 1), 0.70 if dark else 0.35))


def in_light(c, tones):
    """The shade of light that stands for a colour: the darker the drawing,
    the nearer to the background, so the lines in it can still be read."""
    v = _lum(c) ** 0.6
    return tones[0] if v < 0.22 else tones[1] if v < 0.42 else tones[2] if v < 0.66 else tones[3]


def spirit_frame(him, his_eyes, other, other_eyes, p):
    """The swap at progress `p`. `him` and `other` are {(x, up): colour} on one
    grid, `up` counted from the ground, and the eyes are spots on it. Returns
    {(x, up): (colour, True where the pixel is the other's)}."""
    def part(span):
        return max(0.0, min(1.0, (p - span[0]) / (span[1] - span[0])))

    def ease(t):
        return t * t * (3 - 2 * t)

    def reach(eyes, x, up):
        """How far a spot is from the eye, ragged in clumps."""
        return (min(math.hypot(x - ex, (up - ey) * 0.9) for ex, ey in eyes)
                + 7 * morph_grain((x + 256) // 2, up // 2))

    tones = spirit_tones()
    from_his = {at: reach(his_eyes, *at) for at in him}
    from_its = {at: reach(other_eyes, *at) for at in other}
    his_far, far = max(from_his.values()) + 3, max(from_its.values()) + 3
    rises, sinks = part(SPIRIT_RISES), part(SPIRIT_SINKS)
    spread, turned = rises * far, part(TURNS_TO_LIGHT) * his_far
    real, lifted = part(BECOMES_REAL) * far, part(LIFTS_AWAY)
    loom = int(round(SPIRIT_LOOM * (1 - ease(sinks)) - 6 * (1 - ease(rises))))
    out = {}
    for (x, up), c in other.items():
        d = from_its[x, up]
        if d <= real:
            out[x, up + loom] = (c if d < real - 3 or real >= far else tones[3], True)
        elif d <= spread:
            edge = d > spread - 3 and rises < 1
            out[x, up + loom] = (tones[3] if edge else in_light(c, tones), True)
    sparks = {}
    for (x, up), c in him.items():
        d = from_his[x, up]
        if d > turned or not turned:
            out[x, up] = (c, False)                        # still himself, and in front
        elif d > turned - 3:
            out[x, up] = (tones[3], False)
        elif (x, up) not in out:
            when = morph_grain(x + 256, up, 7)
            if when > lifted:
                out[x, up] = (in_light(c, tones), False)
            elif when < 0.22 and lifted:
                age = p - LIFTS_AWAY[0] - when * (LIFTS_AWAY[1] - LIFTS_AWAY[0])
                rise = age * 90
                if rise < 27:
                    at = (x + int(round(math.sin(when * 90 + rise / 4) * 1.5)), up + int(round(rise)))
                    sparks[at] = (tones[3 if rise < 9 else 2 if rise < 18 else 1], False)
    if p > 0.02:
        for ex, ey in his_eyes:                            # lit from the first moment
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (ex + dx, ey + dy)
                own = (dx, dy) == (0, 0) or q in his_eyes
                if q in him and from_his[q] > turned and (own or p > 0.07):
                    out[q] = (tones[3 if own else 2], False)
    for q, v in sparks.items():
        out.setdefault(q, v)
    return out


class Idle:
    """One idle action: the path of frames he goes into it and comes back out
    through -- IDLE_STEP each, the last of them held -- how often it comes and
    how long he holds it.

    Each action carries its own clock, which is the whole of what makes one
    rarer than another: The Dane's hand goes to his beard about a quarter as
    often as to his coffee, and both are far rarer than the stag's graze. He
    works; an office worker who fidgets every twenty seconds reads as a
    screensaver.

    `beat` is the small motion inside the held frame, a range for how long
    each half of it lasts: the nibble, the breath. `when` says whether it is
    the time for it at all. `bouts` is how many times he does it in one go,
    drawn from a list, his head dipping back down the path in between."""

    def __init__(self, path, every, secs, beat=None, when=None, bouts=(1,)):
        self.path = tuple(path)
        self.pose = self.path[-1]
        self.every, self.secs = every, secs
        self.beat, self.when, self.bouts = beat, when, bouts


class Character:
    """What the Pet reads from a character: its name for state.json, the
    label the bubble shows, its drawing, its canvas in sprite pixels and the
    screen pixels each of those takes (--scale overrides it for both); whether
    it roams and whether it mirrors to face the way the Pet faces; the gaits it
    has, how far one frame of its walk travels in sprite pixels, and its
    walking pace as a range in body heights a second; the small motions it has;
    its views and the path between them, for a character that does something
    before he speaks; its idle actions; how many frames it takes to lie
    down, each held `settle_secs`; and `face`, the frame its eyes are found in
    for the swap."""

    def __init__(self, name, label, pixels, size, scale, gaits, walk_step, pace,
                 roams=True, mirrors=True, tics=(), views=(), turn=(), idles=(),
                 settle=1, settle_secs=SETTLE_SECS, face=None):
        self.name, self.label, self.pixels = name, label, pixels
        self.w, self.h, self.scale = size[0], size[1], scale
        self.roams, self.mirrors = roams, mirrors
        self.gaits, self.walk_step, self.pace = gaits, walk_step, pace
        self.tics, self.views, self.turn = tics, views, turn
        self.idles = idles
        self.settle, self.settle_secs = settle, settle_secs
        self.face = face
        self._middle = None

    def own_view(self, want=None):
        """A view this character actually has, given one that may not be
        its own. Mid-swap the Pet is still holding the other character's,
        and the deer's is "side", which is not a state a laptop has: a
        character with a fold falls back to the shut end of it, which is
        where a swap leaves it, and anything else to its first."""
        if not self.views:
            return None
        if want in self.views:
            return want
        return self.turn[-2] if len(self.turn) >= 2 else self.views[0]

    def eyes(self):
        """Where the eyes are, in sprite pixels, for the swap to start from."""
        if self.face:
            return [(x, y) for x, y, c in unpack(self.name)[self.face] if c in ROLES]
        return [(self.w // 2, self.h // 4)]

    def middle(self):
        """Where the drawing's weight sits across its canvas, in sprite
        pixels from the left edge -- the mean of every pixel it puts down
        standing still.

        A canvas is not a character: neither of them fills his evenly. Line the
        two up by their left edges for the swap and the visible mass jumps
        sideways; line them up by this and it does not.

        Measured once, from the standing frame, and kept: an idle action or
        a lowered head moves the weight a little and the anchor must not
        move with it. To the whole pixel, so that a swap can draw the two
        of them on one grid."""
        if self._middle is None:
            view = self.own_view(self.views[0] if self.views else None)
            pts = self.pixels(1, False, "stand", **({"view": view} if view else {}))
            self._middle = int(round(sum(x for x, _, _ in pts) / float(len(pts)) + 0.5))
        return self._middle


SPRITES = {
    "yoru": Character("yoru", "Yoru", pixels, SHEETS["yoru"]["size"], 2, ("walk", "trot"),
                      WALK_STEP, (30 / 92, 42 / 92), tics=("ear", "tail", "cud"),
                      idles=(Idle(STAG_GRAZE, every=(25, 70), secs=(4, 11), beat=NIBBLE),
                             Idle(STAG_ROAR, every=(420, 1200), secs=ROAR_SECS,
                                  beat=PUFF_BEAT, when=rutting, bouts=ROARS)),
                      settle=len(STAG_LIE), face="stand"),
    "dane": Character("dane", "The Dane", dane_pixels, SHEETS["dane"]["size"], 2, (),
                      WALK_STEP, (30 / 92, 42 / 92), roams=False, mirrors=False,
                      views=DANE_VIEWS, turn=DANE_TURN,
                      idles=(Idle(COFFEE_PATH, every=(150, 400), secs=(1.0, 1.6)),
                             Idle(BEARD_PATH, every=(700, 1600), secs=(1.4, 2.4),
                                  beat=STROKE_BEAT)),
                      settle=len(DANE_SNOOZE), face="speak"),
}
DEFAULT_SPRITE = "yoru"

# The swap: SIGUSR2, the way hiding is SIGUSR1. The signal only asks; the
# Pet does the change on its next step, as a transformation, so it
# can never land in the middle of a frame or skip the one frame the user
# is watching for.
_on_swap = []


def request_swap(*_):
    debug("swap: requested (SIGUSR2)")
    for fn in _on_swap:
        fn()
    return True                 # keep the signal watch installed


def sprite_choice(flag=None):
    """Which character to start as: the flag if given (and it is saved),
    else the saved choice, else the deer."""
    st = read_state()
    if flag:
        if st.get("sprite") != flag:
            st["sprite"] = flag
            save_json(STATE, st)
        return flag
    saved = st.get("sprite")
    return saved if saved in SPRITES else DEFAULT_SPRITE


def cmd_swap():
    """`yoru --swap`: SIGUSR2 to the running instance, found by the exact
    path this binary was run as -- the same pattern the Hyprland bind
    uses -- and never to this process, whose own command line matches."""
    me = os.path.abspath(sys.argv[0])
    pattern = "python3 %s( |$)" % re.escape(me)
    r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    pids = [int(p) for p in r.stdout.split() if int(p) != os.getpid()]
    if not pids:
        print("yoru: not running (looked for %s)" % me, file=sys.stderr)
        return 1
    for pid in pids:
        os.kill(pid, signal.SIGUSR2)
    return 0


# ------------------------------------------------------------- knowledge ----
TERM = ("foot", "alacritty", "ghostty", "kitty", "wezterm")
NVIM = ("nvim", "neovim", "lazyvim")
WEB = ("chromium", "chrome", "brave", "firefox", "zen")
# Quattro gives a launched agent its own window class.
AGENT = TERM + ("org.omarchy.agent", "opencode", "claude", "codex", "crush")

# Every entry below was checked against the installed Omarchy 4 (Quattro)
# release — the scripts, Lua and menu under /usr/share/omarchy — not the
# manual, which has listed bindings a release did not have yet.
# tools/README.md says where to look, per topic.
KNOWLEDGE = [
    # ---------------------------------------------------------- windows ----
    ("windows", None, "Super + K", "Shows every shortcut in one list. Type to search it. Nobody memorizes all of them."),
    ("windows", None, "Super + Space", "Opens the Omarchy menu: apps, settings, themes, installs. If you're lost, start here."),
    ("windows", None, "Super + Alt + Space", "Shows every app you have in a grid. Pick one to open it."),
    ("windows", None, "Super + Escape", "Opens the menu to lock, suspend, hibernate, log out, reboot or shut down."),
    ("windows", None, "Alt in the system menu", "Press Super + Escape, then hold Alt. Reboot turns into Reboot to BIOS."),
    ("windows", None, "Super + Ctrl + L", "Locks the screen. It also locks by itself after you've been away a while."),
    ("windows", None, "Super + W", "Closes the window. There's no confirmation dialog. There was never going to be one."),
    ("windows", None, "Ctrl + Alt + Delete", "Closes every window at once. Save your work first."),
    ("windows", None, "Super + T", "Windows share the screen by default. This lets one float free, or puts it back."),
    ("windows", None, "Super + J", "Turns two side-by-side windows into a stack, one above the other, and back again."),
    ("windows", None, "Super + F", "Makes the window full screen. Super + Alt + F fills the width but keeps the top bar."),
    ("windows", None, "Super + Ctrl + F", "Makes a video fill its own window instead of the whole screen. Good beside your work."),
    ("windows", None, "Super + L", "Changes this workspace's layout: tiling, floating, scrolling. Super + Alt + L goes back."),
    ("windows", None, "Super + O", "Pops the window out so it floats on top. It follows you to every workspace, like me."),
    ("windows", None, "Super + M", "Minimizes the window to the dock. Click the app there to bring it back."),
    ("windows", None, "Super + G", "Groups windows into tabs. Super + Alt + G lets one back out again."),
    ("windows", None, "Super + Alt + Tab", "Goes to the next tab in a window group. Super + Alt + 1/2/3/4/5 jumps straight to one."),
    ("windows", None, "Super + Ctrl + Left/Right", "Goes to the tab on the left or right in a window group."),
    ("windows", None, "Super + Arrow", "Moves you to the window in that direction. No mouse needed."),
    ("windows", None, "Super + Shift + Arrow", "Trades places with the window in that direction."),
    ("windows", None, "Super + Minus", "Moves the window's edge to the left. Super + Equal moves it to the right."),
    ("windows", None, "Super + Alt + Minus/Equal", "Resizes the window in small steps. Use Ctrl instead of Alt for big steps."),
    ("windows", None, "Super + Alt + Home", "Saves this window's width. Super + Home brings it back to that width."),
    ("windows", None, "Super + Left Mouse", "Hold Super and drag to move the window, from anywhere inside it."),
    ("windows", None, "Super + Right Mouse", "Hold Super and right-drag to resize the window. No hunting for the edge."),
    ("windows", None, "Super + Ctrl + Z", "Zooms in on the screen, further each press. Super + Ctrl + Alt + Z zooms back out."),
    ("windows", None, "Super + /", "Makes everything on this monitor bigger, one step at a time. Super + Alt + / steps back."),
    ("windows", None, "Alt + Tab", "Switches to the next window on this workspace. Old habits, honored."),
    ("windows", None, "Ctrl + Alt + Tab", "Moves you to the next monitor."),
    ("windows", None, "Super + Backspace", "Makes the window see-through, or solid again. Looks incredible, reads terribly."),
    ("windows", None, "Super + Shift + Backspace", "Removes the gaps between windows, or puts them back."),
    ("windows", None, "Super + Ctrl + Backspace", "Keeps a lone window square, so it doesn't stretch across a wide screen. Again to undo."),

    # ------------------------------------------------------- workspaces ----
    ("workspaces", None, "Super + 1/2/3/4", "Goes to that workspace. Each is its own desktop. There are ten, and you will use four."),
    ("workspaces", None, "Super + Shift + 1/2/3/4", "Takes the window to that workspace, and you go with it."),
    ("workspaces", None, "Super + Shift + Alt + 1/2/3/4", "Sends the window to that workspace. You stay where you are."),
    ("workspaces", None, "Super + Tab", "Goes to the next workspace. Add Shift for the previous one, Ctrl for the last one you used."),
    ("workspaces", None, "Super + S", "Shows or hides the scratchpad, a spare workspace that lies on top of this one."),
    ("workspaces", None, "Super + Alt + S", "Sends the window to the scratchpad, out of sight until you open that."),
    ("workspaces", None, "Super + `", "Drops a small workspace down from the top of the screen. Press it again to hide it."),
    ("workspaces", None, "Super + Shift + `", "Moves the window into the drop-down that Super + ` opens. It's the key above Tab."),
    ("workspaces", None, "Super + Scroll Wheel", "Scrolls through your workspaces. A concession to the mouse."),
    ("workspaces", None, "Super + Shift + Alt + Arrows", "Sends the whole workspace to the monitor in that direction."),
    ("workspaces", None, "Super + Shift + Ctrl + Arrows", "Sends just this window to the monitor in that direction."),

    # ----------------------------------------------------------- panels ----
    ("panels", None, "Super + Ctrl + N", "Opens Network, to pick a Wi-Fi. Most panels are Super + Ctrl and a first letter."),
    ("panels", None, "Super + Ctrl + A", "Opens Audio. Pick where sound plays, and turn one app down without touching the rest."),
    ("panels", None, "Super + Ctrl + B", "Opens Bluetooth. Connect a device and see its battery."),
    ("panels", None, "Super + Ctrl + D", "Opens Display. Set brightness, scale, resolution and refresh rate for each screen."),
    ("panels", None, "Super + Ctrl + P", "Opens Power. See battery health and the last 24 hours, and set a limit on charging."),
    ("panels", None, "Super + Ctrl + X", "Opens Agents, your AI coding tools. See what each has used, and click to launch one."),
    ("panels", None, "Super + Ctrl + Alt + D", "Opens the calendar. Clicking the clock does too."),
    ("panels", None, "Super + Ctrl + Alt + E", "Opens the world clock. One row per city, so you know before you call."),
    ("panels", None, "Super + Ctrl + 1-9", "Opens a panel by its number. 1 is the leftmost icon in the group on the right of the bar."),
    ("apps", None, "Super + Shift + T", "Opens Activity. See what's running and what's using your memory."),
    ("apps", None, "Super + Shift + Q", "Opens the calculator. Faster than reaching for a phone."),
    ("apps", None, "Super + Ctrl + E", "Opens the emoji picker. It types your pick straight into the app you're in."),
    ("panels", None, "Super + Ctrl + H", "Opens the hardware menu. Turn the laptop's display, touchpad or touchscreen on or off."),
    ("panels", None, "Super + Ctrl + O", "Opens the toggle menu. Nightlight, screensaver and stay awake, all in one list."),
    ("panels", None, "Super + Ctrl + S", "Sends a file to another device on your network that has LocalSend. No account, no cloud."),
    ("panels", None, "Super + Ctrl + .", "Converts a picture or video to another format or a smaller size. Pick it from a list."),

    # ---------------------------------------------------------- capture ----
    ("capture", None, "Print Screen", "Screenshot. Pick a window or drag a region."),
    ("capture", None, "Alt + Print Screen", "Records the screen, after asking which audio. Press it again to stop."),
    ("capture", None, "Super + Print Screen", "Picks a color. Click anywhere on screen and its code is on your clipboard."),
    ("capture", None, "Super + Ctrl + Print Screen", "Copies the text out of anything on screen, even a picture. Drag a box around it."),
    ("capture", None, "Super + Ctrl + C", "Opens the capture menu: screenshots, recording, text and color, in one list."),
    ("capture", None, "Super + Ctrl + Alt + C", "Takes a screenshot, for keyboards with no Print Screen key."),
    ("capture", None, "Super + Alt + [", "Makes the webcam picture smaller while recording. ] makes it bigger."),
    ("setup", None, "Setup > Defaults > Dictation", "Pick how to turn speech into text. Then press Alt + Space, or hold Right Alt, and talk."),
    ("browser", ("chromium", "chrome", "brave", "edge"), "Alt + Shift + L", "Copies the address of the page you're on. Works in web apps too."),
    ("browser", ("chromium", "chrome", "brave", "edge"), "Alt + Shift + D", "Downloads the video on this page to your Videos folder."),

    # -------------------------------------------------------- clipboard ----
    ("clipboard", None, "Super + C", "Copies. Super + V pastes. They work in the terminal too, which is rarer than you'd think."),
    ("clipboard", None, "Super + X", "Cuts. It's the one that doesn't work in the terminal."),
    ("clipboard", None, "Super + A", "Selects everything in the app you're in."),
    ("clipboard", None, "Super + Ctrl + V", "Shows everything you've copied, images included. Type to search it."),

    # ---------------------------------------------------- notifications ----
    ("notifications", None, "Super + ,", "Opens the latest notification, presses its button, or dismisses it."),
    ("notifications", None, "Super + Alt + ,", "Dismisses the latest notification."),
    ("notifications", None, "Super + Shift + ,", "Dismisses every notification at once."),
    ("notifications", None, "Super + Ctrl + ,", "Goes through notifications by keyboard. Arrows pick, Enter opens, Delete dismisses."),
    ("notifications", None, "Super + Ctrl + Alt + ,", "Silences notifications. They're held, not lost. Press it again to let them through."),
    ("notifications", None, "Super + Shift + Alt + ,", "Shows past notifications. What you ignored is still there."),

    # ------------------------------------------------------------ style ----
    ("style", None, "Super + Ctrl + T", "Opens the theme picker. You look at it all day. It should be a good one."),
    ("style", None, "Super + Ctrl + W", "Opens the wallpaper picker. Each theme brings its own set."),
    ("style", None, "Super + Shift + Space", "Hides the top bar, or brings it back. Nothing up there was ever that urgent."),
    ("style", None, "Super + Ctrl + Alt + F", "Hides the bar and the gaps together. Press it again and they come back."),
    ("style", None, "~/.config/omarchy/backgrounds", "Put your own wallpapers here, in a folder named after the theme, like nord."),
    ("style", None, "A theme", "Changes the look of everything at once: desktop, terminal, Neovim and browser."),
    ("style", None, "Obsidian", "Can match your theme too. In Obsidian, pick Omarchy once in Appearance > Themes."),

    # ---------------------------------------------------------- toggles ----
    ("toggles", None, "omarchy toggle nightlight", "Makes the screen warmer for the evening. Run it again to turn it off."),
    ("toggles", None, "Super + Ctrl + I", "Keeps the computer awake: no lock, no screensaver. Press it again to turn that off."),
    ("toggles", None, "Super + Ctrl + Delete", "Turns the laptop's own screen off and on, for working at a bigger one."),
    ("toggles", None, "Super + Ctrl + Alt + Delete", "Shows the laptop's screen on every other display too, for presenting."),
    ("toggles", None, "Shift + Mute", "Switches where sound plays, like from speakers to headphones."),
    ("toggles", None, "Shift + Play", "Switches which app the media keys control, when two things want to play."),
    ("toggles", None, "Alt + Play", "Skips to the next track. Alt + Shift + Play goes back."),
    ("toggles", None, "Alt + Brightness Up/Down", "Changes brightness by one percent at a time, for the perfectionists."),
    ("toggles", None, "Shift + Brightness Up/Down", "Goes straight to the brightest or the dimmest."),

    # -------------------------------------------------------- reminders ----
    ("reminders", None, "Super + Ctrl + R", "Sets a reminder. It asks how many minutes, then what for."),
    ("reminders", None, "Super + Ctrl + Alt + R", "Shows every reminder still waiting, and how long each one has left."),
    ("reminders", None, "Super + Shift + Ctrl + R", "Clears every reminder at once."),
    ("reminders", None, "Super + Ctrl + Alt + T", "Shows the time as a notification, for when the bar is hidden."),
    ("panels", None, "Super + Ctrl + Alt + B", "Shows how much battery is left, as a notification."),
    ("panels", None, "Super + Ctrl + Alt + W", "Shows the weather, now and for the next few days. No browser, no ads."),

    # ------------------------------------------------------------- apps ----
    ("apps", None, "Super + Return", "Opens a terminal. Most of what is good here starts in one."),
    ("apps", None, "Super + Alt + Return", "Opens a terminal with tmux, which splits it up and keeps things running when you leave."),
    ("apps", None, "Super + Ctrl + Return", "Opens Herdr, a terminal that keeps your coding agents running when you close it."),
    ("apps", None, "Super + Shift + Return", "Opens your browser. Super + Shift + Alt + B opens a private window."),
    ("apps", None, "Super + Shift + F", "Opens your files. Add Alt to open the folder your terminal is in."),
    ("apps", None, "Super + Shift + N", "Opens your text editor. Choose which one in Setup > Defaults."),
    ("apps", None, "Super + Shift + O", "Opens Obsidian, for notes. They're plain files, and they're yours."),
    ("apps", None, "Super + Shift + D", "Opens Lazydocker, which shows and controls your Docker containers."),
    ("apps", None, "Super + Shift + M", "Opens Spotify."),
    ("apps", None, "Super + Shift + Alt + M", "Opens Cliamp, a music player in the terminal, built like Winamp for no reason but joy."),
    ("apps", None, "Super + Shift + /", "Opens 1Password. If it's missing, the key installs it."),
    ("apps", None, "Super + Shift + G", "Opens Signal, for private messages. If it's missing, the key installs it."),
    ("apps", None, "Super + Shift + W", "Opens Omawrite, for writing. A blank page and nothing else."),
    ("apps", None, "Super + Shift + A", "Opens ChatGPT."),
    ("apps", None, "Super + Shift + Alt + A", "Opens Grok."),
    ("apps", None, "Disktree", "Shows what's filling your home folder, biggest first. Mark things, review, delete."),
    ("apps", None, "About", "Shows your machine on one card: kernel, uptime, theme. Suitable for framing."),
    ("apps", None, "Omacut", "Trims a video. Open it from the app grid, Super + Alt + Space."),

    # ------------------------------------------------------------ setup ----
    ("setup", None, "Install > Editor", "Installs VSCode, Zed, Sublime Text, Helix, Vim or Emacs. Plain and Neovim are here already."),
    ("setup", None, "Install > Package", "Installs programs from Arch. If it isn't there, try Install > AUR."),
    ("setup", None, "Install > TUI", "Turns a terminal program into an app, with its own name and icon."),
    ("setup", None, "Setup > Defaults", "Choose your browser, terminal, editor and dictation once, and every shortcut uses them."),
    ("setup", None, "Setup > Input", "Set up your keyboard layout, mouse and trackpad."),
    ("setup", None, "Dual boot", "Omarchy can sit beside Windows on the same computer. It installs into the free space."),

    # -------------------------------------------------------------- cli ----
    ("cli", TERM, "omarchy", "Shows every group of Omarchy commands. It will not judge you for looking."),
    ("cli", TERM, "omarchy update", "Updates everything, with a snapshot first so you can go back. Type it in a terminal."),
    ("cli", TERM, "omarchy theme list", "Lists your themes. To switch, type omarchy theme set and a name."),
    ("cli", TERM, "omarchy font list", "Lists the fonts you can use. To switch, type omarchy font set and a name."),
    ("cli", TERM, "omarchy commands --all", "Lists every Omarchy command there is."),
    ("cli", TERM, "omarchy-debug", "Collects what someone needs to help you into one log. Add --print to read it yourself."),
    ("cli", TERM, "omarchy-restart-xcompose", "Run this after you edit ~/.XCompose, or nothing changes."),

    # --------------------------------------------------- updates/rescue ----
    ("updates", None, "pacman -Syu", "Omarchy blocks this one. Use omarchy update, which takes a snapshot first."),
    ("updates", None, "Snapshots", "Taken before every update. If one goes wrong, start the computer from the snapshot."),
    ("updates", TERM, "omarchy-snapshot create", "Takes a snapshot right now. Do it before you try something risky, not after."),
    ("updates", TERM, "omarchy-snapshot restore", "Takes the system back to a snapshot. Your home folder and settings are left alone."),
    ("updates", TERM, "omarchy-boot-backend", "Shows what starts your computer: systemd-boot on new installs, Limine on older ones."),
    ("updates", None, "Space at boot", "Hold it while starting up to pick a snapshot. On older installs (Limine), press any key."),
    ("updates", TERM, "omarchy-reinstall", "The last resort. Puts back Omarchy's default packages and settings, over your own."),
    ("updates", None, "Update > Config", "Puts a settings file back to Omarchy's default, for when you've made a mess of it."),
    ("updates", None, "Update > Firmware", "Updates the software inside your hardware: BIOS, SSD and dock."),
    ("updates", None, "#omarchy-help", "The place to ask for help, on Discord: omarchy.org/discord. Bring your omarchy-debug log."),

    # ------------------------------------------------------------ fixes ----
    ("fixes", None, "Update > Hardware", "Restarts Wi-Fi, Bluetooth, audio or the trackpad. Try it before you reboot."),
    ("fixes", None, "Apps too big", "Pick a scale in Super + Ctrl + D. Until you do, apps assume a very sharp screen."),
    ("fixes", None, "Shift + CapsLock", "Starts a typing shortcut. Press it, let go, then type M S for a smile."),
    ("fixes", None, "Ctrl + Minus", "Shrinks Spotify when everything in it looks too big. Ctrl + Plus makes it bigger."),
    ("fixes", TERM, "omarchy audio tuning status", "Shows whether your laptop's speaker tuning is on. Type off instead of status to stop it."),
    ("fixes", None, "Locked out", "Ten wrong passwords lock you out for two minutes. Wait, check CapsLock, try again."),

    # ------------------------------------------------------------ paths ----
    ("config", None, "~/.config", "Your settings files. This half of the system is yours to change."),
    ("config", None, "/usr/share/omarchy", "Omarchy's own files. Look, don't touch. Make your changes in ~/.config."),
    ("config", None, "~/.config/hypr/bindings.lua", "Your keyboard shortcuts. In this file, o.bind adds one and o.rebind replaces a default."),
    ("config", None, "~/.config/hypr/monitors.lua", "Settings for your monitors: resolution and position."),
    ("config", None, "~/.config/hypr/looknfeel.lua", "Settings for the gaps, borders, rounded corners and dimming."),
    ("config", None, "~/.config/hypr/autostart.lua", "Starts programs when you log in. Add a line: o.launch_on_start(\"name\")."),
    ("config", None, "~/.config/omarchy/shell.json", "Settings for the top bar, its widgets, the screensaver and when to lock."),
    ("config", None, "~/.config/foot/foot.ini", "Settings for Foot, the terminal Omarchy ships: font, padding and scrollback."),
    ("config", None, "~/.bashrc", "Your own shell settings and shortcuts. Never overwritten by an update. Ever."),
    ("config", None, "~/.config/omarchy/hooks", "Put scripts here to run them at boot, after an update or when the theme changes."),
    ("config", None, "omarchy-menu.jsonc", "Adds your own items to the Omarchy menu. The file goes in ~/.config/omarchy/extensions."),
    ("config", TERM, "omarchy menu keybindings --print", "Prints every keyboard shortcut you have, with what it does."),
    ("config", None, "~/.config/omarchy/themed", "Makes your own apps follow the theme. Add a name.tpl file and each theme colors it in."),
    ("config", None, "~/.XCompose", "Your typing shortcuts: emoji, your name, your email. Add your own here."),

    # ------------------------------------------------------ shell tools ----
    ("shell", TERM, "ff", "Finds a file in this folder or below, and previews it. Type part of its name."),
    ("shell", TERM, "Ctrl + R", "Searches every command you've run. Type any part of it."),
    ("shell", TERM, "cd oma", "Goes to a folder you've been in before, from part of its name. Here, oma for omarchy."),
    ("shell", TERM, "rg <pattern> <path>", "Searches inside files for a word. Give it the word, then where to look."),
    ("shell", TERM, "man zoxide", "Opens the manual for zoxide, the tool behind cd. Press q to leave."),

    # -------------------------------------------------- shell functions ----
    ("shell", TERM, "compress [file/dir]", "Packs a file or folder into a .tar.gz. decompress unpacks it."),
    ("shell", TERM, "iso2sd [image.iso]", "Writes an .iso file to a drive you can boot from. You pick the drive from a list."),
    ("shell", TERM, "format-drive", "Lists your drives. Add a drive and a name, and it erases everything on that drive."),
    ("shell", TERM, "ga [branch]", "Starts a Git branch in its own folder. gd deletes both, uncommitted work too."),
    ("shell", TERM, "rsw [source] [destination]", "Copies a folder again each time it changes, even to a server. lsw lists, dsw stops."),
    ("shell", TERM, "fip nyc-dev 3000", "Opens port 3000 on the server nyc-dev as your localhost:3000. dip stops it, lip lists."),
    ("shell", TERM, "ssh", "Reconnects by itself when the connection drops. Ctrl + C makes it stop trying."),

    # ------------------------------------------------------------- tmux ----
    ("tmux", TERM, "Ctrl + Space", "The prefix: press it, let go, then press the next key. v splits beside, h splits below."),
    ("tmux", TERM, "Alt + Enter", "Splits the terminal, one above the other. Add Shift for side by side."),
    ("tmux", TERM, "Alt + Escape", "Closes this pane (one part of a split). It doesn't ask first."),
    ("tmux", TERM, "Ctrl + Alt + Arrows", "Moves you between panes, the parts of a split terminal."),
    ("tmux", TERM, "Ctrl + Alt + Shift + Arrows", "Resizes this pane."),
    ("tmux", TERM, "Prefix + z", "Makes this pane fill the window. Same keys to go back."),
    ("tmux", TERM, "Prefix + c", "Opens a new tmux window, like a new tab."),
    ("tmux", TERM, "Prefix + k", "Closes the tmux window and every pane in it."),
    ("tmux", TERM, "Prefix + r", "Renames the tmux window."),
    ("tmux", TERM, "Alt + 1-9", "Goes to a tmux window by its number."),
    ("tmux", TERM, "Prefix + d", "Leaves tmux with everything still running. Type t to come back."),
    ("tmux", TERM, "Prefix + s", "Lists every tmux session, including the ones you left running."),
    ("tmux", TERM, "Prefix + [", "Lets you copy with the keyboard. v starts the selection, y copies it."),
    ("tmux", TERM, "Prefix + ?", "Lists every tmux shortcut. Super + Alt + K shows them from anywhere."),
    ("tmux", TERM, "Prefix + q", "Reloads tmux after you change its settings."),
    ("tmux", TERM, "tdl c", "In tmux, opens your editor, an agent and a terminal together. tdl c cx adds a second agent."),
    ("tmux", TERM, "tds", "In tmux, opens Neovim, live changes, a terminal and OpenCode. Needs Hunk (Install > CLI)."),
    ("tmux", TERM, "tdlm", "In tmux, opens the tdl layout for every folder in this one. Alt + 1/2/3 switches."),
    ("tmux", TERM, "tsl [count] [command]", "In tmux, runs one command in several panes at once. Give it how many, then the command."),
    ("herdr", TERM, "hdl", "The tdl layout for Herdr. hds, hdlm and hsl are its versions of tds, tdlm and tsl."),
    ("herdr", TERM, "Super + Ctrl + K", "Shows every Herdr shortcut in one list."),

    # --------------------------------------------------------- terminal ----
    ("terminal", ("foot",), "Foot", "Omarchy's default terminal. It has no tabs or splits. Use tmux for those."),
    ("terminal", None, "Install > Terminal", "Installs another terminal: Alacritty, Ghostty or Kitty. All three have tabs and splits."),
    ("terminal", None, "Setup > Defaults > Terminal", "Switches between the terminals you've installed."),

    # ----------------------------------------------------------- agents ----
    ("agents", AGENT, "Super + Shift + Ctrl + A", "Opens your default coding agent in its own window, starting in ~/Work."),
    ("agents", AGENT, "omarchy default agent", "Add a name to choose your default coding agent, like codex. It installs it if it's missing."),
    ("agents", AGENT, "a", "Starts your coding agent here. cx is Claude Code, cy is Codex. None asks before it acts."),
    ("agents", AGENT, "omarchy agent prompt", "Add a task in quotes and your agent does it without asking you. Mean what you type."),
    ("agents", AGENT, "The agents icon", "Left click for usage and accounts, right click to launch, middle click to refresh."),
    ("agents", None, "A crash notification", "Click it and your coding agent looks into why the program crashed."),
    ("agents", AGENT, "omarchy crash mute", "Add a program's name to stop its crash notifications. Add off to get them back."),
    ("agents", AGENT, "Agent skills", "Omarchy teaches your coding agent about themes, plugins, apps, games and crashes."),
    ("agents", AGENT, "Agent theming", "Claude Code, Pi, OpenCode and Hermes follow your Omarchy theme."),
    ("agents", None, "Local models", "AI that runs on your own machine. Press + in the agents panel to see what yours can run."),

    # ---------------------------------------------------------- ghostty ----
    ("ghostty", ("ghostty",), "Ctrl + Shift + E", "Splits the terminal, one above the other. Ctrl + Shift + O puts them side by side."),
    ("ghostty", ("ghostty",), "Ctrl + Shift + T", "Opens a new tab."),
    ("ghostty", ("ghostty",), "Ctrl + Shift + Arrows", "Goes to the next or previous tab."),
    ("ghostty", ("ghostty",), "Super + Ctrl + Shift + Arrows", "Resizes a split by 10 lines. Add Alt for 100."),
    ("ghostty", ("ghostty",), "Shift + Pg Up/Down", "Scrolls back through what the terminal has printed."),
    ("ghostty", ("ghostty",), "Ctrl + Left Mouse", "Opens the link under the pointer."),

    # ----------------------------------------------------------- neovim ----
    ("neovim", NVIM, "Space", "Press it and wait. A menu shows what you can do next. Start here when lost."),
    ("neovim", NVIM, "Space Space", "Finds a file. Type part of its name."),
    ("neovim", NVIM, "Space S G", "Searches the text inside every file, with a preview."),
    ("neovim", NVIM, "Space E", "Shows or hides the list of files."),
    ("neovim", NVIM, "Ctrl + W W", "Switches between the list of files and the editor."),
    ("neovim", NVIM, "Space G G", "Opens lazygit, an app for Git, on top of the editor."),
    ("neovim", NVIM, "Shift + H", "Goes to the tab on the left. Shift + L goes right."),
    ("neovim", NVIM, "Space B O", "Closes every tab but this one. Space B D closes this one."),
    ("neovim", NVIM, "Space U W", "Wraps long lines to fit the window, or stops wrapping them."),
    ("neovim", NVIM, "?", "In the list of files, shows every key it has."),
    ("neovim", NVIM, "Ctrl + Left/Right Arrow", "Makes this part of the window narrower or wider."),
    ("neovim", TERM, "n", "Opens Neovim in this folder. Add a file's name to open just that."),
    ("neovim", TERM, "sudoedit", "Edits a system file safely, in your own editor. Add the file's path."),
    ("neovim", NVIM, "lazyvim.org/keymaps", "A web page with every shortcut in Omarchy's Neovim. Bookmark it, you'll be back."),

    # -------------------------------------------------------------- git ----
    ("git", ("lazygit",), "Tab", "Moves to the next part of the lazygit screen."),
    ("git", ("lazygit",), "Space", "Marks the file you're on to go into the next commit."),
    ("git", ("lazygit",), "c", "Commits the files you've marked. It asks for a message."),
    ("git", ("lazygit",), "?", "Lists every key in lazygit, the Git app that runs in your terminal."),
    ("git", TERM, "gh auth login", "Signs you in to GitHub. After that, gh repo clone reaches your private repos too."),

    # ----------------------------------------------------------- docker ----
    ("docker", ("lazydocker", "docker"), "s", "Stops the container you're on. r restarts it."),
    ("docker", ("lazydocker", "docker"), "?", "Lists every key in lazydocker, the Docker app that runs in your terminal."),
    ("docker", ("lazydocker", "docker"), "Install > Development > Docker DB", "Sets up a common database in Docker, for building things on this machine."),

    # ------------------------------------------------------------- btop ----
    ("btop", ("btop",), "Super + T", "Activity opens floating. This puts it in line with your other windows."),

    # ----------------------------------------------------- file manager ----
    ("files", ("folio", "nautilus", "files"), "Ctrl + L", "Lets you type a folder's path and go there."),
    ("files", ("folio", "nautilus", "files"), "Backspace", "Goes up one folder."),
    ("files", ("folio", "nautilus", "files"), "Space", "Previews the file without opening it. Arrows show the next one."),

    # ---------------------------------------------------------- browser ----
    ("browser", WEB, "Install > Web App", "Turns a website into an app of its own. Log in to it in your browser first."),

    # ---------------------------------------------------------- grammar ----
    # The shape of the map, not its contents. Fractions are from the 4.6.3
    # tree (tools/stock-binds.lua stock force, 253 binds). Super+Shift
    # launches on 17 of 18 letters (19 launchers, counting Return and Slash;
    # I switches language); Super alone works the window or workspace on 34
    # of 46; Super+Ctrl is a panel, menu or toggle on 28 of 41. Not bindings,
    # so not in HYPR_TOPICS: a rule about the map must not be withheld
    # because a key it mentions was rebound.
    ("grammar", None, "Super", "The Windows key, or Command on a Mac keyboard. Nearly every shortcut here starts with it."),
    ("grammar", None, "Super + Shift + a letter", "Most letters open an app: F files, N editor, M music, T what's running. Try one."),
    ("grammar", None, "Super alone", "Mostly for the window or workspace in front of you. Close, float, move, full screen."),
    ("grammar", None, "Super + Ctrl", "Mostly opens panels, menus and toggles. Network, Bluetooth, audio, themes, capture."),
    ("grammar", None, "Alt", "Add it to a shortcut you know and you get a variation: a private browser, a smaller resize."),
    ("grammar", None, "Super + Ctrl + Alt", "Quick actions. B battery, T time, W weather, D calendar, E world clock, C screenshot."),

    # ------------------------------------------------------------ emoji ----
    ("emoji", None, "Shift + CapsLock M S", "Types a smile. Press Shift + CapsLock, let go, then M, then S. M H types a heart."),
    ("emoji", None, "Shift + CapsLock Space Space", "Types an em dash, the long one. Press Shift + CapsLock, let go, then Space twice."),
    ("emoji", None, "Shift + CapsLock Space N", "Types your name. End with E instead of N for your email. Small mercies, daily."),
]

# The first hour, in the order a newcomer needs it: what the key is, how to
# find anything, how to open, move between and close things, then the rest.
# While any of these is unseen, ambient tips come from here, top to bottom. A
# random draw taught "Alt is a variant" before anyone had met the menu. No
# word in it may need another tip to explain it. Context still wins, because
# a tip about the window in front of you beats a syllabus. Ids, not tuples,
# so a tip can be edited without touching this.
FIRST_HOUR = (
    "grammar:Super",                        # the key itself; nearly every tip starts with it
    "windows:Super + Space",                # the Omarchy menu
    "windows:Super + K",                    # every keybinding; makes the rest discoverable
    "apps:Super + Return",                  # terminal
    "apps:Super + Shift + Return",          # browser
    "windows:Super + W",                    # close: a tiled window has no button for it
    "windows:Super + Arrow",                # focus
    "clipboard:Super + C",                  # copy and paste, in the terminal too
    "workspaces:Super + 1/2/3/4",           # workspaces
    "workspaces:Super + Shift + 1/2/3/4",   # and taking a window along
    "windows:Super + Escape",               # lock, suspend, shut down: before they need to leave
    "apps:Super + Shift + F",               # files
    "grammar:Super + Shift + a letter",     # the other launchers in one sentence
    "style:Super + Ctrl + T",               # the theme picker: the payoff
    "capture:Print Screen",                 # screenshot
    "windows:Super + F",                    # full screen, full width
    "windows:Super + T",                    # tiling vs floating
    "panels:Super + Ctrl + N",              # network, and how to find the other panels
    "cli:omarchy update",                   # the right way to update
)
FUNDAMENTAL = frozenset(FIRST_HOUR)

# The first days. Someone who can get around wants the things they will use
# every day, not which bootloader they have; the flat draw made those equally
# likely. Shuffled, because nothing here needs anything else here.
EVERYDAY = frozenset([
    "windows:Super + J", "windows:Super + Shift + Arrow", "windows:Super + O",
    "windows:Super + Minus", "windows:Super + L", "windows:Super + G", "windows:Super + M",
    "windows:Super + Left Mouse", "windows:Super + Right Mouse", "windows:Alt + Tab",
    "windows:Super + Alt + Space", "windows:Super + Ctrl + L", "windows:Super + /",
    "workspaces:Super + Tab", "workspaces:Super + S", "workspaces:Super + Alt + S",
    "panels:Super + Ctrl + A", "panels:Super + Ctrl + B", "panels:Super + Ctrl + D",
    "panels:Super + Ctrl + P", "panels:Super + Ctrl + O", "panels:Super + Ctrl + S",
    "clipboard:Super + Ctrl + V", "capture:Alt + Print Screen", "capture:Super + Ctrl + C",
    "capture:Super + Print Screen", "capture:Super + Ctrl + Print Screen",
    "notifications:Super + ,", "notifications:Super + Shift + ,",
    "notifications:Super + Ctrl + Alt + ,", "style:Super + Ctrl + W",
    "style:Super + Shift + Space", "toggles:Super + Ctrl + I", "reminders:Super + Ctrl + R",
    "apps:Super + Ctrl + E", "apps:Super + Shift + N", "apps:Super + Shift + Q",
    "apps:Super + Shift + T", "setup:Install > Package", "setup:Setup > Defaults",
    "setup:Setup > Input", "browser:Install > Web App", "updates:Snapshots",
    "updates:pacman -Syu", "fixes:Apps too big", "fixes:Update > Hardware",
    "config:~/.config", "config:~/.config/hypr/bindings.lua",
    "grammar:Super alone", "grammar:Super + Ctrl", "grammar:Alt",
])

# Who already has the basics. Two signs, either is enough: two weeks with
# Omarchy, or three keys of their own, since it ships bindings.lua with nothing
# live in it. They start at the everyday tips, and the first hour comes right
# after, for whatever they missed. Any doubt means new: a beginner who is
# skipped ahead is lost, and someone who is not hears a few things twice.
SETTLED_KEYS = 3
SETTLED_DAYS = 14
# First login marks every migration Omarchy shipped as done, here. Only the
# oldest file's date is read, never a name or a line of any of them.
MIGRATIONS = os.path.expanduser("~/.local/state/omarchy/migrations")


def omarchy_days(path=MIGRATIONS, now=None):
    """Days since this user's first login to Omarchy, or None if unknown."""
    try:
        with os.scandir(path) as entries:
            first = min((e.stat().st_mtime for e in entries), default=None)
    except OSError:
        return None
    days = None if first is None else ((now or time.time()) - first) / 86400
    return days if days is not None and days >= 0 else None


def knows_basics(tips, days):
    return (sum(t[0] == "yours" for t in tips) >= SETTLED_KEYS
            or (days is not None and days >= SETTLED_DAYS))

# The same idea inside an app. A terminal has some seventy tips, and someone
# opening their first one should hear about history search before tmux grids.
APP_FIRST = (
    "cli:omarchy", "shell:Ctrl + R", "shell:ff", "shell:cd oma", "terminal:Foot",
    "cli:omarchy theme list", "tmux:Ctrl + Space", "agents:a",
    "neovim:Space", "neovim:Space Space", "neovim:Space E", "neovim:Shift + H",
    "git:Space", "git:c", "files:Space", "files:Ctrl + L",
)

# What he says when it is not a tip: one line in twenty (CHATTER_SHARE), and
# never when he is asked. There were fifty of these, most of them opinions
# about software, and with 250 tips to get through they wore out fast.
#
# Most are the manual's own words, exact, which is why they are in quotes and
# the heading says whose they are and what about. A line that is only funny if
# you know where it came from does not belong here. The manual is MIT licensed
# and check 83 holds these to it wherever there is a copy to read.
SAID = {
    "\"There's zero bloat here: Just everything I use.\"": "The manual, on Omarchy",
    "\"Manually editing some config files, sure. Heavy on the terminal, definitely.\"":
        "The manual, on what to expect",
    "\"Hell, even a retro Winamp-style music player is there!\"": "The manual, on what's included",
    "\"Omarchy isn't just for pRoDUcTiVItY, it's also for having fun...\"": "The manual, on gaming",
    "\"Just don't go overboard (or do go overboard, do whatever you want, it's your computer!)\"":
        "The manual, on your prompt",
    "\"Ain't nobody here to tell you what to do!\"": "The manual, on changing Omarchy's code",
    "\"On Windows you had Ctrl + C everywhere \u2014 except the terminal, where it kills your program.\"":
        "The manual, on copying",
    "\"Just don't expect a Photoshop alternative. But it's still got a Magic Wand and layers!\"":
        "The manual, on Pinta",
    "\"...you're safe from anything nasty on the Windows side.\"": "The manual, on running Windows in a VM",
    "\"...be ready for them to actually do things!\"": "The manual, on unattended agents",
    # Two of its author's: a post's title, and his word for Arch
    # and Hyprland set up by hand, written three weeks before Omarchy came out.
    "\"Get in losers, we're moving to Linux!\"": "DHH, July 2025",
    "\"It's Linux on hard mode!\"": "DHH, on Arch and Hyprland before Omarchy",
}

CHATTER = list(SAID) + [
    "Dark mode, please. You know how I get around headlights.",
    "I reread the manual. Still no chapter on deer.",
    "My laptop runs Omarchy too. There's a smaller me in the corner of it.",
    "The beard is load-bearing.",
]
CHATTER_SHARE = 0.05

# A handful that only make sense at the hour they fire. Cheap, and it makes
# him feel like he lives here rather than running on a timer.
LATE = [
    "Go to bed. The window manager will still be tiling in the morning.",
    "Commit it now and you'll meet yourself in the blame tomorrow.",
    "It's late. Close the laptop. I'll show you how.",
]

POKES = [
    "Do that again and I'll explain tmux.",
    "I felt that.",
    "Careful. I startle.",
    "Mid-sentence.",
]

# Bump when what a tap does changes, so people who met him before hear it.
GESTURES = 2

# Lines only one of the two can say. A man at a desk does not graze.
ONLY = {
    "Dark mode, please. You know how I get around headlights.": "yoru",
    "I reread the manual. Still no chapter on deer.": "yoru",
    "Careful. I startle.": "yoru",
    "My laptop runs Omarchy too. There's a smaller me in the corner of it.": "dane",
    "The beard is load-bearing.": "dane",
    "It's late. Close the laptop. I'll show you how.": "dane",
    "Mid-sentence.": "dane",
}


def tip_id(tip):
    return "%s:%s" % (tip[0], tip[2])


# An app's keys mean nothing without the app: "Space E" is only a tip if you
# know it is Neovim's, and a bubble headed "?" looks like a fault. These come
# up away from their app too, so the heading says which. A command says it is
# typed in a terminal and a menu path says which menu, for the same reason.
APP_NAMES = {"tmux": "tmux", "neovim": "Neovim", "ghostty": "Ghostty", "files": "Files",
             "git": "lazygit", "docker": "lazydocker"}
_KEYPRESS = re.compile(r"(?:Ctrl|Alt|Shift|Super|Prefix|Space|Backspace|Tab)\b|.$")
_COMMAND = re.compile(r"[a-z][a-z0-9-]*(?: |$)")
_MENU = re.compile(r"(?:Install|Setup|Update) > ")


def heading(tip):
    """What the bubble puts above the sentence: the key, and whose it is."""
    key = tip[2]
    if tip[0] == "yours":                                 # said the way they wrote it
        return key
    if _MENU.match(key):
        return ("Omarchy menu: " if len(key) < 30 else "Menu: ") + key
    if _COMMAND.match(key) and (len(key) > 1 or "foot" in (tip[1] or ())):
        return "Terminal: %s%s" % ("type " if len(key) == 1 else "", key)
    app = APP_NAMES.get(tip[0])
    if not app or not _KEYPRESS.match(key):
        return key
    key = key.replace("Prefix + ", "Ctrl + Space, then ")
    return "%s: %s%s" % (app, "press " if len(key) == 1 else "", key)


def load_user_tips():
    try:
        with open(USER_TIPS) as fh:
            lines = [l.strip() for l in fh if l.strip() and not l.startswith("#")]
    except OSError:
        return
    for line in lines:
        if "|" in line:
            keys, text = line.split("|", 1)
            KNOWLEDGE.append(("yours", None, keys.strip(), text.strip()))
        else:
            CHATTER.append(line)


# ---------------------------------------------------------- own binds ----
# ~/.config/hypr/bindings.lua is, by Omarchy's own convention, the user's file:
# the shipped defaults live under /usr/share and the template says to add or
# replace bindings here. So every o.bind in it with a description is a tip
# the user wrote themselves. One that keeps Omarchy's own label for the key has
# changed how it launches, not what it does, and leaves the curated tip alone.
_OWN_CALL = re.compile(
    r'o\.(?:re)?bind(?:_toggle)?\(\s*"([^"\n]+)"\s*,\s*"([^"\n]*)"'
    r'(?=(?:\s*,\s*([^\n]*))?)', re.S)
# Does the bind open something? Only then may the sentence say so. The floating
# terminal is left out: it runs a command, and the label names the command.
_OWN_OPENS = re.compile(
    r"""\{[^}]*\b(?:launch|webapp|tui|focus|panel)\b\s*=|["']omarchy-launch-(?!floating)|["']uwsm-app\b""")
_OWN_STOCK = re.compile(r"""["']omarchy-(?!launch-)[a-z-]+["']\s*\)?""")
_OWN_VERBS = frozenset("""open opens launch start stop toggle show hide swap switch move new
    create run play pause next previous lock take make update restart reload copy paste close
    kill set clear go focus resize record capture send edit search find mute turn cycle""".split())
_OWN_COMMON = frozenset("""file files clipboard calendar editor terminal browser email mail music
    notes password passwords calculator photos tasks todo chat camera settings system task
    scratch dashboard""".split())


# The two keys install.sh adds. He knows what those do, and nothing else tells
# anyone there are two of him, so they come up among the everyday tips.
OWN_YORU = {
    "-USR1": "Hides me. Press it again and I'm back.",
    "-USR2": "Swaps me for someone else. Press it again and I'm back.",
}


def own_sentence(desc, action=""):
    """The user's label for their own key, said as a sentence. It adds only
    what the bind itself shows: that it opens something. Anything else keeps
    their words, marked as theirs; nothing is guessed about what it does."""
    for signal_, line in OWN_YORU.items():       # his own two keys, which he can explain
        if signal_ in (action or "") and "yoru" in action:
            return line
    words = desc.split()
    first = words[0].lower()
    stop = "" if desc[-1] in ".!?" else "."
    if len(words) > 4 or desc[-1] in ".!?":      # already a sentence, or near it
        said = desc + stop
    elif first in _OWN_VERBS:
        said = desc + stop
    elif _OWN_OPENS.search(action or ""):
        if first in _OWN_COMMON:
            said = "Opens your " + desc[0].lower() + desc[1:] + stop
        elif any(w.isalpha() and w.islower() for w in words[1:]):
            said = "Opens your " + desc + stop
        else:
            said = "Opens " + desc + stop
    else:
        said = "One of your own keys: " + desc + stop
    return said if len(said) <= 93 else desc


def _own_key(keys):
    """(mods, KEY) the way the verifier normalizes, or None if it isn't a
    plain key string. Built keys like 'SUPER + ' .. key never match the
    regex, so they are already gone by here."""
    parts = [p.strip() for p in keys.split("+")]
    mods = frozenset(p.upper() for p in parts if p.upper() in MODBITS)
    rest = [p for p in parts if p.upper() not in MODBITS]
    if len(rest) != 1 or not rest[0]:
        return None
    key = rest[0]
    if key.startswith("code:"):
        key = KEYCODES.get(key[5:], key)
    elif not key.startswith(("XF86", "mouse", "switch")):
        key = key.upper()
    return mods, key


def _own_label(keys):
    """'SUPER + SHIFT + K' -> 'Super + Shift + K', the corpus's spelling."""
    out = []
    for p in (p.strip() for p in keys.split("+")):
        if p.upper() in MODBITS:
            out.append(p.capitalize())
        elif p.startswith("code:"):
            out.append(KEYCODES.get(p[5:], p))
        elif p.isupper() and len(p) > 1:
            out.append(p.capitalize())
        else:
            out.append(p)
    return " + ".join(out)


def own_bind_tips(path=OWN_BINDS, knowledge=None):
    """(tips, replaced) for the user's own bindings, in file order.

    A key in this file is one the user bound, so their description is the
    truth about it. When a curated tip has that key as its *headline*, the
    curated tip is the one that is wrong now: it goes in `replaced`, keyed
    by tip id, and the user's tip takes its place. A curated tip that only
    mentions the key in passing is left alone — too likely to lose something
    useful over a reference. Capped at OWN_CAP. Any failure to read or
    parse means no tips and no replacements."""
    knowledge = KNOWLEDGE if knowledge is None else knowledge
    try:
        with open(path) as fh:
            src = "".join(l for l in fh if not l.lstrip().startswith("--"))
    except (OSError, UnicodeDecodeError):
        return [], {}
    headline = {}                   # normalized key -> curated tip
    for t in knowledge:
        parsed = parse_keys(t[2])
        if parsed:
            for k in parsed[1]:
                headline.setdefault((parsed[0], k), t)
    # Omarchy's own label on another key, running Omarchy's own command: the
    # curated line already says it properly, so say that.
    known = {}
    for (mods, k), t in headline.items():
        if " + " not in t[3]:
            known.setdefault(STOCK.get(_stock_key(mods, k)), t[3])
    taken = {tip_id(t) for t in knowledge}
    tips, replaced = {}, {}
    for keys, desc, action in _OWN_CALL.findall(src):
        desc = desc.strip()
        norm = _own_key(keys)
        if not desc or norm is None:
            continue
        action = re.split(r"\bo\.(?:re)?bind", action)[0]     # two on one line
        tip = ("yours", None, _own_label(keys), known[desc]
               if desc in known and _OWN_STOCK.match(action) else own_sentence(desc, action))
        if tip_id(tip) in taken:
            continue
        if norm in headline and STOCK.get(_stock_key(*norm)) == desc:
            tips.pop(norm, None)
            replaced.pop(tip_id(headline[norm]), None)
            continue
        tips[norm] = tip            # a later bind of the same key wins
        if norm in headline:
            replaced[tip_id(headline[norm])] = tip
    tips = list(tips.values())[:OWN_CAP]
    kept = {tip_id(t) for t in tips}
    replaced = {k: v for k, v in replaced.items() if tip_id(v) in kept}
    return tips, replaced


# Curated tips whose headline key the user rebound in bindings.lua. Folded
# into `suppressed` on every refresh, so they stay out however the live
# verifier's own set changes.
rebound = {}                    # curated tip id -> reason

# Tips that are useless without a package: the key launches it, the tip is
# about using it, or the command named is that program. A passing mention
# does not count, nor a key that installs the app when it is missing (Signal,
# 1Password), nor anything on the base list nobody removes
# (tmux, foot, fzf: Ctrl + R still searches history without fzf, it is just
# less good). Names are what Omarchy's own installers use.
NEEDS = {
    "ghostty": ["ghostty:Ctrl + Shift + E", "ghostty:Ctrl + Shift + T",
                "ghostty:Super + Ctrl + Shift + Arrows", "ghostty:Shift + Pg Up/Down",
                "ghostty:Ctrl + Shift + Arrows", "ghostty:Ctrl + Left Mouse"],
    "lazydocker": ["apps:Super + Shift + D", "docker:s", "docker:?"],
    "cliamp": ["apps:Super + Shift + Alt + M"],
    "omawrite": ["apps:Super + Shift + W"],
    "obsidian": ["style:Obsidian", "apps:Super + Shift + O"],
    "omacut": ["apps:Omacut"],
    "disktree-bin": ["apps:Disktree"],
    "herdr": ["herdr:hdl", "herdr:Super + Ctrl + K", "apps:Super + Ctrl + Return"],
    "github-cli": ["git:gh auth login"],
    "lazygit": ["git:Tab", "git:Space", "git:c", "git:?", "neovim:Space G G"],
    "tesseract": ["capture:Super + Ctrl + Print Screen"],
}
absent = {}                     # tip id -> reason, from one pacman query


def installed_packages():
    """Names from `pacman -Qq`, or None when that can't be known. None
    means suppress nothing: a tip about software that might be missing
    beats withholding one about software that is there."""
    try:
        r = subprocess.run(["pacman", "-Qq"], capture_output=True, text=True, timeout=5)
    except Exception:
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return set(r.stdout.split())


def missing_package_tips(packages, needs=NEEDS):
    """{tip id: reason} for every tip whose package is not in `packages`."""
    if packages is None:
        return {}
    return {tid: "%s: needs %s, not installed" % (tid.split(":", 1)[1], pkg)
            for pkg, tids in needs.items() if pkg not in packages for tid in tids}


def load_packages():
    packages = installed_packages()
    if packages is None:
        debug("packages: pacman unavailable, suppressing nothing")
        return
    absent.update(missing_package_tips(packages))
    for tid, why in sorted(absent.items()):
        debug("packages: withholding %s (%s)", tid, why)
    debug("packages: %d installed, %d tips withheld", len(packages), len(absent))
    suppressed.update(absent)


def load_own_binds():
    tips, replaced = own_bind_tips()
    by_id = {tip_id(t): t for t in KNOWLEDGE}
    for old_id, new in replaced.items():
        old = by_id[old_id]
        rebound[old_id] = "%s: rebound in bindings.lua, now %r" % (old[2], new[3])
        debug("own binds: replaced %s (%r) with %r — key is rebound in %s",
              old_id, old[3], new[3], OWN_BINDS)
    KNOWLEDGE.extend(tips)
    suppressed.update(rebound)
    debug("own binds: %d tips from %s, %d curated replaced",
          len(tips), OWN_BINDS, len(replaced))


def load_seen():
    return _load_set(SEEN)


def load_known():
    """Tips retired by hand in 1.1.0 or earlier. Nothing adds to these now:
    seen.json keeps him from repeating himself without being told. They were
    promised gone for good, so they stay gone.
    """
    return _load_set(KNOWN)


def _load_set(path):
    try:
        with open(path) as fh:
            return set(json.load(fh))
    except (OSError, ValueError):
        return set()


def save_json(path, data):
    """Whole file or no file. The JSON goes to a sibling temp file and is
    renamed into place, because state.json is rewritten every few minutes
    and a crash mid-write would otherwise leave a truncated file that loads
    as {} — his spot, the intro flag and every retired tip gone without a
    word. A stale temp file is what an unclean shutdown leaves behind, and
    is swept on the next write."""
    try:
        os.makedirs(CONFIG, exist_ok=True)
        d, name = os.path.split(path)
        d = d or "."
        for stale in os.listdir(d):
            if stale.startswith("." + name + ".") and stale.endswith(".tmp"):
                try:
                    if os.path.getmtime(os.path.join(d, stale)) < time.time() - 60:
                        os.unlink(os.path.join(d, stale))
                except OSError:
                    pass
        fd, tmp = tempfile.mkstemp(dir=d, prefix="." + name + ".", suffix=".tmp")
        try:
            # mkstemp is 0600; keep whatever mode the file had, or the
            # umask's usual for a new one, so nothing changes but the safety.
            try:
                mode = os.stat(path).st_mode & 0o777
            except OSError:
                umask = os.umask(0)
                os.umask(umask)
                mode = 0o666 & ~umask
            os.chmod(tmp, mode)
            with os.fdopen(fd, "w") as fh:
                json.dump(data, fh)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except OSError:
        pass


def read_state():
    try:
        with open(STATE) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def load_home():
    try:
        with open(STATE) as fh:
            d = json.load(fh)
        return float(d["x"]), float(d["y"])
    except (OSError, ValueError, KeyError):
        return None


# ------------------------------------------------------------- headless -----
def cmd_list(topics):
    width = max(len(t[2]) for t in KNOWLEDGE)
    for topic in sorted({t[0] for t in KNOWLEDGE}):
        if topics and topic not in topics:
            continue
        print("\n== %s" % topic)
        for t in KNOWLEDGE:
            if t[0] == topic:
                print("  %-*s  %s" % (width, t[2], t[3]))


def cmd_ask(query):
    """Search his knowledge from the command line."""
    q = query.lower()
    hits = [t for t in KNOWLEDGE
            if q in t[2].lower() or q in t[3].lower() or q in t[0].lower()]
    if not hits:
        print("Nothing about %r. Try: yoru --list" % query)
        return 1
    width = max(len(t[2]) for t in hits)
    for t in hits:
        print("%-*s  %s" % (width, t[2], t[3]))
    return 0


# ------------------------------------------------------------------- pet -----
class Bag:
    """Shuffled draw, no repeats until the pool is exhausted. `who` skips
    the lines ONLY gives to the other character; they stay in the pool."""

    def __init__(self, items):
        self.items = items
        self.pool = []

    def next(self, who=None):
        def fits():
            return [i for i, s in enumerate(self.pool)
                    if who is None or ONLY.get(s, who) == who]
        ok = fits()
        if not ok:
            self.pool = list(self.items)
            random.shuffle(self.pool)
            ok = fits()
        return self.pool.pop(ok[-1])


# Cadence. He starts fast and slows down. While the fundamentals tier is
# open he speaks every BASICS_INTERVAL seconds, so a new user has all nineteen
# inside the first sitting; after that it is --interval. Each time he has
# been through the whole corpus the gap doubles — a second hearing is worth
# less than a first — up to DECAY_CAP times what was asked for, so he never
# goes silent. tools/exhaust.py is where these numbers came from.
BASICS_INTERVAL = 300
DECAY_CAP = 4


class Pet:
    def __init__(self, opts, tips):
        self._scale = getattr(opts, "scale", None)      # --scale, or None
        self.interval = opts.interval
        self.quiet = getattr(opts, "quiet", False)
        self.roam = opts.roam
        self.margin = opts.margin
        self.corner = opts.corner

        # Which character he is. The Pet is the same either way; the
        # drawing, the canvas and the gaits are read from this. A swap
        # asked for by SIGUSR2 waits here until step() changes him.
        self.character = SPRITES[getattr(opts, "sprite", None) or DEFAULT_SPRITE]
        self.swap_to = None
        # Mid-swap: the character he is turning into, and how much of it
        # is left. Both of them are drawn while this is set (see the swap).
        self.morph = None
        self.morph_for = 0.0
        # Which way he faces, for a character with views: side by default,
        # front while he speaks, the steps of the character's turn path
        # held TURN_SECS each between.
        self.view = self.character.turn[0] if self.character.turn else "side"
        self.turn_for = 0.0

        self.tips = tips
        self.seen = load_seen()
        self.known = load_known()
        self.basics = not getattr(opts, "no_basics", False)
        self.settled = getattr(opts, "settled", False)
        self.current = None
        # How much of the manual he has already handed over, counted across
        # every session. For the log.
        st = read_state()
        self.shown = st.get("shown", 0)
        # Completed passes through the corpus, for the decay.
        self.passes = st.get("passes", 0)
        self.chatter = Bag(CHATTER)
        self.late = Bag(LATE)
        self.pokes = Bag(POKES)

        self.x = self.y = 0.0
        self.home_x = self.home_y = None
        self.placed = False
        self.size = None            # surface size last seen by step()

        # Which way the open ground lies from home: away from the nearer of
        # the left and right edges. He walks into it, and parks facing the
        # other way -- into the corner, his back to the room. One fact, set
        # where home is set -- place, refit, drag -- and read from.
        self.open = -1
        self.dir = -self.open
        self.speed = 0.0
        self.dist = 0.0
        self.mode = "home"          # home | out | back | drag
        self.target = 0.0
        self.pause = 0.0
        self.next_roam = random.uniform(self.roam * 0.5, self.roam)

        self.blink = 0.0
        self.next_blink = random.uniform(2, 6)
        # Idle tics. A deer standing still is never quite still.
        self.pose = "stand"
        # The idle actions (see Idle): the one running, how far along its
        # path he is, what that frame has left, what the held pose has
        # left, and one clock per action -- which is what lets The Dane's
        # beard stroke be rarer than his coffee.
        self.idle = None
        self.idle_step = -1
        self.idle_hold = 0.0
        self.idle_for = 0.0
        self.idle_bouts = 0
        self.idle_dip = False
        self.roar_due = False
        self.next_idle = self.fresh_idles()
        # Between standing and lying: where he is going, which frame of it
        # he is on, how long that has left, and whether something (a walk)
        # needs him up regardless of the snooze that would keep him down.
        self.settle_to = "stand"
        self.settle_at = 0
        self.settle_for = 0.0
        self.rouse = False
        # The jaw: down or up, time to its next move, and moves left in the
        # bout (0 between bouts). Grazing and roaring borrow it for the small
        # motion inside their held frame.
        self.chew = 0
        self.next_chew = 0.0
        self.chews_left = 0
        # Dozing: eye shut or not, and time to the next change.
        self.doze = False
        self.next_doze = 0.0
        self.was_resting = False
        self.ear = 0.0
        self.next_ear = random.uniform(4, 12)
        # A swish of the tail. A red deer has no white flag to raise.
        self.tail = 0.0
        self.next_tail = random.uniform(8, 20)
        self.next_talk = random.uniform(20, 40)
        self.snooze_until = 0.0
        self.last_spoke = -999.0
        # Presence. Tips are only spent on someone who is actually here;
        # anything else and they'd be burned talking to an empty chair.
        self.idle_after = getattr(opts, "idle", 300)
        self.present_until = 1e9 if not self.idle_after else 0.0
        # --still: parked for good. No walks, no bounds, no grazing; he
        # still blinks and still talks.
        self.still = getattr(opts, "still", False)

        self.head = self.text = None
        self.text_until = 0.0
        # Last values --debug reported, so it only speaks on a change.
        self._last_pose = self.pose
        self._last_doze = False
        self._was_present = self.present(0.0)

    # -- placement ---------------------------------------------------------
    @property
    def px(self):
        return self._scale or self.character.scale

    @property
    def w(self):
        return self.character.w * self.px

    @property
    def h(self):
        return self.character.h * self.px

    def px_of(self, ch):
        """Screen pixels per sprite pixel for a character that is not
        necessarily the one he is: --scale still overrides every one."""
        return self._scale or ch.scale

    def middle_of(self, ch):
        """Where that character's weight sits, in screen pixels from his x."""
        return ch.middle() * self.px_of(ch)

    def morph_shift(self):
        """How far the character arriving is drawn from the one leaving, so
        the two of them share a centre through the swap and the arriving
        one is already standing where it will end up."""
        if self.morph is None:
            return 0.0
        return self.middle_of(self.character) - self.middle_of(self.morph)

    def morph_progress(self):
        """0 at the first frame of the change, 1 at the last."""
        if self.morph is None:
            return 0.0
        return min(1.0, max(0.0, 1.0 - self.morph_for / MORPH_SECS))

    def bounds(self):
        """The box the input region follows. Mid-swap it is both of them:
        the two footprints differ, and a character half-drawn outside the
        region is a character you cannot drag."""
        if self.morph is None:
            return int(self.x), int(self.y), int(self.w), int(self.h)
        px, dx = self.px_of(self.morph), self.morph_shift()
        left = min(0.0, dx)
        right = max(self.w, dx + self.morph.w * px)
        h = max(self.h, self.morph.h * px)
        return (int(self.x + left), int(self.y + self.h - h),
                int(right - left), int(h))

    # -- idle actions ------------------------------------------------------
    def fresh_idles(self):
        """A clock per idle action the character has, started at a random
        point in its own range so two actions never come due together on
        the first pass."""
        return [random.uniform(*a.every) for a in self.character.idles]

    def idling(self):
        return self.idle is not None

    def drop_idle(self):
        """Ask whatever idle action is running to come back out. step() walks
        him back along the path a frame at a time, so the mug goes back on
        the desk rather than vanishing; a frame deep or less, it is over."""
        if self.idle is None:
            return
        self.idle_for, self.idle_bouts, self.idle_dip = 0.0, 0, False
        if self.idle_step <= 0:
            self.idle, self.idle_step, self.idle_hold = None, -1, 0.0
            if self.pose not in ("rest", "settle"):
                self.pose = "stand"

    # -- the swap ---------------------------------------------------------
    def request_roar(self):
        """Poked enough times, he roars, in season or out of it: once, as soon
        as he has finished what he was saying."""
        if any(a.path == STAG_ROAR for a in self.character.idles) and not self.still:
            self.roar_due = True

    def request_swap(self, name=None):
        """Ask for the next character (or `name`). Taken in step(), through
        the change; asked twice before that, the second ask wins."""
        order = list(SPRITES)
        if name is None:
            name = order[(order.index(self.character.name) + 1) % len(order)]
        if name not in SPRITES:
            debug("swap: no character called %r", name)
            return
        self.swap_to = name
        debug("swap: %s -> %s, waiting for the settle", self.character.name, name)

    def swap(self, width, height, into=None):
        """Become the character the change has been drawing, keeping the
        spot, the facing and everything else. A second ask that arrived
        during it is left standing, so it takes effect on the
        next step.

        "The spot" is where he looks like he is, not where his canvas
        starts. Two characters may differ in height, so the feet stay on
        the ground line and the top moves; they may differ in width and in
        where their weight sits across it, so the weight stays put and the
        canvas edge moves (see Character.middle). Holding the edge instead
        slid the visible mass ten pixels sideways every swap."""
        was_h, was_mid = self.h, self.middle_of(self.character)
        self.character = into or SPRITES[self.swap_to]
        if self.swap_to == self.character.name:
            self.swap_to = None
        # He arrives with the laptop still shut, where the change left it,
        # and opens it through the fold -- one frame at a time, the way he
        # closed it. Landing on turn[0] instead would snap it open.
        turn = self.character.turn
        self.view = turn[max(0, len(turn) - 2)] if turn else "side"
        self.turn_for = TURN_SECS
        self.roar_due = False
        # A deer's graze is not a man's coffee: the clocks start again on
        # the character he has become, and nothing is mid-path.
        self.idle, self.idle_step, self.idle_hold, self.idle_for = None, -1, 0.0, 0.0
        self.next_idle = self.fresh_idles()
        dh = was_h - self.h                 # canvas and scale may both differ
        dx = was_mid - self.middle_of(self.character)
        self.x += dx
        self.y += dh
        if self.home_y is not None:
            self.home_x += dx
            self.home_y += dh
            self.clamp_home(width, height)
        # Both, not just the vertical: dragged hard against the right edge
        # the wider character used to run off it, and home_x was clamped
        # while x was not, so he jumped sideways the next time anything
        # read home.
        self.x = max(4, min(self.x, width - self.w - 4))
        self.y = max(4, min(self.y, height - self.h))
        st = read_state()
        st["sprite"] = self.character.name
        save_json(STATE, st)
        debug("swap: now %s at (%d,%d) facing %s, saved", self.character.name,
              self.x, self.y, "right" if self.dir > 0 else "left")

    def place(self, width, height):
        saved = load_home()
        if saved:
            self.home_x, self.home_y = saved
            # What was saved is the top of him, and what should stay put is his
            # feet: he may have been another character, or from before 1.3.0,
            # when both of them stood 96 pixels tall.
            self.home_y += read_state().get("h", 96) - self.h
        else:
            # The bottom of the surface is the ground: hooves land on the
            # sprite's last row, so that row sits on the screen edge (or on
            # the bar, if the bar is at the bottom -- the compositor shrinks
            # the surface around it). --margin is the gap from the side. The
            # top corners have no ground under them; there he keeps the
            # margin below the bar, standing on the shelf he always did.
            m = self.margin
            right = self.corner in ("br", "tr")
            bottom = self.corner in ("br", "bl")
            self.home_x = (width - self.w - m) if right else m
            self.home_y = (height - self.h) if bottom else m
        self.clamp_home(width, height)
        self.x, self.y = self.home_x, self.home_y
        self.face_open(width)
        self.size = (width, height)
        self.placed = True

    def room(self, width, side):
        """Pixels between home and the edge on `side` (-1 left, 1 right)."""
        return (self.home_x - 4) if side < 0 else (width - self.w - 4) - self.home_x

    def face_open(self, width):
        """Point `open` away from the nearer edge, and face him the other
        way, into it. Facing the room reads as watching the user work,
        which is the thing the turn-away exists to avoid; facing out of the
        corner reads as turned away. He turns to walk into the open and
        turns back when he parks, which is what an animal does: it moves
        facing the open and settles facing its cover. Within a body width
        of equidistant he keeps the way he last faced: a deer parked at
        the bottom center must not flip on a pixel of drag."""
        left, right = self.room(width, -1), self.room(width, 1)
        if abs(left - right) >= self.w:
            self.open = 1 if left < right else -1
        self.dir = -self.open

    def clamp_home(self, width, height):
        self.home_x = max(4, min(self.home_x, width - self.w - 4))
        self.home_y = max(4, min(self.home_y, height - self.h))

    def refit(self, width, height):
        """The surface changed size under him — a monitor was unplugged and
        the compositor moved him to a smaller one, or a bigger one arrived.
        A spot that was on-screen may not be now, and off-screen means
        invisible *and* undraggable, since the input region follows him.
        Pull home and his current position back inside the new bounds."""
        was = (self.home_x, self.home_y, self.x, self.y)
        self.clamp_home(width, height)
        self.x = max(4, min(self.x, width - self.w - 4))
        self.y = max(4, min(self.y, height - self.h))
        if self.mode in ("out", "back"):
            self.target = max(4, min(self.target, width - self.w - 4))
        self.face_open(width)           # the other side may be the near one now
        debug("surface: %dx%d -> %dx%d; home (%d,%d) -> (%d,%d), at (%d,%d) -> (%d,%d)",
              self.size[0], self.size[1], width, height, was[0], was[1],
              self.home_x, self.home_y, was[2], was[3], self.x, self.y)

    # -- speech ------------------------------------------------------------
    def snoozing(self, now):
        return now < self.snooze_until

    def present(self, now):
        """True when there is evidence of a human at the machine."""
        return not self.idle_after or now < self.present_until

    def saw_activity(self, now):
        self.present_until = now + self.idle_after

    def mark_seen(self, tip):
        self.shown += 1
        self.seen.add(tip_id(tip))
        if len(self.seen) >= len(self.tips) - len(suppressed):
            self.seen.clear()
            self.passes += 1
            debug("pass %d complete; cadence now %.0fs", self.passes,
                  self.cadence())
        st = read_state()
        st["shown"] = self.shown
        st["passes"] = self.passes
        save_json(STATE, st)
        save_json(SEEN, sorted(self.seen))

    def basics_open(self):
        """True while a fundamental is still to be taught on the first pass:
        unseen, not retired, and not withheld by the binding or package
        checks (a tip he can never say must not hold the fast phase open).
        Second and later passes are never the tutorial again."""
        return (self.basics and not self.settled and self.passes == 0 and any(
            tid in FUNDAMENTAL and tid not in self.seen
            and tid not in self.known and tid not in suppressed
            for tid in (tip_id(t) for t in self.tips)))

    def cadence(self):
        """Average seconds between utterances right now. An explicit
        --interval below the basics rate wins in both phases: someone
        asking for fast means it."""
        if self.quiet:
            return 1e9
        if self.basics_open():
            return min(self.interval, BASICS_INTERVAL)
        return self.interval * min(2 ** self.passes, DECAY_CAP)

    def pick(self, cls="", context=None, why="ambient"):
        """Prefer an unseen tip, and the most specific context match.

        A tip that matches the window *title* (nvim, lazygit, btop running
        inside a terminal) beats one that only matches the terminal's own
        class, so Neovim advice wins over generic shell advice when you are
        actually in Neovim.
        """
        pool = self.tips
        if context is not None:
            scored = []
            for t in self.tips:
                if not t[1]:
                    continue
                if any(m in context and m not in cls for m in t[1]):
                    scored.append((2, t))
                elif any(m in cls for m in t[1]):
                    scored.append((1, t))
            if not scored:
                debug("tip (%s): nothing matches %r", why, cls)
                return None
            best = max(s for s, _ in scored)
            pool = [t for s, t in scored if s == best]
        pool = [t for t in pool if tip_id(t) not in suppressed]
        if not pool:
            debug("tip (%s): every candidate is suppressed", why)
            return None
        # On the first pass the draw has an order: the first hour, top to
        # bottom, then the everyday tips shuffled, then everything. A retired
        # one counts as said: "I know this" must not hold a stage open. From
        # the second pass on, or with --no-basics, it is a flat draw.
        stage = None
        if self.basics and not self.passes:
            unsaid = [t for t in pool if tip_id(t) not in self.seen
                      and tip_id(t) not in self.known]
            order = APP_FIRST if context is not None else () if self.settled else FIRST_HOUR
            lead = [t for t in unsaid if tip_id(t) in order]
            if lead:
                stage = "first hour" if context is None else "app basics"
                pool = [min(lead, key=lambda t: order.index(tip_id(t)))]
            elif context is None:
                daily = [t for t in unsaid if tip_id(t) in EVERYDAY or t[3] in OWN_YORU.values()]
                # Only the settled still have a first hour left by now. They
                # do know what the Super key is.
                missed = [t for t in unsaid if tip_id(t) in FUNDAMENTAL
                          and tip_id(t) != FIRST_HOUR[0]]
                stage = "everyday" if daily else "catching up" if missed else None
                pool = daily or missed or pool
        pool = [t for t in pool if tip_id(t) not in self.known] or pool
        fresh = [t for t in pool if tip_id(t) not in self.seen]
        if context is not None and not fresh:
            # Said everything he has for this app. Opening it every day must
            # not bring the same two tips every day; they come round again
            # with the next pass.
            debug("tip (%s): all %d for %r already said", why, len(pool), cls)
            return None
        tip = random.choice(fresh or pool)
        debug("tip (%s): %s — %d unseen of %d candidates%s%s", why, tip_id(tip),
              len(fresh), len(pool), (" for %r" % cls) if context is not None else "",
              (" [%s]" % stage) if stage else "")
        self.mark_seen(tip)
        self.current = tip
        return tip

    def say(self, head, text, secs, now):
        # Head up before he says anything. Off the ground too, but that
        # goes through the settle frames in step(): text is set here, and
        # a deer with something to say is never one who wants to lie down.
        # Mid-coffee he puts the mug down first, one frame at a time,
        # because step() sees the text and reverses the path.
        self.drop_idle()
        self.head, self.text = head, text
        self.text_until = now + secs
        self.last_spoke = now
        self.pause = max(self.pause, secs)

    def say_tip(self, tip, secs, now):
        self.say(heading(tip), tip[3], secs, now)

    def next_ambient(self, why="ambient"):
        # Asked for a tip, he gives one. The remarks are for his own time.
        if why != "asked" and random.random() < CHATTER_SHARE:
            self.current = None
            hour = datetime.datetime.now().hour
            debug("chatter (%s): after %d tips shown", why, self.shown)
            if (hour >= 23 or hour < 5) and random.random() < 0.5:
                return None, self.late.next(self.character.name)
            return self.remark()
        t = self.pick(why=why)
        if not t:
            debug("chatter (%s): no tip available", why)
        return (heading(t), t[3]) if t else self.remark()

    def remark(self):
        """A line that is not a tip, under the name of whoever said it."""
        line = self.chatter.next(self.character.name)
        return SAID.get(line), line

    # -- motion ------------------------------------------------------------
    def step(self, dt, now, width, height):
        if not self.placed:
            self.place(width, height)
        elif (width, height) != self.size:
            self.refit(width, height)
            self.size = (width, height)
        if DEBUG:
            self._trace(now)

        if self.text and now > self.text_until:
            self.head = self.text = None

        # Does he want to be lying down? Snoozed or nobody here, parked,
        # nothing to say, nothing rousing him, and not in the middle of an
        # idle action -- mid-coffee he finishes putting the mug down
        # first, because a head that drops while the hand is still at the
        # chin is two motions at once.
        sleepy = ((self.snoozing(now) or not self.present(now))
                  and self.mode == "home" and not self.text
                  and self.pause <= 0 and not self.rouse and self.idle is None)
        # A swap that has been asked for and has nothing in its way. It
        # outranks the snooze -- he stands up to change -- and it outranks
        # the bubble, so the laptop shuts and he turns away from you for
        # the half second it takes, which is what asking to swap means.
        swapping = (self.swap_to is not None and not self.moving()
                    and self.mode != "drag")
        sleepy = sleepy and not swapping

        # The turn. A character with views faces the viewer to speak and
        # turns back when the bubble clears, one step along its turn path
        # per TURN_SECS -- The Dane folds the laptop down over two frames,
        # then front, and the same path back. A character without views is
        # drawn from the side whatever this says. A want that flips
        # mid-turn simply reverses along the path from wherever he is.
        #
        # Going to sleep walks the same path, but stops one short of the
        # end: the last state is the one where he looks up at you, and he
        # is not looking at anybody, he is putting his head down. One
        # short is the lid shut and the eyes still down, which is exactly
        # what the head-down frames want behind them. Before this the lid
        # went from fully open to a slab in the single frame the head
        # dropped -- three things moving at once, in 150ms, and the laptop
        # simply vanished.
        path = self.character.turn
        want_view = "side"
        if path:
            want_view = path[-2] if (swapping or sleepy
                                     or self.pose in ("rest", "settle", "morph")) \
                else path[-1] if self.text else path[0]
        # The clock runs on the frame he arrives at too, not only on the
        # ones he is passing through: the state he stops in is a held
        # frame like the others, and the settle below waits for it. Zeroed
        # on arrival instead, the lid reached "closing" and the head went
        # down in the same frame, so the drawing went from a lid five rows
        # tall to a shut one with nothing in between.
        self.turn_for -= dt
        if path and self.view != want_view and self.turn_for <= 0:
            i, j = path.index(self.view), path.index(want_view)
            self.view = path[i + (1 if j > i else -1)]
            self.turn_for = TURN_SECS

        # Lying down is what snooze and an empty chair look like. Middle
        # click used to change nothing on screen, so the only way to see it
        # had worked was to click again, which undid it. He lies down when
        # snoozed or when nobody is here, and gets up the moment either
        # ends -- and, like grazing, before he speaks or walks. Not gated
        # on --still: it is a pose, not a movement. Hidden he is never
        # stepped at all, so hidden he never lies down either.
        #
        # Both ways go through the same frames, a step at a time. Where he is
        # going can flip part way (a tap that wakes him right after the
        # snooze) and he simply turns round from wherever he has got to.
        # He waits for the laptop to be shut before he goes down, which is
        # what the `view` test is: a character with no views is never held
        # up by it.
        want = "rest" if (sleepy and (not path or (self.view == want_view
                                                   and self.turn_for <= 0))) else "stand"
        if self.pose == "morph":
            # The change. Both of him are drawn from here; when it runs
            # out he is the other one, standing, with the laptop shut and
            # the fold still to open.
            self.morph_for -= dt
            if self.morph_for <= 0:
                self.pose = "stand"
                self.swap(width, height, into=self.morph)
                self.morph, self.morph_for = None, 0.0
        elif self.pose == "settle":
            self.settle_to = want
            self.settle_for -= dt
            if self.settle_for <= 0:
                self.settle_at += 1 if want == "rest" else -1
                self.settle_for = self.character.settle_secs
                if self.settle_at >= self.character.settle:
                    self.pose = "rest"
                elif self.settle_at < 0:
                    self.pose = "stand"
                    # Coming up, the view he lands in gets a full turn of
                    # its own before the lid starts opening: he sits up,
                    # and then he opens the laptop. Only coming up -- give
                    # it to him going down too and the clock the settle is
                    # waiting on restarts the moment he reaches the floor,
                    # and he sits up and lies down for ever.
                    self.turn_for = TURN_SECS
        elif want == "rest" and self.pose != "rest":
            self.pose, self.settle_to, self.settle_at = "settle", "rest", 0
            self.settle_for = self.character.settle_secs
            self.drop_idle()
        elif want == "stand" and self.pose == "rest":
            self.pose, self.settle_to = "settle", "stand"
            self.settle_at = self.character.settle - 1
            self.settle_for = self.character.settle_secs
        # And the change starts once he is standing, done with whatever
        # he was doing, and -- if he has a laptop -- has shut it. Mid-walk,
        # mid-drag or mid-graze it simply waits; nothing about the swap is
        # lost by waiting, since the ask is held in swap_to.
        # swap_to is read again rather than trusting `swapping`: the block
        # above may have just finished a change and cleared it, and on
        # that frame he is standing and would otherwise start another.
        if (swapping and self.swap_to is not None and self.pose == "stand"
                and (not path or (self.view == want_view and self.turn_for <= 0))):
            self.morph, self.morph_for, self.pose = SPRITES[self.swap_to], MORPH_SECS, "morph"
            debug("swap: %s -> %s, changing for %.2fs",
                  self.character.name, self.morph.name, MORPH_SECS)
        if self.pose == "stand":
            self.rouse = False
        resting = self.pose == "rest"

        # The doze cycle runs only while he is bedded; anywhere else the
        # eye is open. He lies down alert, then dozes and wakes by turns.
        if resting:
            if not self.was_resting:
                self.doze = False
                self.next_doze = random.uniform(*DOZE_FIRST)
            self.next_doze -= dt
            if self.next_doze <= 0:
                self.doze = not self.doze
                self.next_doze = random.uniform(*(DOZE_FOR if self.doze else DOZE_ALERT))
        else:
            self.doze = False
        self.was_resting = resting

        # A motionless deer reads as crashed; a blinking one reads as
        # asleep. So the blink never stops, and lying down it slows: the
        # lids stay shut longer and the tail goes half as often. The ear
        # goes a little more often -- bedded deer stay alert, and the ears
        # never stop -- but the head itself stays where it is.
        self.blink -= dt
        self.next_blink -= dt
        if self.next_blink <= 0:
            if not self.doze:                  # shut already; nothing to blink
                self.blink = 0.25 if resting else 0.11
            self.next_blink = random.uniform(2.5, 7.5)

        self.ear -= dt
        self.next_ear -= dt
        if self.next_ear <= 0:
            self.ear = 0.25
            self.next_ear = random.uniform(3, 11) if resting else random.uniform(4, 14)

        # Cud, only lying down and only awake: it pauses while the eye is
        # shut and picks the bout back up when it opens. The rhythm is
        # regular inside a bout and the bouts are not, so he never looks
        # like a metronome.
        held = self.idle is not None and self.idle_step == len(self.idle.path) - 1
        if held and self.idle.beat:
            self.next_chew -= dt
            if self.next_chew <= 0:
                self.chew = 1 - self.chew
                self.next_chew = random.uniform(*self.idle.beat)
        elif resting and self.doze:
            self.chew = 0
        elif resting and "cud" in self.character.tics:
            self.next_chew -= dt
            if self.next_chew <= 0:
                if self.chews_left > 0:
                    self.chew = 0 if self.chew else 1
                    self.chews_left -= 1
                    self.next_chew = random.uniform(*CHEW_STEP)
                    if self.chews_left == 0:
                        self.chew = 0
                        self.next_chew = random.uniform(*CHEW_PAUSE)
                else:
                    self.chews_left = 2 * random.randint(*CHEW_BOUT)
                    self.next_chew = 0.0
        elif self.chew or self.chews_left:
            self.chew = 0
            self.chews_left = 0
            self.next_chew = 0.0

        self.tail -= dt
        self.next_tail -= dt
        if self.next_tail <= 0:
            self.tail = WAG_SECS
            self.next_tail = random.uniform(9, 25) * (2 if resting else 1)

        # The idle actions. He only starts one settled, parked and quiet --
        # never mid-sentence, never while walking somewhere, never once
        # he's been told to hush or the chair is empty. Each action has
        # its own clock, and only one runs at a time; an action that comes
        # due while another is out simply waits for its next turn rather
        # than queueing, so two of them can never stack up into a routine.
        #
        # Getting in and out is a path of frames, IDLE_STEP each (see Idle).
        # Anything that wants him back reverses it from wherever he is -- it
        # does not cut -- which is the whole reason the mug ever gets put down.
        if self.pose not in ("rest", "settle", "morph"):
            free = (self.mode == "home" and not self.text and self.pause <= 0
                    and not self.still and not self.snoozing(now)
                    and self.present(now) and not swapping)
            if self.idle is None and free:
                for i, act in enumerate(self.character.idles):
                    self.next_idle[i] -= dt
                    if self.next_idle[i] <= 0:
                        self.next_idle[i] = random.uniform(*act.every)
                        if self.idle is None and (act.when is None or act.when()):
                            self.begin_idle(act, random.choice(act.bouts))
                if self.roar_due and self.idle is None:
                    self.roar_due = False
                    self.begin_idle(next(a for a in self.character.idles
                                         if a.path == STAG_ROAR), 1)
            if self.idle is not None:
                top = len(self.idle.path) - 1
                if self.idle_step == top and free:
                    self.idle_for -= dt
                if self.idle_step == top and self.idle_for <= 0 and self.idle_bouts > 1:
                    # Another: the head comes down the path and back up.
                    self.idle_bouts -= 1
                    self.idle_dip = True
                    self.idle_for = random.uniform(*self.idle.secs) * 0.8
                if self.idle_dip and self.idle_step <= 0:
                    self.idle_dip = False
                want_step = (-1 if not free or self.idle_for <= 0
                             else 0 if self.idle_dip else top)
                self.idle_hold -= dt
                if self.idle_step != want_step and self.idle_hold <= 0:
                    self.idle_step += 1 if want_step > self.idle_step else -1
                    # The held frame is timed by the action, the rest of
                    # the path by IDLE_STEP.
                    self.idle_hold = 0.0 if self.idle_step == top else IDLE_STEP
                self.pose = self.idle.path[self.idle_step] if self.idle_step >= 0 else "stand"
                if self.idle_step < 0:
                    self.idle = None

        self.next_talk -= dt
        if self.next_talk <= 0:
            if self.snoozing(now) or not self.present(now) or not visible:
                # Say nothing and, crucially, pick nothing — an unread tip
                # must not be marked seen. Just look again shortly.
                debug("ambient: held (%s), again in 30s",
                      "snoozing" if self.snoozing(now)
                      else "away" if not self.present(now) else "hidden")
                self.next_talk = 30.0
            else:
                cadence = self.cadence()
                self.next_talk = random.uniform(cadence * 0.6, cadence * 1.4)
                head, text = self.next_ambient()
                self.say(head, text, 8.0, now)

        if self.mode == "home":
            # Facing matters. An agent that watches you measurably raises
            # anxiety and lowers task performance, and Swartz's suggested fix
            # is literally "turn away from the user when not called into
            # service". So he grazes outward, and turns to face you only when
            # he actually has something to say.
            # Idle, into the corner. Speaking, he turns toward the middle
            # of the screen, where the user's attention is.
            self.dir = self.open if self.text else -self.open

        if self.mode == "drag":
            return
        if self.pause > 0:
            self.pause -= dt
            return

        if self.mode == "home":
            if self.still or not self.character.roams:
                return
            if self.snoozing(now):
                return          # told to be quiet for an hour: he stays down
            self.next_roam -= dt
            if self.next_roam <= 0:
                if self.pose != "stand":
                    # Head up, or up off the ground, before he moves. The
                    # walk waits for the settle frames; rouse overrides the
                    # "nobody here" that would otherwise keep him down --
                    # nobody told him to stop, and a deer that never moves
                    # for an hour isn't right either.
                    self.rouse = True
                    self.drop_idle()
                    return
                # He turns and walks into the open ground, away from the
                # nearer edge, as far as that side holds. Home is
                # usually against an edge, and a draw symmetric about it
                # clamped to the surface made half his walks a 20px shuffle
                # -- a truncated cycle. With no room
                # for a trip on the open side there is less on the other,
                # so he skips this one and tries again later.
                span = min(width * 0.45, 520)
                room = self.room(width, self.open)
                if room < self.min_trip():
                    self.next_roam = random.uniform(self.roam * 0.7, self.roam * 1.6)
                    debug("roam: no room for a trip (%dpx open, need %d); later",
                          room, self.min_trip())
                    return
                self.target = self.home_x + self.open * random.uniform(
                    self.min_trip(), min(span, room))
                # A walk only moves x. If y is off the surface he would walk
                # past unseen, so bring it in before he sets off.
                self.y = max(4, min(self.y, height - self.h))
                # One trip in five he trots; a character with no trot walks
                # them all.
                if "trot" in self.character.gaits and random.random() < 0.2:
                    self.speed = TROT_SPEED
                else:
                    self.speed = self.walk_speed()
                self.mode = "out"
            return

        goal = self.target if self.mode == "out" else self.home_x
        delta = goal - self.x
        # Arrive if this frame would reach or overshoot the goal. A fixed
        # threshold smaller than one frame's travel lets a trotting deer
        # skip past it, flip, skip back, and oscillate on the spot forever.
        if abs(delta) <= max(2.0, self.speed * dt):
            self.x = goal
            if self.mode == "out":
                self.mode = "back"
                self.pause = random.uniform(1.5, 5.0)
                if "trot" in self.character.gaits and random.random() < 0.2:
                    self.speed = TROT_SPEED
                else:
                    self.speed = self.walk_speed()
            else:
                self.mode = "home"
                self.next_roam = random.uniform(self.roam * 0.7, self.roam * 1.6)
            return

        self.dir = 1 if delta > 0 else -1
        self.x += self.dir * self.speed * dt
        self.dist += self.speed * dt

    def _trace(self, now):
        """--debug only: report presence and pose the frame after they change."""
        here = self.present(now)
        if here != self._was_present:
            self._was_present = here
            debug("presence: %s", "here" if here
                  else "away (%.0fs without activity)" % self.idle_after)
        if self.doze != self._last_doze:
            self._last_doze = self.doze
            debug("doze: %s", "eye shut" if self.doze else "eye open")
        if self.pose != self._last_pose:
            why = ""
            if self.idle is not None and self.pose == self.idle.pose:
                why = " for %.1fs" % self.idle_for
            elif self.idle is not None:
                why = " (%s %s)" % ("into" if self.idle_for > 0 else "out of",
                                    self.idle.pose)
            elif self.pose == "morph":
                why = " -> %s over %.2fs" % (self.morph.name, MORPH_SECS)
            elif self.pose == "rest":
                why = " (snoozed)" if self.snoozing(now) else " (away)"
            elif self.pose == "settle":
                why = " -> %s" % self.settle_to
            elif self.text:
                why = " (speaking)"
            elif self.mode != "home":
                why = " (%s)" % self.mode
            debug("pose: %s -> %s%s", self._last_pose, self.pose, why)
            self._last_pose = self.pose

    def moving(self):
        return self.mode in ("out", "back") and self.pause <= 0

    def trotting(self):
        return self.moving() and self.speed >= TROT_SPEED

    def begin_idle(self, act, bouts):
        self.idle, self.idle_step, self.idle_hold = act, -1, 0.0
        self.idle_for, self.idle_bouts, self.idle_dip = random.uniform(*act.secs), bouts, False
        self.chew, self.next_chew = 0, 0.0

    def gait(self):
        """None parked; else the trot or the walk."""
        if not self.moving():
            return None
        return "trot" if self.trotting() else "walk"

    def tail_frame(self):
        """1 for the out half of a swish, alternating every WAG_BEAT for two
        swings; else 0. On the move his tail is the drawing's."""
        if self.tail > 0 and int((WAG_SECS - self.tail) / WAG_BEAT) % 2 == 0:
            return 1
        return 0

    def render_key(self):
        """Everything a frame depends on. Two equal keys draw the same
        pixels, so a frame whose key hasn't moved needn't be drawn at all —
        and between a blink, an ear and a tail, most frames haven't."""
        # Position first and character last: tick() reads both to know
        # when the input region must follow him or change size.
        tics = self.character.tics
        return (int(self.x), int(self.y), self.dir, self.frame(), self.pose,
                self.blink > 0, "ear" in tics and self.ear > 0,
                self.tail_frame() if "tail" in tics else 0, self.gait(),
                self.chew, self.settle_at if self.pose == "settle" else 0, self.doze,
                self.head, self.text,
                self.view if self.character.views else "-",
                # The change moves every frame, so the key does too and
                # none of it is skipped. The name stays last and carries
                # the morph with it: it changes exactly when the pair of
                # footprints does, which is when the input region must.
                int(self.morph_progress() * 255),
                self.character.name if self.morph is None
                else "%s>%s" % (self.character.name, self.morph.name))

    def min_trip(self):
        return MIN_TRIP_STRIDES * GAIT_FRAMES * self.character.walk_step * self.px

    def walk_speed(self):
        """Screen pixels a second for a walk: the character's pace, in body
        heights a second, times his height on screen -- so he covers the
        same share of himself a second at any scale."""
        return random.uniform(*self.character.pace) * self.h

    def frame(self):
        if not self.moving():
            return 0
        step = self.px * (TROT_STEP if self.trotting() else self.character.walk_step)
        return int(self.dist / step) % GAIT_FRAMES


# --------------------------------------------------------------- hyprland ----
def cursor_pos():
    """Mouse position, as a cheap presence signal."""
    try:
        r = subprocess.run(["hyprctl", "-j", "cursorpos"],
                           capture_output=True, text=True, timeout=0.5)
        d = json.loads(r.stdout)
        return (d.get("x"), d.get("y"))
    except Exception:
        return None


def active_window():
    """('class', 'class title') for the focused window, or ('', '')."""
    try:
        out = subprocess.run(["hyprctl", "-j", "activewindow"],
                             capture_output=True, text=True, timeout=0.5)
        d = json.loads(out.stdout)
        cls = (d.get("class") or "").lower()
        return cls, (cls + " " + (d.get("title") or "")).lower()
    except Exception:
        return "", ""


# ---------------------------------------------------------------- verify ----
# The manual is the source of truth for what a binding *means*; the running
# compositor is the source of truth for whether it *exists*. A tip whose keys
# have been unbound or never existed here is withheld, not rewritten — a
# live description is a two-word label and can't stand in for a sentence.
#
# Only these topics carry Hyprland binds. tmux, Neovim, Ghostty, lazygit, the
# file manager and the shell have their own keys that look the same and must
# never be checked against the compositor.
HYPR_TOPICS = {"windows", "workspaces", "panels", "capture", "clipboard",
               "notifications", "style", "toggles", "reminders", "apps",
               "herdr", "agents", "btop", "terminal"}
MODBITS = {"SUPER": 64, "SHIFT": 1, "CTRL": 4, "ALT": 8}
# Omarchy declares digits, minus/equal and the brackets by X keycode.
KEYCODES = {str(10 + i): str((i + 1) % 10) for i in range(10)}
KEYCODES.update({"20": "MINUS", "21": "EQUAL", "34": "BRACKETLEFT",
                 "35": "BRACKETRIGHT", "49": "GRAVE"})
# How the manual spells a key -> how hyprctl spells it.
KEY_ALIASES = {
    "PRINT SCREEN": "PRINT", "DEL": "DELETE", "ENTER": "RETURN",
    "/": "SLASH", ",": "COMMA", ".": "PERIOD",
    "[": "BRACKETLEFT", "]": "BRACKETRIGHT", "`": "GRAVE",
    "LEFT MOUSE": "mouse:272", "RIGHT MOUSE": "mouse:273",
    "MUTE": "XF86AudioMute", "PLAY": "XF86AudioPlay",
    "BRIGHTNESS UP": "XF86MonBrightnessUp",
    "BRIGHTNESS DOWN": "XF86MonBrightnessDown",
}
MENTION = re.compile(r"\b((?:Super|Ctrl|Alt|Shift)(?: \+ (?:Super|Ctrl|Alt|Shift))*"
                     r" \+ [A-Za-z0-9/\[\],.]+)")
suppressed = {}     # tip id -> why, refreshed alongside the theme poll


def live_binds():
    """{(modifiers, KEY): description} from the compositor, or None.

    The text form, not `hyprctl -j binds`: JSON reports an empty key for
    every bind declared by keycode — 59 of 226 here, including all the
    workspace and resize keys — while the text form keeps "SUPER + code:10".
    None means "don't know", and the caller must then suppress nothing.
    """
    try:
        out = subprocess.run(["hyprctl", "binds"], capture_output=True,
                             text=True, timeout=1).stdout
    except Exception:
        return None
    binds = {}
    for block in out.split("\n\n"):
        f = dict((k.strip(), v.strip()) for k, v in
                 (l.split(":", 1) for l in block.splitlines() if ":" in l))
        if "modmask" not in f or "key" not in f:
            continue
        try:
            mask = int(f["modmask"])
        except ValueError:
            continue
        mods = frozenset(m for m, bit in MODBITS.items() if mask & bit)
        key = re.sub(r"^(?:(?:SUPER|SHIFT|CTRL|ALT) \+ )+", "", f["key"])
        if key.startswith("code:"):
            key = KEYCODES.get(key[5:], key)
        elif not key.startswith(("XF86", "mouse", "switch")):
            key = key.upper()
        binds[(mods, key)] = f.get("description", "")
    return binds or None


def _expand(expr):
    """'1/2/3/4', '1-9', 'Arrow', 'Brightness Up/Down' -> hyprctl key names."""
    e = expr.strip()
    if e.lower() in ("arrow", "arrows"):
        return ["LEFT", "RIGHT", "UP", "DOWN"]
    if e.lower() == "scroll wheel":
        return ["mouse_down", "mouse_up"]
    m = re.match(r"^(\d)-(\d)$", e)
    if m:
        return [str(i) for i in range(int(m.group(1)), int(m.group(2)) + 1)]
    if "/" in e and len(e) > 1:
        parts = [p.strip() for p in e.split("/")]
        if " " in parts[0] and " " not in parts[1]:   # "Brightness Up/Down"
            head = parts[0].rsplit(" ", 1)[0]
            parts = parts[:1] + [head + " " + p for p in parts[1:]]
        return [k for p in parts for k in _expand(p)]
    return [KEY_ALIASES.get(e.upper(), e.upper())]


def parse_keys(keys):
    """(modifiers, [KEY, ...]) for a Hyprland-shaped key string, else None."""
    parts = [p.strip() for p in keys.split("+")]
    mods = frozenset(p.upper() for p in parts if p.upper() in MODBITS)
    rest = [p for p in parts if p.upper() not in MODBITS]
    if len(rest) != 1 or not (mods or rest[0].upper() in KEY_ALIASES):
        return None
    return mods, _expand(rest[0])


def _missing(binds, mods, keys):
    """Which of a compound's members are unbound. A compound survives while
    more than half of it exists — one unbound workspace shouldn't take the
    whole "Super + 1/2/3/4" tip with it."""
    gone = [k for k in keys if (mods, k) not in binds]
    return gone if len(gone) * 2 >= len(keys) else []


# What Omarchy 4.6.3 calls each key the tips teach. Being bound is not enough:
# 4.6 moved Wi-Fi off Super + Ctrl + W and put the wallpaper picker there, and
# a check that only asked "is it bound?" went on teaching Wi-Fi. Regenerate with
# tools/make-labels.py after checking the tips against a new release.
STOCK = {
    'PRINT': 'Screenshot',
    'ALT+PRINT': 'Screenrecording',
    'ALT+TAB': 'Reveal active window on top',
    'ALT+XF86AudioPlay': 'Next track',
    'ALT+XF86MonBrightnessDown': 'Brightness down precise',
    'ALT+XF86MonBrightnessUp': 'Brightness up precise',
    'ALT+CTRL+DELETE': 'Close all windows',
    'ALT+CTRL+TAB': 'Focus on next monitor',
    'ALT+CTRL+SUPER+B': 'Show battery remaining',
    'ALT+CTRL+SUPER+C': 'Screenshot',
    'ALT+CTRL+SUPER+COMMA': 'Toggle silencing notifications',
    'ALT+CTRL+SUPER+D': 'Calendar',
    'ALT+CTRL+SUPER+DELETE': 'Toggle laptop display mirroring',
    'ALT+CTRL+SUPER+E': 'World clock',
    'ALT+CTRL+SUPER+F': 'Toggle full screen desktop',
    'ALT+CTRL+SUPER+R': 'Show reminders',
    'ALT+CTRL+SUPER+T': 'Show time',
    'ALT+CTRL+SUPER+W': 'Toggle weather',
    'ALT+CTRL+SUPER+Z': 'Reset zoom',
    'ALT+SHIFT+XF86AudioPlay': 'Previous track',
    'ALT+SHIFT+SUPER+1': 'Move window silently to workspace 1',
    'ALT+SHIFT+SUPER+2': 'Move window silently to workspace 2',
    'ALT+SHIFT+SUPER+3': 'Move window silently to workspace 3',
    'ALT+SHIFT+SUPER+4': 'Move window silently to workspace 4',
    'ALT+SHIFT+SUPER+A': 'Grok',
    'ALT+SHIFT+SUPER+B': 'Browser (private)',
    'ALT+SHIFT+SUPER+COMMA': 'Open notification history',
    'ALT+SHIFT+SUPER+DOWN': 'Move workspace to down monitor',
    'ALT+SHIFT+SUPER+LEFT': 'Move workspace to left monitor',
    'ALT+SHIFT+SUPER+M': 'Music TUI',
    'ALT+SHIFT+SUPER+RIGHT': 'Move workspace to right monitor',
    'ALT+SHIFT+SUPER+UP': 'Move workspace to up monitor',
    'ALT+SUPER+1': 'Switch to group window 1',
    'ALT+SUPER+2': 'Switch to group window 2',
    'ALT+SUPER+3': 'Switch to group window 3',
    'ALT+SUPER+4': 'Switch to group window 4',
    'ALT+SUPER+5': 'Switch to group window 5',
    'ALT+SUPER+BRACKETLEFT': 'Make webcam overlay smaller',
    'ALT+SUPER+COMMA': 'Dismiss last notification',
    'ALT+SUPER+EQUAL': 'Shrink window left a little',
    'ALT+SUPER+F': 'Full width',
    'ALT+SUPER+G': 'Move active window out of group',
    'ALT+SUPER+HOME': 'Save window width',
    'ALT+SUPER+K': 'Tmux keybindings',
    'ALT+SUPER+L': 'Cycle workspace layout back',
    'ALT+SUPER+MINUS': 'Expand window left a little',
    'ALT+SUPER+RETURN': 'Tmux',
    'ALT+SUPER+S': 'Move window to scratchpad',
    'ALT+SUPER+SLASH': 'Monitor scaling down',
    'ALT+SUPER+SPACE': 'Apps',
    'ALT+SUPER+TAB': 'Next window in group',
    'CTRL+SPACE': 'Direct input for the terminal prefix',
    'CTRL+SHIFT+SUPER+A': 'Agent',
    'CTRL+SHIFT+SUPER+DOWN': 'Move window to down monitor',
    'CTRL+SHIFT+SUPER+LEFT': 'Move window to left monitor',
    'CTRL+SHIFT+SUPER+R': 'Clear reminders',
    'CTRL+SHIFT+SUPER+RIGHT': 'Move window to right monitor',
    'CTRL+SHIFT+SUPER+UP': 'Move window to up monitor',
    'CTRL+SUPER+1': 'Bar panel 1',
    'CTRL+SUPER+2': 'Bar panel 2',
    'CTRL+SUPER+3': 'Bar panel 3',
    'CTRL+SUPER+4': 'Bar panel 4',
    'CTRL+SUPER+5': 'Bar panel 5',
    'CTRL+SUPER+6': 'Bar panel 6',
    'CTRL+SUPER+7': 'Bar panel 7',
    'CTRL+SUPER+8': 'Bar panel 8',
    'CTRL+SUPER+9': 'Bar panel 9',
    'CTRL+SUPER+A': 'Audio',
    'CTRL+SUPER+B': 'Bluetooth',
    'CTRL+SUPER+BACKSPACE': 'Toggle single-window square aspect',
    'CTRL+SUPER+C': 'Capture menu',
    'CTRL+SUPER+COMMA': 'Control notifications with the keyboard',
    'CTRL+SUPER+D': 'Display',
    'CTRL+SUPER+DELETE': 'Toggle laptop display',
    'CTRL+SUPER+E': 'Emojis',
    'CTRL+SUPER+F': 'Tiled full screen',
    'CTRL+SUPER+H': 'Hardware menu',
    'CTRL+SUPER+I': 'Toggle locking on idle',
    'CTRL+SUPER+K': 'Herdr keybindings',
    'CTRL+SUPER+L': 'Lock system',
    'CTRL+SUPER+LEFT': 'Move grouped window focus left',
    'CTRL+SUPER+N': 'Network',
    'CTRL+SUPER+O': 'Toggle menu',
    'CTRL+SUPER+P': 'Power',
    'CTRL+SUPER+PERIOD': 'Transcode',
    'CTRL+SUPER+PRINT': 'Extract text (OCR) from screenshot',
    'CTRL+SUPER+R': 'Set reminder',
    'CTRL+SUPER+RETURN': 'Herdr',
    'CTRL+SUPER+RIGHT': 'Move grouped window focus right',
    'CTRL+SUPER+S': 'Share',
    'CTRL+SUPER+T': 'Theme menu',
    'CTRL+SUPER+V': 'Clipboard manager',
    'CTRL+SUPER+W': 'Background switcher',
    'CTRL+SUPER+X': 'Agents',
    'CTRL+SUPER+Z': 'Zoom in',
    'SHIFT+XF86AudioMute': 'Switch audio output',
    'SHIFT+XF86AudioPlay': 'Switch media source',
    'SHIFT+XF86MonBrightnessDown': 'Brightness minimum',
    'SHIFT+XF86MonBrightnessUp': 'Brightness maximum',
    'SHIFT+SUPER+1': 'Move window to workspace 1',
    'SHIFT+SUPER+2': 'Move window to workspace 2',
    'SHIFT+SUPER+3': 'Move window to workspace 3',
    'SHIFT+SUPER+4': 'Move window to workspace 4',
    'SHIFT+SUPER+A': 'ChatGPT',
    'SHIFT+SUPER+BACKSPACE': 'Toggle window gaps',
    'SHIFT+SUPER+COMMA': 'Dismiss all notifications',
    'SHIFT+SUPER+D': 'Docker',
    'SHIFT+SUPER+DOWN': 'Swap window down',
    'SHIFT+SUPER+F': 'File manager',
    'SHIFT+SUPER+G': 'Signal',
    'SHIFT+SUPER+GRAVE': 'Move window to Quake console',
    'SHIFT+SUPER+LEFT': 'Swap window to the left',
    'SHIFT+SUPER+M': 'Music',
    'SHIFT+SUPER+N': 'Editor',
    'SHIFT+SUPER+O': 'Obsidian',
    'SHIFT+SUPER+Q': 'Calculator',
    'SHIFT+SUPER+RETURN': 'Browser',
    'SHIFT+SUPER+RIGHT': 'Swap window to the right',
    'SHIFT+SUPER+SLASH': 'Passwords',
    'SHIFT+SUPER+SPACE': 'Toggle top bar',
    'SHIFT+SUPER+T': 'Activity',
    'SHIFT+SUPER+UP': 'Swap window up',
    'SHIFT+SUPER+W': 'Omawrite',
    'SUPER+1': 'Switch to workspace 1',
    'SUPER+2': 'Switch to workspace 2',
    'SUPER+3': 'Switch to workspace 3',
    'SUPER+4': 'Switch to workspace 4',
    'SUPER+A': 'Select all',
    'SUPER+BACKSPACE': 'Toggle transparency on a window',
    'SUPER+C': 'Universal copy',
    'SUPER+COMMA': 'Dismiss, invoke, or focus last notification',
    'SUPER+DOWN': 'Focus on below window',
    'SUPER+EQUAL': 'Shrink window left',
    'SUPER+ESCAPE': 'System menu',
    'SUPER+F': 'Full screen',
    'SUPER+G': 'Toggle window grouping',
    'SUPER+GRAVE': 'Toggle Quake console',
    'SUPER+HOME': 'Restore window width',
    'SUPER+J': 'Toggle window split',
    'SUPER+K': 'Keybindings',
    'SUPER+L': 'Cycle workspace layout',
    'SUPER+LEFT': 'Focus on left window',
    'SUPER+M': 'Minimize window to the dock',
    'SUPER+MINUS': 'Expand window left',
    'SUPER+O': 'Pop window out (float & pin)',
    'SUPER+PRINT': 'Color picker',
    'SUPER+RETURN': 'Terminal',
    'SUPER+RIGHT': 'Focus on right window',
    'SUPER+S': 'Toggle scratchpad',
    'SUPER+SLASH': 'Monitor scaling up',
    'SUPER+SPACE': 'Omarchy menu',
    'SUPER+T': 'Toggle window floating/tiling',
    'SUPER+TAB': 'Next workspace',
    'SUPER+UP': 'Focus on above window',
    'SUPER+V': 'Universal paste',
    'SUPER+W': 'Close window',
    'SUPER+X': 'Universal cut',
    'SUPER+mouse:272': 'Move window',
    'SUPER+mouse:273': 'Resize window',
    'SUPER+mouse_down': 'Scroll active workspace forward',
    'SUPER+mouse_up': 'Scroll active workspace backward',
}


def _stock_key(mods, key):
    return "+".join(sorted(mods) + [key])


def taught_keys(tip, binds):
    """Every live (mods, KEY) a tip teaches: its headline, then the keys its
    sentence spells out. The manual abbreviates -- "Alt + K for tmux" under a
    Super + K heading means Super + Alt + K -- so a mention that isn't bound
    as written is tried with the heading's modifiers. Outside HYPR_TOPICS
    only a mention with Super in it can be the compositor's."""
    if tip[0] == "grammar":
        return []
    scoped = tip[0] in HYPR_TOPICS
    parsed = parse_keys(tip[2]) if scoped else None
    mods = parsed[0] if parsed else frozenset()
    found = [(mods, k) for k in parsed[1]] if parsed else []
    for m in MENTION.findall(tip[3]):
        mention = parse_keys(m)
        if not mention:             # "Super + Ctrl and a letter" names no key
            continue
        mm, mk = mention
        if not parsed and "SUPER" not in mm:
            continue
        found += [(mm if (mm, k) in binds else mm | mods, k) for k in mk]
    return [k for k in found if k in binds]


def changed_tips(tips, binds):
    """{tip id: reason} for every tip that teaches a key which is bound here
    but does something other than what the tip was written against: moved by
    an Omarchy release, or by the user in a file own_bind_tips never reads.

    A label is only evidence when labels here are Omarchy's. If most of them
    differ they have been translated or reworded wholesale, and that says
    nothing about any one key, so nothing is withheld."""
    def moved(k):
        was, now = STOCK.get(_stock_key(*k)), binds[k]
        return bool(was and now and was != now)
    taught = {tip_id(t): (t, taught_keys(t, binds)) for t in tips if t[0] != "yours"}
    every = {k for _, ks in taught.values() for k in ks if _stock_key(*k) in STOCK}
    if len([k for k in every if moved(k)]) * 2 > len(every):
        return {}
    out = {}
    for tid, (t, ks) in taught.items():
        hit = [k for k in ks if moved(k)]
        # As in _missing: one odd workspace key doesn't sink a compound.
        if hit and (len(ks) < 4 or len(hit) * 2 >= len(ks)):
            out[tid] = "%s: %s now does %r" % (t[2], _stock_key(*hit[0]), binds[hit[0]])
    return out


def verify_tips(tips, binds):
    """{tip id: reason} for every tip whose keys aren't bound here, or are
    bound to something else."""
    out = {}
    for t in tips:
        if t[0] not in HYPR_TOPICS:
            continue
        parsed = parse_keys(t[2])
        if parsed is None:
            continue
        mods, keys = parsed
        gone = _missing(binds, mods, keys)
        if gone:
            out[tip_id(t)] = "%s: %s not bound" % (t[2], ", ".join(gone))
            continue
        # Bindings the sentence itself teaches. The manual abbreviates —
        # "Alt + K for tmux" under a Super + K heading means Super + Alt + K
        # — so a mention gets the heading's modifiers before it counts as gone.
        for m in MENTION.findall(t[3]):
            mention = parse_keys(m)
            if not mention:             # "Super + Ctrl and a letter" names no key
                continue
            mm, mk = mention
            if _missing(binds, mm, mk) and _missing(binds, mm | mods, mk):
                out[tip_id(t)] = "%s: mentions %s, not bound" % (t[2], m)
                break
    for tid, why in changed_tips(tips, binds).items():
        out.setdefault(tid, why)
    return out


def refresh_suppressed(tips):
    binds = live_binds()
    if binds is None:
        if not refresh_suppressed.blind:
            debug("suppression: hyprctl binds unavailable, keeping %d withheld",
                  len(suppressed))
        refresh_suppressed.blind = True
        suppressed.update(rebound)  # can't see the compositor: change nothing
        suppressed.update(absent)   # else; neither of these needs it
        return
    refresh_suppressed.blind = False
    fresh = verify_tips(tips, binds)
    fresh.update(rebound)
    fresh.update(absent)
    if DEBUG and fresh != suppressed:
        debug("suppression: %d of %d tips withheld against %d live binds",
              len(fresh), len(tips), len(binds))
        for k in sorted(set(fresh) - set(suppressed)):
            debug("suppression: + %s", fresh[k])
        for k in sorted(set(suppressed) - set(fresh)):
            debug("suppression: - %s (bound again)", k)
    suppressed.clear()
    suppressed.update(fresh)


refresh_suppressed.blind = False    # last poll couldn't see the compositor


def cmd_verify_report(tips):
    binds = live_binds()
    if binds is None:
        print("hyprctl binds unavailable — nothing would be suppressed.")
        return 0
    scoped = [t for t in tips if t[0] in HYPR_TOPICS and parse_keys(t[2])]
    gone = verify_tips(tips, binds)
    gone.update(rebound)
    gone.update(absent)
    for t in tips:
        if tip_id(t) in gone:
            print("  %-13s %s" % (t[0], gone[tip_id(t)]))
    unbound = len(set(gone) - set(rebound) - set(absent))
    print("\n%d live key combos; %d of %d Hyprland-scope tips unbound or changed here; "
          "%d rebound in your bindings.lua; %d need software that isn't installed; "
          "%d other tips never checked."
          % (len(binds), unbound, len(scoped), len(rebound), len(absent),
             len(tips) - len(scoped)))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Yoru, a Clippy for Omarchy.")
    p.add_argument("--scale", type=int, default=None,
                   help="screen pixels per sprite pixel, for every character "
                        "(default 2)")
    p.add_argument("--corner", default="br", choices=["br", "bl", "tr", "tl"],
                   help="where he parks on first run (default bottom right)")
    p.add_argument("--margin", type=int, default=24,
                   help="gap from the side of the screen; the bottom is the ground, so "
                        "the bottom corners have none (the top corners keep it, below the bar)")
    p.add_argument("--interval", type=float, default=900,
                   help="average seconds between utterances, tips and remarks "
                        "alike, once the first-hour tips are done (default 900; "
                        "300 until then; doubles per pass through the corpus)")
    p.add_argument("--roam", type=float, default=180,
                   help="average seconds between short walks (default 180)")
    p.add_argument("--idle", type=float, default=300,
                   help="seconds of no mouse or window activity before he "
                        "assumes you're away and stops spending tips (0 = off)")
    p.add_argument("--cooldown", type=float, default=90,
                   help="minimum quiet seconds before a contextual tip")
    p.add_argument("--topics", default="", help="comma-separated topics to limit him to")
    p.add_argument("--no-theme", action="store_true",
                   help="keep the built-in palette instead of following the theme")
    p.add_argument("--no-context", action="store_true",
                   help="ignore the focused window entirely")
    p.add_argument("--no-own", action="store_true",
                   help="don't make tips from your own ~/.config/hypr/bindings.lua")
    p.add_argument("--no-packages", action="store_true",
                   help="teach software whether or not pacman says it's installed")
    p.add_argument("--no-basics", action="store_true",
                   help="no teaching order; every tip equally likely from the start")
    p.add_argument("--quiet", action="store_true",
                   help="no ambient tips; only when asked or on context")
    p.add_argument("--still", action="store_true",
                   help="never walk, graze, roar or reach for the coffee; "
                        "he only blinks and talks")
    p.add_argument("--sprite", choices=sorted(SPRITES),
                   help="which character: yoru (the deer, default) or dane; "
                        "remembered, so it survives a restart")
    p.add_argument("--swap", action="store_true",
                   help="swap the running instance's character (SIGUSR2) and exit")
    p.add_argument("--version", action="version", version="yoru " + VERSION)
    p.add_argument("--start-hidden", action="store_true",
                   help="begin off screen; SIGUSR1 toggles him")
    p.add_argument("--monitor", metavar="NAME",
                   help="connector to live on, e.g. DP-1 (default: the focused "
                        "one when he starts)")
    p.add_argument("--layer", default="overlay",
                   choices=["background", "bottom", "top", "overlay"])
    p.add_argument("--ask", metavar="QUERY", help="search his knowledge and exit")
    p.add_argument("--list", action="store_true", help="print everything he knows and exit")
    p.add_argument("--verify-report", action="store_true",
                   help="show which tips this machine's bindings rule out, and exit")
    p.add_argument("--forget-known", action="store_true",
                   help="bring back tips you retired in 1.1.0 or earlier")
    p.add_argument("--debug", action="store_true",
                   help="log every decision to stderr, for bug reports")
    opts = p.parse_args(argv)

    global DEBUG
    DEBUG = opts.debug

    load_user_tips()
    if not opts.no_own:
        load_own_binds()
    topics = {t.strip() for t in opts.topics.split(",") if t.strip()}

    if opts.forget_known:
        save_json(KNOWN, [])
        print("Retired tips restored.")
        return 0
    if opts.swap:
        return cmd_swap()
    opts.sprite = sprite_choice(opts.sprite)
    if opts.ask:
        return cmd_ask(opts.ask)
    if opts.list:
        cmd_list(topics)
        return 0

    tips = [t for t in KNOWLEDGE if not topics or t[0] in topics]
    if not tips:
        print("No tips match --topics %s" % opts.topics, file=sys.stderr)
        return 1
    if not opts.no_packages:
        load_packages()
    if opts.verify_report:
        return cmd_verify_report(tips)

    refresh_suppressed(tips)
    return run(opts, tips)


# ------------------------------------------------------------------- gui -----
def _load_gtk():
    """Imported lazily so --ask and --list work on a machine without GTK.

    Order matters here. gtk4-layer-shell has to be linked before
    libwayland-client, which means loading the shared object with ctypes
    *before* gi pulls in Gtk — upstream's own Python example does exactly
    this, and skipping it is the classic way to get a layer-shell app that
    builds fine and then refuses to map its surface.
    """
    from ctypes import CDLL

    layer_lib = None
    for soname in ("libgtk4-layer-shell.so.0", "libgtk4-layer-shell.so"):
        try:
            layer_lib = CDLL(soname)
            break
        except OSError:
            continue

    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, GLib, Gdk, Pango, PangoCairo
    import cairo

    # PyGObject needs pycairo's foreign-type integration to hand a Cairo
    # context to Pango. Without it the first speech bubble dies with an
    # unhelpful KeyError, so fail loudly and usefully right here instead.
    try:
        gi.require_foreign("cairo")
    except Exception:
        sys.exit("yoru: PyGObject is missing its cairo integration.\n"
                 "  sudo pacman -S --needed python-cairo python-gobject")

    LayerShell = None
    if layer_lib is not None:
        try:
            gi.require_version("Gtk4LayerShell", "1.0")
            from gi.repository import Gtk4LayerShell as _LS
            LayerShell = _LS
        except (ValueError, ImportError):
            LayerShell = None

    # GLib.unix_signal_add now lives in the GLibUnix namespace and PyGObject
    # warns on the old spelling. Older PyGObject has no GLibUnix typelib at
    # all, so the old call stays as the fallback rather than being swapped.
    GLibUnix = None
    try:
        gi.require_version("GLibUnix", "2.0")
        from gi.repository import GLibUnix as _GU
        if hasattr(_GU, "signal_add"):
            GLibUnix = _GU
    except (ValueError, ImportError):
        pass

    globals().update(Gtk=Gtk, GLib=GLib, Gdk=Gdk, Pango=Pango,
                     PangoCairo=PangoCairo, cairo=cairo, LayerShell=LayerShell,
                     GLibUnix=GLibUnix)


def resolve_monitor(name, monitors):
    """The monitor object whose connector is `name`, or None with a warning
    naming what is connected. None means "let the compositor choose", which
    is exactly what no --monitor does; nothing here may exit."""
    for connector, monitor in monitors:
        if connector == name:
            return monitor
    print("yoru: no monitor called %r; using the focused one. Connected: %s"
          % (name, ", ".join(c for c, _ in monitors) or "none"), file=sys.stderr)
    return None


def sprite_pixels(pet, ch):
    """One character's pixels for this frame -- the one he is, or the one
    he is turning into. A character is only ever handed a view of its own:
    mid-swap the Pet is still holding the other one's, and the deer's is
    "side", which is not a state a laptop has."""
    extra = {}
    view = ch.own_view(pet.view)
    if view:
        extra["view"] = view
    return ch.pixels(pet.frame(), pet.blink > 0, pet.pose,
                     1 if pet.ear > 0 else 0, pet.tail_frame(),
                     pet.gait(), pet.chew, pet.doze, pet.settle_at, **extra)


def paint_sprite(cr, pet, ch, oy, pts, ox=0.0):
    px = pet.px_of(ch)
    flip = pet.dir < 0 and ch.mirrors        # a character that doesn't mirror ignores the facing

    def sx(x):
        return pet.x + ox + ((ch.w - 1 - x) if flip else x) * px

    cr.set_source_rgba(*OUTLINE, 0.85)
    for x, y, _ in pts:
        cr.rectangle(sx(x) - 1, oy + y * px - 1, px + 2, px + 2)
    cr.fill()
    for x, y, col in pts:
        cr.set_source_rgb(*col)
        cr.rectangle(sx(x), oy + y * px, px, px)
        cr.fill()


def draw_sprite(cr, pet, oy):
    """One character, or -- for as long as a swap lasts -- both of them (see
    the swap)."""
    ch = pet.character
    if pet.morph is None:
        paint_sprite(cr, pet, ch, oy, sprite_pixels(pet, ch))
        return
    px = pet.px
    ground = oy + pet.h
    pts = [(x, up, c) for (x, up), (c, _) in morph_points(pet).items()]

    cr.set_source_rgba(*OUTLINE, 0.85)
    for x, up, _ in pts:
        cr.rectangle(pet.x + x * px - 1, ground - (up + 1) * px - 1, px + 2, px + 2)
    cr.fill()
    for x, up, c in pts:
        cr.set_source_rgb(*c)
        cr.rectangle(pet.x + x * px, ground - (up + 1) * px, px, px)
        cr.fill()


def morph_points(pet):
    """This frame of the swap, on a grid that starts at his left edge and at
    the ground. Both are drawn at his pixel size, which they share."""
    def onto(ch, view, along):
        flip = pet.dir < 0 and ch.mirrors
        extra = {"view": view} if view else {}
        body = ch.pixels(0, False, "stand", **extra)

        def spot(x, y):
            return ((ch.w - 1 - x) if flip else x) + along, ch.h - 1 - y
        return {spot(x, y): c for x, y, c in body}, [spot(x, y) for x, y in ch.eyes()]

    ch, into = pet.character, pet.morph
    him, his_eyes = onto(ch, ch.views[-1] if ch.views else None, 0)
    other, other_eyes = onto(into, into.own_view("closed") if into.views else None,
                             int(round(pet.morph_shift() / pet.px)))
    return spirit_frame(him, his_eyes, other, other_eyes, pet.morph_progress())


def draw_bubble(cr, pet, oy, width):
    esc = GLib.markup_escape_text
    markup = ('<span foreground="%s">%s</span>\n%s'
              % (ACCENT_HEX, esc(pet.head or pet.character.label), esc(pet.text)))

    layout = PangoCairo.create_layout(cr)
    layout.set_font_description(Pango.FontDescription("monospace 10"))
    layout.set_width(int(360 * Pango.SCALE))
    layout.set_wrap(Pango.WrapMode.WORD_CHAR)
    layout.set_spacing(int(3 * Pango.SCALE))
    layout.set_markup(markup)
    tw, th = layout.get_pixel_size()

    pad = 11
    bw, bh = tw + pad * 2, th + pad * 2
    bx = max(8, min(pet.x + pet.w / 2 - bw / 2, width - bw - 8))
    above = oy - bh - 14 >= 8
    by = (oy - bh - 14) if above else (oy + pet.h + 14)

    cr.set_source_rgba(0, 0, 0, 0.45)
    cr.rectangle(bx + 4, by + 4, bw, bh)
    cr.fill()

    cr.set_source_rgb(*BUBBLE_BG)
    cr.rectangle(bx, by, bw, bh)
    cr.fill_preserve()
    cr.set_source_rgb(*PAL["b"])
    cr.set_line_width(2)
    cr.stroke()

    tail = max(bx + 14, min(pet.x + pet.w / 2, bx + bw - 14))
    ty, tip = (by + bh - 1, by + bh + 9) if above else (by + 1, by - 9)
    cr.set_source_rgb(*BUBBLE_BG)
    cr.move_to(tail - 7, ty)
    cr.line_to(tail + 7, ty)
    cr.line_to(tail, tip)
    cr.close_path()
    cr.fill()
    cr.set_source_rgb(*PAL["b"])
    cr.move_to(tail - 7, ty)
    cr.line_to(tail, tip)
    cr.line_to(tail + 7, ty)
    cr.stroke()

    cr.set_source_rgb(*PAL["b"])
    cr.move_to(bx + pad, by + pad)
    PangoCairo.show_layout(cr, layout)


def build_app(opts, tips):
    class Yoru(Gtk.Application):
        def __init__(self):
            super().__init__(application_id="dev.local.yoru")
            self.opts = opts
            days = omarchy_days()
            opts.settled = knows_basics(tips, days)
            debug("reader: %s days with Omarchy, %s",
                  "unknown" if days is None else "%d" % days,
                  "knows the basics" if opts.settled else "new")
            self.pet = Pet(opts, tips)
            self.last = GLib.get_monotonic_time() / 1e6
            self.ctx_cls = None
            self.ctx_offers = {}
            self.ctx_day = datetime.date.today()
            self.last_cursor = None
            self.ctx_full = (None, None)
            self._grab = (0.0, 0.0)
            self._sources = {}          # name -> GLib source id, while running
            self._key = None            # last frame drawn
            self._palette = 0           # bumps on every theme repaint

        # -- setup -------------------------------------------------------
        def do_activate(self):
            # A second `yoru` while one runs is forwarded here by GTK's
            # single-instance machinery. Without this it opened a second
            # window in the running process: two deer, one Pet.
            if getattr(self, "win", None) is not None:
                debug("activate: already running, ignoring a second launch")
                return
            win = Gtk.ApplicationWindow(application=self)
            win.set_decorated(False)
            win.add_css_class("yoru")

            css = Gtk.CssProvider()
            css.load_from_data(b"window.yoru, window.yoru > * "
                               b"{ background: transparent; }")
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(), css,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

            if LayerShell is None:
                print("yoru: gtk4-layer-shell unavailable — falling back to a\n"
                      "normal window, which Hyprland will tile. Install it with:\n"
                      "  sudo pacman -S --needed gtk4-layer-shell",
                      file=sys.stderr)
                win.set_default_size(900, 400)
            else:
                LayerShell.init_for_window(win)
                LayerShell.set_namespace(win, "yoru")
                LayerShell.set_layer(win, {
                    "background": LayerShell.Layer.BACKGROUND,
                    "bottom": LayerShell.Layer.BOTTOM,
                    "top": LayerShell.Layer.TOP,
                    "overlay": LayerShell.Layer.OVERLAY,
                }[opts.layer])
                for edge in (LayerShell.Edge.LEFT, LayerShell.Edge.RIGHT,
                             LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM):
                    LayerShell.set_anchor(win, edge, True)
                LayerShell.set_exclusive_zone(win, 0)
                LayerShell.set_keyboard_mode(win, LayerShell.KeyboardMode.NONE)
                # A layer surface lives on one output, and without a choice
                # the compositor uses the one with keyboard focus when he
                # maps. --monitor pins it — when that output is here. It
                # must never stop him starting: the flag lives in
                # autostart.lua, and a laptop boots undocked.
                if opts.monitor:
                    monitors = Gdk.Display.get_default().get_monitors()
                    chosen = resolve_monitor(opts.monitor, [
                        (monitors.get_item(i).get_connector(), monitors.get_item(i))
                        for i in range(monitors.get_n_items())])
                    if chosen is not None:
                        LayerShell.set_monitor(win, chosen)
                        debug("monitor: pinned to %s", opts.monitor)

            area = Gtk.DrawingArea()
            area.set_draw_func(self.on_draw)
            win.set_child(area)

            click = Gtk.GestureClick()
            click.set_button(0)
            click.connect("pressed", self.on_click)
            area.add_controller(click)

            drag = Gtk.GestureDrag()
            drag.connect("drag-begin", self.on_drag_begin)
            drag.connect("drag-update", self.on_drag_update)
            drag.connect("drag-end", self.on_drag_end)
            area.add_controller(drag)

            self.win, self.area = win, area
            self._tapped = self._twoed = -1.0
            self._taps = []
            # --no-theme means the built-in palette and no look at the theme
            # files at all, at start or later.
            self._theme_stamp = None
            if not opts.no_theme:
                themed = apply_theme()
                if DEBUG:
                    debug("theme: %s at start (%s)", _theme_label(),
                          "applied" if themed else "unreadable, built-in palette")
                self._theme_stamp = theme_stamp()
            # The surface exists from realize, before its first commit, and
            # that is where the input region has to start: a layer surface
            # anchored to all four edges takes the whole monitor's input by
            # default, and --start-hidden never ticks to replace it. That
            # was every click on the desktop gone to a deer nobody could see.
            # Every size change re-applies it too, so a monitor coming or
            # going cannot hand the default back.
            win.connect("realize", self.on_realize)
            win.present()
            if read_state().get("introduced") != GESTURES:
                GLib.timeout_add_seconds(4, self.intro)
            _on_visibility.append(self.set_visible)
            _on_swap.append(self.pet.request_swap)
            if visible:
                self.start()

        # -- scheduling --------------------------------------------------
        # Every recurring job is a source in self._sources, so hiding him
        # can stop all of it and showing him can start it again. The
        # polls reschedule themselves each time with an interval chosen
        # from what the machine is doing: 2s and 4s with someone there,
        # 30s when presence says they're away or he's snoozed. The first
        # poll that sees activity handles it in the same call, so the
        # window that woke you up still gets its tip.
        def start(self):
            self._running = True
            self.last = GLib.get_monotonic_time() / 1e6
            self._key = None
            self._sources["tick"] = GLib.timeout_add(33, self.tick)
            if not opts.no_theme:
                self._schedule("theme", self.poll_theme, 4)
            # The binding re-check is its own source: it has nothing to do
            # with themes, and must not vanish with --no-theme.
            self._schedule("binds", self.poll_binds, 4)
            if not opts.no_context:
                self.poll_context()     # now, so a window you're in gets its
                                        # tip; it schedules the next itself

        def stop(self):
            self._running = False
            for src in self._sources.values():
                GLib.source_remove(src)
            self._sources.clear()

        def _schedule(self, name, fn, seconds):
            self._sources[name] = GLib.timeout_add_seconds(seconds, fn)

        def _reschedule(self, name, fn, busy_seconds, now):
            """Return False from the caller after this: the old source is
            done, a new one is queued at the interval that fits."""
            self._sources.pop(name, None)
            if not getattr(self, "_running", False):
                return False            # stopped while we ran
            quiet = not self.pet.present(now) or self.pet.snoozing(now)
            self._schedule(name, fn, 30 if quiet else busy_seconds)
            return False

        def set_visible(self, shown):
            """SIGUSR1. Hidden means no stepping and no polling at all — he
            is invisible and untouchable, so nothing he'd do could show.
            The Pet keeps its state untouched; showing him resumes it."""
            if shown:
                self.start()
            else:
                self.stop()
            self.sync_input_region()
            self.area.queue_draw()

        # -- input region ------------------------------------------------
        # One rule, in one place, for every path that touches it: the region
        # is his bounds while he is drawn, and empty otherwise -- hidden,
        # however he got there, or not yet placed on the canvas. A surface
        # of his never takes a click where nothing of him is.
        def input_rect(self):
            if not visible or not self.pet.placed:
                return None
            return self.pet.bounds()

        def sync_input_region(self, *_):
            surface = self.win.get_surface()
            if surface is None:
                return
            rect = self.input_rect()
            surface.set_input_region(cairo.Region() if rect is None else
                                     cairo.Region(cairo.RectangleInt(*rect)))

        def on_realize(self, win):
            self.sync_input_region()
            win.get_surface().connect("layout", self.sync_input_region)

        # -- input -------------------------------------------------------
        def on_click(self, gesture, n_press, x, y):
            now = GLib.get_monotonic_time() / 1e6
            button = gesture.get_current_button()
            pet = self.pet
            if button in (2, 3):
                self.on_two(now)

        # One finger asks for more of him, two fingers for less. Most of the
        # people who run this are on a touchpad, where a tap is a left click,
        # a two-finger tap is a right click (Omarchy's default), and three
        # fingers belong to Omarchy's own gestures -- so nothing needs three.
        # Each gesture means one thing whatever is on screen, and one tap
        # undoes either, so a stray touch costs nothing. There was an "I know
        # this one" that retired a tip for good; he keeps track by himself.
        def on_tap(self, now):
            """One finger, or a left click that didn't drag."""
            pet = self.pet
            if pet.snoozing(now):
                return self.wake(now)
            if now - self._tapped < 0.35:                     # a double tap is one tap
                return
            self._tapped = now
            self._taps = [t for t in self._taps if now - t < 12] + [now]
            if len(self._taps) >= 5:                          # now he's just being poked
                self._taps = []
                pet.current = None
                pet.say(None, pet.pokes.next(pet.character.name), 3.0, now)
                pet.request_roar()
                return
            head, text = pet.next_ambient(why="asked")
            pet.say(head, text, 9.0, now)

        def on_two(self, now):
            """Two fingers, or any other mouse button: an hour of quiet."""
            if now - self._twoed < 0.35:
                return
            self._twoed = now
            if self.pet.snoozing(now):
                self.wake(now)
            else:
                self.snooze(now)

        def snooze(self, now):
            self.pet.snooze_until = now + 3600
            debug("snooze: on for 3600s")
            self.pet.say(None, "Quiet for an hour. Tap me to undo.", 3.0, now)

        def wake(self, now):
            self.pet.snooze_until = 0.0
            self._tapped = self._twoed = now
            debug("snooze: off")
            self.pet.say(None, "Back. What did I miss?", 3.0, now)

        def on_drag_begin(self, gesture, x, y):
            self.pet.mode = "drag"
            self._grab = (self.pet.x, self.pet.y)

        def on_drag_update(self, gesture, dx, dy):
            pet = self.pet
            if pet.mode != "drag":
                return
            w, h = self.area.get_width(), self.area.get_height()
            pet.x = max(4, min(self._grab[0] + dx, w - pet.w - 4))
            pet.y = max(4, min(self._grab[1] + dy, h - pet.h))

        def on_drag_end(self, gesture, dx, dy):
            pet = self.pet
            if pet.mode != "drag":
                return
            if abs(dx) < 3 and abs(dy) < 3:                   # a poke, not a drag
                pet.mode = "home"
                self.on_tap(GLib.get_monotonic_time() / 1e6)
                return
            pet.home_x, pet.home_y = pet.x, pet.y
            pet.mode = "home"
            pet.next_roam = random.uniform(pet.roam * 0.7, pet.roam * 1.6)
            pet.face_open(self.area.get_width())
            state = read_state()
            state.update(x=round(pet.home_x), y=round(pet.home_y), h=round(pet.h))
            debug("moved: home is now (%d, %d), saved", state["x"], state["y"])
            save_json(STATE, state)

        def poll_theme(self):
            """Repaint when the Omarchy theme changes, silently."""
            stamp = theme_stamp()
            if stamp != self._theme_stamp:
                self._theme_stamp = stamp
                themed = apply_theme()
                self._palette += 1
                if DEBUG:
                    debug("theme: reloaded %s (%s)", _theme_label(),
                          "applied" if themed else "unreadable, palette kept")
            return self._reschedule("theme", self.poll_theme, 4,
                                    GLib.get_monotonic_time() / 1e6)

        def poll_binds(self):
            """Re-read hyprctl binds, so a rebind lands without a restart."""
            refresh_suppressed(self.pet.tips)
            return self._reschedule("binds", self.poll_binds, 4,
                                    GLib.get_monotonic_time() / 1e6)

        # -- context -----------------------------------------------------
        def poll_context(self):
            pet, now = self.pet, GLib.get_monotonic_time() / 1e6

            # The per-app cap is a daily allowance, not a per-process one.
            # He lives for weeks at a time; without this, contextual tips
            # would go silent after the first day of uptime.
            today = datetime.date.today()
            if today != self.ctx_day:
                self.ctx_day = today
                self.ctx_offers.clear()

            cls, full = active_window()
            cursor = cursor_pos()

            # No hyprctl at all means no presence signal, and a pet that
            # would sulk forever. Fall back to assuming someone is there.
            if cursor is None and not cls:
                pet.saw_activity(now)
            else:
                moved = cursor is not None and cursor != self.last_cursor
                changed = bool(cls) and (cls, full) != self.ctx_full
                if moved or changed:
                    pet.saw_activity(now)
            self.last_cursor = cursor
            self.ctx_full = (cls, full)

            if not cls or cls == self.ctx_cls:
                return self._reschedule("context", self.poll_context, 2, now)
            self.ctx_cls = cls
            held = ("snoozing" if pet.snoozing(now)
                    else "away" if not pet.present(now)
                    else "hidden" if not visible
                    else "cooldown, %.0fs left" % (opts.cooldown - (now - pet.last_spoke))
                    if now - pet.last_spoke < opts.cooldown
                    else "daily cap" if self.ctx_offers.get(cls, 0) >= 2
                    else None)
            if held:
                debug("context %r: held (%s)", cls, held)
                return self._reschedule("context", self.poll_context, 2, now)
            tip = pet.pick(cls=cls, context=full, why="contextual")
            if tip:
                pet.say_tip(tip, 9.0, now)
                self.ctx_offers[cls] = self.ctx_offers.get(cls, 0) + 1
            return self._reschedule("context", self.poll_context, 2, now)

        def intro(self):
            """Say hello once, and once more when what a tap does has changed —
            tapping him is his best feature and nothing else advertises it."""
            if not visible:
                return True     # try again once he is on screen
            now = GLib.get_monotonic_time() / 1e6
            self.pet.saw_activity(now)
            debug("intro: first run, saying hello")
            self.pet.say(self.pet.character.label,
                         "I know the Omarchy manual. Tap me for a tip. Two "
                         "fingers, or a right click, and I'm quiet for an hour. "
                         "Drag to move me.",
                         14.0, now)
            state = read_state()
            state["introduced"] = GESTURES
            save_json(STATE, state)
            return False

        # -- loop --------------------------------------------------------
        def tick(self):
            now = GLib.get_monotonic_time() / 1e6
            dt = min(now - self.last, 0.05)
            self.last = now
            self.pet.step(dt, now,
                          self.area.get_width() or 1920,
                          self.area.get_height() or 1080)
            key = self.pet.render_key() + (self._palette,)
            if key == self._key:
                return True             # same pixels as last frame; no draw
            if (self._key is None or key[:2] != self._key[:2]
                    or key[-1] != self._key[-1]):     # moved, or a new canvas
                # The input region follows him, and nothing else.
                self.sync_input_region()
            self._key = key
            self.area.queue_draw()
            return True

        def on_draw(self, area, cr, width, height):
            cr.set_operator(cairo.OPERATOR_SOURCE)
            cr.set_source_rgba(0, 0, 0, 0)
            cr.paint()
            if not visible:
                return
            cr.set_operator(cairo.OPERATOR_OVER)
            cr.set_antialias(cairo.ANTIALIAS_NONE)

            if not self.pet.placed:
                self.pet.place(width, height)
                self.sync_input_region()
            draw_sprite(cr, self.pet, self.pet.y)
            if self.pet.text:
                cr.set_antialias(cairo.ANTIALIAS_DEFAULT)
                draw_bubble(cr, self.pet, self.pet.y, width)

    return Yoru()


def run(opts, tips):
    global visible
    visible = not opts.start_hidden
    _load_gtk()
    if DEBUG:
        st = read_state()
        debug("start: yoru %s | python %s | gtk %d.%d.%d | layer-shell %s | "
              "hyprctl %s | signals via %s",
              " ".join(sys.argv[1:]), sys.version.split()[0],
              Gtk.get_major_version(), Gtk.get_minor_version(),
              Gtk.get_micro_version(),
              "yes" if LayerShell else "no",
              "yes" if shutil.which("hyprctl") else "no",
              "GLibUnix" if GLibUnix else "GLib (deprecated)")
        debug("start: %d tips | %d seen, %d retired, %d shown, %d passes | "
              "introduced %s | home %s | %s | as %s", len(tips), len(load_seen()),
              len(load_known()), st.get("shown", 0), st.get("passes", 0),
              bool(st.get("introduced")),
              load_home() or "default %s" % opts.corner, CONFIG, opts.sprite)
    # Dispatched from the main loop, not from inside the signal handler, so
    # the flip can never land in the middle of a frame.
    add = GLibUnix.signal_add if GLibUnix else GLib.unix_signal_add
    add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, toggle_visible)
    add(GLib.PRIORITY_DEFAULT, signal.SIGUSR2, request_swap)
    return build_app(opts, tips).run([])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
    except KeyboardInterrupt:
        os._exit(0)
