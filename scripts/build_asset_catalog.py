#!/usr/bin/env python3
"""Render every generated SVG and sample three frames of each GIF into a catalog.

Requires Pillow and an optional local installation of @resvg/resvg-js via NODE_PATH.
"""
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'profile-assets'
WIDTH, INSET = 1100, 50
BG, TEXT, ACCENT = '#0d1117', '#f5f3ed', '#f3c34e'
font_path = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
FONT = ImageFont.truetype(str(font_path), 15) if font_path.exists() else ImageFont.load_default()


def main():
    svgs = sorted(DIST.glob('*.svg'))
    gifs = sorted(DIST.glob('*.gif'))
    blocks = []
    def label(text):
        image = Image.new('RGB', (WIDTH, 42), BG)
        ImageDraw.Draw(image).text((INSET, 14), text, fill=ACCENT, font=FONT)
        blocks.append(image)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        node = r'''const fs=require('fs'), path=require('path'), {Resvg}=require('@resvg/resvg-js');
const [dir,out,...files]=process.argv.slice(1);
for(const file of files){let data=fs.readFileSync(path.join(dir,file),'utf8');
fs.writeFileSync(path.join(out,file+'.png'),new Resvg(data,{fitTo:{mode:'width',value:1000}}).render().asPng());}'''
        subprocess.run(['node', '-e', node, str(DIST), str(tmp), *(p.name for p in svgs)], check=True)
        label('ASSET CATALOG  /  SVG static render and GIF frame samples')
        label('Hero image may show initials: the avatar CDN is blocked in this environment.')
        for asset in svgs:
            label(asset.name + ('  /  legacy; not displayed in README' if asset.name == 'github-contribution-grid-snake.svg' else ''))
            image = Image.open(tmp / (asset.name+'.png')).convert('RGB')
            block = Image.new('RGB', (WIDTH, image.height+12), BG)
            block.paste(image, ((WIDTH-image.width)//2, 6)); blocks.append(block)
        for asset in gifs:
            with Image.open(asset) as gif:
                indices = [0, gif.n_frames//2, gif.n_frames-1]
                label(f'{asset.name}  /  {gif.n_frames} frames  /  showing frames {", ".join(map(str, indices))}')
                images = []
                for index in indices:
                    gif.seek(index)
                    image = gif.convert('RGB')
                    image.thumbnail((325, 9999))
                    images.append(image.copy())
                block = Image.new('RGB', (WIDTH, max(im.height for im in images)+20), BG)
                for i, image in enumerate(images): block.paste(image, (50+i*340, 10))
                blocks.append(block)
    output = Image.new('RGB', (WIDTH, sum(b.height for b in blocks)+20), BG)
    y=0
    for block in blocks:
        output.paste(block, (0,y)); y += block.height
    output.save(ROOT / 'asset-catalog.png')
    print(f'Rendered {len(svgs)} SVGs and sampled {len(gifs)} GIFs into asset-catalog.png')

if __name__ == '__main__':
    main()
