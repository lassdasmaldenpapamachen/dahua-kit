"""Exact VTO2000A/1.00 kernel/data bounds, reused from the verified reference installer."""
import struct
import zlib

REGIONS = {'kernel': (0x02060000, 0x02260000), 'data': (0x02da0000, 0x02ec0000)}

def validate_partition(data, part):
    if len(data) < 64: raise ValueError('Truncated partition: '+part)
    magic, hcrc, _, size, start, end, dcrc = struct.unpack_from('>7I', data)
    if magic != 0x27051956 or size != len(data)-64: raise ValueError('Invalid header: '+part)
    if (start, end) != REGIONS[part] or size > end-start: raise ValueError('Wrong flash region: '+part)
    head = bytearray(data[:64]); struct.pack_into('>I', head, 4, 0)
    if zlib.crc32(head) & 0xffffffff != hcrc: raise ValueError('Header CRC: '+part)
    if zlib.crc32(data[64:]) & 0xffffffff != dcrc: raise ValueError('Payload CRC: '+part)
