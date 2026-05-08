"""
Hex viewer utility.
Generates formatted hex dump string.
"""


def generate_hex_dump(data: bytes, bytes_per_row: int = 16) -> str:
    """Generate classic hex dump with offset, hex, ASCII columns."""
    lines = []
    for i in range(0, len(data), bytes_per_row):
        chunk = data[i:i+bytes_per_row]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        asc_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"{i:08x}  {hex_part:<{bytes_per_row*3}}  |{asc_part}|")
    return "\n".join(lines)