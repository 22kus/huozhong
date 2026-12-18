#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 GitHub Actions 云端编译前把 FlClash 源码品牌替换为 火种VPN / Huozhong。"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCOPES = [
    "lib",
    "arb",
    "windows",
    "tool",
    "services",
    "plugins/rust_api",
    "plugins/setup",
    "build_config.yaml",
    "pubspec.yaml",
]
SKIP_DIRS = {".git", ".dart_tool", "build", "target", "node_modules", "libclash", "dist", ".idea"}
SKIP_FILES = {"Cargo.lock", "pubspec.lock", "changelog.json", "CHANGELOG.md"}

BRAND = {
    "name": "Huozhong",
    "lower": "huozhong",
    "display_zh": "火种VPN",
    "display_en": "火种VPN",
    "package": "com.huozhong.vpn",
    "core_bundle": "com.huozhong.vpn.core",
    "color": "0xFF3B82F6",
    "repo": "22kus/huozhong",
    "publisher": "Huozhong",
    "publisher_url": "https://github.com/22kus/huozhong",
    "app_id": "68B05B36-6241-4887-BB6D-F4B57F3996C0",
}


def iter_files():
    for scope in SCOPES:
        base = ROOT / scope
        if not base.exists():
            continue
        if base.is_file():
            yield base
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            if set(p.relative_to(ROOT).parts) & SKIP_DIRS:
                continue
            if p.name in SKIP_FILES or p.stat().st_size > 4 * 1024 * 1024:
                continue
            yield p


def replace_tokens():
    pat = re.compile(r"(?<![A-Za-z0-9_])flclash")
    n = 0
    for p in iter_files():
        data = p.read_bytes()
        if b"\x00" in data:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        orig = text
        text = text.replace("FlClash", BRAND["name"])
        text = pat.sub(BRAND["lower"], text)
        if text != orig:
            p.write_bytes(text.encode("utf-8"))
            n += 1
    print("token replaced in", n, "files")


def patch(rel, pattern, repl, flags=0, count=1, must=True):
    p = ROOT / rel
    if not p.exists():
        if must:
            raise SystemExit(f"missing {rel}")
        return
    t = p.read_text(encoding="utf-8")
    nt, k = re.subn(pattern, repl, t, count=count, flags=flags)
    if must and not k:
        raise SystemExit(f"pattern not found in {rel}: {pattern}")
    p.write_text(nt, encoding="utf-8")


def main():
    replace_tokens()
    c = BRAND["color"]
    patch("lib/common/constant.dart", r"const packageName = '[^']*';", f"const packageName = '{BRAND['package']}';")
    patch("lib/common/constant.dart", r"const repository = '[^']*';", f"const repository = '{BRAND['repo']}';")
    patch("lib/common/constant.dart", r"const defaultPrimaryColor = 0x[0-9A-Fa-f]+;", f"const defaultPrimaryColor = {c};")
    patch("build_config.yaml", r"(?m)^core_bundle_id: .*$", f"core_bundle_id: {BRAND['core_bundle']}")
    mc = "windows/packaging/exe/make_config.yaml"
    patch(mc, r"(?m)^app_id: .*$", f"app_id: {BRAND['app_id']}")
    patch(mc, r"(?m)^app_name: .*$", f"app_name: {BRAND['name']}")
    patch(mc, r"(?m)^publisher: .*$", f"publisher: {BRAND['publisher']}")
    patch(mc, r"(?m)^publisher_url: .*$", f"publisher_url: {BRAND['publisher_url']}")
    patch(mc, r"(?m)^display_name: .*$", f"display_name: {BRAND['display_en']}")
    patch(mc, r"(?m)^executable_name: .*$", f"executable_name: {BRAND['name']}.exe")

    rc = "windows/runner/Runner.rc"
    nul = chr(92) + "0"
    patch(rc, r'VALUE "CompanyName", "[^"]*" "' + chr(92) * 2 + r'0"', lambda m: f'VALUE "CompanyName", "Huozhong" "{nul}"')
    patch(rc, r'VALUE "InternalName", "[^"]*" "' + chr(92) * 2 + r'0"', lambda m: f'VALUE "InternalName", "huozhong" "{nul}"')
    patch(rc, r'VALUE "ProductName", "[^"]*" "' + chr(92) * 2 + r'0"', lambda m: f'VALUE "ProductName", "Huozhong" "{nul}"')
    patch(rc, r'VALUE "LegalCopyright", "[^"]*" "' + chr(92) * 2 + r'0"', lambda m: f'VALUE "LegalCopyright", "Copyright (C) 2026 Huozhong. All rights reserved." "{nul}"')

    about = ROOT / "lib/views/about.dart"
    if about.exists():
        t = about.read_text(encoding="utf-8")
        t2 = re.sub(r"\n\s*_buildLinkItem\(\s*leading: buildLeading\(AppGlyphs\.send\),.*?\n\s*\),", "", t, count=1, flags=re.S)
        if t2 != t:
            about.write_text(t2, encoding="utf-8")

    for rel in ("arb/intl_zh.arb", "lib/l10n/l10n_zh.dart"):
        p = ROOT / rel
        if p.exists():
            t = p.read_text(encoding="utf-8")
            t2 = t.replace(BRAND["name"], BRAND["display_zh"])
            if t2 != t:
                p.write_text(t2, encoding="utf-8")

    brand_dir = ROOT / ".github/brand"
    copies = [
        ("icon.png", "assets/images/icon.png"),
        ("icon.ico", "assets/images/icon.ico"),
        ("app_icon.ico", "windows/runner/resources/app_icon.ico"),
    ]
    for src, dst in copies:
        s = brand_dir / src
        if not s.exists():
            raise SystemExit(f"missing brand file {s}")
        shutil.copyfile(s, ROOT / dst)
        print("icon copied ->", dst)

    const = (ROOT / "lib/common/constant.dart").read_text(encoding="utf-8")
    assert f"const appName = '{BRAND['name']}';" in const
    assert f"const repository = '{BRAND['repo']}';" in const
    left = []
    for base in ("lib", "windows", "services"):
        for p in (ROOT / base).rglob("*"):
            if p.is_file() and p.suffix in (".dart", ".yaml", ".rc", ".cpp", ".rs", ".txt") and b"FlClash" in p.read_bytes():
                left.append(p)
    if left:
        print("still contains FlClash:", [str(x.relative_to(ROOT)) for x in left[:10]])
        raise SystemExit(1)
    print("rebrand complete")


if __name__ == "__main__":
    main()
