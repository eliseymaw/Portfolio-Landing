# Before the cart

[Play 16:9](https://eliseymaw.github.io/sayeli-portfolio/projects/before-the-cart/) · [Play 9:16](https://eliseymaw.github.io/sayeli-portfolio/projects/before-the-cart/#shorts) · [Wide MP4](Before-the-cart.mp4) · [Vertical MP4](Before-the-cart-Shorts.mp4) · [English captions](captions.srt) · [Voice and transcript](source/voice/)

[![Costco, Before the cart. An illustrated shopping cart in a warehouse aisle.](opening.jpg)](https://eliseymaw.github.io/sayeli-portfolio/projects/before-the-cart/)

A short editorial film about what customers buy before they fill a shopping cart. A membership card turns into a receipt, the fee becomes a sliver of total revenue, and ten cards show how often members renew.

Original script, Blender props, animation, type, edit and score. The narration uses five synthesized takes. This is an independent portfolio study.

## Follow the numbers

Costco's [2026 Form 10-K](https://www.sec.gov/Archives/edgar/data/909832/000090983226000093/cost-20260830.htm) covers the 52 weeks ended August 30, 2026. The income statement gives these figures in millions of US dollars.

| Item | USD millions |
|---|---:|
| Net sales | 297,247 |
| Membership fees | 5,907 |
| Total revenue | 303,154 |

The receipt uses the three reported figures. Dividing fees by revenue gives 1.9485146%, shown as 1.95%. The closing 89.8% is the worldwide membership renewal rate at fiscal year-end. See the filing’s membership section for the trailing measurement window.

## Edit and timing

| In point | Frames from zero | What changes |
|---|---:|---|
| 0.00 s | 0 | A shopping cart and a question |
| 3.24 s | 81 | A membership card answers it |
| 4.44 s | 111 | An itemized receipt reveals the source of the figure |
| 8.04 s | 201 | The rounded fee total fills the frame |
| 10.60 s | 265 | The same fees as a share of revenue |
| 13.16 s | 329 | A separate measure, the renewal rate |

Both films run for 18 seconds at 25 fps. The 1600 × 900 and 1080 × 1920 versions share the same 450-frame timeline and stereo track. Switch formats in the player to compare a moment or jump to a chapter. English captions are supplied in WebVTT and SRT.

The phone edit uses a separate [layout](source/portrait.cjs). The receipt slides sideways into the space above the captions. A mint marker follows each word, using [onsets measured in frames](source/words.json). Each word has a start frame and each group has an exclusive end.

## Rebuild

The [source folder](source/) includes two rendered layers and all five voice clips. The tested mix used Python 3.13, NumPy and SciPy. The renderer uses Node.js 24, @napi-rs/canvas 0.1.100, and FFmpeg with libx264 and AAC. Put FFmpeg on the path or set the FFMPEG environment variable. The original typography uses Impact, Georgia, Consolas and Arial from Windows. Font files are not included.

Run these commands from the source folder. The output files are written there, separate from the published film.

```sh
python -m pip install numpy scipy
npm install --no-save --no-package-lock @napi-rs/canvas@0.1.100
python mix.py
node paper.cjs --preview
node paper.cjs
node paper.cjs --tall --preview
node paper.cjs --tall
```

To regenerate the two Blender layers with the bpy Python module, use `python props.py cart` and `python props.py aisle`. These commands replace the PNGs in the art folder. The [voice notes](source/voice/) describe how to reproduce the five edited takes without a voice model.

For checks in a full portfolio checkout, run `node --test check.test.cjs` from this folder. The tests reuse the [title editor](../title-studio/) to check the caption timeline. Both re-encoded samples kept all 450 frames and the same AAC stream. Rendering, fonts and compression can affect pixel values on a fresh build.
