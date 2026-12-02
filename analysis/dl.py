import hashlib, sys, time, urllib.request, urllib.parse, os
UA={'User-Agent':'dart-sim-research/1.0 (educational project)'}
def commons_url(name, width=None):
    fn=name.replace(' ','_'); h=hashlib.md5(fn.encode()).hexdigest()
    q=urllib.parse.quote(fn)
    if width: return f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{width}px-{q}'+('.png' if fn.endswith(('.tiff','.tif')) else '')
    return f'https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}'
def get(url,out):
    try:
        r=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=90); data=r.read()
        open(out,'wb').write(data); print('OK',out,len(data))
    except Exception as e: print('FAIL',out,url,e)
if __name__=='__main__':
    for line in sys.argv[1:]:
        out,src=line.split('=',1)
        url=commons_url(src[8:]) if src.startswith('commons:') else src
        get(url,out); time.sleep(2)
