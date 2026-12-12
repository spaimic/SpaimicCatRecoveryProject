#!/usr/bin/env python3
"""SCRP theme patcher. Reads the stock TWRP theme (reference/twres_stock) and writes the
SCRP-styled ui.xml / portrait.xml / art into <out>. Run after make_icons.py, before repack.py.

usage: patch_theme.py <stock_twres_dir> <out_twres_dir> <splash_png> [icons_src_dir]
The stock theme is authored at 1080x1920 and TWRP scales it to the screen, so all art here
is authored at that LOGICAL size (physical = logical x 0.667 wide, x 0.7917 tall on the A10).
"""
import os, re, sys, datetime
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scrp_settings

STOCK, OUT, SPLASH = sys.argv[1:4]
ICONS = sys.argv[4] if len(sys.argv) > 4 else None
GOLD = '#FFC94D'
# SCRP_CPP=1 when the recovery is built with patches/bootable_recovery (rich rows + in-list search)
CPP = os.environ.get('SCRP_CPP') == '1'
NEW_ACCENT = (208, 58, 34)

def rep(s, old, new, count=1):
    assert s.count(old) == count, f'expected {count}x: {old[:70]!r}, found {s.count(old)}'
    return s.replace(old, new)

def cond_xml(conds):
    if not conds: return ''
    if len(conds) == 1: return conds[0]
    return '<conditions>\n\t\t\t\t\t' + '\n\t\t\t\t\t'.join(conds) + '\n\t\t\t\t</conditions>'

# ============================================================ tab bar (shared by SCRP pages)
TAB_Y, TAB_H, TAB_W = 1602, 190, 216
TABS = [
 ('filemanager', 'File', 'Manager', '<action function="page">filemanagerlist</action>'),
 ('wipe', 'Advanced', 'Wipe', '<actions>\n\t\t\t\t\t<action function="set">partitionlisterror=0</action>\n\t\t\t\t\t<action function="page">advancedwipe</action>\n\t\t\t\t</actions>'),
 ('backups', 'Backups', '', '<action function="page">restore</action>'),
 ('extra', 'Extra', 'Options', '<action function="page">advanced</action>'),
 ('settings', 'Settings', '', '<action function="page">settings</action>'),
]

def tabbar(active):
    x = [f'''<fill color="%accent_color%">
				<placement x="0" y="{TAB_Y}" w="%screen_width%" h="{TAB_H}"/>
			</fill>
			<fill color="%gold_color%">
				<placement x="0" y="{TAB_Y}" w="%screen_width%" h="4"/>
			</fill>''']
    for k, (key, l1, l2, act) in enumerate(TABS):
        cx = k * TAB_W + TAB_W // 2; on = (key == active)
        if on:
            x.append(f'''
			<fill color="#00000038">
				<placement x="{k*TAB_W}" y="{TAB_Y+4}" w="{TAB_W}" h="{TAB_H-4}"/>
			</fill>
			<fill color="%gold_color%">
				<placement x="{k*TAB_W+20}" y="{TAB_Y+TAB_H-10}" w="{TAB_W-40}" h="8"/>
			</fill>''')
        elif k:
            x.append(f'''
			<fill color="#00000040">
				<placement x="{k*TAB_W-1}" y="{TAB_Y+10}" w="2" h="{TAB_H-20}"/>
			</fill>''')
        x.append(f'''
			<image>
				<image resource="scrp_tab_{key}{'_active' if on else ''}"/>
				<placement x="{cx}" y="{TAB_Y+62}" placement="4"/>
			</image>''')
        ys = (TAB_Y + 112, TAB_Y + 148) if l2 else (TAB_Y + 130,)
        for yy, txt in zip(ys, (l1, l2)):
            x.append(f'''
			<text color="{'%gold_color%' if on else '%tab_text_color%'}">
				<font resource="font_tab"/>
				<placement x="{cx}" y="{yy}" placement="5"/>
				<text>{txt}</text>
			</text>''')
        x.append(f'''
			<button style="tab">
				<placement x="{k*TAB_W}" y="{TAB_Y}" w="{TAB_W}" h="{TAB_H}"/>
				{act}
			</button>''')
    return '\n'.join(x)

def chip(x, y, w, h, label, act, conds=(), icon=None, font='font_s', bg='%chip_bg_color%'):
    c = cond_xml(list(conds))
    cc = ('\n\t\t\t\t' + c) if c else ''
    out = f'''
			<fill color="%gold_color%">{cc}
				<placement x="{x}" y="{y}" w="{w}" h="{h}"/>
			</fill>
			<fill color="{bg}">{cc}
				<placement x="{x+3}" y="{y+3}" w="{w-6}" h="{h-6}"/>
			</fill>'''
    tx = x + w // 2; place = 'placement="5"'
    if icon:
        out += f'''
			<image>{cc}
				<image resource="scrp_act_{icon}"/>
				<placement x="{x+72}" y="{y+h//2}" placement="4"/>
			</image>'''
        tx = x + 140; place = ''
    out += f'''
			<text color="%text_color%">{cc}
				<font resource="{font}"/>
				<placement x="{tx}" y="{y+(h-36)//2}" {place}/>
				<text>{label}</text>
			</text>
			<button style="tab">{cc}
				<placement x="{x}" y="{y}" w="{w}" h="{h}"/>
				{act}
			</button>
'''
    return out

# ============================================================ ui.xml
ui = open(os.path.join(STOCK, 'ui.xml'), encoding='utf-8').read()
ui = rep(ui, '<title>Backup Naowz</title>', '<title>SpaimicCat Recovery Project</title>')
ui = rep(ui, '<variable name="background_color" value="#1A1A1A"/>', '<variable name="background_color" value="#232323"/>')
ui = rep(ui, '<variable name="accent_color" value="#0090CA"/>',
         '<variable name="accent_color" value="#D03A22"/>\n'
         f'\t\t<variable name="gold_color" value="{GOLD}"/>\n'
         '\t\t<variable name="chip_bg_color" value="#2E2E2E"/>\n'
         '\t\t<variable name="tab_text_color" value="#F3E3DD"/>\n'
         '\t\t<variable name="tw_scrp_searching" value="0"/>\n'
         '\t\t<variable name="tw_scrp_filter" value=""/>\n'
         '\t\t<variable name="tw_scrp_query" value=""/>\n'
         '\t\t<variable name="partitionlisterror" value="0"/>\n'
         '\t\t<variable name="tw_scrp_backup_count" value="0"/>\n'
         '\t\t<variable name="tw_scrp_storage_text" value=""/>')
