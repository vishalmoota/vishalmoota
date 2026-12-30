#!/usr/bin/env python3
"""Render a readable, first-frame README-order preview (optional Pillow + resvg).

The profile itself does not depend on this script. Set NODE_PATH to a local
installation of @resvg/resvg-js. External README images are labeled, not fetched.
"""
import re
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WIDTH, MARGIN = 1100, 50
FG, MUTED, ACCENT = '#f5f3ed', '#a9b0c1', '#f3c34e'
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')


def font(size, bold=False):
    path = FONT_DIR / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def strip_markup(text):
    text = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    return text.replace('**', '').replace('`', '').replace('&amp;', '&').strip()


def wrap(draw, text, f, width):
    result, line = [], ''
    for word in text.split():
        next_line = (line + ' ' + word).strip()
        if line and draw.textbbox((0, 0), next_line, font=f)[2] > width:
            result.append(line)
            line = word
        else:
            line = next_line
    if line: result.append(line)
    return result


def main():
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    svg_files = list(dict.fromkeys(re.findall(r'<img[^>]+src="(profile-assets/[^\"]+\.svg)"', readme)))
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        node = r'''const fs=require('fs'), path=require('path'), {Resvg}=require('@resvg/resvg-js');
const [root,out,...names]=process.argv.slice(1);
for(const name of names){const svg=fs.readFileSync(path.join(root,name),'utf8');
fs.writeFileSync(path.join(out,path.basename(name)+'.png'),new Resvg(svg,{fitTo:{mode:'width',value:1000}}).render().asPng());}'''
        subprocess.run(['node', '-e', node, str(ROOT), str(folder), *svg_files], check=True)
        # Work as a sequence of independently sized blocks; this avoids clipping tall READMEs.
        blocks = []
        def text_block(text, size=16, color=FG, bold=False, top=4, bottom=8):
            f=font(size,bold); measure=ImageDraw.Draw(Image.new('RGB',(1,1)))
            lines=wrap(measure, text, f, WIDTH-MARGIN*2)
            if not lines: return
            height=top+len(lines)*(size+8)+bottom
            image=Image.new('RGB',(WIDTH,height),'#0d1117'); draw=ImageDraw.Draw(image)
            for i,line in enumerate(lines): draw.text((MARGIN,top+i*(size+8)),line,font=f,fill=color)
            blocks.append(image)
        text_block('README PREVIEW  /  first animation frames', 14, ACCENT, True, 14, 8)
        text_block('External avatar cannot be fetched in this preview environment; the README uses the real GitHub avatar URL.', 13, MUTED)
        for raw in readme.splitlines():
            line=raw.strip()
            if not line: continue
            match=re.search(r'<img[^>]+src="([^\"]+)"[^>]*alt="([^\"]*)"',line)
            if match:
                source, alt=match.groups()
                if source.startswith('profile-assets/'):
                    if source.endswith('.svg'):
                        path=folder/(Path(source).name+'.png')
                        image=Image.open(path).convert('RGB')
                    else:
                        image=Image.open(ROOT/source).convert('RGB')
                        image.thumbnail((1000, 9999))
                    block=Image.new('RGB',(WIDTH,image.height+20),'#0d1117'); block.paste(image,((WIDTH-image.width)//2,10)); blocks.append(block)
                elif 'github.com/vishalmoota.png' in source:
                    text_block('[Actual GitHub avatar: external CDN unavailable in local preview]',14,MUTED)
                else:
                    text_block('[External image: '+alt+']',13,MUTED)
                continue
            if line.startswith(('<div','</div','<p','</p')): continue
            if line == '---': text_block('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━',12,'#3A435A'); continue
            if line.startswith('### '): text_block(strip_markup(line[4:]),19,ACCENT,True,12); continue
            if line.startswith('## '): text_block(strip_markup(line[3:]),25,FG,True,24,12); continue
            content=strip_markup(line)
            if content: text_block(content,15,FG,False,3,5)
        canvas=Image.new('RGB',(WIDTH,sum(im.height for im in blocks)+25),'#0d1117'); y=0
        for im in blocks: canvas.paste(im,(0,y)); y += im.height
        canvas.save(ROOT/'profile-preview.png')
        print(f'Rendered README in order: {len(blocks)} text/image blocks, {len(svg_files)} SVG images; external avatar labeled.')

if __name__ == '__main__':
    main()
