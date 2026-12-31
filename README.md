# ONE STOP

**An original one-minute animated short, made in Blood.**

Rusty gets his head through the doors of a tram. The rest of him has to find another way aboard.

![One Stop title frame featuring Rusty, the tram-chasing robot](docs/one-stop.jpg)

The picture runs for 1,440 frames at 24 fps. Stereo sound runs at 48,000 sample frames per second. There are 2,000 sample frames per film frame, including the three brass punch hits at frames 636, 732 and 1,068.

## What the program does

`studio/` is a single Blood package. `image` draws a requested frame from a clean canvas and `sound` synthesizes the score and effects from the start of the reel. The functions use drawing primitives, explicit character poses, two-link inverse kinematics, procedural scenery, timing curves and seeded variations. The antialiasing pass resolves four samples per pixel with a moving ink edge and two scales of paper grain.

All lettering, camera moves, character acting, graphic effects, edits, music, sound effects and stereo processing are authored in Blood. The renderer reads no generated images, typefaces, prerecorded sound, animation clips or video. Midjourney supplied 96 visual studies during preproduction. Those studies are omitted from this repository and are unnecessary for rendering the film.

## Reproduce the film

The tested setup is Windows x64 with **Blood 0.0.28** (compiler build `905363dd`) and **Python 3.12.10**. The compiler is available from [Blood](https://blood-lang.org). This is an early version of the language. Use the matching compiler because the host adapter expects its LLVM function naming and slice ABI.

Run these commands from the directory containing this file. Put `blood` on the executable search path or set the environment variable `BLOOD` to the full path of the compiler. The original project also checks for the compiler in `../.tools/blood/bin/blood.exe`.

```powershell
python -m pip install -r requirements.txt
python screen.py 101 801 1370 -w 1280
python printfilm.py out/One-Stop-1080p.mp4 -w 1920 -j 5 --preset medium --crf 16
```

Frame numbers start at zero. The first command after setup writes stills to `qa/`. The second streams the frames to the encoder and writes a fast-start H.264 MP4 with 256 kb/s stereo AAC. `tmp/track.wav` is the full stereo mix before AAC encoding. A first render creates the `tmp`, `out` and `qa` directories as needed.

For a quick iteration, these examples render the spring-launch sequence, make a sound-only mix or rerun the tests.

```powershell
python printfilm.py qa/launch.mp4 --first 780 --last 840 -w 960 --fast --preset veryfast --crf 19
python printfilm.py --audio-only
Set-Location studio
blood check
blood test --engine vm
blood lint
```

The range starts at `--first` and excludes `--last`. The mixer renders the preceding audio when printing a range, so tails and echoes match the complete track. `--mute` omits sound. `--fast` shortens the compiler optimization pass. `--reuse` is for a previously built, unchanged local package. Omit it after any code change.

## Where to edit

| Time in seconds | Blood modules | Action |
| --- | --- | --- |
| 0–11.75 | `route`, `departure`, `seats` | Seaside approach, sprint, trapped neck and the inspector |
| 11.75–21 | `bakery`, `chapel`, `family`, `market` | Bread, wedding, laundry and the hidden collision |
| 21–32.5 | `descent`, `plunge` | Cart, stalls, ticket punches, steps and ramp |
| 32.5–42 | `air`, `canopy` | Orange, gull, viaduct, striped parachute and roof |
| 42–48 | `fare`, `reunited` | Ticket, landing, spinning head and ratchet |
| 48–60 | `loop`, `arrive`, `wave`, `curtain` | Sling, nap, bell, missing arm and title |

- `check.blood` is the picture entry point and main timeline. `tools` and `finish` implement the pen, rasterizer and final color pass.
- `rig`, `rusty` and `limbs` contain the character, head shell, expression controls, joints, fingers, gait and shoes.
- `bay`, `town`, `inspector`, `transport` and `fx` contain reusable settings, the inspector, the tram and effects.
- `mixer` owns the stereo master. `players` and `kit` define the instruments. `overture`, `pursuit`, `above` and `coda` hold the score. Phrase times and note lengths are in beats at 120 bpm. Event times are in seconds.
- `acoustic` and `foley` define sound generators. The four files ending in `_sound.blood` place the effects to picture.
- `film_tests.blood` checks timing, limb geometry, stereo placement, saturation, transforms, antialiasing and buffer boundaries.

## Projection host

`screen.py` runs the Blood compiler with `build --emit ir`, adapts the two public functions to the host calling convention and executes the compiled code using LLVM through llvmlite. Python allocates buffers, calls compiled functions, schedules independent frames and writes preview files. `printfilm.py` serializes the sound samples and streams the pixels to FFmpeg for color format conversion, compression and muxing. It requires no graphics library or GPU.

The package's `main` is a tiny smoke test. Use the projection host to export the movie. On an isolated checkout, a compiler and the four packages listed in `requirements.txt` are required. No build cache or machine-specific binaries are bundled.

## License

The source code is available under the [MIT License](LICENSE).