ui = rep(ui, '<variable name="accent_color_semitransparent" value="#0090CA30"/>', '<variable name="accent_color_semitransparent" value="#D03A2230"/>')
ui = rep(ui, '<variable name="highlight" value="#0090CA"/>', '<variable name="highlight" value="#D03A22"/>')
ui = rep(ui, '<variable name="fileselector_linecolor" value="#555555"/>', '<variable name="fileselector_linecolor" value="#3A3A3A"/>')
ui = rep(ui, '<variable name="fileselector_highlight_color" value="#555555"/>', '<variable name="fileselector_highlight_color" value="#7A2E22"/>')
ui = rep(ui, '<font name="font_s" filename="RobotoCondensed-Regular.ttf" size="36"/>',
         '<font name="font_s" filename="RobotoCondensed-Regular.ttf" size="36"/>\n'
         '\t\t<font name="font_tab" filename="RobotoCondensed-Regular.ttf" size="33"/>')
imgs = '<image name="logo" filename="logo" retainaspect="1"/>\n\t\t<image name="home_bg" filename="home_bg"/>\n'
for t in ('filemanager', 'wipe', 'backups', 'extra', 'settings'):
    imgs += f'\t\t<image name="scrp_tab_{t}" filename="tab_{t}" retainaspect="1"/>\n'
    imgs += f'\t\t<image name="scrp_tab_{t}_active" filename="tab_{t}_active" retainaspect="1"/>\n'
ACT_ICONS = ('copy', 'move', 'rename', 'delete', 'chmod', 'perms', 'checksum', 'info', 'install', 'terminal', 'edit')
for a in ACT_ICONS:
    imgs += f'\t\t<image name="scrp_act_{a}" filename="act_{a}" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_search" filename="search" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_check_on" filename="scrp_check_on" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_check_off" filename="scrp_check_off" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_ic_warning" filename="ic_warning" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_backup_icon" filename="ic_backup" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_ic_storage" filename="ic_storage" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_sad_cat" filename="sad_cat" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_search_clear" filename="search_clear" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_extra_cat" filename="extra_cat" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_extra_cat_s" filename="extra_cat_s" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_paw_bg" filename="paw_bg"/>\n'
imgs += '\t\t<image name="scrp_card" filename="scrp_card"/>\n'
imgs += '\t\t<image name="scrp_card_dim" filename="scrp_card_dim"/>\n'
imgs += '\t\t<image name="scrp_pill" filename="scrp_pill" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_check_on_s" filename="scrp_check_on_s" retainaspect="1"/>\n'
imgs += '\t\t<image name="scrp_check_off_s" filename="scrp_check_off_s" retainaspect="1"/>\n'
for _n in ('log', 'adb', 'terminal', 'shield', 'storage', 'power', 'reboot', 'rb_system', 'rb_download'):
    imgs += f'\t\t<image name="scrp_x_{_n}" filename="ic_{_n}" retainaspect="1"/>\n'
ui = rep(ui, '<image name="logo" filename="logo" retainaspect="1"/>\n', imgs)
hdr = '''<fill color="%accent_color%">
				<placement x="0" y="0" w="%screen_width%" h="%header_height%"/>
			</fill>
'''
ui = rep(ui, hdr, hdr + '''
			<fill color="%gold_color%">
				<placement x="0" y="250" w="%screen_width%" h="6"/>
			</fill>
''')
tpl = ''.join(f'\t\t<template name="scrp_tabs_{k}">\n\t\t\t{tabbar(None if k == "none" else k)}\n\t\t</template>\n\n'
              for k in ['none'] + [t[0] for t in TABS])
ui = rep(ui, '\t\t<template name="progress_bar">', tpl + '\t\t<template name="progress_bar">')

# ============================================================ portrait.xml
pt = open(os.path.join(STOCK, 'portrait.xml'), encoding='utf-8').read()

def page_span(text, name):
    i = text.index(f'<page name="{name}">'); j = text.index('</page>', i) + len('</page>'); return i, j

def stock_page(name):
    i, j = page_span(pt, name); return pt[i:j]

# fileselector style: gold path header
i = pt.index('<style name="fileselector">'); j = pt.index('</style>', i)
blk = rep(pt[i:j], 'textcolor="%accent_color%" separatorcolor="%accent_color%"', 'textcolor="%gold_color%" separatorcolor="%gold_color%"')
pt = pt[:i] + blk + pt[j:]

# ---- main2 (home)
def main2():
    x = ['''<page name="main2">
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
''']
    for cx, label, act in ((140, 'Mount', '<action function="page">mount</action>'),
                           (560, 'Reboot', '<action function="page">reboot</action>')):
        x.append(chip(cx, 1430, 380, 96, label, act, font='font_m'))
    x.append('\n\t\t\t<template name="scrp_tabs_none"/>\n\t\t</page>')
    return ''.join(x)

i, j = page_span(pt, 'main2'); pt = pt[:i] + main2() + pt[j:]

# ---- filemanagerlist (SCRP)
old = stock_page('filemanagerlist')
fsel = re.search(r'<fileselector>.*?</fileselector>', old, re.S).group(0)
fsel = rep(fsel, 'h="%fileselector_filemanager_height%"', 'h="1218"')
if CPP:
    fsel = rep(fsel, '</fileselector>', '''\t<rowinfo font="font_s" color="#9A9A9A" badge="%gold_color%" badgetext="#1A1A1A" archive="%accent_color%" apk="#3DA35D"/>
\t\t\t\t<search name="tw_scrp_filter"/>
\t\t\t</fileselector>''')
type_action = re.search(r'\t\t\t<action>\s*<actions>\s*<action function="set">tw_fm_type=.*?</action>\s*</actions>\s*</action>', old, re.S).group(0)
fab_actions = re.search(r'<button style="fab">.*?(<actions>.*?</actions>)', old, re.S).group(1)
modified = re.search(r'\t\t\t<action>\s*<condition var1="tw_filename1" op="modified"/>.*?</action>\s*</action>', old, re.S).group(0)
fm_list = f'''<page name="filemanagerlist">
			<template name="page"/>
			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>File Manager</text>
			</text>
			<text style="text_m">
				<condition var1="tw_scrp_searching" var2="0"/>
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>Tap a file for actions</text>
			</text>
			<text style="text_m">
				<condition var1="tw_scrp_searching" var2="1"/>
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>Search: %tw_scrp_filter%</text>
			</text>
			<template name="sort_options"/>
			{fsel}
			<button>
				<highlight color="%highlight_color%"/>
				<placement x="%indent_right%" y="1380" placement="1"/>
				<image resource="fab_selectfolder"/>
				{fab_actions}
			</button>
			<button>
				<condition var1="tw_scrp_searching" var2="0"/>
				<highlight color="%highlight_color%"/>
				<placement x="960" y="150" placement="4"/>
				<image resource="scrp_search"/>
				<actions>
					<action function="set">tw_scrp_query=</action>
					<action function="page">scrp_fm_search</action>
				</actions>
			</button>
			<button>
				<condition var1="tw_scrp_searching" var2="1"/>
				<highlight color="%highlight_color%"/>
				<placement x="960" y="150" placement="4"/>
				<image resource="scrp_search_clear"/>
				<actions>
					<action function="set">tw_scrp_filter=</action>
				</actions>
			</button>
{type_action}
			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">main</action>
			</action>
{modified}
			<template name="scrp_tabs_filemanager"/>
		</page>'''
