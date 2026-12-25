"""Moto Výlet – rýchly regresný test (Playwright + headless Chrome, všetko mockované).
Spustenie:  python3 tests/smoke.py            (z koreňa repozitára)
Vyrobí tests/out/*.png a vypíše [OK]/[FAIL]. Žiadne skutočné API sa nevolá."""
import json, math, os, re, sys, urllib.parse
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=os.path.join(ROOT,'tests','out'); os.makedirs(OUT,exist_ok=True)
html=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read(); mock=open(os.path.join(ROOT,'tests','mock.js'),encoding='utf-8').read()
k=html.find('<body>')+6; TEST=os.path.join(OUT,'test.html'); open(TEST,'w',encoding='utf-8').write(html[:k]+'<script>'+mock+'</script>'+html[k:])
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
def enc(coords):
    out='';pl=pg=0
    def e(v):
        v=~(v<<1) if v<0 else v<<1;s=''
        while v>=0x20:s+=chr((0x20|(v&0x1f))+63);v>>=5
        return s+chr(v+63)
    for la,lg in coords:
        a=round(la*1e6);b=round(lg*1e6);out+=e(a-pl)+e(b-pg);pl,pg=a,b
    return out
def valhalla(route):
    o=json.loads(urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query)['json'][0])
    L=o['locations'];a=(L[0]['lat'],L[0]['lon']);b=(L[-1]['lat'],L[-1]['lon'])
    c=[(a[0],a[1]+(b[1]-a[1])*i/40) for i in range(41)]+[(a[0]+(b[0]-a[0])*i/20,b[1]) for i in range(1,21)]
    man=[{"type":1,"instruction":"Choďte na východ.","street_names":["Vlárska"],"begin_shape_index":0},{"type":15,"instruction":"Odbočte doľava na Hlavná.","street_names":["Hlavná"],"begin_shape_index":40},{"type":4,"instruction":"Cieľ","begin_shape_index":60}]
    route.fulfill(status=200,content_type='application/json',body=json.dumps({"trip":{"legs":[{"shape":enc(c),"maneuvers":man}],"summary":{"length":20,"time":1500}}}))
OVER={"elements":[{"type":"node","id":7,"lat":48.95,"lon":18.1,"tags":{"tourism":"attraction","name":"Hrad Test"}},{"type":"node","id":8,"lat":49.0,"lon":18.21,"tags":{"tourism":"hotel","name":"Hotel Test","stars":"4"}},{"type":"node","id":1,"lat":48.9001,"lon":18.15,"tags":{"highway":"speed_camera","maxspeed":"70"}},{"type":"way","id":5,"tags":{"highway":"primary","maxspeed":"90"},"geometry":[{"lat":48.9,"lon":17.9+i*0.02} for i in range(20)]}]}
def nomi(r):
    u=r.request.url
    if '/search' in u: body=[{"lat":"49.0","lon":"18.2","name":"Trenčín","display_name":"Trenčín, Slovensko"}]
    else: body={"address":{"country_code":"sk","town":"Trenčín"}}
    r.fulfill(status=200,content_type='application/json',body=json.dumps(body))
def meteo(r):
    u=r.request.url
    if '/elevation' in u:
        n=len(urllib.parse.parse_qs(urllib.parse.urlparse(u).query)['latitude'][0].split(','));body={"elevation":[400+i*3 for i in range(n)]}
    else: body={"current":{"temperature_2m":14,"wind_speed_10m":30,"wind_direction_10m":200,"wind_gusts_10m":45,"precipitation":0}}
    r.fulfill(status=200,content_type='application/json',body=json.dumps(body))
