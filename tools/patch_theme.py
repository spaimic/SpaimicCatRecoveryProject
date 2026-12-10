#!/usr/bin/env python3
"""SCRP theme patcher. Reads the stock TWRP theme (reference/twres_stock) and writes the
SCRP-styled ui.xml / portrait.xml / art into <out>. Run after make_icons.py, before repack.py.

usage: patch_theme.py <stock_twres_dir> <out_twres_dir> <splash_png> [icons_src_dir]
The stock theme is authored at 1080x1920 and TWRP scales it to the screen, so all art here
is authored at that LOGICAL size (physical = logical x 0.667 wide, x 0.7917 tall on the A10).
"""
import os, re, sys
from PIL import Image, ImageDraw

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
print(f'theme patched -> {OUT} ({recolored} stock images recolored)')
