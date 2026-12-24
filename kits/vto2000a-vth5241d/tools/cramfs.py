from pathlib import Path
import struct, stat, zlib, io, zipfile, json, hashlib, copy, subprocess

def sha(b):
    return hashlib.sha256(b).hexdigest()

def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]

def inode(b, p):
    a, s, c = struct.unpack_from('<III', b, p)
    return (a & 65535, s & 16777215, (c & 63) * 4, (c >> 6) * 4)

def inventory(b):
    assert u32(b, 0) == 684539205 and (not u32(b, 8) & 2048)
    result = {}

    def walk(p, path):
        mode, size, _, off = inode(b, p)
        result[path] = (p, mode, size, off)
        if stat.S_ISDIR(mode):
            pos = off
            while pos < off + size:
                _, _, n, _ = inode(b, pos)
                name = b[pos + 12:pos + 12 + n].split(b'\x00')[0].decode()
                assert name not in ['.', '..'] and '/' not in name
                walk(pos, path + '/' + name)
                pos += 12 + n
            assert pos == off + size
    walk(64, '')
    return result

def contents(b, entry):
    _, mode, size, off = entry
    if not (stat.S_ISREG(mode) or stat.S_ISLNK(mode)):
        return None
    if not size:
        return b''
    n = (size + 4095) // 4096
    start = off + 4 * n
    parts = []
    for i in range(n):
        end = u32(b, off + 4 * i)
        assert start <= end <= len(b)
        parts.append(zlib.decompress(b[start:end]) if end > start else bytes(4096))
        start = end
    data = b''.join(parts)[:size]
    assert len(data) == size
    return data

def change_cramfs(original, replacements):
    old = inventory(original)
    b = bytearray(original)
    added = 0
    changes = []
    for name, data in sorted(replacements.items()):
        pos, mode, size, offset = old[name]
        assert stat.S_ISREG(mode) and len(data) < 1 << 24
        b.extend(bytes(-len(b) % 4))
        new_offset = len(b)
        assert new_offset // 4 < 1 << 26
        n = (len(data) + 4095) // 4096
        b.extend(bytes(4 * n))
        for i in range(n):
            b.extend(zlib.compress(data[i * 4096:(i + 1) * 4096], 9))
            struct.pack_into('<I', b, new_offset + 4 * i, len(b))
        struct.pack_into('<I', b, pos + 4, u32(b, pos + 4) & 4278190080 | len(data))
        struct.pack_into('<I', b, pos + 8, u32(b, pos + 8) & 63 | new_offset // 4 << 6)
        added += n
        changes.append({'path': name, 'before_sha256': sha(contents(original, old[name])), 'after_sha256': sha(data), 'bytes': len(data)})
    b.extend(bytes(-len(b) % 4096))
    struct.pack_into('<I', b, 4, len(b))
    struct.pack_into('<I', b, 40, u32(original, 40) + added)
    struct.pack_into('<I', b, 32, 0)
    struct.pack_into('<I', b, 32, zlib.crc32(b) & 4294967295)
    new = inventory(b)
    assert old.keys() == new.keys()
    for name, entry in old.items():
        p = entry[0]
        assert b[p:p + 4] == original[p:p + 4] and b[p + 7] == original[p + 7]
        before = contents(original, entry)
        after = contents(b, new[name])
        assert after == (replacements[name] if name in replacements else before), name
    return (bytes(b), changes)

def wrap(original, payload):
    h = bytearray(original[:64])
    assert struct.unpack_from('>I', h)[0] == 654645590
    start, end = struct.unpack_from('>II', h, 16)
    assert end > start
    assert len(payload) <= end - start, (len(payload), end - start)
    struct.pack_into('>I', h, 12, len(payload))
    struct.pack_into('>I', h, 24, zlib.crc32(payload) & 4294967295)
    struct.pack_into('>I', h, 4, 0)
    struct.pack_into('>I', h, 4, zlib.crc32(h) & 4294967295)
    return (bytes(h) + payload, {'declared_start': hex(start), 'declared_end': hex(end), 'declared_capacity': end - start, 'payload_bytes': len(payload), 'margin': end - start - len(payload)})
