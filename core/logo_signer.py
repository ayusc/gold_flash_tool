import base64
import hashlib
import os
import struct
import tempfile
import zlib
from typing import Tuple

_MTK_PART_MAGIC = 0x58881688
_MTK_EXT_MAGIC = 0x58891689

_OID_HDR_HASH_PREFIX = b"\x06\x07\x60\x86\x76\x93\x16\x02\x04\x03\x21\x00"
_OID_DATA_HASH_PREFIX = b"\x06\x07\x60\x86\x76\x93\x16\x02\x01\x03\x21\x00"

_LOGO_HDR_TPL_Z = "eNrrEOuIeOvNyZCTn57PgAf8h4JOsc4IBiYGBkYkOQEs6kbB0AAAOCu8Ww=="
_CERT1_HDR_Z = "eNrrEOuIWMvGwJCcWlRiyIAbVISZCP0Hgk6xzggGJgYGRogwE4gQQKhR+j8KhhQAABUjujk="
_CERT1_DATA_Z = (
    "eNozaGJbadDEGrGAmYmRiYmTofeM4rc9B4JiDHjZOLXaPNq+8zIycrMyGJgachtwsjGHsrAJMzmG"
    "GgobCII4HDxcwfm5qbrBJYklqYaCBvwgQS4eDt/UlEygSLaBnDivoamBmYGJgbGhiYlJlDivMTKX"
    "XGObGJWQHcjIysDcxMjPABTnYmpiZGS4f893/Zmmlpmpb0pPvbu/YupR+0uvWbcLGz1cXSLJK3BD"
    "QGKxe+rOcElbAaE1Gk9MJvBxi89q+VNzQLg3Jdv+iv2MI5NY9Vf375ld5ecu1Hbk1HOHgptePCm7"
    "xCYfSb4m+DrN06ycSeXMr//9O80Y9Tt/cM38srjw1W73nzK/Fvx7sJLPzPCz+FflZ+nuBn+PODQs"
    "jU8MEFVvjdFa1aKpznnCbLHfIQmXP51x+/+m65q90typXKE16bapi65L4c2Lcnc+sK1+8PfYjTtX"
    "2br/7mOQz5QPn8DdZJqYZpno9XvFBtvY1jXbwkNeRW2zrbvJr/fz2uUS8ZsNnU+4vi6rsv6zy1LR"
    "IczUuD7m0E0mZkYGRjb2hLayyWLMjEyMDFA2IxPBoLu4NuANS+bv8y3tSddubchPXavyWOHRnUdW"
    "57i/NB3lUTBOrvWxEQrSrIn7/mhTpP5yvdszrxrezuA3FfI8uXi2i8Tb+e9sjdRVRHNC7QU6hO+H"
    "sT+VNnyltHnjtVPeSr/Sl4nlueSfX6hdEXMjrGOqjM4sHv6fIpKcifmGWeFrp552V74iJdm3hUPB"
    "Vt9kFVNvE3Novs2DjjN5yr9lM24maahNnGr40Zvf6Mv7A0GcbUcmPy65UB6lEf/sBp/LTiGxmxGH"
    "+m0XmL/uevP++DvdvaW+NpMLX2kpTxOs3H11SwTLuXPHT62dJKTJ58e7y6129+VMVzsGXdmCO7WP"
    "9ddUzD8apTtbNfmVhfh+5KBjZGRuYuJlYGYAAkYGBggFZYxQMNJzFjRlMDExMcJSCRMrEpsZkdmY"
    "QWoM3BB5jcvAcgE/KPMltHkwpjKzMAEz30IZAymECg402UVA4xQWAwlgQgTmzW07TLcu4OrLsv5/"
    "XdjthnTEnP3GReblTz5klrH+blm749NPd/VZxyY8WX24ZNvO0MjHDr1m0rFXs2QFa6Yr21yeaz9J"
    "arpXyGuHjJxJWa++Hpf9kitds07oktzz9zvYGj5tWmWdtlPc4FVt2b1HC+dc8ysMDvxp/ifkptvv"
    "/vIUldINVwzOVcyuZnJd2f7uvmeXTb7qa5UjN0yLDqtG3dnNJXZy4nvmSR2PNvTz3T7vVtgmzxDP"
    "tuOV430Rhby3L7x29H27LjrhQIZAwI/PJmfY55l+TS79fbOZ0elBU3X4+zvHU3MCpuw8u47RpVIl"
    "n1HznM+RtrIslQcscw7NqequkXB8+HXjpF8x6os/zQEAgHJCvw=="
)
_CERT2_HDR_Z = "eNrrEOuI2MvMwJCcWlRixIAbVISZCP0Hgk6xzggGJgYGRqAYkGIC0QIINUr/R8GQAgA2LrpK"
_CERT2_DATA_Z = (
    "eNozaGLeadDElLGAmYmRiYmTofeM4rc9B4JiDHjZOLXaPNq+8zIycrMyGJgachtwsjGHsrAJMzmG"
    "GgobCII4HDxcwfm5qbrBJYklqYaCBvwgQS4eDt/UlEygSLaBnDivoamBmYGJgbGhiYlJlDivMTKX"
    "XGObGJWQHcjIysDcxMjPABTnYmpiZGS4uDbgDUvm7/Mt7UnXbm3IT12r8ljh0Z1HVue4vzQd5VEw"
    "Tq71sREK0qyJ+/5oU6T+cr3bM68a3s7gNxXyPLl4tovE2/nvbI3UVURzQu0FOoTvh7E/lTZ8pbR5"
    "47VT3kq/0peJ5bnkn1+oXRFzI6xjqozOLB7+nyKSnIn5hlnha6eedle+IiXZt4VDwVbfZBVTbxNz"
    "aL7Ng44zecq/ZTNuJmmoTZxq+NGb3+jL+wNBnG1HJj8uuVAepRH/7Aafy04hsZsRh/ptF5i/7nrz"
    "/vg73b2lvjaTC19pKU8TrNx9dUsEy7lzx0+tnSSkyefHu8utdvflTFc7Bl3Zgju1j/XXVMw/GqU7"
    "WzX5lYX4fiZmRgZGNvaEtrLJYsyMTIwMUDYTI7Miw0oHwUrdu/u3X2SP7DTdabdBt6z0zm1+c/WG"
    "d3zND60ENsDUMjExwsxgYgHq07a73WvmYaHlInZsf/FtVeWKcxNPNfb9D7ujFKq2ase5JphaNmYm"
    "BpiFzMiGsAszGhi4IaKNy8ByAT8oHhPaPBhTmVmYgPG4UMZACqGCA012ETCVKiwGEozMoGh2kZxq"
    "8ke+0X3rnbcrZxy25XonlGuj0deibVhuvvrMwgkfFqlYnLphz8xltOeDOrvkj9Bv0z8vEL/Yue6V"
    "Ipfhn51yrYr3wvv9XtaZLD1wjonBPLyNTWy+mHb92hd6+iV8P19MmqsW47pZdu2q3CKNvG4WDbX/"
    "ybq6cdwHD7+anC3A0HioquY2/9zmK9N7ZV3K59Q8XVa+YH/1AuEenV+MCY4iKzXZvGZqHkv+q8zw"
    "ca5lJW9uxeu8qNdLFk/JZ38ie8U/JS/PXc1A6YCuKGt+3IveuT/MerbOn3mNm622ePLdyvmHnz94"
    "u6h3TdF81YapgouTJxeuFEqXtHoe+c/d9OI693AHI2+tt5+jFwEAsNpTrQ=="
)


