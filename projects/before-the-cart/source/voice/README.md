# Aisle narration

Five individual voice clips, in American English. The finished files in `../narration/` are mono WAV, signed PCM16 at 48,000 Hz. Each clip peaks at −6 dBFS. The five clips total 15.774271 seconds before any gaps between files.

## Script and cue sheet

Times are in seconds from the beginning of each file.

| Clip | Duration | Spoken text |
| --- | ---: | --- |
| 01 | 3.169521 | What does Costco sell before you even fill a cart? |
| 02 | 0.859146 | A membership. |
| 03 | 5.988125 | In fiscal twenty twenty-six, membership fees brought in five point nine billion dollars. |
| 04 | 2.310396 | That's less than two percent of revenue. |
| 05 | 3.447083 | The worldwide renewal rate? Almost ninety percent. |

- In 03, the pauses after “six” and “fees” run from about 1.94 to 2.10 and 3.15 to 3.30. “Five” starts near 3.68, “point” near 4.14, “nine” near 4.42 and “billion” near 4.83.
- In 05, the pause after “rate” runs from about 1.67 to 1.91. “Almost” starts near 1.91, “ninety” near 2.35 and “percent” near 2.73.
- The clips have about 15–20 ms of lead-in and 100–125 ms of tail measured at a −47 dBFS RMS threshold. Word cues are listening estimates. Keep the tails to preserve final consonants.

The figures come from Costco's [2026 Form 10-K](https://www.sec.gov/Archives/edgar/data/909832/000090983226000093/cost-20260830.htm). Membership fees were $5.907 billion on total revenue of $303.154 billion, or about 1.95%. The worldwide renewal rate was 89.8%.

## Rebuild from the approved takes

From this directory, run `python -B narrate.py --out verify` for a separate rebuild, or run `python -B narrate.py` to recreate the five files in `../narration/`. Both commands use the selected PCM16 recordings in `takes/` and require Python and NumPy only. Compare the output against `SHA256SUMS`. Tested with Python 3.13.15 and NumPy 2.5.5.

The original 22,050 Hz takes have short fades at their outer edges. The script shortens a verified silence in C3 by 200 ms and adds 15 ms of lead-in to D5. It resamples with a polyphase Kaiser-windowed sinc filter and sets the output peaks before PCM16 conversion.

## New synthesis

Run `python -B narrate.py --synthesize` to create alternative takes and finished WAV files in `rerender/`. The original selections stay intact. The tested synthesis environment also uses piper-tts 1.9.2 and onnxruntime 1.32.0. For optional synthesis, supply matching model and configuration files separately. The voice model is not bundled.

Piper varies its readings between runs. The new takes need a fresh timing check. The edit points measured on C3 and D5 apply only to the selected takes.

## Voice and sources

The synthetic narrator is Piper's single-speaker US English voice `en_US-ljspeech-high`.

- [Bryce Beattie, model author](https://brycebeattie.com/files/tts/) designates LJSpeech High as public domain. The [Piper distribution](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/high) provides the ONNX weights, configuration and [model card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/high/MODEL_CARD). The script verifies both model file hashes before synthesis.
- [The LJ Speech Dataset](https://keithito.com/LJ-Speech-Dataset/), credited to Keith Ito and Linda Johnson, 2017, is designated public domain in the United States. The dataset authors permit unrestricted use without attribution. This includes the source texts, recordings and annotations. The voice and dataset sources state no noncommercial restriction.
- The two source statements above concern the voice model and data. The Python dependencies have separate licenses and are not bundled in this folder.
