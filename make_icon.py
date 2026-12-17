"""Draw the home-screen icon: the map with exactly 10% of land highlighted (oceans only, Antarctica included)."""
import base64, gzip, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H = 1440, 720; N = W * H
FONT = '/usr/share/fonts/liberation/LiberationSans-Bold.ttf'
BG, HOT, LAND, SEA = (15, 23, 32), (255, 176, 46), (74, 90, 94), (21, 44, 68)

buf = gzip.decompress(base64.b64decode(open('data.b64').read()))
keys = json.load(open('layers.json')); k = keys.index('ocean')
cat = np.frombuffer(buf, np.uint8, N).reshape(H, W)
ocean = np.cumsum(np.frombuffer(buf, '<u2', N, N + k * N * 2).reshape(H, W), axis=1, dtype=np.uint16)

# smallest whole-km distance at which the highlighted share of land is 10% or less
w = np.cos(np.radians(90 - (np.arange(H) + .5) / 4))[:, None] * (cat == 1)
share = lambda km: 100 * w[ocean > km].sum() / w.sum()
km = next(d for d in range(2700) if share(d) <= 10)
print(f'10% threshold: {km} km ({share(km):.2f}% of land)')

# Equal Earth projection, same formulas as the app
A1, A2, A3, A4, M = 1.340264, -0.081106, 0.000893, 0.003796, 3 ** .5 / 2
fy = lambda t: t * (A1 + A2 * t * t + t ** 6 * (A3 + A4 * t * t))
dy = lambda t: A1 + 3 * A2 * t * t + t ** 6 * (7 * A3 + 9 * A4 * t * t)
XMAX, YMAX = np.pi / (M * A1), fy(np.pi / 3)
S = 2048                                  # icon is drawn at 2x and shrunk for smooth edges
mw = int(S * .93); mh = round(mw * YMAX / XMAX)
y = (1 - 2 * (np.arange(mh) + .5) / mh) * YMAX; t = y / A1
for _ in range(8): t -= (fy(t) - y) / dy(t)
lat = np.degrees(np.arcsin(np.clip(np.sin(t) / M, -1, 1)))
lon = np.degrees(M * dy(t) / np.cos(t))[:, None] * ((2 * (np.arange(mw) + .5) / mw - 1) * XMAX)[None, :]
inside = np.abs(lon) <= 180
r = np.clip(((90 - lat) * 4).astype(int), 0, H - 1)[:, None]; c = np.clip(((lon + 180) * 4).astype(int), 0, W - 1)
img = np.empty((mh, mw, 3), np.uint8); img[:] = SEA
img[cat[r, c] == 1] = LAND; img[(cat[r, c] == 1) & (ocean[r, c] > km)] = HOT; img[~inside] = BG

icon = Image.new('RGB', (S, S), BG)
top = int(S * .47)
icon.paste(Image.fromarray(img), ((S - mw) // 2, top))
d = ImageDraw.Draw(icon); f = ImageFont.truetype(FONT, int(S * .31))
d.text((S // 2, int(S * .27)), '10%', font=f, fill=HOT, anchor='mm')
for n in (512, 192, 180):
    icon.resize((n, n), Image.LANCZOS).save(f'icon-{n}.png', optimize=True)
json.dump({'name': 'Far From Water', 'short_name': 'Far From Water', 'start_url': '.', 'display': 'standalone',
           'background_color': '#0f1720', 'theme_color': '#0f1720',
           'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                     {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png'}]},
          open('manifest.webmanifest', 'w'), indent=1)
