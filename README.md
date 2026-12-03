# Spider Lily Bloom

### ✨ [Live demo → aanya-11.github.io/spider-lily-bloom](https://aanya-11.github.io/spider-lily-bloom/)

Generative art of two red spider lilies (higanbana) blooming on a black background, with a glowing white butterfly that flies in, circles the flowers, and lands. Sparkles, drifting embers and a soft glow make it dreamy.

[![preview](preview.png)](https://aanya-11.github.io/spider-lily-bloom/)

## Web version (`index.html`)

Pure HTML + Canvas, no libraries and no build step. Open `index.html` in a browser.

- **Tap / click / R / Space**: grow a new random bloom
- **A key or top-right button**: switch between ASCII and painted mode
- **Move the pointer**: the flowers sway

### Host it free with GitHub Pages
1. Push this repo to GitHub.
2. Repo **Settings → Pages**, choose branch `main` and folder `/ (root)`, then Save.
3. Your page goes live at <https://aanya-11.github.io/spider-lily-bloom/>.

## Python versions (`python/`)

| File | What it does | Needs |
|---|---|---|
| `lily_ascii_terminal.py` | Animated ASCII lily blooming in your terminal | Python 3 only |
| `lily_image.py` | Renders the lily as a PNG (and a blooming GIF with `--gif`) | `pip install pillow numpy` |

```bash
python python/lily_ascii_terminal.py            # Ctrl+C to stop; --once, --fps 60
python python/lily_image.py --gif --seed 5      # spider_lily.png + spider_lily_bloom.gif
```

The terminal version needs a 24-bit colour terminal (Windows Terminal, VS Code, iTerm2, GNOME Terminal).

## How it works
Each petal and stamen is a curve whose curl, wobble and length grow as the flower opens (eased with a slight overshoot). Petals are drawn as shaded ribbons, stamens as thin glowing lines with tips. The glow comes from drawing a downscaled copy back over the scene. The ASCII mode samples the canvas in 2×2 sub-pixels per character, so thin lines become `/ \ | _` and filled areas use dense characters.
