#!/usr/bin/env python3
"""Regenerate fictional Demo Greens PNGs. Pillow is a development-only extra."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def main():
    root = Path(__file__).resolve().parents[1] / 'examples' / 'demo-brand'
    root.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=38)
    pack = Image.new('RGBA', (600, 800))
    d = ImageDraw.Draw(pack)
    d.rounded_rectangle((80, 25, 520, 770), radius=35, fill='#E8E6D3')
    d.rectangle((80, 25, 520, 105), fill='#275C4B')
    d.rectangle((80, 220, 520, 570), fill='#173F36')
    d.multiline_text((125, 270), 'DEMO\nGREENS', font=font, fill='white', spacing=12)
    d.text((125, 445), 'FICTIONAL', font=ImageFont.load_default(size=28), fill='#B4DFA3')
    d.text((125, 505), 'NOT FOR SALE', font=ImageFont.load_default(size=24), fill='white')
    pack.save(root / 'packshot.png')
    logo = Image.new('RGBA', (600, 100))
    ImageDraw.Draw(logo).text((0, 10), 'DEMO GREENS', font=font, fill='white')
    logo.save(root / 'logo.png')
    print('Created fictional packaging and logo; no real product claims or brand assets.')


if __name__ == '__main__':
    main()
