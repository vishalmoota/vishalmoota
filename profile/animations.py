"""Create small animated GIF fallbacks from the same GitHub calendar as the SVGs."""
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FRAMES = 1100, 235, 24
BG, CARD, MUTED, TEXT, GOLD = '#101322', '#1B2235', '#A9B0C1', '#F5F3ED', '#F3C34E'
LEVELS = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
PALETTE = ('#252D42', '#58683B', '#819E42', '#B4D45A', '#F3C34E')


def font(size, bold=False):
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    path = Path('/usr/share/fonts/truetype/dejavu') / name
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def calendar(user):
    weeks = user['contributionsCollection']['contributionCalendar']['weeks']
    days = [day for week in weeks for day in week['contributionDays']]
    if not days:
        raise ValueError('No contribution days available; refusing to generate misleading GIFs')
    offset = (datetime.strptime(days[0]['date'], '%Y-%m-%d').weekday() + 1) % 7
    return [(day, *divmod(i + offset, 7)) for i, day in enumerate(days)]


def draw_shell(title, note):
    image = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, WIDTH-2, HEIGHT-2), radius=20, outline='#3A435A', width=2)
    draw.text((32, 20), title, fill=TEXT, font=font(19, True))
    draw.text((32, 207), note, fill=MUTED, font=font(11))
    return image


def save_gif(frames, filename):
    frames[0].save(filename, format='GIF', save_all=True, append_images=frames[1:],
                   duration=180, loop=0, optimize=True, disposal=2)


def write_contribution_gifs(user, out):
    entries = calendar(user)
    x0, y0, step, size = 40, 62, 18, 13
    snake_frames, block_frames = [], []
    # The snake traverses the real day cells in chronological order; it does not add activity.
    for frame_number in range(FRAMES):
        snake = draw_shell('Contribution snake', 'Decorative motion over GitHub’s actual daily contribution levels')
        draw = ImageDraw.Draw(snake)
        for day, col, row in entries:
            x, y = x0 + col * step, y0 + row * step
            draw.rounded_rectangle((x, y, x+size, y+size), radius=3, fill=PALETTE[LEVELS.get(day.get('contributionLevel'), 0)])
        head = frame_number * (len(entries)-1) // (FRAMES-1)
        for i in range(5, -1, -1):
            _, col, row = entries[max(0, head-i)]
            cx, cy = x0 + col * step + size/2, y0 + row * step + size/2
            radius = 6 if i == 0 else 4
            draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=GOLD, outline='#FFF4C7')
        snake_frames.append(snake)

        blocks = draw_shell('Contribution blocks', 'Falling blocks are a decorative interpretation of the same real daily calendar')
        draw = ImageDraw.Draw(blocks)
        for day, col, row in entries:
            x, y = x0 + col * step, y0 + row * step
            draw.rounded_rectangle((x, y, x+size, y+size), radius=3, fill=PALETTE[0])
        layer = Image.new('RGBA', (WIDTH, 135))
        layer_draw = ImageDraw.Draw(layer)
        for day, col, row in entries:
            level = LEVELS.get(day.get('contributionLevel'), 0)
            if not level:
                continue
            # Staggered drops loop; the settled location and color are the actual day.
            progress = min(1.0, ((frame_number + col % 8) % FRAMES) / 8)
            x, y = x0 + col * step, row * step - round((1-progress) * 80)
            layer_draw.rounded_rectangle((x, y, x+size, y+size), radius=3, fill=PALETTE[level])
        blocks.paste(layer, (0, y0), layer)
        # A small progress glint keeps the 24-frame loop visually continuous even
        # when sparse activity leaves consecutive block positions unchanged.
        ImageDraw.Draw(blocks).ellipse((990 + frame_number * 3, 210, 994 + frame_number * 3, 214), fill=GOLD)
        block_frames.append(blocks)
    save_gif(snake_frames, out / 'contribution-snake.gif')
    save_gif(block_frames, out / 'contribution-tetris.gif')
