"""Pack country and state/province border lines from Natural Earth 1:50m into borders.b64.
Needs data/ne_50m_admin_0_boundary_lines_land.geojson and data/ne_50m_admin_1_states_provinces_lines.geojson."""
import json, gzip, base64, numpy as np
out = []
for name in ['ne_50m_admin_0_boundary_lines_land', 'ne_50m_admin_1_states_provinces_lines']:
    lines = []
    for f in json.load(open(f'data/{name}.geojson'))['features']:
        g = f['geometry']
        lines += [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
    out.append(len(lines))
    for l in lines:
        q = np.rint(np.asarray(l)[:, :2] * 100).astype(int)        # hundredths of a degree
        q = q[np.r_[True, np.any(np.diff(q, axis=0) != 0, axis=1)]]  # drop repeated points
        out.append(len(q)); out += np.diff(q, axis=0, prepend=[[0, 0]]).ravel().tolist()  # first point, then steps
    print(name, len(lines), 'lines')
a = np.asarray(out); assert np.abs(a).max() < 32768
z = base64.b64encode(gzip.compress(a.astype('<i2').tobytes(), 9)).decode()
open('borders.b64', 'w').write(z); print('borders kB', len(z) / 1e3)
