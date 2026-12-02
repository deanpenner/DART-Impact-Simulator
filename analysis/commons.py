import json, sys, time, urllib.request, urllib.parse
UA={'User-Agent':'dart-sim-research/1.0 (educational)'}
def q(params):
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
    return json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=30))
for s in sys.argv[1:]:
    print('==',s)
    try:
        d=q(dict(action='query',list='search',srsearch=s,srnamespace=6,srlimit=12,format='json'))
        for it in d['query']['search']: print('  ',it['title'])
    except Exception as e: print('ERR',e)
    time.sleep(1)
