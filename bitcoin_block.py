"""Cleaned bitcoin block fields and small parsing helpers.

This module normalizes the provided fields, converts the datetime
to a tz-aware `datetime` and converts hex fields to integers/bytes.
"""

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from functools import cached_property
import re


def parse_hex_int(s):
    """Parse a hex string like '0x1a' to int, or return int(s) otherwise."""
    if isinstance(s, str) and s.lower().startswith("0x"):
        return int(s, 16)
    return int(s)

# Two numbers
tn=r"\d{2}"
datetime_pattern = rf"(\d{{4}})-({tn})-({tn}) ({tn}):({tn}):({tn}) GMT ([+-]\d{{1,2}})"

def parse_datetime(s):
    """
    Parse strings like '2018-01-06 16:29:21 GMT +1' to a tz-aware datetime.
    """
    match = re.match(datetime_pattern, s)
    if not match:
        raise ValueError(f"Invalid datetime format: {s}")
    year, month, day, hour, minute, second, tz_offset = match.groups()
    dt = datetime(
        int(year), int(month), int(day),
        int(hour), int(minute), int(second)
    ).replace(tzinfo=timezone(timedelta(hours=int(tz_offset))))

    return dt

@dataclass(frozen=True)
class BlockHeader:
    version: int
    previous_block_hash: bytes
    merkle_root: bytes 
    timestamp: datetime
    bits: int 
    nonce: int

    @cached_property
    def as_bytes(self):
        """Return the serialized block header as bytes (little-endian)."""
        parts = [
            self.version.to_bytes(4, 'little'),
            self.previous_block_hash[::-1],
            self.merkle_root[::-1],
            int(self.timestamp.timestamp()).to_bytes(4, 'little'),
            self.bits.to_bytes(4, 'little'),
            self.nonce.to_bytes(4, 'little'),
        ]
        return b''.join(parts)
    
    @cached_property
    def hash(self):
        """Return the double SHA256 hash of the block header."""
        import hashlib
        header_bytes = self.as_bytes
        hash1 = hashlib.sha256(header_bytes).digest()
        hash2 = hashlib.sha256(hash1).digest()
        return hash2[::-1]
    
    @cached_property
    def target(self):
        """Calculate the target from the bits field."""
        exponent = (self.bits >> 24) & 0xff
        coefficient = self.bits & 0x00ffffff
        target = (coefficient * (1 << (8 * (exponent - 3))))
        return target

if __name__ == "__main__":
    # Could parse this from command-line or user input
    block = {
        "version": "0x20000000",
        "previousblockhash": "00000000000000000061abcd4f51d81ddba5498cff67fed44b287de0990b7266",
        "merkleroot": "871148c57dad60c0cde483233b099daa3e6492a91c13b337a5413a4c4f842978",
        "datetime": "2018-01-06 16:29:21 GMT +1", 
        "bits": "0x180091c1",
        "nonce": "0x02b319de",
    }

    header = BlockHeader(
        version=parse_hex_int(block["version"]),
        previous_block_hash=bytes.fromhex(block["previousblockhash"]),
        merkle_root=bytes.fromhex(block["merkleroot"]),
        timestamp=parse_datetime(block["datetime"]),
        bits=parse_hex_int(block["bits"]),
        nonce=parse_hex_int(block["nonce"]),
    )

    print(f"Hex: {header.as_bytes.hex()}")
    print(f"Hash: {header.hash.hex()}")
    print(f"Target: {header.target:#x}")