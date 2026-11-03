# SPDX-FileCopyrightText: 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

"""
Stamp `ignore_max_page_size: true` onto the modules in blobs/Android.bp whose
prebuilt .so has a PT_LOAD alignment under 16384.

OPPO's my_product camera JNI libs are linked with 4k page alignment. Soong
rejects them with:

    LOAD segment has alignment 4096 but 16384 required.

Rewriting the ELFs is not an option: the RW segments' file offsets and virtual
addresses are congruent only mod 4096, so a bare p_align bump to 16384 would
produce an ELF that fails the very 16k runtime check it was trying to satisfy.
The reference build runs a 4k kernel, on which these blobs work as shipped by
the stock firmware, so the soong-recommended bypass
`ignore_max_page_size: true` is the honest fix.

Idempotent: modules already carrying the property are left untouched, so this
is safe to re-run after every extract-files.py run (which regenerates
blobs/Android.bp from scratch and would otherwise drop the property).
"""

import re
import struct
from pathlib import Path
from typing import Final

_DEVICE_DIR: Final = Path(__file__).parent
ANDROID_BP: Final = _DEVICE_DIR / 'blobs' / 'Android.bp'
BLOBS_PROP_DIR: Final = _DEVICE_DIR / 'blobs' / 'proprietary'
BLOBS_DIR_NAME: Final = 'blobs'

PAGE_SIZE_16K = 0x4000

_MODULE_HEADER_RE: Final = re.compile(
    r'^cc_prebuilt_(?:library_shared|library_static|binary)\s*\{$'
)
_SRC_REF_RE: Final = re.compile(r'"(proprietary/[^"]+\.so)"')
_HAS_PROPERTY_RE: Final = re.compile(r'^\s*ignore_max_page_size\s*:')
_NAME_LINE_RE: Final = re.compile(r'^(\s*)name:\s*"[^"]+"\s*,\s*$')


def _blob_rel_path(blob_path: Path) -> str:
    """Path of a proprietary blob as it appears as srcs in blobs/Android.bp."""
    return blob_path.relative_to(_DEVICE_DIR / BLOBS_DIR_NAME).as_posix()


def has_load_alignment_below_16k(blob_path: Path) -> bool:
    """True if any PT_LOAD of a 64-bit little-endian ELF has p_align < 16k."""
    data = blob_path.read_bytes()
    if len(data) < 0x40 or data[:4] != b'\x7fELF':
        return False

    # Android blob trees are all 64-bit little-endian arm64 here, but keep the
    # check explicit instead of parsing garbage as program headers.
    if data[4] != 2 or data[5] != 1:
        return False

    e_phoff = struct.unpack_from('<Q', data, 0x20)[0]
    e_phentsize = struct.unpack_from('<H', data, 0x36)[0]
    e_phnum = struct.unpack_from('<H', data, 0x38)[0]

    for i in range(e_phnum):
        offset = e_phoff + i * e_phentsize
        p_type, _, _, _, _, _, _, p_align = struct.unpack_from(
            '<IIQQQQQQ', data, offset
        )
        if p_type == 1 and p_align < PAGE_SIZE_16K:
            return True

    return False


def problematic_src_ref_paths() -> set[str]:
    """All proprietary blob paths soong rejects for page alignment."""
    return {
        _blob_rel_path(path)
        for path in sorted(BLOBS_PROP_DIR.rglob('*.so'))
        if has_load_alignment_below_16k(path)
    }


def patch_android_bp(bp_path: Path = ANDROID_BP) -> int:
    """
    Insert `ignore_max_page_size: true,` right after the `name:` line of every
    module whose srcs reference one of the rejected blobs. Returns the number
    of properties inserted.
    """
    problematic = problematic_src_ref_paths()
    if not problematic:
        return 0

    lines = bp_path.read_text(encoding='utf-8').splitlines(keepends=True)

    # The file is machine-generated with a stable shape. A module is a chunk
    # starting with a `cc_prebuilt_* {` header at column 0 and ending with the
    # first matching `}` at column 0.
    module_starts = [
        i for i, line in enumerate(lines) if _MODULE_HEADER_RE.match(line)
    ]
    if not module_starts:
        return 0

    new_lines: list[str] = list(lines[: module_starts[0]])
    inserted = 0
    bounds = [*module_starts[1:], len(lines)]

    for start, up_to in zip(module_starts, bounds):
        chunk = lines[start:up_to]

        srcs = set().union(
            *(
                _SRC_REF_RE.findall(line)
                for line in chunk
            ),
        ) if any('"' in line for line in chunk) else set()

        if srcs & problematic and not any(
            _HAS_PROPERTY_RE.match(line) for line in chunk
        ):
            name_index = next(
                (
                    i
                    for i, line in enumerate(chunk)
                    if _NAME_LINE_RE.match(line)
                ),
                None,
            )
            if name_index is None:
                raise RuntimeError(
                    f'{bp_path}: chunk at line {start + 1} references '
                    f'{sorted(srcs & problematic)} but has no module name line'
                )
            indent = _NAME_LINE_RE.match(chunk[name_index]).group(1)
            chunk.insert(name_index + 1, f'{indent}ignore_max_page_size: true,\n')
            inserted += 1

        new_lines.extend(chunk)

    if inserted:
        bp_path.write_text(''.join(new_lines), encoding='utf-8')

    return inserted


if __name__ == '__main__':
    count = patch_android_bp()
    print(f'max_page_size fixup: stamped {count} module(s) in {ANDROID_BP}')
