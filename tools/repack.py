#!/usr/bin/env python3
"""SCRP stage-1 repacker: overlay files onto a stock TWRP recovery.img ramdisk.

Handles Samsung boot header v1 (kernel | ramdisk | second | recovery_dtbo),
keeps kernel + recovery_dtbo + SEANDROIDENFORCE trailer byte-identical,
rebuilds the header (ramdisk size, dtbo offset, id SHA1), enforces the size
limit, and writes an Odin .tar / .tar.md5.
"""
import argparse, gzip, hashlib, io, os, struct, sys, tarfile, time

HDR_FMT = '<8s10I16s512s32s'          # 0x000-0x260
HDR_LEN = struct.calcsize(HDR_FMT)    # 608
V1_OFF  = 0x660                       # recovery_dtbo_size(u32) offset(u64) header_size(u32)
MAGIC   = b'ANDROID!'

# ---------------------------------------------------------------- boot image
def pg(n, ps): return (n + ps - 1) // ps * ps

def read_image(data):
    f = struct.unpack(HDR_FMT, data[:HDR_LEN])
    if f[0] != MAGIC: raise SystemExit('not an Android boot image')
    ks, ka, rs, ra, ss, sa, ta, ps, hv, osv = f[1:11]
    if hv not in (0, 1): raise SystemExit(f'unsupported header version {hv}')
    dsz = doff = hsz = 0
    if hv == 1: dsz, doff, hsz = struct.unpack('<IQI', data[V1_OFF:V1_OFF + 16])
    ko = ps; ro = ko + pg(ks, ps); so = ro + pg(rs, ps); do_ = so + pg(ss, ps)
    img = dict(header=bytearray(data[:max(ps, V1_OFF + 16)]), ps=ps, hv=hv,
               kernel=data[ko:ko + ks], ramdisk=data[ro:ro + rs], second=data[so:so + ss],
               dtbo=b'', dtbo_off=doff)
    end = do_
    if hv == 1:
        if doff != do_: raise SystemExit(f'unexpected dtbo offset {doff} != {do_}')
        img['dtbo'] = data[doff:doff + dsz]; end = doff + pg(dsz, ps)
    img['tail'] = data[end:]          # SEANDROIDENFORCE
    return img

def image_id(img):
    h = hashlib.sha1()
    parts = [img['kernel'], img['ramdisk'], img['second']] + ([img['dtbo']] if img['hv'] == 1 else [])
    for p in parts: h.update(p); h.update(struct.pack('<I', len(p)))
    return h.digest() + b'\0' * 12

def build_image(img):
    ps = img['ps']; hdr = bytearray(img['header'])
    if len(hdr) < ps: hdr += b'\0' * (ps - len(hdr))
    struct.pack_into('<I', hdr, 16, len(img['ramdisk']))              # ramdisk_size
    ko = ps; ro = ko + pg(len(img['kernel']), ps)
    so = ro + pg(len(img['ramdisk']), ps); do_ = so + pg(len(img['second']), ps)
    if img['hv'] == 1:
        struct.pack_into('<IQ', hdr, V1_OFF, len(img['dtbo']), do_)    # keep header_size as is
    hdr[0x240:0x260] = image_id(img)
    out = bytearray(hdr[:ps])
    for blob in (img['kernel'], img['ramdisk'], img['second'], img['dtbo']):
        out += blob + b'\0' * (pg(len(blob), ps) - len(blob))
    out += img['tail']
    return bytes(out)

# --------------------------------------------------------------------- cpio
def parse_cpio(data):
    ents, pos = [], 0
    while True:
        if data[pos:pos + 6] != b'070701': raise SystemExit('ramdisk is not newc cpio')
        v = [int(data[pos + 6 + 8 * i: pos + 14 + 8 * i], 16) for i in range(13)]
        ino, mode, uid, gid, nlink, mtime, fsz, dmaj, dmin, rmaj, rmin, nsz, _ = v
        name = data[pos + 110: pos + 110 + nsz - 1].decode()
        p = (pos + 110 + nsz + 3) & ~3
        body = data[p:p + fsz]; pos = (p + fsz + 3) & ~3
        if name == 'TRAILER!!!': return ents
        ents.append(dict(ino=ino, mode=mode, uid=uid, gid=gid, nlink=nlink, mtime=mtime,
                         dmaj=dmaj, dmin=dmin, rmaj=rmaj, rmin=rmin, name=name, body=body))

def write_cpio(ents):
    out = bytearray()
    def put(e):
        nm = e['name'].encode() + b'\0'
        out.extend(b'070701' + b''.join(b'%08x' % x for x in (
            e['ino'], e['mode'], e['uid'], e['gid'], e['nlink'], e['mtime'], len(e['body']),
            e['dmaj'], e['dmin'], e['rmaj'], e['rmin'], len(nm), 0)))
        out.extend(nm); out.extend(b'\0' * (-(110 + len(nm)) % 4))
        out.extend(e['body']); out.extend(b'\0' * (-len(e['body']) % 4))
    for e in ents: put(e)
    put(dict(ino=0, mode=0, uid=0, gid=0, nlink=1, mtime=0, dmaj=0, dmin=0, rmaj=0, rmin=0,
             name='TRAILER!!!', body=b''))
    out.extend(b'\0' * (-len(out) % 512))
    return bytes(out)

