import asyncio, json, math
from playwright.async_api import async_playwright
CLEAN="document.head.insertAdjacentHTML('beforeend','<style id=clean>.top,h1,#chips,.phase,.photos,footer,.rail,.tl,.clock,.labels{display:none!important}.app{max-width:none!important;padding:0!important}.view{height:100vh!important;margin:0!important}body{overflow:hidden!important}</style>');window.dispatchEvent(new Event('resize'));"
D=1503.0*86400
TSEQ=(1508+15.36/24)*86400
SHOTS=[
 ("draco_m150",-150,"draco",None,(1000,1000)),
 ("draco_m11",-11,"draco",None,(1000,1000)),
 ("draco_m2",-2.2,"draco",None,(1000,1000)),
 ("lice_160",160,"lice",None,(1600,840)),
 ("earth_22m",22*60,"custom",("earth",2.0e7,2.9),(700,700)),
 ("earth_5h",5*3600,"custom",("earth",2.0e7,2.9),(700,700)),
 ("earth_8h",8.2*3600,"custom",("earth",2.0e7,2.9),(700,700)),
 ("earth_2d",2*86400,"custom",("earth",4.0e7,40),(1500,1000)),
 ("earth_18d",18.5*86400,"custom",("earth",4.0e7,40),(1500,1000)),
 ("hera_pair",D,"custom",("herawide",29000,4.6),(1020,1020)),
 ("hera_crater",D+60,"custom",("crater",650,24),(1000,700)),
 ("hera_boulders",D+120,"custom",("herawide",29000,30),(1660,881)),
]
for k in range(4): SHOTS.append((f"hera_seq{k}",TSEQ+k*40*60,"custom",("herawide",29100,4.25),(800,800)))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg=await b.new_page(viewport={'width':1000,'height':1000})
        errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8765/test/index.html')
        await pg.wait_for_function('window.dartSim && window.dartSim.sim',timeout=60000)
        await pg.evaluate('dartSim.pause()'); await pg.evaluate(CLEAN); await pg.evaluate('dartSim.rockSize(6)'); await pg.evaluate("document.getElementById('t-orbit').checked=false")
        for name,T,cam,cv,size in SHOTS:
            await pg.set_viewport_size({'width':size[0],'height':size[1]})
            await pg.evaluate(f'dartSim.goto({T}, {json.dumps(cam if cam!="custom" else None)})')
            await pg.wait_for_function('!dartSim.busy',timeout=900000)
            if cam=="custom":
                kind,dist,fov=cv
                if kind=="earth": js=f"(()=>{{const e=dartSim.earthDir();dartSim.view([e[0]*{dist},e[1]*{dist},e[2]*{dist}],{fov},[0,0,0]);}})()"
                elif kind=="crater": js=f"(()=>{{const d=dartSim.dimo().r,n=dartSim.craterNormal(),h=dartSim.heraDir();const v=[n[0]+.35*h[0],n[1]+.35*h[1],n[2]+.35*h[2]];const L=Math.hypot(...v);dartSim.view([d[0]+v[0]/L*{dist},d[1]+v[1]/L*{dist},d[2]+v[2]/L*{dist}],{fov},d);}})()"
                else: js=f"(()=>{{const h=dartSim.heraDir();dartSim.view([h[0]*{dist},h[1]*{dist},h[2]*{dist}],{fov},[0,0,0]);}})()"
                await pg.evaluate(js)
            await pg.wait_for_timeout(900)
            await pg.screenshot(path=f'slides_sim/{name}.png')
            print(name, round(await pg.evaluate('dartSim.t'),1), flush=True)
        print('errors:',errs)
        await b.close()
asyncio.run(main())
