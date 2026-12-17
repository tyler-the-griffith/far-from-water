import json
h=open('template.html').read()
for k,v in [('__DATA__',open('data.b64').read()),('__BORDERS__',open('borders.b64').read()),('__BOULDER__',open('boulder.json').read()),('__KEYS__',open('layers.json').read())]: h=h.replace(k,v)
open('index.html','w').write(h); print(len(h)/1e6,'MB')