fails=[]
def check(name,cond,info=''):
    print(('[OK]  ' if cond else '[FAIL]')+' '+name+(' – '+str(info) if info and not cond else ''));
    if not cond: fails.append(name)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/valhalla1.openstreetmap.de/**',valhalla);pg.route('**/router.project-osrm.org/**',lambda r:r.fulfill(status=500,body='x'))
    pg.route('**/api/interpreter',lambda r:r.fulfill(status=200,content_type='application/json',body=json.dumps(OVER)))
    pg.route('**/nominatim.openstreetmap.org/**',nomi);pg.route('**/api.open-meteo.com/**',meteo)
    pg.route(re.compile(r'.*(arcgisonline|opentopomap|tile\.openstreetmap|google).*'),lambda r:r.abort())
    pg.goto('file://'+TEST);pg.wait_for_timeout(800)
    AUTO="new MutationObserver(()=>{const b=document.getElementById('uiYes');if(b&&!b._c){b._c=1;setTimeout(()=>b.click(),30)}}).observe(document.body,{childList:true})"
    pg.evaluate(AUTO)
    def pos(la,lg,s=20,h=90):pg.evaluate(f"onPos({{coords:{{latitude:{la},longitude:{lg},speed:{s},accuracy:5,heading:{h},altitude:500}},timestamp:Date.now()}})")
    # 1) navigácia bez plánovania
    pg.evaluate("navigator.geolocation.watchPosition=()=>1;quickNav()");pg.wait_for_timeout(400)
    check('quickNav otvorí jazdu na celú obrazovku',pg.evaluate("S.view==='ride'&&trip().quick&&document.body.classList.contains('rfull')"))
    pos(48.9,18.0,14);pg.wait_for_timeout(600)
    pg.evaluate("hudSearch(true)");pg.fill('#navQ2','Trenčín');pg.evaluate("navSearch('navQ2','navRes2')");pg.wait_for_timeout(500)
    check('hľadanie má tlačidlo ▶ Navigovať',pg.locator('#navRes2 .go').count()>0)
    pg.click('#navRes2 .go >> nth=0');pg.wait_for_timeout(2000)
    check('náhľad trasy s ▶ Spustiť navigáciu',pg.locator('#hud .hgo').count()==1);pg.screenshot(path=os.path.join(OUT,'1_preview.png'))
    pg.click('#hud .hgo');pg.wait_for_timeout(400)
    pos(48.9,18.05,20);m1=pg.evaluate("PRO.me.getLatLng().lng");pg.wait_for_timeout(700);m2=pg.evaluate("PRO.me.getLatLng().lng")
    check('plynulý pohyb medzi GPS bodmi (predikcia)',m2>m1+0.0001,(m1,m2))
    pos(48.9,18.1);pos(48.9,18.142,25);pg.wait_for_timeout(1200)
    check('radar: veľká výstraha',pg.evaluate("$('#xAlert').style.display!=='none'&&/RADAR/.test($('#xAlert').innerText)"),pg.evaluate("$('#xAlert').innerText"))
    check('limit na displeji',pg.evaluate("$('#hLim').textContent")!='')
    pg.screenshot(path=os.path.join(OUT,'2_radar.png'))
    pos(48.9,18.198,15);pg.wait_for_timeout(1200)
    check('pokyn na odbočenie + blikanie do 300 m',pg.evaluate("$('#hTop').style.display!=='none'&&$('#hTop').classList.contains('soon')"))
    check('mapa sa otáča v smere jazdy',pg.evaluate("PRO.rot&&/rotate/.test($('#map').style.transform)"))
    pg.screenshot(path=os.path.join(OUT,'3_turn.png'))
    pg.evaluate("NAV.lastRR=0");[pos(48.85,18.1) for _ in range(5)];pg.wait_for_timeout(1500)
    check('mimo trasy → prepočítanie',pg.evaluate("Math.abs(day().waypoints[0].lat-48.85)<0.001"))
    # 2) koniec jazdy → mapa inde musí fungovať
    pg.evaluate("rideEnd(day().id)");pg.wait_for_timeout(600);pg.evaluate("openCommunity()");pg.wait_for_timeout(600)
    st=pg.evaluate("(()=>{const m=$('#map');return [m.style.position,m.style.transform,m.classList.contains('rot'),document.body.classList.contains('rfull')]})()")
    check('po jazde je mapa v poriadku (position:relative, bez rotácie)',st[0]=='relative' and not st[1] and not st[2] and not st[3],st)
    pg.screenshot(path=os.path.join(OUT,'4_community.png'),full_page=True)
    check('komunita sa načíta aj po jazde (prihlásenie zdieľané)',pg.evaluate("C.ready==='ok'")and pg.locator('#content').inner_text().find('Načítavam')<0,pg.evaluate("C.ready"))
    pg.evaluate("quickNav()");pg.wait_for_timeout(300);pg.evaluate("saveNow()");pg.wait_for_timeout(500);pg.reload();pg.wait_for_timeout(1500);pg.evaluate(AUTO)
    check('po reštarte sa neotvorí výlet Voľné jazdy, ale posledný skutočný',pg.evaluate("!trip().quick"),pg.evaluate("trip().name"))
    pg.evaluate("openCommunity()");pg.wait_for_timeout(600)
    pg.evaluate("setCTab('legends')");pg.wait_for_timeout(1200)
    check('legendy sa na mape zhlukujú',pg.locator('.clu').count()>0,pg.locator('.clu').count())
    pg.evaluate("$('#map').scrollIntoView()");pg.wait_for_timeout(300);pg.screenshot(path=os.path.join(OUT,'5_cluster.png'))
    pg.evaluate("xModalClose&&xModalClose()") if False else None
    # 3) vlastná trasa v komunite: úprava názvu, bodov, aktualizácia; export do Mapy.com
    pg.on('dialog',lambda d:d.accept())
    pg.evaluate("(async()=>{trip().routeStyle='fast';const d=day();S.view='day';d.waypoints=[{lat:48.9,lng:18.0,name:'A'},{lat:49.0,lng:18.2,name:'B'}];await routeDay(d,true)})()");pg.wait_for_timeout(1500)
    pg.evaluate("CDB().signIn()");pg.wait_for_timeout(300)
    pg.evaluate("openCommunity('routes')");pg.wait_for_timeout(500);pg.evaluate("startShare()");pg.wait_for_timeout(800)
    pg.evaluate("C.share.title='Moja trasa';publishRoute()");pg.wait_for_timeout(1500)
    rid=pg.evaluate("C.sel&&C.sel.id")
    check('vlastná trasa zverejnená a otvorená',bool(rid))
    check('pri vlastnej trase je ✏️ Upraviť',pg.locator('text=Upraviť názov a popis').count()==1)
    pg.evaluate("crEditStart()");pg.wait_for_timeout(200);pg.evaluate("C.edit.title='Nový názov';crEditSave()");pg.wait_for_timeout(500)
    check('názov sa uložil do komunity',pg.evaluate(f"CDB()._store.routes['{rid}'].title")=='Nový názov')
    pg.evaluate("crEditRoute()");pg.wait_for_timeout(800)
    check('úprava trasy otvorí deň v plánovači',pg.evaluate("S.view==='day'&&day().commId")==rid)
    pg.evaluate("onMapClick({latlng:{lat:48.95,lng:18.1}})");pg.wait_for_timeout(1800)
    check('pridanie bodu do prevzatej trasy funguje',pg.evaluate("day().waypoints.length")==3,pg.evaluate("day().waypoints.length"))
    pg.evaluate("crUpdateFromDay()");pg.wait_for_timeout(800)
    check('aktualizácia v komunite (body aj geometria)',pg.evaluate(f"CDB()._store.routes['{rid}'].wps.length===3&&!!CDB()._store.routeGeo['{rid}']"))
    pg.evaluate("S.dayTab='route';renderMain()");pg.fill('#dayTitleIn','Deň 2 – HU okruh');pg.wait_for_timeout(200)
    check('názov dňa sa dá premenovať (✏️ + pole)',pg.evaluate("day().title")=='HU okruh' and pg.locator('#viewHead').inner_text().find('HU okruh')>=0)
    pg.fill('#dayTitleIn','Maďarsko okruh');pg.wait_for_timeout(200);hd=pg.locator('#viewHead h2').inner_text()
    check('dá sa prepísať aj „Deň N“',hd.startswith('Maďarsko okruh'),hd)
    pg.evaluate("""(()=>{lsSet('gkey','AIzaTESTTESTTESTTESTTEST');window.loadGoogle=async()=>{};let k=0;const mk=(cat,lat,lng,r,n)=>({id:'p'+(k++),displayName:cat+k,location:{lat:()=>lat,lng:()=>lng},rating:r,userRatingCount:n,googleMapsURI:'https://maps.google.com/?q='+k,formattedAddress:'Adresa '+k});
      window.google={maps:{importLibrary:async lib=>lib==='places'?{SearchNearbyRankPreference:{POPULARITY:1},Place:{searchNearby:async o=>{const t=o.includedTypes[0],c=o.locationRestriction.center;return {places:[mk(t,c.lat+0.001,c.lng,4.8,900),mk(t,c.lat-0.002,c.lng+0.01,4.2,2000),mk(t,c.lat,c.lng+0.003,4.6,120)]}}}}:{}}};})()""")
    pg.evaluate("const d=day();d.pois=[];d.acc={name:'',address:'',price:'',phone:'',link:'',lat:null,lng:null};autoFillDay()");pg.wait_for_timeout(2500)
    r=pg.evaluate("[day().pois.filter(p=>p.type==='castle').length,day().pois.filter(p=>p.type==='food').length,day().pois.filter(p=>p.type==='hotel').length,day().acc.name,day().pois.every(p=>/★ 4\\.[5-9]/.test(p.note))]")
    check('vlastné dialógy namiesto confirm/prompt',pg.evaluate("typeof uiConfirm==='function'"))
    check('✨ Doplniť deň: zaujímavosti, reštaurácie, ubytovanie ★4,5+',r[0]>0 and r[1]>0 and r[2]>0 and bool(r[3]) and r[4],r)
    pg.evaluate("window.google.maps.importLibrary=async lib=>lib==='places'?{SearchNearbyRankPreference:{POPULARITY:1},Place:{searchNearby:async()=>{throw new Error('PERMISSION_DENIED')}}}:{}")
    pg.evaluate("day().pois=[];autoFillDay()");pg.wait_for_timeout(3000)
    check('bez Google: záloha z OpenStreetMap',pg.evaluate("day().pois.length")>0,pg.evaluate("day().pois.length"))
    n=pg.evaluate("(()=>{let u='';window.open=x=>{u=x};openNav('m');return (u.match(/waypoints=([^&]*)/)||['',''])[1].split(';').filter(Boolean).length})()")
    check('export do Mapy.com posiela tvarové body trasy',n>=1,n)
    pg.evaluate("xSettings()");pg.wait_for_timeout(300)
    check('nastavenia ukazujú offline mapy',pg.locator('#stoInfo').count()==1)
    check('žiadne JS chyby',not errs,errs);b.close()
print('\nVÝSLEDOK:', 'všetko OK' if not fails else f'{len(fails)} chýb: {fails}');sys.exit(1 if fails else 0)
