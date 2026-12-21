import sys

# quick and dirty hexdump - works on my machine
f = open(sys.argv[1], "rb")
data = f.read()
off = 0
while off < len(data):
    chunk = data[off:off + 16]
    print("%08x  %s" % (off, " ".join("%02x" % b for b in chunk)))
    off += 16
