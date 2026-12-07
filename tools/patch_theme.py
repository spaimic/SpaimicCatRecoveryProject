#!/usr/bin/env python3
"""SCRP theme patcher. Reads the stock TWRP theme (reference/twres_stock) and writes the
SCRP-styled ui.xml / portrait.xml / art into <out>/twres. Run before repack.py.

usage: patch_theme.py <stock_twres_dir> <out_dir> <splash_png>
The stock theme is authored at 1080x1920 and TWRP scales it to the screen, so all art
here is authored at that LOGICAL size (physical = logical x 0.667 wide, x 0.7917 tall on A10).
"""
import os, re, sys
from PIL import Image, ImageDraw

STOCK, OUT, SPLASH = sys.argv[1:4]
GOLD = '#FFC94D'

def rep(s, old, new, count=1):
    assert s.count(old) == count, f'expected {count}x: {old[:60]!r}, found {s.count(old)}'
    return s.replace(old, new)

# ------------------------------------------------------------------ ui.xml
ui = open(os.path.join(STOCK, 'ui.xml'), encoding='utf-8').read()
ui = rep(ui, '<title>Backup Naowz</title>', '<title>SpaimicCat Recovery Project</title>')
ui = rep(ui, '<variable name="background_color" value="#1A1A1A"/>', '<variable name="background_color" value="#232323"/>')
ui = rep(ui, '<variable name="accent_color" value="#0090CA"/>',
         '<variable name="accent_color" value="#D03A22"/>\n'
         f'\t\t<variable name="gold_color" value="{GOLD}"/>\n'
         '\t\t<variable name="chip_bg_color" value="#2E2E2E"/>\n'
         '\t\t<variable name="tab_text_color" value="#F3E3DD"/>')
ui = rep(ui, '<variable name="accent_color_semitransparent" value="#0090CA30"/>', '<variable name="accent_color_semitransparent" value="#D03A2230"/>')
ui = rep(ui, '<variable name="highlight" value="#0090CA"/>', '<variable name="highlight" value="#D03A22"/>')
ui = rep(ui, '<font name="font_s" filename="RobotoCondensed-Regular.ttf" size="36"/>',
         '<font name="font_s" filename="RobotoCondensed-Regular.ttf" size="36"/>\n'
         '\t\t<font name="font_tab" filename="RobotoCondensed-Regular.ttf" size="33"/>')
imgs = '<image name="logo" filename="logo" retainaspect="1"/>\n\t\t<image name="home_bg" filename="home_bg"/>\n'
for t in ('filemanager', 'wipe', 'backups', 'extra', 'settings'):
    imgs += f'\t\t<image name="scrp_tab_{t}" filename="tab_{t}" retainaspect="1"/>\n'
    imgs += f'\t\t<image name="scrp_tab_{t}_active" filename="tab_{t}_active" retainaspect="1"/>\n'
ui = rep(ui, '<image name="logo" filename="logo" retainaspect="1"/>\n', imgs)
# gold line under the header on every page (header fill is the first accent fill in the page template)
hdr = '''<fill color="%accent_color%">
				<placement x="0" y="0" w="%screen_width%" h="%header_height%"/>
			</fill>
'''
ui = rep(ui, hdr, hdr + '''
			<fill color="%gold_color%">
				<placement x="0" y="250" w="%screen_width%" h="6"/>
			</fill>
''')

# ------------------------------------------------------------------ portrait.xml main2
pt = open(os.path.join(STOCK, 'portrait.xml'), encoding='utf-8').read()
i = pt.index('<page name="main2">'); j = pt.index('</page>', i) + len('</page>')