i, j = page_span(pt, 'filemanagerlist'); pt = pt[:i] + fm_list + pt[j:]

def run_page(name, arg, back):
    """Page that runs a shell command with TWRP's terminalcommand action (output goes to the console),
    then jumps to the standard 'action complete' page which keeps showing that console."""
    return f'''<page name="{name}">
			<template name="page"/>
			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>File Manager</text>
			</text>
			<text style="text_m">
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>%tw_fm_text1%</text>
			</text>
			<template name="console"/>
			<template name="progress_bar"/>
			<action>
				<conditions>
					<condition var1="tw_operation_state" var2="1"/>
					<condition var1="tw_operation_status" var2="0"/>
				</conditions>
				<actions>
					<action function="set">tw_back={back}</action>
					<action function="set">tw_complete_text1=Done</action>
					<action function="page">action_complete</action>
				</actions>
			</action>
			<action>
				<actions>
					<action function="set">tw_terminal_location=/</action>
					<action function="terminalcommand">{arg}</action>
				</actions>
			</action>
		</page>'''

# ---- filemanageroptions (SCRP): grid of action chips, stock actions reused verbatim
oldopt = stock_page('filemanageroptions')
variants = []
for b in re.findall(r'<button style="main_button_half_height">(.*?)</button>', oldopt, re.S):
    conds = re.findall(r'<condition [^>]*/>', b)
    label = re.search(r'<text>\{@\w+=([^}]*)\}</text>', b).group(1)
    act = b[b.index('</text>') + 7:].strip()
    variants.append((label, conds, act))
SLOT = {'Copy File': (0, 'copy'), 'Copy Folder': (0, 'copy'), 'Move': (1, 'move'),
        'Rename File': (2, 'rename'), 'Rename Folder': (2, 'rename'), 'Delete': (3, 'delete'),
        'chmod 755': (4, 'chmod'), 'chmod': (5, 'perms'),
        'Edit File': (9, 'edit'), 'Open Terminal Here': (9, 'terminal')}
