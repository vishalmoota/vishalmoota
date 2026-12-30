#!/usr/bin/env python3
"""Validate profile configuration, SVG XML, animated GIFs, and local README paths."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
from PIL import Image

root = Path(__file__).resolve().parents[1]
config = json.loads((root / 'profile/config.json').read_text())
assert config['username'] and config['projects']
assets = list((root / 'profile-assets').glob('*.svg'))
assert assets
for asset in assets:
    node = ET.parse(asset).getroot()
    assert node.tag == '{http://www.w3.org/2000/svg}svg', asset
readme = (root / 'README.md').read_text()
paths = re.findall(r'<img[^>]+src="(profile-assets/[^"]+)"', readme)
paths += re.findall(r'\]\((profile-assets/[^)]+)\)', readme)
for path in paths:
    assert (root / path).is_file(), path
# Check all Markdown and HTML link targets, not just generated image paths.
targets = re.findall(r'(?:src|href)="([^"]+)"', readme)
targets += re.findall(r'\]\(([^)]+)\)', readme)
for target in targets:
    parsed = urlsplit(target)
    if parsed.scheme:
        assert parsed.scheme in ('https', 'mailto'), target
        assert parsed.netloc if parsed.scheme == 'https' else '@' in parsed.path, target
    elif not target.startswith('#'):
        assert (root / parsed.path).is_file(), target
for path in sorted(set(p for p in paths if p.endswith('.gif'))):
    with Image.open(root / path) as image:
        assert image.format == 'GIF' and image.n_frames > 1, f'Not animated: {path}'
        frames = set()
        for i in range(image.n_frames):
            image.seek(i)
            frames.add(hashlib.sha256(image.convert('RGB').tobytes()).digest())
        assert len(frames) > 1, f'No visual variation: {path}'
        print(f'{path}: {image.n_frames} frames, {len(frames)} visually distinct')
print(f'Validated config, {len(assets)} SVGs and {len(paths)} local asset paths and {len(targets)} total README targets.')