TAB_Y, TAB_H, TAB_W = 1602, 190, 216
tabs = [  # key, line1, line2, actions
 ('filemanager', 'File', 'Manager', '<action function="page">filemanagerlist</action>'),
 ('wipe', 'Advanced', 'Wipe', '<actions>\n\t\t\t\t\t<action function="set">partitionlisterror=0</action>\n\t\t\t\t\t<action function="page">advancedwipe</action>\n\t\t\t\t</actions>'),
 ('backups', 'Backups', '', '<action function="page">backup</action>'),
 ('extra', 'Extra', 'Options', '<action function="page">advanced</action>'),
 ('settings', 'Settings', '', '<action function="page">settings</action>'),
]
chips = [
 (60, 'Install', '<actions>\n\t\t\t\t\t<action function="queueclear"/>\n\t\t\t\t\t<action function="set">tw_selectimage=0</action>\n\t\t\t\t\t<action function="page">install</action>\n\t\t\t\t</actions>'),
 (390, 'Mount', '<action function="page">mount</action>'),
 (720, 'Reboot', '<action function="page">reboot</action>'),
]
x = []
x.append('''<page name="main2">
			<template name="page"/>

			<image>
				<image resource="home_bg"/>
				<placement x="0" y="%header_height%"/>
			</image>

			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>SpaimicCat Recovery Project</text>
			</text>

			<text style="text_m">
				<condition var1="tw_no_cpu_temp" var2="0"/>
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>%tw_version%</text>
			</text>

			<text style="text_s">
				<placement x="%center_x%" y="274" placement="5"/>
				<text>Welcome to SCRP | Device: SM-A105F | Status: Ready</text>
			</text>

			<text style="text_m">
				<placement x="%center_x%" y="1262" placement="5"/>
				<text>Click any menu at the bottom to start</text>
			</text>
''')
for cx, label, act in chips:
    x.append(f'''
			<fill color="%gold_color%">
				<placement x="{cx}" y="1430" w="300" h="96"/>
			</fill>
			<fill color="%chip_bg_color%">
				<placement x="{cx+3}" y="1433" w="294" h="90"/>
			</fill>
			<button style="tab">
				<placement x="{cx}" y="1430" w="300" h="96"/>
				<text>{label}</text>
				{act}
			</button>
''')
x.append(f'''
			<fill color="%accent_color%">
				<placement x="0" y="{TAB_Y}" w="%screen_width%" h="{TAB_H}"/>
			</fill>
			<fill color="%gold_color%">
				<placement x="0" y="{TAB_Y}" w="%screen_width%" h="4"/>
			</fill>
''')
for k, (key, l1, l2, act) in enumerate(tabs):
    cx = k * TAB_W + TAB_W // 2
    if k: x.append(f'''
			<fill color="#00000040">
				<placement x="{k*TAB_W-1}" y="{TAB_Y+10}" w="2" h="{TAB_H-20}"/>
			</fill>''')
    x.append(f'''
			<image>
				<image resource="scrp_tab_{key}"/>
				<placement x="{cx}" y="{TAB_Y+62}" placement="4"/>
			</image>''')
    ys = (TAB_Y + 112, TAB_Y + 148) if l2 else (TAB_Y + 130,)
    for yy, txt in zip(ys, (l1, l2)):
        x.append(f'''
			<text color="%tab_text_color%">
				<font resource="font_tab"/>
				<placement x="{cx}" y="{yy}" placement="5"/>
				<text>{txt}</text>
			</text>''')
    x.append(f'''
			<button style="tab">
				<placement x="{k*TAB_W}" y="{TAB_Y}" w="{TAB_W}" h="{TAB_H}"/>
				{act}
			</button>
''')
x.append('\t\t</page>')
pt = pt[:i] + ''.join(x) + pt[j:]

# ------------------------------------------------------------------ write xml
os.makedirs(os.path.join(OUT, 'images'), exist_ok=True)
open(os.path.join(OUT, 'ui.xml'), 'w', encoding='utf-8').write(ui)
open(os.path.join(OUT, 'portrait.xml'), 'w', encoding='utf-8').write(pt)

# ------------------------------------------------------------------ art (logical size)
# paw logo, 184x256 (stock logo size), drawn 4x then downsampled
S = 4; W, H = 184 * S, 256 * S
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
gold = (255, 201, 77, 255); cx, cy = W // 2, H // 2 + 20
d.ellipse((cx - 150, cy + 10, cx + 150, cy + 230), fill=gold)                 # main pad
for dx, dy, rx, ry in ((-210, -60, 52, 72), (-80, -150, 56, 78), (80, -150, 56, 78), (210, -60, 52, 72)):
    d.ellipse((cx + dx - rx, cy + dy - ry, cx + dx + rx, cy + dy + ry), fill=gold)
im.resize((184, 256), Image.LANCZOS).save(os.path.join(OUT, 'images', 'logo.png'), optimize=True)

# home background: splash art rows between header and navbar, stretched to logical size
sp = Image.open(SPLASH).convert('RGB')
assert sp.size == (720, 1520), sp.size
sp.crop((0, 203, 720, 1419)).resize((1080, 1536), Image.LANCZOS).save(os.path.join(OUT, 'images', 'home_bg.png'), optimize=True)
print('theme patched ->', OUT)