assert {v[0] for v in variants} == set(SLOT), {v[0] for v in variants} ^ set(SLOT)
NOT_FOLDER = '<condition var1="tw_fm_isfolder" var2="0"/>'
new = [  # label, conds, actions, slot, icon
 ('SHA-256 checksum', [NOT_FOLDER],
  '<actions>\n\t\t\t\t\t<action function="set">tw_filemanager_command=sha256sum</action>\n\t\t\t\t\t<action function="set">tw_fm_text1=SHA-256 checksum</action>\n\t\t\t\t\t<action function="set">tw_operation_state=0</action>\n\t\t\t\t\t<action function="page">scrp_fm_run</action>\n\t\t\t\t</actions>', 6, 'checksum'),
 ('File info', [],
  '<actions>\n\t\t\t\t\t<action function="set">tw_filemanager_command=stat</action>\n\t\t\t\t\t<action function="set">tw_fm_text1=File info</action>\n\t\t\t\t\t<action function="set">tw_operation_state=0</action>\n\t\t\t\t\t<action function="page">scrp_fm_run</action>\n\t\t\t\t</actions>', 7, 'info'),
 ('Install zip', [NOT_FOLDER],
  '<actions>\n\t\t\t\t\t<action function="queueclear"/>\n\t\t\t\t\t<action function="set">tw_selectimage=0</action>\n\t\t\t\t\t<action function="set">tw_zip_location=%tw_file_location1%</action>\n\t\t\t\t\t<action function="set">tw_filename=%tw_filename1%</action>\n\t\t\t\t\t<action function="set">tw_file=%tw_selection1%</action>\n\t\t\t\t\t<action function="queuezip"/>\n\t\t\t\t\t<action function="page">flash_confirm</action>\n\t\t\t\t</actions>', 8, 'install'),
]
chips_xml = ''
COLX, ROWY, CW, CH = (36, 552), 470, 492, 118
for label, conds, act in variants:
    slot, icon = SLOT[label]
    chips_xml += chip(COLX[slot % 2], ROWY + (slot // 2) * 140, CW, CH, label, act, conds, icon)
for label, conds, act, slot, icon in new:
    chips_xml += chip(COLX[slot % 2], ROWY + (slot // 2) * 140, CW, CH, label, act, conds, icon)
if CPP:   # the patched file list filters itself and its rows are tappable
    SEARCH_ENTER = '<action function="set">tw_scrp_filter=%tw_scrp_query%</action>\n\t\t\t\t\t<action function="page">filemanagerlist</action>'
else:     # stock file list: fall back to find + ls output in the console
    SEARCH_ENTER = ('<action function="set">tw_fm_text1=Search: %tw_scrp_query%</action>\n\t\t\t\t\t'
                    '<action function="set">tw_operation_state=0</action>\n\t\t\t\t\t<action function="page">scrp_fm_search_run</action>')
fm_opt = f'''<page name="filemanageroptions">
			<template name="page"/>
			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>File Manager</text>
			</text>
			<text style="text_m">
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>Choose Action</text>
			</text>
			<text color="%gold_color%">
				<font resource="font_m"/>
				<placement x="%indent%" y="290"/>
				<text>{{@fm_selected=%tw_fm_type% selected:}}</text>
			</text>
			<text style="text_m">
				<placement x="%indent%" y="350"/>
				<text>%tw_filename1%</text>
			</text>
{chips_xml}
			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">filemanagerlist</action>
			</action>
			<template name="scrp_tabs_filemanager"/>
		</page>

		{run_page('scrp_fm_run', '%tw_filemanager_command% "%tw_filename1%"', 'filemanageroptions')}

		<page name="scrp_fm_search">
			<template name="page"/>
			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>Search</text>
			</text>
			<text style="text_m">
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>in %tw_file_location1%</text>
			</text>
			<text color="%gold_color%">
				<font resource="font_m"/>
				<placement x="%indent%" y="%row2_y%"/>
				<text>Name contains:</text>
			</text>
			<input>
				<placement x="%indent%" y="%row2_input_y%" w="%content_width%" h="%input_height%"/>
				<text>%tw_scrp_query%</text>
				<data name="tw_scrp_query"/>
				<restrict minlen="1" maxlen="64"/>
				<actions>
					{SEARCH_ENTER}
				</actions>
			</input>
			<fill color="%gold_color%">
				<placement x="%indent%" y="row4_y" w="%content_width%" h="input_line_width" placement="1"/>
			</fill>
			<button style="tab">
				<placement x="%indent%" y="%row10_y%" w="300" h="96"/>
				<text>Cancel</text>
				<action function="page">filemanagerlist</action>
			</button>
			<template name="keyboardtemplate"/>
			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">filemanagerlist</action>
			</action>
		</page>

		{run_page('scrp_fm_search_run', 'find "%tw_file_location1%" -iname "*%tw_scrp_query%*" -exec ls -ldh {} + 2&gt;/dev/null | head -n 300', 'filemanagerlist')}'''
i, j = page_span(pt, 'filemanageroptions'); pt = pt[:i] + fm_opt + pt[j:]


# ---- partition list style: gold check boxes everywhere (backup/restore/mount lists too)
i = pt.index('<style name="partitionlist">'); j = pt.index('</style>', i)
blk = rep(pt[i:j], '<icon selected="checkbox_true" unselected="checkbox_false"/>', '<icon selected="scrp_check_on" unselected="scrp_check_off"/>')
pt = pt[:i] + blk + pt[j:]

VARS = dict(re.findall(r'<variable name="(\w+)" value="(-?\d+)"/>', ui))
def rowv(n): return int(VARS[n])

# ---- advancedwipe (SCRP): warning banner, checkbox list, chips, slider, tab bar
adv_old = stock_page('advancedwipe')
repair_actions = re.search(r'<button style="main_button_half_height_full_width">.*?(<actions>.*?</actions>)', adv_old, re.S).group(1)
slider_actions = re.search(r'<slider>.*?(<actions>.*?</actions>)', adv_old, re.S).group(1)
adv_new = f"""<page name="advancedwipe">
			<template name="page"/>
			<action>
				<action function="set">tw_wipe_list=</action>
			</action>
			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>Advanced Wipe</text>
			</text>
			<text style="text_m">
				<condition var1="partitionlisterror" var2="0"/>
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>Select partitions to wipe</text>
			</text>
			<text style="text_m_fail">
				<condition var1="partitionlisterror" var2="1"/>
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>Invalid partition selection</text>
			</text>
			<fill color="%accent_color%">
				<placement x="36" y="276" w="1008" h="128"/>
			</fill>
			<fill color="#3A1511">
				<placement x="39" y="279" w="1002" h="122"/>
			</fill>
			<image>
				<image resource="scrp_ic_warning"/>
				<placement x="104" y="340" placement="4"/>
			</image>
			<text color="%gold_color%">
				<font resource="font_m"/>
				<placement x="172" y="292"/>
				<text>WARNING</text>
			</text>
			<text color="%text_color%">
				<font resource="font_s"/>
				<placement x="172" y="342"/>
				<text>Selected partitions will be permanently wiped</text>
			</text>
			<partitionlist>
				<placement x="%indent%" y="416" w="%content_width%" h="900"/>
				<data name="tw_wipe_list"/>
				<listtype name="wipe"/>
				<rowinfo font="font_s" color="#9A9A9A" dim="#6E6E6E"/>
			</partitionlist>
{chip(36, 1330, 620, 90, 'Repair or Change File System', repair_actions)}
{chip(672, 1330, 372, 90, 'Format Data', '<action function="page">formatdata</action>', ['<condition var1="tw_has_data_media" var2="1"/>'])}
			<slider>
				<placement x="%center_x%" y="1418" placement="5"/>
				<text>Swipe to Wipe</text>
				{slider_actions}
			</slider>
			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">main</action>
			</action>
			<template name="scrp_tabs_wipe"/>
		</page>"""
i, j = page_span(pt, 'advancedwipe'); pt = pt[:i] + adv_new + pt[j:]

# ---- formatdata: red warning card behind the stock text rows, gold input underline
fd = stock_page('formatdata')
fd2 = rep(fd, '<template name="page"/>', f"""<template name="page"/>
			<fill color="%accent_color%">
				<placement x="36" y="{rowv('row2_y')-24}" w="1008" h="{rowv('row6_y')-rowv('row2_y')+112}"/>
			</fill>
			<fill color="#3A1511">
				<placement x="39" y="{rowv('row2_y')-21}" w="1002" h="{rowv('row6_y')-rowv('row2_y')+106}"/>
			</fill>""")
fd2 = rep(fd2, '<fill color="%accent_color%">\n\t\t\t\t<placement x="%indent%" y="row11_y"', '<fill color="%gold_color%">\n\t\t\t\t<placement x="%indent%" y="row11_y"')
i, j = page_span(pt, 'formatdata'); pt = pt[:i] + fd2 + pt[j:]

# ---- partitionoptions (Repair or Change File System): info card behind the stock rows
po = stock_page('partitionoptions')
po2 = rep(po, '<template name="page"/>', f"""<template name="page"/>
			<fill color="%gold_color%">
				<placement x="36" y="{rowv('row2_y')-24}" w="1008" h="{rowv('row9_y')-rowv('row2_y')+112}"/>
			</fill>
			<fill color="#2A2A2A">
				<placement x="39" y="{rowv('row2_y')-21}" w="1002" h="{rowv('row9_y')-rowv('row2_y')+106}"/>
			</fill>""")
i, j = page_span(pt, 'partitionoptions'); pt = pt[:i] + po2 + pt[j:]


# ---- bug fix: Back on Format Data returned to TWRP's "Factory Reset" page; go back to Advanced Wipe instead
fd2 = rep(fd2, '<touch key="back"/>\n\t\t\t\t<action function="page">wipe</action>',
          '<touch key="back"/>\n\t\t\t\t<actions>\n\t\t\t\t\t<action function="set">partitionlisterror=0</action>\n\t\t\t\t\t<action function="page">advancedwipe</action>\n\t\t\t\t</actions>')
i, j = page_span(pt, 'formatdata'); pt = pt[:i] + fd2 + pt[j:]
fc = stock_page('formatdata_confirm')
fc2 = rep(fc, '<action function="set">tw_back=formatdata</action>', '<action function="set">tw_back=advancedwipe</action>')
i, j = page_span(pt, 'formatdata_confirm'); pt = pt[:i] + fc2 + pt[j:]

# ---- backup (new backup): Back returns to the Backups page
bk = stock_page('backup')
bk2 = rep(bk, '<touch key="back"/>\n\t\t\t\t<action function="page">main</action>', '<touch key="back"/>\n\t\t\t\t<action function="page">restore</action>')
i, j = page_span(pt, 'backup'); pt = pt[:i] + bk2 + pt[j:]

# ---- Backups landing page. It reuses the stock page name "restore" so every stock flow that
#      returns to "restore" (restore_select, storage overlay, ...) lands here.
rs_old = stock_page('restore')
fbe = re.search(r'\t\t\t<action>\s*<conditions>\s*<condition var1="tw_is_fbe".*?</actions>\s*</action>', rs_old, re.S).group(0)
crypto = re.search(r'\t\t\t<action>\s*<condition var1="tw_crypto_pwtype".*?</actions>\s*</action>', rs_old, re.S).group(0)
modified_r = re.search(r'\t\t\t<action>\s*<condition var1="tw_restore" op="modified"/>.*?</actions>\s*</action>', rs_old, re.S).group(0)
fsel_r = re.search(r'<fileselector>.*?</fileselector>', rs_old, re.S).group(0)
fsel_r = re.sub(r'\s*<text>[^<]*</text>', '', fsel_r, count=1)
fsel_r = rep(fsel_r, 'y="%row3_y%" w="%content_width%" h="%fileselector_install_height%"', 'y="416" w="%content_width%" h="880"')
fsel_r = rep(fsel_r, '</fileselector>', """\t<icon folder="scrp_backup_icon" file="scrp_backup_icon"/>
				<rowinfo font="font_s" color="#9A9A9A" badge="%gold_color%" badgetext="#1A1A1A" archive="%accent_color%" backup="1" countvar="tw_scrp_backup_count"/>
			</fileselector>""")
HAS = '<condition var1="tw_scrp_backup_count" op="&gt;" var2="0"/>'
NONE = '<condition var1="tw_scrp_backup_count" var2="0"/>'
select_storage = '<actions>\n\t\t\t\t\t<action function="set">tw_back=restore</action>\n\t\t\t\t\t<action function="overlay">select_storage</action>\n\t\t\t\t</actions>'
new_backup = '<action function="page">backup</action>'
rs_new = f"""<page name="restore">
			<template name="page"/>
{fbe}
			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>Backups</text>
			</text>
			<text style="text_m">
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>Manage or restore existing backups</text>
			</text>
			{fsel_r}
			<fill color="%accent_color%">
				{HAS}
				<placement x="36" y="276" w="1008" h="124"/>
			</fill>
			<fill color="#3A1511">
				{HAS}
				<placement x="39" y="279" w="1002" h="118"/>
			</fill>
			<image>
				{HAS}
				<image resource="scrp_ic_storage"/>
				<placement x="104" y="338" placement="4"/>
			</image>
			<text color="%text_color%">
				{HAS}
				<font resource="font_m"/>
				<placement x="172" y="292"/>
				<text>Storage: %tw_storage_display_name%</text>
			</text>
			<text color="#CFC3BD">
				{HAS}
				<font resource="font_s"/>
				<placement x="172" y="344"/>
				<text>%tw_scrp_storage_text%</text>
			</text>
			<fill color="#7A2E22">
				{HAS}
				<placement x="800" y="312" w="212" h="52"/>
			</fill>
			<text color="%text_color%">
				<condition var1="tw_scrp_backup_count" var2="1"/>
				<font resource="font_s"/>
				<placement x="906" y="320" placement="5"/>
				<text>1 Backup Found</text>
			</text>
			<text color="%text_color%">
				<condition var1="tw_scrp_backup_count" op="&gt;" var2="1"/>
				<font resource="font_s"/>
				<placement x="906" y="320" placement="5"/>
				<text>%tw_scrp_backup_count% Backups</text>
			</text>
			<image>
				{NONE}
				<image resource="scrp_sad_cat"/>
				<placement x="540" y="640" placement="4"/>
			</image>
			<text color="%gold_color%">
				{NONE}
				<font resource="font_l"/>
				<placement x="540" y="930" placement="5"/>
				<text>Where are the backups?</text>
			</text>
			<text color="%text_color%">
				{NONE}
				<font resource="font_m"/>
				<placement x="540" y="1010" placement="5"/>
				<text>%tw_storage_display_name% (%tw_scrp_storage_text%)</text>
			</text>
{chip(190, 1100, 700, 120, 'Create New Backup', new_backup, [NONE], font='font_m', bg='%accent_color%')}
{chip(330, 1250, 420, 84, 'Select Storage', select_storage, [NONE], bg='#5A1D16')}
{chip(36, 1330, 492, 90, 'Select Storage', select_storage, [HAS], bg='#6E1D14')}
{chip(552, 1330, 492, 90, 'New Backup', new_backup, [HAS], bg='#6E1D14')}
			<text color="#CFC3BD">
				{HAS}
				<font resource="font_s"/>
				<placement x="540" y="1450" placement="5"/>
				<text>Tap a backup to restore, rename or delete it</text>
			</text>
{crypto}
{modified_r}
			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">main</action>
			</action>
			<template name="scrp_tabs_backups"/>
		</page>"""
i, j = page_span(pt, 'restore'); pt = pt[:i] + rs_new + pt[j:]


# ---- Extra Options, Reboot and Mount (SCRP): cat + label pill, tool cards, TWRP's own actions reused
def card(y, title, sub, icon, act, conds=(), dim=False, h=148):
    c = cond_xml(list(conds)); cc = ('\n\t\t\t\t' + c) if c else ''
    tcol = '#8C7D78' if dim else '%text_color%'
    scol = '#96783C' if dim else '%gold_color%'
    return f"""			<image>{cc}
				<image resource="{'scrp_card_dim' if dim else 'scrp_card'}"/>
				<placement x="36" y="{y}"/>
			</image>
			<image>{cc}
				<image resource="scrp_x_{icon}"/>
				<placement x="120" y="{y + h // 2}" placement="4"/>
			</image>
			<text color="{tcol}">{cc}
				<font resource="font_m"/>
				<placement x="196" y="{y + 20}"/>
				<text>{title}</text>
			</text>
			<text color="{scol}">{cc}
				<font resource="font_s"/>
				<placement x="196" y="{y + 78}"/>
				<text>{sub}</text>
			</text>
			<button style="tab">{cc}
				<placement x="36" y="{y}" w="1008" h="{h}"/>
				{act}
			</button>
"""

def page_top(name, title, subtitle, cat='scrp_extra_cat', pill=None, cat_y=352, pill_y=462, cat_conds=(), paw=True):
    cc = cond_xml(list(cat_conds) + ['<condition var1="tw_scrp_show_cat" var2="1"/>']); cc = ('\n\t\t\t\t' + cc) if cc else ''
    out = f"""<page name="{name}">
			<template name="page"/>
"""
    if paw:
        out += """			<image>
				<condition var1="tw_scrp_show_paw_bg" var2="1"/>
				<image resource="scrp_paw_bg"/>
				<placement x="0" y="%header_height%"/>
			</image>
"""
    out += f"""			<text style="text_l">
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>{title}</text>
			</text>
			<text style="text_m">
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>{subtitle}</text>
			</text>
"""
    if cat:
        out += f"""			<image>{cc}
				<image resource="{cat}"/>
				<placement x="540" y="{cat_y}" placement="4"/>
			</image>
"""
    if pill:
        out += f"""			<image>
				<image resource="scrp_pill"/>
				<placement x="540" y="{pill_y}" placement="4"/>
			</image>
			<text color="%gold_color%">
				<font resource="font_s"/>
				<placement x="540" y="{pill_y - 18}" placement="5"/>
				<text>{pill}</text>
			</text>
"""
    return out

KEYS = lambda back: f"""			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">{back}</action>
			</action>
"""
BACK_EXTRA = '<action function="page">advanced</action>'

# --- Extra Options: six cards
CARDS = [
 ('Copy Log', 'Save recovery log to internal storage or SD card', 'log', '<action function="page">copylog</action>', []),
 ('ADB Sideload', 'Install packages via ADB sideload command', 'adb', '<action function="page">sideload</action>', ['<condition var1="tw_has_data_media" var2="1"/>']),
 ('Terminal', 'Access recovery shell and command line', 'terminal', '<action function="page">terminalcommand</action>', []),
 ('Fix Contexts', 'Restore SELinux contexts and permissions', 'shield', '<action function="page">fixcontexts</action>', ['<condition var1="tw_has_data_media" var2="1"/>']),
 ('Mount', 'Mount or unmount system partitions and storage', 'storage', '<action function="page">mount</action>', []),
 ('Reboot', 'Reboot system, recovery, bootloader, or power off', 'power', '<action function="page">reboot</action>', []),
]
ex = page_top('advanced', 'Extra Options', 'Advanced system and developer tools', pill='Developer Tools')
for k, (title, sub, icon, act, conds) in enumerate(CARDS):
    ex += card(520 + k * 164, title, sub, icon, act, conds)
ex += """			<text color="#CFC3BD">
				<font resource="font_s"/>
				<placement x="540" y="1522" placement="5"/>
				<text>Select an option to run advanced tools</text>
			</text>
""" + KEYS('main') + """			<template name="scrp_tabs_extra"/>
		</page>"""
i, j = page_span(pt, 'advanced'); pt = pt[:i] + ex + pt[j:]

# --- Reboot: targets come from TWRP's own reboot list (same conditions and actions)
rb_old = stock_page('reboot')
rb_items = {}
for m in re.finditer(r'<listitem name="\{@\w+=([^}]*)\}">(.*?)</listitem>', rb_old, re.S):
    rb_items[m.group(1)] = (re.findall(r'<condition [^>]*/>', m.group(2)), re.search(r'<actions>.*?</actions>', m.group(2), re.S).group(0))
RB = [  # stock label, card title, subtitle, icon, dim
 ('System', 'System', 'Reboot normally into Android system', 'rb_system', False),
 ('Recovery', 'Recovery', 'Restart directly back into SCRP recovery', 'reboot', False),
 ('Download', 'Download Mode', 'Reboot into Samsung Download mode (Odin)', 'rb_download', False),
 ('Fastboot', 'Fastboot', 'Reboot into Fastboot / Bootloader mode', 'adb', False),
 ('Power Off', 'Power Off', 'Shut down the device completely', 'power', True),
]
NO_SYS = '<condition var1="tw_backup_system_size" op="&lt;" var2="%tw_min_system%"/>'
HAS_SYS = '<condition var1="tw_backup_system_size" op="&gt;=" var2="%tw_min_system%"/>'
rb = page_top('reboot', 'Reboot', 'Select a reboot target or power off', pill='Power Options', cat_conds=[HAS_SYS])
rb += f"""			<fill color="%accent_color%">
				{NO_SYS}
				<placement x="36" y="276" w="1008" h="148"/>
			</fill>
			<fill color="#3A1511">
				{NO_SYS}
				<placement x="39" y="279" w="1002" h="142"/>
			</fill>
			<image>
				{NO_SYS}
				<image resource="scrp_ic_warning"/>
				<placement x="104" y="350" placement="4"/>
			</image>
			<text color="%gold_color%">
				{NO_SYS}
				<font resource="font_m"/>
				<placement x="172" y="292"/>
				<text>WARNING</text>
			</text>
			<text color="%text_color%">
				{NO_SYS}
				<font resource="font_s"/>
				<placement x="172" y="342"/>
				<text>No system found! The phone may bootloop when</text>
			</text>
			<text color="%text_color%">
				{NO_SYS}
				<font resource="font_s"/>
				<placement x="172" y="380"/>
				<text>you try to boot into the android.</text>
			</text>
"""
for k, (label, title, sub, icon, dim) in enumerate(RB):
    conds, acts = rb_items[label]
    rb += card(520 + k * 164, title, sub, icon, acts, conds, dim=dim)
rb += chip(260, 1360, 560, 84, 'Back to Extra Options', BACK_EXTRA, bg='#2A2A2A')
rb += """			<text color="#CFC3BD">
				<font resource="font_s"/>
				<placement x="540" y="1478" placement="5"/>
				<text>Select reboot target</text>
			</text>
""" + KEYS('advanced') + """			<template name="scrp_tabs_extra"/>
		</page>"""
i, j = page_span(pt, 'reboot'); pt = pt[:i] + rb + pt[j:]

# --- Mount: checklist, read-only switch, storage / MTP chips
mt = page_top('mount', 'Mount', 'Select partitions to mount', cat='scrp_extra_cat_s', pill='Mount Partitions', cat_y=336, pill_y=412)
mt += """			<partitionlist>
				<placement x="%indent%" y="458" w="%content_width%" h="700"/>
				<listtype name="mount"/>
				<icon selected="scrp_check_on_s" unselected="scrp_check_off_s"/>
				<rowinfo font="font_s" color="#9A9A9A" dim="#6E6E6E"/>
			</partitionlist>
"""
NOT_SUPER = '<condition var1="tw_is_super" op="=" var2="0"/>'
RO_OFF = '<condition var1="tw_mount_system_ro" op="=" var2="0"/>'
RO_ON = '<condition var1="tw_mount_system_ro" op="!=" var2="0"/>'
mt += f"""			<fill color="#5A5A5A">
				{NOT_SUPER}
				<placement x="36" y="1176" w="1008" h="104"/>
			</fill>
			<fill color="#2A2A2A">
				{NOT_SUPER}
				<placement x="39" y="1179" w="1002" h="98"/>
			</fill>
"""
for state, cond, icon_res, act in (
        ('off', RO_OFF, 'scrp_check_off_s', '<action function="mountsystemtoggle">1</action>'),
        ('on', RO_ON, 'scrp_check_on_s', '<actions>\n\t\t\t\t\t<action function="set">tw_lifetime_writes=2</action>\n\t\t\t\t\t<action function="page">system_readonly_check</action>\n\t\t\t\t</actions>')):
    cx_ = cond_xml([cond, NOT_SUPER])
    mt += f"""			<image>
				{cx_}
				<image resource="{icon_res}"/>
				<placement x="100" y="1228" placement="4"/>
			</image>
			<text color="%text_color%">
				{cx_}
				<font resource="font_s"/>
				<placement x="160" y="1186"/>
				<text>Mount system partition read-only</text>
			</text>
			<text color="#9A9A9A">
				{cx_}
				<font resource="font_s"/>
				<placement x="160" y="1230"/>
				<text>Protects system from accidental modification</text>
			</text>
			<button style="tab">
				{cx_}
				<placement x="36" y="1176" w="1008" h="104"/>
				{act}
			</button>
"""
sel_storage = '<actions>\n\t\t\t\t\t<action function="set">tw_back=mount</action>\n\t\t\t\t\t<action function="overlay">select_storage</action>\n\t\t\t\t</actions>'
mt += chip(36, 1300, 492, 84, 'Select Storage', sel_storage, bg='#6E1D14')
mt += chip(552, 1300, 492, 84, 'Enable MTP', '<action function="startmtp"/>', ['<condition var1="tw_has_mtp" var2="1"/>', '<condition var1="tw_mtp_enabled" var2="0"/>'], bg='#6E1D14')
mt += chip(552, 1300, 492, 84, 'Disable MTP', '<action function="stopmtp"/>', ['<condition var1="tw_has_mtp" var2="1"/>', '<condition var1="tw_mtp_enabled" var2="1"/>'], bg='#6E1D14')
NEEDS_DECRYPT = ['<condition var1="tw_is_encrypted" var2="1"/>', '<condition var1="tw_is_decrypted" var2="0"/>']
decrypt_act = ('<actions>\n\t\t\t\t\t<action function="set">tw_crypto_user_id=0</action>\n\t\t\t\t\t<action function="set">tw_crypto_password=</action>'
               '\n\t\t\t\t\t<action function="set">tw_password_fail=0</action>\n\t\t\t\t\t<action function="set">tw_crypto_pwtype=%tw_crypto_pwtype_0%</action>'
               '\n\t\t\t\t\t<action function="page">decrypt</action>\n\t\t\t\t</actions>')
mt += chip(260, 1404, 560, 84, 'Back to Extra Options', BACK_EXTRA, ['<condition var1="tw_is_encrypted" var2="0"/>'], bg='#2A2A2A')
mt += chip(260, 1404, 560, 84, 'Back to Extra Options', BACK_EXTRA, ['<condition var1="tw_is_encrypted" var2="1"/>', '<condition var1="tw_is_decrypted" var2="1"/>'], bg='#2A2A2A')
mt += chip(36, 1404, 492, 84, 'Back to Extra Options', BACK_EXTRA, NEEDS_DECRYPT, bg='#2A2A2A')
mt += chip(552, 1404, 492, 84, 'Decrypt Data', decrypt_act, NEEDS_DECRYPT, bg='#6E1D14')
mt += KEYS('advanced') + """			<template name="scrp_tabs_extra"/>
		</page>"""
i, j = page_span(pt, 'mount'); pt = pt[:i] + mt + pt[j:]


# ---- Settings screens (own module)
_info = dict(build=os.environ.get('SCRP_BUILD', 'dev'),
             kernel=os.environ.get('SCRP_KERNEL', '4.4.177-TeamWinRecoveryProject'),
             date=datetime.datetime.now(datetime.timezone.utc).strftime('%b %d, %Y'))
ui, pt, _grp_heights = scrp_settings.apply(ui, pt, None, ICONS, dict(cond_xml=cond_xml, chip=chip, page_span=page_span, stock_page=stock_page), _info)

# ============================================================ write
os.makedirs(os.path.join(OUT, 'images'), exist_ok=True)
open(os.path.join(OUT, 'ui.xml'), 'w', encoding='utf-8').write(ui)
open(os.path.join(OUT, 'portrait.xml'), 'w', encoding='utf-8').write(pt)

# ============================================================ art (logical size)
IMG = os.path.join(OUT, 'images')
# 1) recolor the stock images that have the blue accent baked in (checkboxes, progress, sliders...)
SKIP = {'splashlogo.png', 'splashteamwin.png', 'file.png', 'fab_selectfolder.png', 'logo.png'}
recolored = 0
for fn in sorted(os.listdir(os.path.join(STOCK, 'images'))):
    if not fn.endswith('.png') or fn in SKIP: continue
    im = Image.open(os.path.join(STOCK, 'images', fn)).convert('RGBA'); px = im.load(); changed = False
    for yy in range(im.height):
        for xx in range(im.width):
            r, g, b, a = px[xx, yy]
            if a and b > r + 60 and b >= g and 100 <= g <= 200 and r < 140:   # blue family
                w = r / 255.0                                                   # blend toward white
                px[xx, yy] = tuple(int(NEW_ACCENT[k] * (1 - w) + 255 * w) for k in range(3)) + (a,); changed = True
    if changed: im.save(os.path.join(IMG, fn), optimize=True); recolored += 1
# 2) paw logo, 184x256 (stock logo size)
S = 4; W, H = 184 * S, 256 * S
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
gold = (255, 201, 77, 255); cx, cy = W // 2, H // 2 + 20
d.ellipse((cx - 150, cy + 10, cx + 150, cy + 230), fill=gold)
for dx, dy, rx, ry in ((-210, -60, 52, 72), (-80, -150, 56, 78), (80, -150, 56, 78), (210, -60, 52, 72)):
    d.ellipse((cx + dx - rx, cy + dy - ry, cx + dx + rx, cy + dy + ry), fill=gold)
im.resize((184, 256), Image.LANCZOS).save(os.path.join(IMG, 'logo.png'), optimize=True)
# 3) home background (splash art rows between header and navbar, stretched to logical size)
sp = Image.open(SPLASH).convert('RGB'); assert sp.size == (720, 1520), sp.size
sp.crop((0, 203, 720, 1419)).resize((1080, 1536), Image.LANCZOS).save(os.path.join(IMG, 'home_bg.png'), optimize=True)
# 3b) search (magnifier) icon, 120x120 logical, light on a translucent dark disc
S2 = 4; sz = 120 * S2
mg = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); md = ImageDraw.Draw(mg)
md.ellipse((0, 0, sz - 1, sz - 1), fill=(0, 0, 0, 70))
lc = (243, 227, 221, 255)
md.ellipse((30 * S2, 28 * S2, 74 * S2, 72 * S2), outline=lc, width=8 * S2 // 2)
md.line((68 * S2, 68 * S2, 90 * S2, 90 * S2), fill=lc, width=9 * S2)
md.ellipse((86 * S2 - 4 * S2, 86 * S2 - 4 * S2, 90 * S2 + 4 * S2 + 1, 90 * S2 + 4 * S2 + 1), fill=lc)
mg.resize((120, 120), Image.LANCZOS).save(os.path.join(IMG, 'search.png'), optimize=True)
# 3c) clear-search (X) icon, same disc as the magnifier
cl = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
cd.ellipse((0, 0, sz - 1, sz - 1), fill=(0, 0, 0, 70))
cd.line((38 * S2, 38 * S2, 82 * S2, 82 * S2), fill=lc, width=9 * S2)
cd.line((82 * S2, 38 * S2, 38 * S2, 82 * S2), fill=lc, width=9 * S2)
cl.resize((120, 120), Image.LANCZOS).save(os.path.join(IMG, 'search_clear.png'), optimize=True)
# 4) file list icons (from the generated icon set) and the folder FAB
for src, dst in (('ic_folder.png', 'folder.png'), ('ic_file.png', 'file.png')):
    Image.open(os.path.join(IMG, src)).convert('RGBA').save(os.path.join(IMG, dst), optimize=True)
if ICONS:
    ic = Image.open(os.path.join(ICONS, 'folder_open.png')).convert('RGBA').resize((92, 92), Image.LANCZOS)
    big = Image.new('RGBA', (216 * 4, 192 * 4), (0, 0, 0, 0)); dd = ImageDraw.Draw(big)
    dd.ellipse((108 * 4 - 84 * 4, 96 * 4 - 84 * 4, 108 * 4 + 84 * 4, 96 * 4 + 84 * 4), fill=gold)
    fab = big.resize((216, 192), Image.LANCZOS); fab.alpha_composite(ic, (108 - 46, 96 - 46))
    fab.save(os.path.join(IMG, 'fab_selectfolder.png'), optimize=True)

# 5) SCRP buttons, sliders and check boxes (same canvas sizes as the stock images they replace)
def rrect(size, box, radius, fill, outline=None, width=0, S=4):
    W, H = size
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius * S, fill=fill, outline=outline, width=width * S)
    return im
def save(im, name, size):
    im.resize(size, Image.LANCZOS).save(os.path.join(IMG, name + '.png'), optimize=True)

G = (255, 201, 77, 255)
for name, size, box in (('main_button_half_height', (504, 192), (36, 32, 468, 160)),
                        ('main_button_half_height_full_width', (1008, 192), (36, 32, 972, 160)),
                        ('main_button', (504, 288), (36, 32, 468, 256))):
    save(rrect(size, box, 26, (46, 46, 46, 255), G, 4), name, size)
save(rrect((936, 192), (0, 32, 936, 160), 64, (74, 26, 20, 255), G, 4), 'slider', (936, 192))
save(rrect((936, 192), (0, 32, 936, 160), 64, (208, 58, 34, 255), G, 4), 'slider_used', (936, 192))
th = rrect((288, 192), (0, 32, 288, 160), 64, G)
td = ImageDraw.Draw(th)
for ox in (0, 40):
    td.line([((108 + ox) * 4, 72 * 4), ((144 + ox) * 4, 96 * 4), ((108 + ox) * 4, 120 * 4)], fill=(26, 26, 26, 255), width=14 * 4, joint='curve')
save(th, 'slider_touch', (288, 192))
on = rrect((84, 84), (4, 4, 80, 80), 16, G)
od = ImageDraw.Draw(on)
od.line([(26 * 4, 26 * 4), (58 * 4, 58 * 4)], fill=(26, 26, 26, 255), width=9 * 4)
od.line([(58 * 4, 26 * 4), (26 * 4, 58 * 4)], fill=(26, 26, 26, 255), width=9 * 4)
save(on, 'scrp_check_on', (84, 84))
save(rrect((84, 84), (6, 6, 78, 78), 16, (0, 0, 0, 0), G, 5), 'scrp_check_off', (84, 84))

# 6) sad cat for the empty Backups screen (source art with its own transparency, bottom edge faded)
cat_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'sad_cat.png')
if os.path.exists(cat_src):
    cat = Image.open(cat_src).convert('RGBA'); ca = cat.getchannel('A'); cw, ch = cat.size
    start = int(ch * 0.84); px = ca.load()
    for yy in range(start, ch):
        f = 1.0 - (yy - start) / float(ch - start)
        for xx in range(cw): px[xx, yy] = int(px[xx, yy] * f)
    cat.putalpha(ca); cat.save(os.path.join(IMG, 'sad_cat.png'), optimize=True)


# 7) Extra Options / Reboot / Mount art: excited cat, faint paw-print background, rounded tool cards, label pill
import random
art_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art')
ec = os.path.join(art_dir, 'excited_cat.png')
if os.path.exists(ec):
    ecat = Image.open(ec).convert('RGBA')
    ecat.resize((190, 190), Image.LANCZOS).save(os.path.join(IMG, 'extra_cat.png'), optimize=True)
    ecat.resize((140, 140), Image.LANCZOS).save(os.path.join(IMG, 'extra_cat_s.png'), optimize=True)

def paw_tile(size, rgba):
    S4 = 4; w, h = size
    pm = Image.new('RGBA', (w * S4, h * S4), (0, 0, 0, 0)); pd = ImageDraw.Draw(pm)
    cx, cy = w * S4 // 2, h * S4 // 2 + h * S4 // 10
    u = w * S4 / 100.0
    pd.ellipse((cx - 28 * u, cy - 2 * u, cx + 28 * u, cy + 38 * u), fill=rgba)
    for dx, dy, rx, ry in ((-38, -14, 9, 13), (-14, -30, 10, 14), (14, -30, 10, 14), (38, -14, 9, 13)):
        pd.ellipse((cx + (dx - rx) * u, cy + (dy - ry) * u, cx + (dx + rx) * u, cy + (dy + ry) * u), fill=rgba)
    return pm.resize((w, h), Image.LANCZOS)

bgw, bgh = 1080, 1346                    # between the header and the tab bar (logical px)
pb = Image.new('RGBA', (bgw, bgh), (35, 35, 35, 255)); rnd = random.Random(7)
for gy in range(5):
    for gx in range(4):
        sz = rnd.randint(110, 150)
        px_ = int(gx * 270 + 135 + rnd.randint(-45, 45) - sz / 2 + (135 if gy % 2 else 0)) % (bgw - sz)
        py_ = int(gy * 270 + 135 + rnd.randint(-40, 40) - sz / 2)
        tile = paw_tile((sz, sz), (58, 58, 58, 255)).rotate(rnd.randint(-40, 40), expand=True, resample=Image.BICUBIC)
        pb.alpha_composite(tile, (max(0, min(bgw - tile.width, px_)), max(0, min(bgh - tile.height, py_))))
pb.convert('RGB').save(os.path.join(IMG, 'paw_bg.png'), optimize=True)

save(rrect((1008, 148), (2, 2, 1006, 146), 34, (116, 22, 17, 255), G, 4), 'scrp_card', (1008, 148))
save(rrect((1008, 148), (2, 2, 1006, 146), 34, (74, 24, 20, 255), (150, 120, 60, 255), 4), 'scrp_card_dim', (1008, 148))
save(rrect((340, 64), (1, 1, 339, 63), 31, (0, 0, 0, 96), (255, 201, 77, 70), 2), 'scrp_pill', (340, 64))
# small check boxes for the dense Mount list
son = rrect((64, 64), (3, 3, 61, 61), 12, G)
sd = ImageDraw.Draw(son)
sd.line([(20 * 4, 20 * 4), (44 * 4, 44 * 4)], fill=(26, 26, 26, 255), width=7 * 4)
sd.line([(44 * 4, 20 * 4), (20 * 4, 44 * 4)], fill=(26, 26, 26, 255), width=7 * 4)
save(son, 'scrp_check_on_s', (64, 64))
save(rrect((64, 64), (5, 5, 59, 59), 12, (0, 0, 0, 0), G, 4), 'scrp_check_off_s', (64, 64))

scrp_settings.make_art(IMG, ICONS, _grp_heights)
print(f'theme patched -> {OUT} ({recolored} stock images recolored)')
