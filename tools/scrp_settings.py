#!/usr/bin/env python3
"""SCRP Settings screens (landing page + General, Customization, Security, Display, Vibration,
Regional (+Language), About (+Licenses)).  Called from patch_theme.py:

    ui, pt = scrp_settings.apply(ui, pt, IMG, ICONS, helpers, info)

Only settings that TWRP really has are wired up (stock variables, stock actions).  A few new
persistent switches (tw_scrp_show_*) are implemented in the theme itself (conditions).
"""
import os
from PIL import Image, ImageDraw

GOLD_RGB = (255, 201, 77, 255)
PANEL = (30, 28, 25, 255)
PANEL_LINE = (92, 76, 38, 255)
BAND = (56, 46, 26, 255)

# --------------------------------------------------------------------------- art
def _rr(w, h, r, fill, outline=None, width=0, S=3, corners=None):
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    kw = dict(fill=fill, outline=outline, width=width * S)
    if corners: kw['corners'] = corners
    d.rounded_rectangle((0, 0, w * S - 1, h * S - 1), r * S, **kw)
    return im

def _down(im, size): return im.resize(size, Image.LANCZOS)

def _group_png(path, h):
    S = 3
    body = _rr(1008, h, 28, PANEL, PANEL_LINE, 3, S)
    band = _rr(1008, 56, 28, BAND, None, 0, S, corners=(True, True, False, False))
    body.alpha_composite(band, (0, 0))
    d = ImageDraw.Draw(body)
    d.line((0, 56 * S, 1008 * S, 56 * S), fill=PANEL_LINE, width=2 * S)
    d.rounded_rectangle((0, 0, 1008 * S - 1, h * S - 1), 28 * S, outline=PANEL_LINE, width=3 * S)
    _down(body, (1008, h)).save(path, optimize=True)

