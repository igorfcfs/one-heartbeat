![One Heartbeat](media/cover.jpg)

# One Heartbeat

A 43-second film of a human heart, computed entirely in code. No footage and no AI video model in the final picture.

![Mitral valve closing](media/mitral.gif)

Claude Opus 5.6 wrote everything in this repository: the valve physics, the anatomy, the renderer, the edit, the heart sounds and the score. Blyth MCP supplied the still images used as look references and the narration voice.

## What is in it

| | |
|---|---|
| ![](media/01_heart.jpg) | ![](media/02_capillary.jpg) |
| ![](media/03_mitral.jpg) | ![](media/04_aortic.jpg) |

- **Mitral valve.** The leaflets are a membrane of about 25,000 points, held by branching cords and loaded by blood pressure (XPBD solver, C). The pressure curve and the ring's contraction are given; the leaflet motion is solved, not keyframed.
- **Aortic valve.** Three cusps solved the same way.
- **Whole heart and section.** Signed distance fields turned into meshes. Coronary arteries are walked across the surface.
- **Renderer.** A CPU rasterizer in C with wet specular, approximate subsurface scattering, translucent tissue, soft shadows and depth of field. Between 2 and 8 seconds per 1080p frame per core, no GPU.
- **Sound.** Heart sounds and music are synthesized in Python. "Lub" and "dub" are placed on the frames where the leaflets touch.

## Run it

Tested on Linux. Needs `gcc`, `ffmpeg`, Python 3.10+ and `npm` (only to fetch the fonts).

```sh
pip install -r requirements.txt
cd src
./fonts.sh                       # Inter and Cormorant Garamond
./build.sh                       # simulate and build meshes, about 5 minutes
python3 film.py still mit 5.8    # one test frame, saved as st_mit_5.8.png
./render.sh                      # the full film, about 2 hours on one core
```

Scenes are `ext`, `cap`, `mit`, `ao` and `cut`. To split the work across cores, render part of a scene with `python3 film.py job mit 0 0.5 seg/mit_a.mp4`.

The narration recordings are not included. Put your own in `src/vo/1.wav` to `5.wav` (48 kHz mono), or leave the folder out for music only.

## How close is it to real anatomy?

`python3 measure.py` prints these from the simulated valve.

| Mitral valve | Published | This model |
|---|---|---|
| Annulus, front to back × side to side [1] | 29.3 × 33.8 mm | 29.3 × 33.8 mm (input) |
| Saddle height [2] | 7.9 ± 1.9 mm | 7.9 mm (input) |
| Tenting height [2] | 7.4 ± 1.3 mm | 7.2 mm (result) |
| Anterior leaflet [2] | 21.2 ± 3.0 mm | 22.2 mm |
| Posterior leaflet [2] | 9.8 ± 2.0 mm | **14.8 mm** |
| Cords to A2 [1] | 19.4 ± 1.2 mm | 19.3 mm |
| Cords to P2 [1] | 14.5 ± 0.9 mm | 15.3 mm |
| Cords to the commissures [1] | 13.2 and 15.0 mm | **18.6 mm** |

Bold rows are outside the published range.

**Known limits**

- This is a visualization, not a medical or educational reference.
- The closed mitral valve keeps a gap of about 0.08 cm².
- The whole heart and the section are modelled by hand with realistic proportions. They do not come from a scan, and the small valves inside the section are animated, not simulated.
- The red specks near the valves only show flow. Real blood cells would be invisible at that scale.
- Colours, lighting and the muscle texture are artistic choices.

## Sources

1. Barry M, Gun M, Hun-Chabry Y, et al. *Anatomical and biometric study of the mitral valve apparatus: application in valve repair surgery.* Journal of Cardiothoracic Surgery 18:141, 2023. https://doi.org/10.1186/s13019-023-02232-2
2. Oliveira D, Srinivasan J, Espino D, et al. *Geometric description for the anatomy of the mitral valve: A review.* Journal of Anatomy 237(2):209-224, 2020. https://pmc.ncbi.nlm.nih.gov/articles/PMC7369193

For comparison with the aortic valve: Yang T, Wen H, El-Hamamsy I, et al. *Relationship Between Leaflets and Root in Normal Aortic Valve Based on Computed Tomography Imaging.* Frontiers in Cardiovascular Medicine 8:731440, 2021. https://doi.org/10.3389/fcvm.2021.731440

## License

MIT for the code. The fonts are downloaded separately under the SIL Open Font License.
