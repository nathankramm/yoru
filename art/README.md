# art

The drawings Yoru and The Dane are made of, as PNGs. `yoru.py` never reads
them: `tools/pack-sprites.py` cleans them and packs every frame into it, so it
is still one file to install.

They were made in [Retro Diffusion](https://retrodiffusion.ai), an AI pixel-art
model, over many rounds, then corrected by hand. The corrections are written
down in `tools/pack-sprites.py` rather than painted into the files, so you can
see what was changed and why.

| File | Size of a frame | Frames |
|---|---|---|
| `stag/stand.png` | 48×48 | the standing pose every clip starts from |
| `stag/walk.png`, `trot.png` | 64×80 | 1–8, a loop |
| `stag/graze.png` | 64×80 | 1–5 used |
| `stag/liedown.png` | 64×80 | 1–5 used; getting up is the same in reverse |
| `stag/roar.png` | 64×80 | 1, 2 and 6 used; the others shimmer |
| `dane/work.png`, `closed.png` | 56×48 | laptop open, laptop shut |
| `dane/lidclose.png` | 56×48 | 2, 3, 5, 6, 7, 8 used |
| `dane/coffee.png` | 56×48 | 2–8 used |
| `dane/beard.png` | 56×48 | 1–5 used |
| `dane/snooze.png` | 56×48 | 1–6 used |

To change a drawing, edit the PNG and run `python3 tools/pack-sprites.py`. It
needs Pillow (`python-pillow`).