def make_art(IMG, ICONS, grp_heights):
    _down(_rr(1008, 124, 30, PANEL, PANEL_LINE, 3), (1008, 124)).save(os.path.join(IMG, 'scrp_set_card.png'), optimize=True)
    for h in sorted(grp_heights): _group_png(os.path.join(IMG, f'scrp_grp_{h}.png'), h)
    # chevron
    S = 4; ch = Image.new('RGBA', (36 * S, 36 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(ch)
    d.line([(10 * S, 5 * S), (26 * S, 18 * S), (10 * S, 31 * S)], fill=GOLD_RGB, width=5 * S, joint='curve')
    _down(ch, (36, 36)).save(os.path.join(IMG, 'scrp_chev.png'), optimize=True)
    # radio buttons
    S = 4
    for name, on in (('scrp_radio_on', True), ('scrp_radio_off', False)):
        r = Image.new('RGBA', (56 * S, 56 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(r)
        d.ellipse((5 * S, 5 * S, 51 * S, 51 * S), outline=GOLD_RGB if on else (140, 112, 52, 255), width=5 * S)
        if on: d.ellipse((17 * S, 17 * S, 39 * S, 39 * S), fill=GOLD_RGB)
        _down(r, (56, 56)).save(os.path.join(IMG, name + '.png'), optimize=True)
    # transparent stand-in for the header paw, slider handle
    Image.new('RGBA', (184, 256), (0, 0, 0, 0)).save(os.path.join(IMG, 'scrp_blank.png'), optimize=True)
    S = 4; hd = Image.new('RGBA', (72 * S, 108 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(hd)
    d.ellipse((14 * S, 32 * S, 58 * S, 76 * S), fill=GOLD_RGB)
    _down(hd, (72, 108)).save(os.path.join(IMG, 'handle.png'), optimize=True)
    # round icon badges for the landing page
    badges = {'general': ('settings', (47, 109, 181)), 'custom': ('edit_square', (192, 113, 42)), 'security': ('lock', (176, 40, 90)),
              'display': ('image', (201, 162, 39)), 'vibration': ('bolt', (31, 154, 160)), 'regional': ('language', (44, 134, 201)),
              'about': ('verified', (150, 138, 112))}
    for key, (icon, rgb) in badges.items():
        S = 3; b = Image.new('RGBA', (88 * S, 88 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.ellipse((0, 0, 88 * S - 1, 88 * S - 1), fill=rgb + (255,), outline=tuple(min(255, c + 50) for c in rgb) + (255,), width=3 * S)
        b = _down(b, (88, 88))
        src = None
        for pat in (icon + '.png',):
            p = os.path.join(ICONS, pat)
            if os.path.exists(p): src = p
        if src is None:
            import glob; g = glob.glob(os.path.join(ICONS, icon + '_64dp_000000_*.png')); src = g[0] if g else None
        if src:
            ic = Image.open(src).convert('RGBA'); a = ic.getchannel('A')
            white = Image.new('RGBA', ic.size, (255, 255, 255, 0)); white.putalpha(a)
            white = white.resize((52, 52), Image.LANCZOS); b.alpha_composite(white, (18, 18))
        b.save(os.path.join(IMG, f'scrp_badge_{key}.png'), optimize=True)

# --------------------------------------------------------------------------- xml helpers
class Ctx(object):
    def __init__(self, helpers, info):
        self.cond_xml = helpers['cond_xml']; self.chip = helpers['chip']; self.info = info
        self.grp = set()
        self.out = []

    def cc(self, conds):
        c = self.cond_xml(list(conds)); return ('\n\t\t\t\t' + c) if c else ''

def _esc(t):
    import re as _r
    return _r.sub(r'&(?!amp;|lt;|gt;|quot;)', '&amp;', t)

def _text(x, y, txt, color, font, conds_cc='', placement=''):
    txt = _esc(txt)
    pl = f' placement="{placement}"' if placement else ''
    return f"""			<text color="{color}">{conds_cc}
				<font resource="{font}"/>
				<placement x="{x}" y="{y}"{pl}/>
				<text>{txt}</text>
			</text>
"""

def group(c, y, h, title, conds=()):
    c.grp.add(h); cc = c.cc(conds)
    return f"""			<image>{cc}
				<image resource="scrp_grp_{h}"/>
				<placement x="36" y="{y}"/>
			</image>
""" + _text(72, y + 11, title, '%gold_color%', 'font_s', cc)

def toggle(c, y, title, sub, var, on='1', off='0', conds=(), last=False):
    """Checkbox row (88 px). Checked when var == on; tapping sets var to off/on."""
    base = list(conds)
    c_on = c.cc(base + [f'<condition var1="{var}" var2="{on}"/>'])
    c_off = c.cc(base + [f'<condition var1="{var}" op="!=" var2="{on}"/>'])
    cc = c.cc(base)
    out = f"""			<image>{c_on}
				<image resource="scrp_check_on_s"/>
				<placement x="104" y="{y + 44}" placement="4"/>
			</image>
			<image>{c_off}
				<image resource="scrp_check_off_s"/>
				<placement x="104" y="{y + 44}" placement="4"/>
			</image>
""" + _text(160, y + 6, title, '%text_color%', 'font_m', cc) + _text(160, y + 50, sub, '%gold_color%', 'font_s', cc)
    out += f"""			<button style="tab">{c_on}
				<placement x="36" y="{y}" w="1008" h="88"/>
				<action function="set">{var}={off}</action>
			</button>
			<button style="tab">{c_off}
				<placement x="36" y="{y}" w="1008" h="88"/>
				<action function="set">{var}={on}</action>
			</button>
"""
    if not last:
        out += f"""			<fill color="#3A3426">{cc}
				<placement x="72" y="{y + 88}" w="936" h="2"/>
			</fill>
"""
    return out

def frame(c, name, title, sub, pill, body, back_target='settings', back_label='Back to Settings', cat=True, extra_back=None):
    cat_c = c.cc(['<condition var1="tw_scrp_show_cat" var2="1"/>'])
    paw_c = c.cc(['<condition var1="tw_scrp_show_paw_bg" var2="1"/>'])
    out = f"""<page name="{name}">
			<template name="page"/>
			<image>{paw_c}
				<image resource="scrp_paw_bg"/>
				<placement x="0" y="%header_height%"/>
			</image>
			<text color="%gold_color%">
				<font resource="font_l"/>
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>{_esc(title)}</text>
			</text>
			<text style="text_m">
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>{_esc(sub)}</text>
			</text>
"""
    if cat:
        out += f"""			<image>{cat_c}
				<image resource="scrp_extra_cat_s"/>
				<placement x="540" y="322" placement="4"/>
			</image>
"""
    out += f"""			<image>
				<image resource="scrp_pill"/>
				<placement x="540" y="394" placement="4"/>
			</image>
""" + _text(540, 376, pill, '%gold_color%', 'font_s', '', '5')
    out += body
    if extra_back:
        out += extra_back
    else:
        out += c.chip(260, 1500, 560, 76, back_label, f'<action function="page">{back_target}</action>', bg='#2A2A2A')
    out += f"""			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">{back_target}</action>
			</action>
			<template name="scrp_tabs_settings"/>
		</page>"""
    return out

def slider(y, label, var, lo, hi, conds_cc=''):
    return f"""			<slidervalue>{conds_cc}
				<placement x="80" y="{y}" w="920"/>
				<text>{label}</text>
				<data variable="{var}" min="{lo}" max="{hi}"/>
			</slidervalue>
"""

# --------------------------------------------------------------------------- pages
def build_pages(c, stock_page):
    P = {}
    info = c.info
    ROW = 88

    # ---------------- landing
    items = [('General', 'Install behavior, backups and file handling', 'general', 'scrp_set_general'),
             ('Customization', 'Status bar, mascot and background options', 'custom', 'scrp_set_custom'),
             ('Security', 'Verification checks and data encryption', 'security', 'scrp_set_security'),
             ('Display', 'Screen brightness, timeout and navigation bar', 'display', 'settings_screen'),
             ('Vibration', 'Haptic feedback strength for taps and actions', 'vibration', 'settings_vibration'),
             ('Regional', 'Language, time zone and 24-hour clock', 'regional', 'settings_timezone'),
             ('About', 'SCRP version, credits, device info and licenses', 'about', 'scrp_set_about')]
    land = """<page name="settings">
			<template name="page"/>
			<image>
				<condition var1="tw_scrp_show_paw_bg" var2="1"/>
				<image resource="scrp_paw_bg"/>
				<placement x="0" y="%header_height%"/>
			</image>
			<text color="%gold_color%">
				<font resource="font_l"/>
				<placement x="%col1_x_header%" y="%row3_header_y%"/>
				<text>Settings</text>
			</text>
			<text style="text_m">
				<placement x="%col1_x_header%" y="%row4_header_y%"/>
				<text>Configure recovery preferences and options</text>
			</text>
			<image>
				<condition var1="tw_scrp_show_cat" var2="1"/>
				<image resource="scrp_extra_cat_s"/>
				<placement x="540" y="336" placement="4"/>
			</image>
			<image>
				<image resource="scrp_pill"/>
				<placement x="540" y="412" placement="4"/>
			</image>
""" + _text(540, 394, 'System Preferences', '%gold_color%', 'font_s', '', '5')
    for k, (title, sub, badge, target) in enumerate(items):
        y = 470 + k * 140
        land += f"""			<image>
				<image resource="scrp_set_card"/>
				<placement x="36" y="{y}"/>
			</image>
			<image>
				<image resource="scrp_badge_{badge}"/>
				<placement x="116" y="{y + 62}" placement="4"/>
			</image>
""" + _text(190, y + 22, title, '%text_color%', 'font_m') + _text(190, y + 72, sub, '%gold_color%', 'font_s') + f"""			<image>
				<image resource="scrp_chev"/>
				<placement x="1002" y="{y + 62}" placement="4"/>
			</image>
			<button style="tab">
				<placement x="36" y="{y}" w="1008" h="124"/>
				<action function="page">{target}</action>
			</button>
"""
    land += _text(540, 1470, 'Tap a category to customize recovery preferences', '#CFC3BD', 'font_s', '', '5')
    land += """			<action>
				<touch key="home"/>
				<action function="page">main</action>
			</action>
			<action>
				<touch key="back"/>
				<action function="page">main</action>
			</action>
			<template name="scrp_tabs_settings"/>
		</page>"""
    P['settings'] = land

    # ---------------- General
    body = group(c, 440, 56 + 2 * ROW + 8, 'INSTALLING ZIPS')
    body += toggle(c, 440 + 56 + 4, 'Reboot after installing', 'Restart automatically when a zip finishes flashing', 'tw_install_reboot')
    body += toggle(c, 440 + 56 + 4 + ROW, 'Unmount system before installing', 'Release the system partition before flashing a zip', 'tw_unmount_system', last=True)
    y2 = 440 + 56 + 2 * ROW + 8 + 16
    body += group(c, y2, 56 + 2 * ROW + 8, 'BACKUP & WIPE')
    body += toggle(c, y2 + 60, 'Use rm -rf instead of formatting', 'Delete files one by one instead of formatting the partition', 'tw_rm_rf')
    body += toggle(c, y2 + 60 + ROW, 'Skip free space check before backup', 'Start a backup even when free space looks too low', 'tw_disable_free_space', last=True)
    restore = '<actions>\n\t\t\t\t\t<action function="set">tw_samsung_navbar=0</action>\n\t\t\t\t\t<action function="set">tw_tab_icons=0</action>\n\t\t\t\t\t<action function="restoredefaultsettings"/>\n\t\t\t\t</actions>'
    back = c.chip(36, 1500, 492, 76, 'Back to Settings', '<action function="page">settings</action>', bg='#2A2A2A') + c.chip(552, 1500, 492, 76, 'Restore Defaults', restore, bg='#6E1D14')
    P['scrp_set_general'] = frame(c, 'scrp_set_general', 'General', 'Install behavior, backups and file handling', 'General Settings', body, extra_back=back)

    # ---------------- Customization
    body = group(c, 440, 56 + 4 * ROW + 8, 'STATUS BAR & TOP BAR')
    rows = [('Show CPU temperature', 'Display the CPU temperature in the status bar', 'tw_scrp_show_cpu'),
            ('Show battery percentage', 'Show the exact battery level in the status bar', 'tw_scrp_show_battery'),
            ('Use 24-hour clock', 'Show the time in 24-hour format', 'tw_military_time'),
            ('Show paw icon in header', 'Display the gold paw print in the top banner', 'tw_scrp_show_paw')]
    for k, (t, s_, v) in enumerate(rows):
        body += toggle(c, 440 + 60 + k * ROW, t, s_, v, last=(k == 3))
    y2 = 440 + 56 + 4 * ROW + 8 + 16
    body += group(c, y2, 56 + 2 * ROW + 8, 'UI ELEMENTS & MASCOT')
    body += toggle(c, y2 + 60, 'Show cat mascot on menu screens', 'Display the SpaimicCat mascot illustrations', 'tw_scrp_show_cat')
    body += toggle(c, y2 + 60 + ROW, 'Show paw print background', 'Show the faint paw watermark behind menus', 'tw_scrp_show_paw_bg', last=True)
    P['scrp_set_custom'] = frame(c, 'scrp_set_custom', 'Customization', 'Status bar, mascot and background options', 'Customization', body)

    # ---------------- Security
    body = group(c, 440, 56 + 3 * ROW + 8, 'ZIP VERIFICATION')
    body += toggle(c, 500, 'Zip signature verification', 'Only install zip files that carry a valid signature', 'tw_signed_zip_verify')
    body += toggle(c, 500 + ROW, 'Skip digest check before installing', 'Install zips without checking their digest file', 'tw_skip_digest_check_zip')
    body += toggle(c, 500 + 2 * ROW, 'Use SHA2 for hashing', 'Use SHA2 instead of MD5 for backup digests', 'tw_use_sha2', conds=['<condition var1="tw_no_sha2" var2="0"/>'], last=True)
    y2 = 440 + 56 + 3 * ROW + 8 + 16
    body += group(c, y2, 56 + 2 * ROW + 8, 'BACKUP VERIFICATION')
    body += toggle(c, y2 + 60, 'Skip digest generation during backup', 'Faster backups, but nothing to verify later', 'tw_skip_digest_generate')
    body += toggle(c, y2 + 60 + ROW, 'Verify backup files before restoring', 'Check backup digests when restoring a backup', 'tw_skip_digest_check', last=True)
    y3 = y2 + 56 + 2 * ROW + 8 + 16
    body += group(c, y3, 56 + ROW + 100, 'ENCRYPTION & DATA')
    body += _text(72, y3 + 68, 'Data partition', '%text_color%', 'font_m')
    NOENC = '<condition var1="tw_is_encrypted" var2="0"/>'
    ENC_OK = ['<condition var1="tw_is_encrypted" var2="1"/>', '<condition var1="tw_is_decrypted" var2="1"/>']
    ENC_LOCK = ['<condition var1="tw_is_encrypted" var2="1"/>', '<condition var1="tw_is_decrypted" var2="0"/>']
    for txt, cd, col in (('Not encrypted', [NOENC], '%gold_color%'), ('Encrypted - unlocked', ENC_OK, '%gold_color%'), ('Encrypted - locked', ENC_LOCK, '%text_fail_color%')):
        cc = c.cc(cd)
        body += f"""			<text color="{col}">{cc}
				<font resource="font_m"/>
				<placement x="1008" y="{y3 + 68}" placement="1"/>
				<text>{txt}</text>
			</text>
"""
    decrypt = ('<actions>\n\t\t\t\t\t<action function="set">tw_crypto_user_id=0</action>\n\t\t\t\t\t<action function="set">tw_crypto_password=</action>'
               '\n\t\t\t\t\t<action function="set">tw_password_fail=0</action>\n\t\t\t\t\t<action function="set">tw_crypto_pwtype=%tw_crypto_pwtype_0%</action>'
               '\n\t\t\t\t\t<action function="page">decrypt</action>\n\t\t\t\t</actions>')
    body += c.chip(72, y3 + 56 + ROW + 4, 936, 76, 'Decrypt Data', decrypt, ENC_LOCK, bg='#6E1D14')
    P['scrp_set_security'] = frame(c, 'scrp_set_security', 'Security', 'Verification checks and data encryption', 'Security Options', body)

    # ---------------- Display (stock page name settings_screen)
    NOT_NOTIMEOUT = '<condition var1="tw_no_screen_timeout" op="!=" var2="1"/>'
    HAS_BRIGHT = '<condition var1="tw_has_brightnesss_file" var2="1"/>'
    NO_BRIGHT = '<condition var1="tw_has_brightnesss_file" op="!=" var2="1"/>'
    body = group(c, 440, 56 + 170, 'SCREEN BRIGHTNESS')
    bcc = c.cc([HAS_BRIGHT])
    body += f"""			<slidervalue>{bcc}
				<placement x="80" y="512" w="920"/>
				<text>Brightness: %tw_brightness_pct%%</text>
				<data variable="tw_brightness_pct" min="10" max="100"/>
				<actions>
					<action function="set">tw_brightness=%tw_brightness_max%</action>
					<action function="compute">tw_brightness*%tw_brightness_pct%</action>
					<action function="compute">tw_brightness/100</action>
					<action function="setbrightness">%tw_brightness%</action>
				</actions>
			</slidervalue>
"""
    body += _text(72, 530, 'Brightness control is not available on this device', '#CFC3BD', 'font_s', c.cc([NO_BRIGHT]))
    y2 = 440 + 56 + 170 + 16
    body += group(c, y2, 56 + 150, 'SCREEN TIMEOUT', [NOT_NOTIMEOUT])
    opts = [('15s', 15), ('30s', 30), ('1m', 60), ('2m', 120), ('5m', 300), ('Never', 0)]
    for k, (lab, val) in enumerate(opts):
        x = 64 + k * 160
        on_c = c.cc([NOT_NOTIMEOUT, f'<condition var1="tw_screen_timeout_secs" var2="{val}"/>'])
        off_c = c.cc([NOT_NOTIMEOUT, f'<condition var1="tw_screen_timeout_secs" op="!=" var2="{val}"/>'])
        body += f"""			<image>{on_c}
				<image resource="scrp_radio_on"/>
				<placement x="{x + 28}" y="{y2 + 104}" placement="4"/>
			</image>
			<image>{off_c}
				<image resource="scrp_radio_off"/>
				<placement x="{x + 28}" y="{y2 + 104}" placement="4"/>
			</image>
""" + _text(x + 60, y2 + 86, lab, '%text_color%', 'font_s', c.cc([NOT_NOTIMEOUT])) + f"""			<button style="tab">{c.cc([NOT_NOTIMEOUT])}
				<placement x="{x}" y="{y2 + 64}" w="150" h="80"/>
				<action function="set">tw_screen_timeout_secs={val}</action>
			</button>
"""
    body += _text(72, y2 + 150, 'Turn off the screen when inactive to save battery', '%gold_color%', 'font_s', c.cc([NOT_NOTIMEOUT]))
    y3 = y2 + 56 + 150 + 16
    body += group(c, y3, 56 + ROW + 8, 'NAVIGATION BAR')
    body += toggle(c, y3 + 60, 'Reversed navbar layout', 'Swap the back and log buttons (Samsung style)', 'tw_samsung_navbar', last=True)
    P['settings_screen'] = frame(c, 'settings_screen', 'Display', 'Screen brightness, timeout and navigation bar', 'Display Settings', body)

    # ---------------- Vibration
    HAPTICS = '<condition var1="tw_disable_haptics" var2="0"/>'
    NOHAPT = '<condition var1="tw_disable_haptics" var2="1"/>'
    body = group(c, 440, 56 + 3 * 150 + 20, 'VIBRATION STRENGTH (MS)')
    hc = c.cc([HAPTICS])
    body += slider(512, 'Button Taps:', 'tw_button_vibrate', 0, 300, hc)
    body += slider(662, 'Keyboard Taps:', 'tw_keyboard_vibrate', 0, 300, hc)
    body += slider(812, 'Action Complete:', 'tw_action_vibrate', 0, 500, hc)
    body += _text(72, 530, 'Vibration is turned off for this device', '%text_fail_color%', 'font_m', c.cc([NOHAPT]))
    body += _text(540, 1010 + 40, 'Set a slider to 0 to turn that vibration off', '#CFC3BD', 'font_s', c.cc([HAPTICS]), '5')
    P['settings_vibration'] = frame(c, 'settings_vibration', 'Vibration', 'Haptic feedback strength for taps and actions', 'Vibration Settings', body)

    # ---------------- Regional (stock page name settings_timezone)
    body = group(c, 440, 56 + 410, 'TIME ZONE')
    tz_old = stock_page('settings_timezone')
    import re as _re
    items_xml = ''.join(_re.findall(r'\t\t\t\t<listitem name="[^"]*">[^<]*</listitem>\n', tz_old))
    body += f"""			<listbox>
				<placement x="48" y="502" w="984" h="390"/>
				<background color="#1E1C19"/>
				<icon selected="scrp_radio_on" unselected="scrp_radio_off"/>
				<data name="tw_time_zone_guisel"/>
{items_xml}			</listbox>
"""
    y2 = 440 + 56 + 410 + 16
    body += group(c, y2, 56 + 2 * ROW + 8, 'OPTIONS')
    body += toggle(c, y2 + 60, 'Use daylight savings time (DST)', 'Adjust the clock for daylight savings', 'tw_time_zone_guidst')
    body += toggle(c, y2 + 60 + ROW, 'Use 24-hour clock', 'Show the time in 24-hour format', 'tw_military_time', last=True)
    y3 = y2 + 56 + 2 * ROW + 8 + 16
    body += group(c, y3, 56 + 76, 'OFFSET (MINUTES, USUALLY 0)')
    for k, (lab, val) in enumerate((('None', 0), ('15', 15), ('30', 30), ('45', 45))):
        x = 64 + k * 240
        on_c = c.cc([f'<condition var1="tw_time_zone_guioffset" var2="{val}"/>'])
        off_c = c.cc([f'<condition var1="tw_time_zone_guioffset" op="!=" var2="{val}"/>'])
        body += f"""			<fill color="%gold_color%">{on_c}
				<placement x="{x}" y="{y3 + 62}" w="216" h="60"/>
			</fill>
			<fill color="#2E2E2E">{on_c}
				<placement x="{x + 4}" y="{y3 + 66}" w="208" h="52"/>
			</fill>
			<fill color="#6A5A2C">{off_c}
				<placement x="{x}" y="{y3 + 62}" w="216" h="60"/>
			</fill>
			<fill color="#2A2A2A">{off_c}
				<placement x="{x + 3}" y="{y3 + 65}" w="210" h="54"/>
			</fill>
""" + _text(x + 108, y3 + 74, lab, '%text_color%', 'font_s', '', '5') + f"""			<button style="tab">
				<placement x="{x}" y="{y3 + 62}" w="216" h="60"/>
				<action function="set">tw_time_zone_guioffset={val}</action>
			</button>
"""
    y4 = y3 + 56 + 76 + 16
    body += c.chip(36, y4, 492, 76, 'Language: %tw_language_display%', '<action function="page">settings_language</action>', bg='#6E1D14')
    body += c.chip(552, y4, 492, 76, 'Set Time Zone', '<action function="setguitimezone"/>', bg='#6E1D14')
    P['settings_timezone'] = frame(c, 'settings_timezone', 'Regional', 'Language, time zone and 24-hour clock', 'Regional Settings', body)

    # ---------------- Language
    body = group(c, 440, 56 + 770, 'SELECT LANGUAGE')
    body += f"""			<listbox>
				<placement x="48" y="502" w="984" h="750"/>
				<background color="#1E1C19"/>
				<icon selected="scrp_radio_on" unselected="scrp_radio_off"/>
				<data name="tw_language"/>
			</listbox>
"""
    body += c.chip(36, 1424, 1008, 64, 'Set Language', '<action function="setlanguage"></action>', bg='#6E1D14')
    P['settings_language'] = frame(c, 'settings_language', 'Language', 'Current: %tw_language_display%', 'Language', body, back_target='settings_timezone', back_label='Back to Regional', cat=False)

    # ---------------- About
    body = _text(540, 446, 'SpaimicCat Recovery Project', '%text_color%', 'font_l', '', '5')
    body += _text(540, 512, 'Build ' + info['build'] + '  |  TWRP %tw_version%', '%gold_color%', 'font_s', '', '5')
    def line(y, label, value):
        return _text(72, y, label, '%text_color%', 'font_s') + _text(1008, y, value, '%gold_color%', 'font_s', '', '1')
    y = 570
    body += group(c, y, 56 + 3 * 52 + 16, 'DEVICE INFORMATION')
    body += line(y + 68, 'Device', 'Samsung Galaxy A10 (SM-A105F)') + line(y + 120, 'Kernel', info['kernel']) + line(y + 172, 'Build date', info['date'])
    y2 = y + 56 + 3 * 52 + 16 + 16
    body += group(c, y2, 56 + 2 * 52 + 16, 'PROJECT CREDITS')
    body += line(y2 + 68, 'Lead developer', 'Spaimic') + line(y2 + 120, 'Based on', 'TeamWin Recovery Project (TWRP)')
    y3 = y2 + 56 + 2 * 52 + 16 + 16
    body += group(c, y3, 56 + 2 * 52 + 88, 'LEGAL & LICENSE')
    body += _text(72, y3 + 68, 'Licensed under GNU General Public License v3.0 (GPLv3)', '%text_color%', 'font_s')
    body += _text(72, y3 + 120, 'Copyright \u00a9 2026 SpaimicCat Projects', '%text_color%', 'font_s')
    body += c.chip(72, y3 + 56 + 2 * 52 + 4, 520, 64, 'View Open Source Licenses', '<action function="page">scrp_set_licenses</action>', bg='#2E2E2E')
    P['scrp_set_about'] = frame(c, 'scrp_set_about', 'About', 'SCRP version, credits, device info and licenses', 'About SCRP', body)

    # ---------------- Licenses
    lic = [('SCRP (this recovery)', 'GPLv3 - github.com/spaimic/SpaimicCatRecoveryProject'),
           ('TWRP - TeamWin Recovery Project', 'GPLv3 - github.com/TeamWin/android_bootable_recovery'),
           ('Linux kernel', 'GPLv2'),
           ('Roboto Condensed font', 'Apache License 2.0'),
           ('Material Symbols icons', 'Apache License 2.0')]
    body = group(c, 440, 56 + len(lic) * 104 + 16, 'OPEN SOURCE COMPONENTS')
    for k, (a, b) in enumerate(lic):
        body += _text(72, 440 + 66 + k * 104, a, '%text_color%', 'font_m') + _text(72, 440 + 66 + k * 104 + 46, b, '%gold_color%', 'font_s')
    P['scrp_set_licenses'] = frame(c, 'scrp_set_licenses', 'Licenses', 'Open source components used by SCRP', 'Licenses', body, back_target='scrp_set_about', back_label='Back to About', cat=False)
    return P

# --------------------------------------------------------------------------- entry point
def apply(ui, pt, IMG, ICONS, helpers, info):
    page_span = helpers['page_span']; stock_page = helpers['stock_page']
    c = Ctx(helpers, info)
    P = build_pages(c, stock_page)

    # --- new persistent switches
    sw = ''.join(f'\t\t<variable name="{n}" value="1" persist="1"/>\n' for n in ('tw_scrp_show_cpu', 'tw_scrp_show_battery', 'tw_scrp_show_paw', 'tw_scrp_show_cat', 'tw_scrp_show_paw_bg'))
    marker = '\t\t<variable name="tw_scrp_searching" value="0"/>\n'
    assert ui.count(marker) == 1
    ui = ui.replace(marker, sw + marker)

    # --- resources
    res = ''
    for h in sorted(c.grp): res += f'\t\t<image name="scrp_grp_{h}" filename="scrp_grp_{h}"/>\n'
    res += '\t\t<image name="scrp_set_card" filename="scrp_set_card"/>\n'
    for k in ('general', 'custom', 'security', 'display', 'vibration', 'regional', 'about'):
        res += f'\t\t<image name="scrp_badge_{k}" filename="scrp_badge_{k}" retainaspect="1"/>\n'
    for n in ('scrp_chev', 'scrp_radio_on', 'scrp_radio_off', 'scrp_blank'):
        res += f'\t\t<image name="{n}" filename="{n}" retainaspect="1"/>\n'
    anchor = '\t\t<image name="scrp_pill"'
    assert ui.count(anchor) == 1
    ui = ui.replace(anchor, res + anchor)

    # --- header paw + status bar switches (page template)
    def rep(s, old, new, cnt=1):
        assert s.count(old) == cnt, (old[:70], s.count(old)); return s.replace(old, new)
    ui = rep(ui, '''			<image>
				<condition var1="tw_busy" var2="1"/>
				<image resource="logo"/>
				<placement x="0" y="0"/>
			</image>

			<button>
				<condition var1="tw_busy" var2="0"/>
				<placement x="0" y="0"/>
				<image resource="logo"/>
				<action function="key">home</action>
			</button>''', '''			<image>
				<conditions>
					<condition var1="tw_busy" var2="1"/>
					<condition var1="tw_scrp_show_paw" var2="1"/>
				</conditions>
				<image resource="logo"/>
				<placement x="0" y="0"/>
			</image>
			<button>
				<conditions>
					<condition var1="tw_busy" var2="0"/>
					<condition var1="tw_scrp_show_paw" var2="1"/>
				</conditions>
				<placement x="0" y="0"/>
				<image resource="logo"/>
				<action function="key">home</action>
			</button>
			<button>
				<conditions>
					<condition var1="tw_busy" var2="0"/>
					<condition var1="tw_scrp_show_paw" var2="0"/>
				</conditions>
				<placement x="0" y="0"/>
				<image resource="scrp_blank"/>
				<action function="key">home</action>
			</button>''')
    ui = rep(ui, '''				<condition var1="tw_no_cpu_temp" var2="0"/>
				<condition var1="tw_cpu_pos_x" var2="0"/>''', '''				<condition var1="tw_no_cpu_temp" var2="0"/>
				<condition var1="tw_cpu_pos_x" var2="0"/>
				<condition var1="tw_scrp_show_cpu" var2="1"/>''')
    ui = rep(ui, '''				<condition var1="tw_no_cpu_temp" var2="0"/>
				<condition var1="tw_cpu_pos_x" op="!=" var2="0"/>''', '''				<condition var1="tw_no_cpu_temp" var2="0"/>
				<condition var1="tw_cpu_pos_x" op="!=" var2="0"/>
				<condition var1="tw_scrp_show_cpu" var2="1"/>''')
    ui = rep(ui, '''					<condition var1="tw_no_battery_percent" var2="0"/>''', '''					<condition var1="tw_no_battery_percent" var2="0"/>
					<condition var1="tw_scrp_show_battery" var2="1"/>''', 2)

    # --- replace / add pages
    i, j = page_span(pt, 'settings'); 
    new_first = P.pop('settings')
    rest = '\n\n\t\t'.join(P[k] for k in ('scrp_set_general', 'scrp_set_custom', 'scrp_set_security', 'scrp_set_about', 'scrp_set_licenses'))
    pt = pt[:i] + new_first + '\n\n\t\t' + rest + pt[j:]
    for name in ('settings_screen', 'settings_vibration', 'settings_timezone', 'settings_language'):
        i, j = page_span(pt, name); pt = pt[:i] + P[name] + pt[j:]
    return ui, pt, set(c.grp)
