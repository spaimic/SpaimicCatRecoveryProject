#!/usr/bin/env python3
"""SCRP icon packer: recolor Material icons, rename to theme names, write PNGs.
Usage: make_icons.py <src_dir_1> [src_dir_2 ...] <out_dir>
Looks up icons by Material name (e.g. folder_open) in all src dirs."""
import sys, os, glob
from PIL import Image

LIGHT = (240, 230, 230)   # inactive tab / list icons
GOLD  = (255, 201, 77)    # folders
SRC, OUT = sys.argv[1:-1], sys.argv[-1]
# The stock theme is authored at 1080x1920 and TWRP scales it to the A10 screen
# (x0.667 for retainaspect images), so icons are authored 1.5x larger than their on-screen size.
SCALE = float(os.environ.get('SCRP_ICON_SCALE', '1.5'))

def find(name, color=None):
    """color=None -> black original; 'FFFF00' -> yellow variant"""
    tag = color or '000000'
    for d in SRC:
        for pat in (f'{name}_64dp_{tag}_*.png', f'{name}.png'):
            hit = glob.glob(os.path.join(d, pat))
            if hit and (color is None or '64dp' in hit[0]):
                return hit[0]
    return None

def recolor(path, rgb, size):
    im = Image.open(path).convert('RGBA')
    a = im.getchannel('A')
    out = Image.new('RGBA', im.size, rgb + (0,))
    out.putalpha(a)
    size = int(round(size * SCALE))
    if size != im.size[0]:
        out = out.resize((size, size), Image.LANCZOS)
    return out

# (theme name, material name, color, size) ; color: LIGHT/GOLD/None=keep as-is (yellow)
JOBS = [
 # tabs, inactive then active (user's yellow files, kept as-is)
 ('tab_filemanager','folder_open',LIGHT,64), ('tab_wipe','delete_sweep',LIGHT,64),
 ('tab_backups','settings_backup_restore',LIGHT,64), ('tab_extra','more',LIGHT,64),
 ('tab_settings','settings',LIGHT,64),
 ('tab_filemanager_active','folder_open','Y',64), ('tab_wipe_active','delete_sweep','Y',64),
 ('tab_backups_active','settings_backup_restore','Y',64), ('tab_extra_active','more','Y',64),
 ('tab_settings_active','settings','Y',64),
 # file list
 ('ic_folder','folder',GOLD,64), ('ic_file','files',LIGHT,64), ('ic_img','image',LIGHT,64),
 ('ic_zip','zip_folder',LIGHT,64), ('ic_json','fileJSON',LIGHT,64), ('ic_image','filePNG',LIGHT,64),
 # file actions
 ('act_install','system_update_alt',LIGHT,48), ('act_copy','file_copy',LIGHT,48),
 ('act_move','drive_file_move',LIGHT,48), ('act_rename','edit',LIGHT,48),
 ('act_delete','delete',LIGHT,48), ('act_checksum','fingerprint',LIGHT,48),
 ('ic_backup','archive',(224,69,43),64),
 ('ic_rb_system','update',LIGHT,64), ('ic_rb_download','download',LIGHT,64),
 ('ic_shield','shield',LIGHT,64), ('ic_log','file_copy',LIGHT,64),
 ('act_chmod','lock_open',LIGHT,48), ('act_info','file_open',LIGHT,48),
 ('act_terminal','terminal',LIGHT,48), ('act_edit','edit_square',LIGHT,48),
 ('act_perms','lock',LIGHT,48), ('act_newfolder','add',LIGHT,48),
 # generic
 ('btn_close','close',LIGHT,48), ('btn_ok','check_mark',LIGHT,48), ('btn_save','save',LIGHT,48),
 ('ic_reboot','restart_alt',LIGHT,64), ('ic_power','power_settings_new',LIGHT,64),
 ('ic_terminal','terminal',LIGHT,64), ('ic_game','sports_esports',LIGHT,64),
 ('ic_adb','adb',LIGHT,64), ('ic_storage','storage',LIGHT,64), ('ic_warning','warning',LIGHT,48),
]
os.makedirs(OUT, exist_ok=True)
missing, total = [], 0
for theme, mat, col, size in JOBS:
    if col == 'Y':
        p = find(mat, 'FFFF00')
        if not p: missing.append(theme); continue
        im = Image.open(p).convert('RGBA')
        n = int(round(size * SCALE))
        if n != im.size[0]: im = im.resize((n, n), Image.LANCZOS)
    else:
        p = find(mat)
        if not p: missing.append(theme); continue
        im = recolor(p, col, size)
    f = os.path.join(OUT, theme + '.png'); im.save(f, optimize=True); total += os.path.getsize(f)
print(f'wrote {len(JOBS)-len(missing)} icons, {total/1024:.1f} KB total')
if missing: print('MISSING:', missing)