def _inflate(b64_z: str) -> bytes:
    return zlib.decompress(base64.b64decode(b64_z))


def _pad_to(data: bytes, align: int) -> bytes:
    if align <= 1:
        return data
    rem = len(data) % align
    return data if rem == 0 else data + b"\x00" * (align - rem)


def _parse_part_header(buf: bytes, offset: int) -> Tuple[int, bytes, int, int]:
    """Return (dsize, name_bytes, hdr_size, align) for an MTK PART_HDR at offset."""
    magic, dsize = struct.unpack_from("<II", buf, offset)
    if magic != _MTK_PART_MAGIC:
        raise ValueError("Invalid MTK PART_HDR magic")
    name = buf[offset + 8 : offset + 40].split(b"\x00", 1)[0]
    ext_magic = struct.unpack_from("<I", buf, offset + 0x30)[0]
    if ext_magic == _MTK_EXT_MAGIC:
        hdr_size = struct.unpack_from("<I", buf, offset + 0x34)[0] or 0x200
        align = struct.unpack_from("<I", buf, offset + 0x44)[0] or 16
    else:
        hdr_size = 0x200
        align = 16
    return dsize, name, hdr_size, align


def _has_valid_logo_certs(raw: bytes) -> bool:
    """Return True if raw already contains matching MTK cert1+cert2 hashes for logo."""
    if len(raw) < 0x200 or struct.unpack_from("<I", raw, 0)[0] != _MTK_PART_MAGIC:
        return False
    dsize, name, hdr_size, align = _parse_part_header(raw, 0)
    if name != b"logo" or len(raw) < hdr_size + dsize:
        return False

    aligned_data_len = ((dsize + align - 1) // align) * align
    c1_off = hdr_size + aligned_data_len
    if c1_off + 0x200 > len(raw) or struct.unpack_from("<I", raw, c1_off)[0] != _MTK_PART_MAGIC:
        return False
    c1_dsize, c1_name, c1_hdr_sz, c1_align = _parse_part_header(raw, c1_off)
    if c1_name != b"cert1":
        return False

    c2_off = c1_off + c1_hdr_sz + ((c1_dsize + c1_align - 1) // c1_align) * c1_align
    if c2_off + 0x200 > len(raw) or struct.unpack_from("<I", raw, c2_off)[0] != _MTK_PART_MAGIC:
        return False
    c2_dsize, c2_name, c2_hdr_sz, _ = _parse_part_header(raw, c2_off)
    if c2_name != b"cert2" or c2_off + c2_hdr_sz + c2_dsize > len(raw):
        return False

    c1_data = raw[c1_off + c1_hdr_sz : c1_off + c1_hdr_sz + c1_dsize]
    c2_data = raw[c2_off + c2_hdr_sz : c2_off + c2_hdr_sz + c2_dsize]
    if c1_data != _inflate(_CERT1_DATA_Z):
        return False

    logo_hdr = raw[:hdr_size]
    padded_body = _pad_to(raw[hdr_size : hdr_size + dsize], align)
    h_hdr = hashlib.sha256(logo_hdr).digest()
    h_body = hashlib.sha256(padded_body).digest()
    return (_OID_HDR_HASH_PREFIX + h_hdr) in c2_data and (_OID_DATA_HASH_PREFIX + h_body) in c2_data


def wrap_logo_bytes(raw: bytes) -> bytes:
    """Wrap raw or modified MTK logo bytes with valid stock logo cert1 + prefixed cert2."""
    if len(raw) >= 0x200 and struct.unpack_from("<I", raw, 0)[0] == _MTK_PART_MAGIC:
        dsize, name, hdr_size, align = _parse_part_header(raw, 0)
        if name == b"logo" and hdr_size >= 0x200 and len(raw) >= hdr_size:
            logo_hdr = bytearray(raw[:hdr_size])
            aligned_end = hdr_size + ((dsize + align - 1) // align) * align
            has_trailing_part = (
                aligned_end + 4 <= len(raw)
                and struct.unpack_from("<I", raw, aligned_end)[0] == _MTK_PART_MAGIC
            )
            if has_trailing_part and hdr_size + dsize <= len(raw):
                logo_body = raw[hdr_size : hdr_size + dsize]
            elif hdr_size + dsize <= len(raw) and len(raw) <= aligned_end:
                logo_body = raw[hdr_size : hdr_size + dsize]
            else:
                # Re-sync dsize if payload was modified without updating PART_HDR or certs were stripped
                logo_body = raw[hdr_size:]
                struct.pack_into("<I", logo_hdr, 4, len(logo_body))
        else:
            logo_hdr = bytearray(_inflate(_LOGO_HDR_TPL_Z))
            struct.pack_into("<I", logo_hdr, 4, len(raw))
            logo_body = raw
            align = 16
    else:
        logo_hdr = bytearray(_inflate(_LOGO_HDR_TPL_Z))
        struct.pack_into("<I", logo_hdr, 4, len(raw))
        logo_body = raw
        align = 16

    padded_body = _pad_to(logo_body, align)
    h_hdr = hashlib.sha256(bytes(logo_hdr)).digest()
    h_body = hashlib.sha256(padded_body).digest()

    cert1_hdr = _inflate(_CERT1_HDR_Z)
    cert1_padded = _pad_to(_inflate(_CERT1_DATA_Z), 16)

    cert2_prefix = (
        b"\xa0\x58"
        + _OID_HDR_HASH_PREFIX + h_hdr
        + _OID_DATA_HASH_PREFIX + h_body
    )
    cert2_data = cert2_prefix + _inflate(_CERT2_DATA_Z)
    cert2_hdr = bytearray(_inflate(_CERT2_HDR_Z))
    struct.pack_into("<I", cert2_hdr, 4, len(cert2_data))
    cert2_padded = _pad_to(cert2_data, 16)

    return bytes(logo_hdr) + padded_body + cert1_hdr + cert1_padded + bytes(cert2_hdr) + cert2_padded


def prepare_logo_image(in_filepath: str) -> Tuple[str, bool]:
    """Return (filepath_to_flash, is_temp) for a logo image, wrapping modified images so DA passes verify."""
    with open(in_filepath, "rb") as f:
        raw = f.read()

    if _has_valid_logo_certs(raw):
        return in_filepath, False

    wrapped = wrap_logo_bytes(raw)
    fd, tmp_path = tempfile.mkstemp(prefix="gold_logo_", suffix=".bin")
    try:
        with os.fdopen(fd, "wb") as tf:
            tf.write(wrapped)
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise
    return tmp_path, True
