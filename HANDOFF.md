# Far From Water: handoff

## Task
Create a new GitHub repository named `far-from-water`, commit this folder, turn on GitHub Pages
(main branch, root), and give me the live URL. Confirm with me that the repo and site may be public.
Then help me check it on my iPhone, which runs an iOS older than 26.2.

## What this is
A one-page world map highlighting land farther than a chosen distance from oceans and large lakes.
`index.html` is the finished app and needs no build step or server code.

## Files
- `compute.py`: builds `data.b64`, `boulder.json`, `layers.json` from Natural Earth GeoJSON
- `template.html`: the interface
- `build.py`: combines template and data into `index.html` (`python3 build.py`)

To recompute, download ne_10m_land, ne_10m_ocean and ne_10m_lakes `.geojson` into `data/` from
https://github.com/nvkelso/natural-earth-vector/tree/master/geojson
and `pip install numpy scipy shapely rasterio`. It takes about 5 minutes. Do not commit `data/`.

## State
- Tested in headless Chromium at phone and desktop widths. Not tested in Safari or on a real phone.
- Uses `DecompressionStream`, so it needs iOS 16.4 or later.

## How to work with me
I'm the project manager and UI designer; you're the development team and an educator.
Keep two records up to date: (1) high-level concepts and how the parts connect,
(2) low-level workings and your reasoning. Current versions:
https://claude.ai/artifact/DuyrgkEFszNUmdPTJwHvKZ
If you can't open that link, recreate them as markdown files in the repo.
