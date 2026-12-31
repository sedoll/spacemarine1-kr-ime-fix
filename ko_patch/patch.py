#!/usr/bin/env python3
"""
Warhammer 40,000: Space Marine (Anniversary Edition)
All-in-One Windows 11 IME Fix & Korean Translation + Noto Sans KR Font Patcher
"""

import argparse
import json
import os
import re
import shutil
import struct
import sys
import zlib

from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.varLib.instancer import instantiateVariableFont


def resource_path(rel_path):
    """Resolve bundled data file whether running from PyInstaller --onefile or source."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        p = os.path.join(sys._MEIPASS, rel_path)
        if os.path.exists(p):
            return p
    base = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(base, rel_path)
    if os.path.exists(p):
        return p
    return os.path.join(os.path.dirname(base), rel_path)


# =============================================================================
# SWF / Scaleform GFX DefineFont3 Builder
# =============================================================================
class BitWriter:
    def __init__(self):
        self.buf = bytearray()
        self.cur = 0
        self.nbits = 0

    def write_ub(self, nbits, val):
        if nbits == 0:
            return
        val &= (1 << nbits) - 1
        for i in range(nbits - 1, -1, -1):
            self.cur = (self.cur << 1) | ((val >> i) & 1)
            self.nbits += 1
            if self.nbits == 8:
                self.buf.append(self.cur)
                self.cur = 0
                self.nbits = 0

    def write_sb(self, nbits, val):
        if nbits == 0:
            return
        if val < 0:
            val = (1 << nbits) + val
        self.write_ub(nbits, val)

    def align(self):
        if self.nbits > 0:
            self.cur <<= (8 - self.nbits)
            self.buf.append(self.cur)
            self.cur = 0
            self.nbits = 0

    def getvalue(self):
        self.align()
        return bytes(self.buf)


def sb_bits(*vals):
    m = max((abs(v) for v in vals), default=0)
    if m == 0:
        return 1
    bits = 1
    while True:
        lo = -(1 << (bits - 1))
        hi = (1 << (bits - 1)) - 1
        if all(lo <= v <= hi for v in vals):
            return bits
        bits += 1


def encode_rect(xmin, xmax, ymin, ymax):
    bw = BitWriter()
    if xmin == 0 and xmax == 0 and ymin == 0 and ymax == 0:
        bw.write_ub(5, 0)
        return bw.getvalue()
    nb = sb_bits(xmin, xmax, ymin, ymax)
    bw.write_ub(5, nb)
    bw.write_sb(nb, xmin)
    bw.write_sb(nb, xmax)
    bw.write_sb(nb, ymin)
    bw.write_sb(nb, ymax)
    return bw.getvalue()


def encode_glyph_shape(glyph_set, glyph_name, scale):
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[glyph_name].draw(pen)

    bw = BitWriter()
    bw.write_ub(4, 1)  # NumFillBits = 1
    bw.write_ub(4, 0)  # NumLineBits = 0

    cur_x = cur_y = start_x = start_y = 0
    first_contour = True
    min_x = max_x = min_y = max_y = None

    def track(x, y):
        nonlocal min_x, max_x, min_y, max_y
        if min_x is None:
            min_x = max_x = x
            min_y = max_y = y
        else:
            if x < min_x: min_x = x
            if x > max_x: max_x = x
            if y < min_y: min_y = y
            if y > max_y: max_y = y

    def emit_line(nx, ny):
        nonlocal cur_x, cur_y
        dx, dy = nx - cur_x, ny - cur_y
        if dx == 0 and dy == 0:
            return
        bw.write_ub(1, 1)
        bw.write_ub(1, 1)
        nb = max(2, sb_bits(dx, dy))
        bw.write_ub(4, nb - 2)
        if dx != 0 and dy != 0:
            bw.write_ub(1, 1)
            bw.write_sb(nb, dx)
            bw.write_sb(nb, dy)
        elif dx == 0:
            bw.write_ub(1, 0)
            bw.write_ub(1, 1)
            bw.write_sb(nb, dy)
        else:
            bw.write_ub(1, 0)
            bw.write_ub(1, 0)
            bw.write_sb(nb, dx)
        cur_x, cur_y = nx, ny
        track(cur_x, cur_y)

    def emit_quad(cx, cy, ax, ay):
        nonlocal cur_x, cur_y
        cdx, cdy = cx - cur_x, cy - cur_y
        adx, ady = ax - cx, ay - cy
        if cdx == 0 and cdy == 0 and adx == 0 and ady == 0:
            return
        bw.write_ub(1, 1)
        bw.write_ub(1, 0)
        nb = max(2, sb_bits(cdx, cdy, adx, ady))
        bw.write_ub(4, nb - 2)
        bw.write_sb(nb, cdx)
        bw.write_sb(nb, cdy)
        bw.write_sb(nb, adx)
        bw.write_sb(nb, ady)
        cur_x, cur_y = ax, ay
        track(cx, cy)
        track(ax, ay)

    def sx(x): return int(round(x * scale))
    def sy(y): return int(round(-y * scale))

    for op, pts in pen.value:
        if op == "moveTo":
            nx, ny = sx(pts[0][0]), sy(pts[0][1])
            start_x, start_y = nx, ny
            bw.write_ub(1, 0)
            bw.write_ub(1, 0)
            bw.write_ub(1, 0)
            bw.write_ub(1, 0)
            bw.write_ub(1, 1 if first_contour else 0)
            bw.write_ub(1, 1)
            nb = sb_bits(nx, ny) if (nx != 0 or ny != 0) else 0
            bw.write_ub(5, nb)
            if nb > 0:
                bw.write_sb(nb, nx)
                bw.write_sb(nb, ny)
            if first_contour:
                bw.write_ub(1, 1)
                first_contour = False
            cur_x, cur_y = nx, ny
            track(cur_x, cur_y)
        elif op == "lineTo":
            emit_line(sx(pts[0][0]), sy(pts[0][1]))
        elif op == "qCurveTo":
            if len(pts) == 1:
                if pts[0] is not None:
                    emit_line(sx(pts[0][0]), sy(pts[0][1]))
            else:
                pts_list = list(pts)
                if pts_list[-1] is None:
                    lp, fp = pts_list[-2], pts_list[0]
                    pts_list[-1] = ((lp[0] + fp[0]) / 2.0, (lp[1] + fp[1]) / 2.0)
                for i in range(len(pts_list) - 2):
                    c, nxt = pts_list[i], pts_list[i + 1]
                    emit_quad(sx(c[0]), sy(c[1]), sx((c[0] + nxt[0]) / 2.0), sy((c[1] + nxt[1]) / 2.0))
                c, a = pts_list[-2], pts_list[-1]
                emit_quad(sx(c[0]), sy(c[1]), sx(a[0]), sy(a[1]))
        elif op == "closePath":
            if cur_x != start_x or cur_y != start_y:
                emit_line(start_x, start_y)

    bw.write_ub(6, 0)
    bounds = (0, 0, 0, 0) if min_x is None else (min_x, max_x, min_y, max_y)
    return bw.getvalue(), bounds


def build_define_font3(font_id, font_name_ascii, ttf_path, codepoints, wght=None):
    tt = TTFont(ttf_path)
    if "fvar" in tt and wght is not None:
        tt = instantiateVariableFont(tt, {"wght": wght}, inplace=True)
    if "glyf" not in tt:
        raise RuntimeError(f"Font must be a TrueType (.ttf) font with a glyf table: {ttf_path}")

    upem = tt["head"].unitsPerEm
    scale = 20480.0 / upem
    cmap = tt.getBestCmap()
    glyph_set = tt.getGlyphSet()
    hmtx = tt["hmtx"].metrics
    os2 = tt["OS/2"]

    ascent = int(round(os2.sTypoAscender * scale))
    descent = int(round(abs(os2.sTypoDescender) * scale))
    leading = int(round(max(0, os2.sTypoLineGap) * scale))

    valid_cps = sorted(cp for cp in set(codepoints) if cp in cmap)
    shapes, advances, bounds_list = [], [], []
    for cp in valid_cps:
        gname = cmap[cp]
        shp, bnd = encode_glyph_shape(glyph_set, gname, scale)
        shapes.append(shp)
        adv = int(round(hmtx[gname][0] * scale))
        advances.append(max(-32768, min(32767, adv)))
        bounds_list.append(bnd)

    num_glyphs = len(valid_cps)
    cur_off = (num_glyphs + 1) * 4
    offsets = []
    for shp in shapes:
        offsets.append(cur_off)
        cur_off += len(shp)
    code_table_offset = cur_off

    flags = 0x80 | 0x08 | 0x04  # HasLayout | WideOffsets | WideCodes
    name_bytes = font_name_ascii.encode("ascii") + b"\x00"

    out = bytearray()
    out += struct.pack("<HBBB", font_id, flags, 1, len(name_bytes))
    out += name_bytes
    out += struct.pack("<H", num_glyphs)
    for o in offsets:
        out += struct.pack("<I", o)
    out += struct.pack("<I", code_table_offset)
    for shp in shapes:
        out += shp
    for cp in valid_cps:
        out += struct.pack("<H", cp)
    out += struct.pack("<hhh", ascent, descent, leading)
    for adv in advances:
        out += struct.pack("<h", adv)
    for xmin, xmax, ymin, ymax in bounds_list:
        out += encode_rect(xmin, xmax, ymin, ymax)
    out += struct.pack("<H", 0)
    return bytes(out), num_glyphs


def make_swf_tag(tag_type, body):
    n = len(body)
    if n < 0x3F and tag_type not in (75,):
        return struct.pack("<H", (tag_type << 6) | n) + body
    return struct.pack("<HI", (tag_type << 6) | 0x3F, n) + body


def build_fonts_en_gfx(orig_gfx, ttf_regular, ttf_bold, codepoints):
    nbits = orig_gfx[8] >> 3
    rect_bytes = (5 + 4 * nbits + 7) // 8
    header_prefix = orig_gfx[8 : 8 + rect_bytes + 4]
    pos = 8 + rect_bytes + 4

    new_tags = bytearray()
    while pos + 2 <= len(orig_gfx):
        hdr = struct.unpack_from("<H", orig_gfx, pos)[0]
        pos += 2
        t, l = hdr >> 6, hdr & 0x3F
        if l == 0x3F:
            l = struct.unpack_from("<I", orig_gfx, pos)[0]
            pos += 4
        body = orig_gfx[pos : pos + l]
        pos += l

        if t == 1002:
            continue
        elif t == 75:
            fid = struct.unpack_from("<H", body, 0)[0]
            if fid == 1:
                fbody, ng = build_define_font3(1, "XBourgeoix OT Medium", ttf_regular, codepoints, wght=500)
                print(f"  DefineFont3 Medium: {ng} glyphs ({len(fbody):,} bytes)")
                new_tags += make_swf_tag(75, fbody)
            elif fid == 3:
                fbody, ng = build_define_font3(3, "XBourgeoix OT Bold Alternate", ttf_bold, codepoints, wght=700)
                print(f"  DefineFont3 BoldAlt: {ng} glyphs ({len(fbody):,} bytes)")
                new_tags += make_swf_tag(75, fbody)
            else:
                new_tags += make_swf_tag(t, body)
        else:
            new_tags += make_swf_tag(t, body)

        if t == 0:
            break

    total_len = 8 + len(header_prefix) + len(new_tags)
    return b"GFX\x09" + struct.pack("<I", total_len) + header_prefix + bytes(new_tags)


def collect_codepoints(ucs_text):
    cps = set(range(0x20, 0x7F)) | set(range(0xA0, 0x100))
    for ch in "…—–‘’“”·•™®©°×÷±→←↑↓★☆※「」『』【】〈〉《》":
        cps.add(ord(ch))
    for b1 in range(0xB0, 0xC9):
        for b2 in range(0xA1, 0xFF):
            try:
                ch = bytes([b1, b2]).decode("euc-kr")
                if len(ch) == 1:
                    cps.add(ord(ch))
            except UnicodeDecodeError:
                pass
    for ch in ucs_text:
        oc = ord(ch)
        if 0x20 <= oc <= 0xFFFF:
            cps.add(oc)
    return cps


# =============================================================================
# Steam Auto-Detection & Patch/Restore Helpers
# =============================================================================
def detect_game_dir():
    candidates = []
    # Check Windows Steam registry + libraryfolders.vdf
    try:
        import winreg
        for key_path in (r"SOFTWARE\WOW6432Node\Valve\Steam", r"SOFTWARE\Valve\Steam"):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as k:
                    steam_dir, _ = winreg.QueryValueEx(k, "InstallPath")
                    candidates.append(os.path.join(steam_dir, "steamapps", "common", "Warhammer 40,000 Space Marine"))
                    vdf = os.path.join(steam_dir, "steamapps", "libraryfolders.vdf")
                    if os.path.exists(vdf):
                        with open(vdf, "r", encoding="utf-8", errors="ignore") as f:
                            for m in re.finditer(r'"path"\s+"([^"]+)"', f.read()):
                                lib = m.group(1).replace("\\\\", "\\")
                                candidates.append(os.path.join(lib, "steamapps", "common", "Warhammer 40,000 Space Marine"))
            except OSError:
                pass
    except ImportError:
        pass

    for drive in ("C:", "D:", "E:", "F:", "G:"):
        candidates.append(os.path.join(drive + "\\", "Program Files (x86)", "Steam", "steamapps", "common", "Warhammer 40,000 Space Marine"))
        candidates.append(os.path.join(drive + "\\", "SteamLibrary", "steamapps", "common", "Warhammer 40,000 Space Marine"))

    for c in candidates:
        if os.path.exists(os.path.join(c, "SpaceMarine.exe")):
            return c
    return None


def find_default_font():
    candidates = [
        (r"C:\Windows\Fonts\NotoSansKR-VF.ttf", r"C:\Windows\Fonts\NotoSansKR-VF.ttf"),
        (r"C:\Windows\Fonts\malgun.ttf", r"C:\Windows\Fonts\malgunbd.ttf"),
    ]
    for reg, bold in candidates:
        if os.path.exists(reg) and os.path.exists(bold):
            return reg, bold
    return None, None


def install_ime_fix(game_dir):
    src = resource_path("version.dll")
    if not os.path.exists(src):
        src = resource_path(os.path.join("release", "version.dll"))
    if not os.path.exists(src):
        raise FileNotFoundError("version.dll not found next to patcher or in release/version.dll")
    dst = os.path.join(game_dir, "version.dll")
    shutil.copy2(src, dst)
    print(f"[IME Fix] Installed: {dst}")


def remove_ime_fix(game_dir):
    dst = os.path.join(game_dir, "version.dll")
    if os.path.exists(dst):
        os.remove(dst)
        print(f"[IME Fix] Removed: {dst}")


def apply_ko_patch(game_dir, translations_path, ttf_regular, ttf_bold):
    ucs_rel = os.path.join("data", "locale", "english", "ucs.pc")
    oppc_rel = os.path.join("data", "packages", "ui_common_pc.oppc")
    backup_dir = os.path.join(game_dir, "_backup_english")

    for rel in (ucs_rel, oppc_rel):
        orig = os.path.join(game_dir, rel)
        bak = os.path.join(backup_dir, rel)
        if not os.path.exists(orig):
            raise FileNotFoundError(f"Game file not found: {orig}")
        if not os.path.exists(bak):
            os.makedirs(os.path.dirname(bak), exist_ok=True)
            shutil.copy2(orig, bak)
            print(f"[Backup] {rel} -> _backup_english\\{rel}")

    print("[1/2] Patching ucs.pc...")
    with open(translations_path, "r", encoding="utf-8") as f:
        id_to_ko = json.load(f)

    bak_ucs = os.path.join(backup_dir, ucs_rel)
    with open(bak_ucs, "rb") as f:
        orig_txt = zlib.decompress(f.read()[4:]).decode("utf-16-le")
    has_bom = orig_txt.startswith("\ufeff")
    if has_bom:
        orig_txt = orig_txt[1:]

    out_lines = []
    replaced = 0
    for line in orig_txt.split("\r\n"):
        if "\t" in line:
            k, _ = line.split("\t", 1)
            if k in id_to_ko:
                out_lines.append(f"{k}\t{id_to_ko[k]}")
                replaced += 1
                continue
        out_lines.append(line)

    new_txt = ("\ufeff" if has_bom else "") + "\r\n".join(out_lines)
    new_utf16 = new_txt.encode("utf-16-le")
    packed_ucs = struct.pack("<I", len(new_utf16)) + zlib.compress(new_utf16, level=9)
    with open(os.path.join(game_dir, ucs_rel), "wb") as f:
        f.write(packed_ucs)
    print(f"  Applied {replaced:,} Korean strings ({len(packed_ucs):,} bytes)")

    print(f"[2/2] Building Korean vector font from {ttf_regular} (takes ~15-35s)...")
    bak_oppc = os.path.join(backup_dir, oppc_rel)
    with open(bak_oppc, "rb") as f:
        d = bytearray(f.read())

    ver, unk0, n_assets, n_strings, st_off, unk_eaf, total_uncomp = struct.unpack_from("<7I", d, 5)
    zoff = 0x1000
    assert struct.unpack_from("<I", d, zoff)[0] == total_uncomp
    dec = zlib.decompress(bytes(d[zoff + 4:]))

    pos = st_off + 8
    for _ in range(n_strings):
        pos += 4 + struct.unpack_from("<I", d, pos)[0]
    n_types = struct.unpack_from("<I", d, pos)[0]
    pos += 4
    types = []
    for _ in range(n_types):
        types.append((d[pos : pos + 8].hex(), struct.unpack_from("<I", d, pos + 8)[0]))
        pos += 12

    dec_off = 0
    fonts_en_info = None
    for thash, tcnt in types:
        for _ in range(tcnt):
            nlen = struct.unpack_from("<I", d, pos)[0]
            name = d[pos + 4 : pos + 4 + nlen].decode("ascii", "replace")
            meta_pos = pos + 4 + nlen + 5
            sz1 = struct.unpack_from("<I", d, meta_pos)[0]
            extra_len = 8 if thash == "7383a34db2b0f14f" else 5
            if name == "fonts_en":
                fonts_en_info = (meta_pos, dec_off, sz1)
            dec_off += sz1
            pos = meta_pos + 20 + extra_len

    assert fonts_en_info is not None, "fonts_en not found in ui_common_pc.oppc"
    meta_pos, f_dec_off, f_old_sz = fonts_en_info
    orig_gfx = dec[f_dec_off : f_dec_off + f_old_sz]

    cps = collect_codepoints(new_txt)
    new_gfx = build_fonts_en_gfx(orig_gfx, ttf_regular, ttf_bold, cps)
    f_new_sz = len(new_gfx)

    new_dec = dec[:f_dec_off] + new_gfx + dec[f_dec_off + f_old_sz:]
    new_total_uncomp = len(new_dec)

    struct.pack_into("<I", d, 5 + 6 * 4, new_total_uncomp)
    struct.pack_into("<I", d, meta_pos, f_new_sz)
    struct.pack_into("<I", d, meta_pos + 8, f_new_sz)
    struct.pack_into("<I", d, meta_pos + 21, f_new_sz)

    out_bytes = bytes(d[:zoff]) + struct.pack("<I", new_total_uncomp) + zlib.compress(new_dec, level=9)
    with open(os.path.join(game_dir, oppc_rel), "wb") as f:
        f.write(out_bytes)
    print(f"  Patched ui_common_pc.oppc ({len(out_bytes):,} bytes)")


def restore_backup(game_dir, remove_ime=True):
    backup_dir = os.path.join(game_dir, "_backup_english")
    if os.path.exists(backup_dir):
        for rel in (
            os.path.join("data", "locale", "english", "ucs.pc"),
            os.path.join("data", "packages", "ui_common_pc.oppc"),
        ):
            bak = os.path.join(backup_dir, rel)
            dst = os.path.join(game_dir, rel)
            if os.path.exists(bak):
                shutil.copy2(bak, dst)
                print(f"[Restored] {rel}")
    else:
        print("No _backup_english folder found.")
    if remove_ime:
        remove_ime_fix(game_dir)
    print("Restore complete.")


def interactive_mode():
    print("=" * 64)
    print(" Warhammer 40,000: Space Marine (Anniversary Edition)")
    print(" Windows 11 IME Fix & Korean Translation Patcher")
    print("=" * 64)
    detected = detect_game_dir()
    if detected:
        print(f"\n[자동 감지된 게임 폴더]\n  {detected}")
        ans = input("이 경로로 진행할까요? (Enter=예 / 다른 경로 직접 입력): ").strip().strip('"')
        game_dir = ans if ans else detected
    else:
        game_dir = input("\n게임 설치 폴더 경로를 입력하세요 (SpaceMarine.exe 위치): ").strip().strip('"')

    if not os.path.exists(os.path.join(game_dir, "SpaceMarine.exe")):
        print(f"\n[오류] SpaceMarine.exe를 찾을 수 없습니다: {game_dir}")
        input("\n엔터를 눌러 종료합니다...")
        sys.exit(1)

    print("\n원하는 작업을 선택하세요:")
    print("  [1] IME 픽스 + 한글패치 모두 설치 (권장)")
    print("  [2] Windows 11 IME 픽스 (version.dll)만 설치")
    print("  [3] 한글패치만 설치")
    print("  [4] 전체 원복 (영문 원본 복구 + version.dll 제거)")
    choice = input("\n번호 선택 (기본 1): ").strip() or "1"

    try:
        if choice == "4":
            restore_backup(game_dir, remove_ime=True)
        elif choice == "2":
            install_ime_fix(game_dir)
        elif choice in ("1", "3"):
            if choice == "1":
                install_ime_fix(game_dir)
            ttf_reg, ttf_bold = find_default_font()
            if not ttf_reg:
                ttf_reg = input("한글 TrueType 폰트(.ttf) 경로를 입력하세요: ").strip().strip('"')
                ttf_bold = ttf_reg
            translations_path = resource_path("translations_ko.json")
            apply_ko_patch(game_dir, translations_path, ttf_reg, ttf_bold)
        else:
            print("잘못된 선택입니다.")
        print("\n완료되었습니다! 스팀에서 게임을 실행해 보세요.")
    except Exception as e:
        print(f"\n[오류 발생] {e}")
    input("\n엔터를 눌러 창을 닫습니다...")


def main():
    if len(sys.argv) == 1:
        interactive_mode()
        return

    parser = argparse.ArgumentParser(description="Space Marine 1 Windows 11 IME Fix & Korean Patcher")
    parser.add_argument("--game-dir", help="Path to 'Warhammer 40,000 Space Marine' directory (auto-detected if omitted)")
    parser.add_argument("--font", help="Path to Regular/Variable TrueType font (.ttf, e.g. NotoSansKR-VF.ttf)")
    parser.add_argument("--font-bold", help="Optional path to Bold TrueType font (.ttf)")
    parser.add_argument("--ime-only", action="store_true", help="Install only version.dll IME fix")
    parser.add_argument("--ko-only", action="store_true", help="Install only Korean translation & font patch")
    parser.add_argument("--restore", action="store_true", help="Restore original English files and remove version.dll")
    args = parser.parse_args()

    game_dir = args.game_dir or detect_game_dir()
    if not game_dir or not os.path.exists(os.path.join(game_dir, "SpaceMarine.exe")):
        print("Error: Could not find SpaceMarine.exe. Pass --game-dir <path>", file=sys.stderr)
        sys.exit(1)

    if args.restore:
        restore_backup(game_dir, remove_ime=True)
        return

    if not args.ko_only:
        install_ime_fix(game_dir)

    if not args.ime_only:
        ttf_reg = args.font
        ttf_bold = args.font_bold or args.font
        if not ttf_reg:
            ttf_reg, ttf_bold = find_default_font()
            if not ttf_reg:
                print("Error: No Korean TrueType font found. Pass --font path/to/NotoSansKR-VF.ttf", file=sys.stderr)
                sys.exit(1)
        translations_path = resource_path("translations_ko.json")
        apply_ko_patch(game_dir, translations_path, ttf_reg, ttf_bold)
    print("All done!")


if __name__ == "__main__":
    main()