def apply_overlay(ents, roots):
    by = {e['name']: e for e in ents}
    ino = max(e['ino'] for e in ents) + 1
    now = int(os.environ.get('SOURCE_DATE_EPOCH', time.time()))
    stats = dict(replaced=0, added=0, deleted=0); wanted = {}
    for root in roots:
        if not os.path.isdir(root): continue
        dl = os.path.join(root, 'DELETE.txt')
        if os.path.isfile(dl):
            for line in open(dl):
                p = line.split('#')[0].strip().strip('/')
                if not p: continue
                gone = [n for n in by if n == p or n.startswith(p + '/')]
                for n in gone: del by[n]; stats['deleted'] += 1
        for dp, _, fs in os.walk(root):
            for fn in sorted(fs):
                if fn in ('.gitkeep', 'DELETE.txt') or fn.startswith('README'): continue
                full = os.path.join(dp, fn)
                wanted[os.path.relpath(full, root).replace(os.sep, '/')] = full
    for name, full in sorted(wanted.items()):
        body = open(full, 'rb').read()
        if name in by:
            by[name]['body'] = body; stats['replaced'] += 1; continue
        parts = name.split('/')
        for i in range(1, len(parts)):                     # make parent dirs
            d = '/'.join(parts[:i])
            if d not in by:
                by[d] = dict(ino=ino, mode=0o040755, uid=0, gid=0, nlink=2, mtime=now,
                             dmaj=0, dmin=0, rmaj=0, rmin=0, name=d, body=b''); ino += 1
        mode = 0o100755 if os.access(full, os.X_OK) else 0o100644
        by[name] = dict(ino=ino, mode=mode, uid=0, gid=0, nlink=1, mtime=now,
                        dmaj=0, dmin=0, rmaj=0, rmin=0, name=name, body=body); ino += 1
        stats['added'] += 1
    order = {e['name']: i for i, e in enumerate(ents)}      # keep original order, new last
    res = sorted(by.values(), key=lambda e: (order.get(e['name'], 10**9), e['name']))
    return res, stats, wanted

# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--overlay', action='append', default=[])
    ap.add_argument('--name', default='SCRP'); ap.add_argument('--version', default='dev')
    ap.add_argument('--max-size', type=int, default=55574528)
    ap.add_argument('--warn-size', type=int, default=52428800)
    a = ap.parse_args()

    base = open(a.base, 'rb').read()
    img = read_image(base)
    ents = parse_cpio(gzip.decompress(img['ramdisk']))
    ents2, st, wanted = apply_overlay(ents, a.overlay)
    cpio = write_cpio(ents2)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=9, mtime=0) as g: g.write(cpio)
    new = dict(img); new['ramdisk'] = buf.getvalue()
    out = build_image(new)

    # ---- self-check: re-read what we built
    chk = read_image(out)
    assert chk['kernel'] == img['kernel'] and chk['dtbo'] == img['dtbo'] and chk['tail'] == img['tail']
    assert chk['header'][0x240:0x260] == image_id(chk), 'id mismatch'
    back = {e['name']: e['body'] for e in parse_cpio(gzip.decompress(chk['ramdisk']))}
    for n, full in wanted.items(): assert back[n] == open(full, 'rb').read(), n
    assert out.endswith(b'SEANDROIDENFORCE')

    os.makedirs(a.out, exist_ok=True)
    img_path = os.path.join(a.out, 'recovery.img'); open(img_path, 'wb').write(out)
    base_name = f'{a.name}-{a.version}-sm-a105f'
    tar_path = os.path.join(a.out, base_name + '.tar')
    with tarfile.open(tar_path, 'w', format=tarfile.USTAR_FORMAT) as t:
        ti = tarfile.TarInfo('recovery.img'); ti.size = len(out); ti.mode = 0o644
        ti.mtime = int(time.time()); t.addfile(ti, io.BytesIO(out))
    tb = open(tar_path, 'rb').read()
    open(tar_path + '.md5', 'wb').write(tb + f'{hashlib.md5(tb).hexdigest()}  {base_name}.tar\n'.encode())
    sha = hashlib.sha256(out).hexdigest()
    open(os.path.join(a.out, 'recovery.img.sha256'), 'w').write(f'{sha}  recovery.img\n')

    size = len(out); free = a.max_size - size
    rep = (f'{a.name} {a.version}\n'
           f'base size : {len(base):>10,} B\nnew size  : {size:>10,} B\n'
           f'limit     : {a.max_size:>10,} B  (free {free:,} B = {free/1048576:.2f} MiB)\n'
           f'overlay   : {st["replaced"]} replaced, {st["added"]} added, {st["deleted"]} deleted\n'
           f'ramdisk   : {len(img["ramdisk"]):,} -> {len(new["ramdisk"]):,} B (gzip)\n'
           f'sha256    : {sha}\n')
    open(os.path.join(a.out, 'report.txt'), 'w').write(rep); print(rep)
    if size > a.max_size: sys.exit(f'ERROR: image is {-free:,} bytes over the partition limit')
    if size > a.warn_size: print('WARNING: over the comfort margin (50 MiB)')

if __name__ == '__main__': main()
