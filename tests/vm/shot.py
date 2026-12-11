import sys, vmjob
from PIL import Image
n = sys.argv[1]
print(vmjob.job('shot', vmjob.SHOT.replace('__GSH__', vmjob.GSH).replace('__NAME__', n), wait=60)[-30:])
im = Image.open(r'I:/VMShare/ZBTest/stagekeep/shot_%s.png' % n)
if len(sys.argv) > 2:
    im = im.crop(tuple(int(v) for v in sys.argv[2].split(',')))
im.thumbnail((1600, 1600)); im.save(r'I:/VMShare/ZBTest/stagekeep/shot_%s_s.png' % n)
