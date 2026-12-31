"""Draw the profile streak with the same bitmap alphabet as the dashboard."""
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from overview import pixel_label

LABELS = ['Total Contributions', 'Current Streak', 'Longest Streak']


def render_streak(source):
    # Only take validated values, never embed third-party SVG markup.
    if len(source) > 250000 or b'<!DOCTYPE' in source.upper():
        raise ValueError('Unexpected streak document')
    data = [' '.join(''.join(el.itertext()).split())
            for el in ET.fromstring(source).iter('{http://www.w3.org/2000/svg}text')]
    if len(data) != 9 or data[1::3] != LABELS:
        raise ValueError('Unexpected streak fields')
    for number, dates in zip(data[::3], data[2::3]):
        if not re.fullmatch(r'[0-9,]{1,12}', number) or not re.fullmatch(
                r'[a-zA-Z0-9, .—-]{1,35}', dates):
            raise ValueError('Invalid streak data')

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="320" viewBox="0 0 960 320" role="img" aria-labelledby="title desc">',
           '<title id="title">GitHub contribution streak</title>',
           '<desc id="desc">' + ' · '.join(data) + '</desc>',
           '<rect width="960" height="320" fill="#130f2d"/>']
    for x in (319, 639):
        out.append(f'<path fill="#685597" d="M{x} 46h2v228h-2z"/>')
    # Stepped ring around the active streak.
    for y in range(-15, 16):
        for x in range(-15, 16):
            if 13**2 <= x*x+y*y < 15**2 and not (y < 0 and abs(x) < 5):
                out.append(f'<path fill="#ff83a6" d="M{477+6*x} {120+6*y}h6v6h-6z"/>')
    fire = ['     x   ', '     xx  ', '    xxx  ', ' x  xxxx ', ' xxxxxxx ',
            'xxxxoxxxx', 'xxxoooxxx', 'xxooooxxx', ' xxoooxx ', '  xxxxx  ']
    for row, line in enumerate(fire):
        for col, bit in enumerate(line):
            if bit != ' ':
                color = '#ffc36e' if bit == 'x' else '#fff0cc'
                out.append(f'<path fill="{color}" d="M{453+6*col} {12+6*row}h6v6h-6z"/>')
    for i, x in enumerate((160, 480, 800)):
        number, title, dates = data[3*i:3*i+3]
        zoom = min(1.5, (125 if i == 1 else 240)/(24*len(number)-4))
        out.append(f'<g transform="translate({x} 123) scale({zoom:.3f})">')
        out.append(pixel_label(0, 14, number, 32, '#fff0cc', 'middle', ''))
        out.append('</g>')
        y = 247 if i == 1 else 199
        color = '#ff83a6' if i == 1 else '#83deff'
        out.append(pixel_label(x, y, title, 16, color, 'middle', ''))
        out.append(pixel_label(x, y+38, dates, 16, '#d6c6ff', 'middle', ''))
    return '\n'.join(out + ['</svg>', ''])


if __name__ == '__main__':
    image = render_streak(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(image, encoding='utf-8')
