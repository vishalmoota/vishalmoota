#!/usr/bin/env python3
"""Sample technology and trophy SMIL translations into shareable animated GIFs.

Optional preview tools: pip install Pillow; npm install @resvg/resvg-js and set
NODE_PATH to its node_modules. The profile generator needs Pillow but does not need resvg.
"""
import hashlib
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'


def sample_svg(source, seconds):
    root = ET.fromstring(source)
    for group in root.iter(SVG + 'g'):
        for animation in list(group):
            if animation.tag != SVG + 'animateTransform' or animation.get('type') != 'translate':
                continue
            duration = float(animation.get('dur').rstrip('s'))
            values = [list(map(float, v.split())) for v in animation.get('values').split(';')]
            fraction = (seconds % duration) / duration * (len(values)-1)
            segment = min(int(fraction), len(values)-2)
            t = fraction-segment
            xy = [values[segment][i] * (1-t) + values[segment+1][i] * t for i in range(2)]
            group.set('transform', f'translate({xy[0]:.3f} {xy[1]:.3f})')
            group.remove(animation)
    return ET.tostring(root, encoding='unicode')


def render_gif(name):
    src = (ROOT / f'profile-assets/{name}.svg').read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for index in range(24):
            (tmp / f'{index:02d}.svg').write_text(sample_svg(src, index * .16), encoding='utf-8')
        node = r'''const fs=require('fs'), path=require('path'), {Resvg}=require('@resvg/resvg-js');
const dir=process.argv[1]; for (const f of fs.readdirSync(dir).filter(x=>x.endsWith('.svg')).sort()) {
 const png=new Resvg(fs.readFileSync(path.join(dir,f),'utf8'),{fitTo:{mode:'width',value:1000}}).render().asPng();
 fs.writeFileSync(path.join(dir,f.replace('.svg','.png')),png);
}'''
        subprocess.run(['node', '-e', node, str(tmp)], check=True)
        files = sorted(tmp.glob('*.png'))
        assert len({hashlib.sha256(f.read_bytes()).hexdigest() for f in files}) > 1, 'Animation frames are identical'
        frames = [Image.open(path).convert('RGB') for path in files]
        frames[0].save(ROOT / f'profile-assets/{name}.gif', save_all=True, append_images=frames[1:], duration=160, loop=0, optimize=True)
        print(f'{name}: generated and checked {len(frames)} sampled animation frames.')


def main():
    for name in ('tech-stack', 'trophy-cabinet'):
        render_gif(name)

if __name__ == '__main__':
    main()
