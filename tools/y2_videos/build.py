# python3 tools/y2_videos/build.py : data/y2/videos.js from tools/y2_videos/videos.json
# videos.json: {playlist, items:[{k,mod,title,sub,yt,len,ch}]}. After an upload, put the YouTube id in "yt" and run this.
import json, os
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..', '..')
d = json.load(open(H + '/videos.json'))
for v in d['items']:
    v['img'] = f"img/vid/y2-{v['k']}.jpg"; assert os.path.exists(os.path.join(R, v['img'])), v['img']
open(os.path.join(R, 'data/y2/videos.js'), 'w').write('/* built by tools/y2_videos/build.py */\nconst VIDEO_DATA=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';\n')
print(len(d['items']), 'videos,', sum(1 for v in d['items'] if v['yt']), 'on YouTube')
