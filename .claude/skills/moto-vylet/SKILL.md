---
name: moto-vylet
description: Úpravy, opravy a nové funkcie appky Moto Výlet (moto plánovač a navigácia, GitHub milanhesko-beep/moto-v-let). Použi pri každej zmene index.html, sw.js alebo firestore.rules tejto appky.
---

# Moto Výlet – ako na appku

Appka pre motorkárov: plánovanie výletov, kľukaté trasy a okruhy, navigácia s pokynmi po slovensky, radary a limity, komunita (Firebase), garáž, skupinová jazda. Beží ako PWA na GitHub Pages: https://milanhesko-beep.github.io/moto-v-let/

Používateľ je Slovák, píše stručne, chce hotový výsledok. **Celé UI aj odpovede po slovensky.** Testuje na Androide (Chrome/Brave, nainštalovaná PWA).

## Súbory
- `index.html` – celá appka v jednom súbore (~600 KB): inline Leaflet 1.9.4, GoogleMutant, qrcode, CSS a jeden veľký `<script>` na konci. Nič nenačítava z CDN okrem Firebase (gstatic).
- `sw.js` – service worker. Pri každom nasadení **zvýš `SHELL = 'mv-shell-vN'`**.
- `firestore.rules` – pravidlá Firestore. Používateľ ich musí ručne vložiť do Firebase konzoly (Rules → zmazať všetko → vložiť → Publish), preto pri zmene **vlož celý text pravidiel do odpovede**.
- `tests/smoke.py` + `tests/mock.js` – regresný test (pozri nižšie).
- `apps-script-Code.gs` – e-mailové upozornenia (Google Apps Script), mení sa zriedka.

## Architektúra (hlavné názvy)
- Stav: `S` (trips, tripId, dayId, view, dayTab…), `trip()`, `day()`, `save()`, `renderAll(fit)`, `renderMain()`, `setView(v)`. Úložisko IndexedDB (`kvGet/kvSet`) + `lsGet/lsSet` (prefix `mvp_`).
- Mapa: `map`, `drawMap(fit)` = `drawMap0` + `drawExt` (rozšírenia kreslia do `L_ext`). Súradnice vždy **[lat, lng]**; GeoJSON/OSRM sú [lng, lat] → `toC()`.
- Trasovanie: `valhalla()` (FOSSGIS, motorcycle, `language:'sk-SK'`, `directions_type:'instructions'`, preferencie `rpOpts(t)`), záloha `osrm()` + `osrmMan()`. `routeDay(d)` uloží `d.route={coords,distance,duration,man}`. Manévre `man=[{i,t,s,v,n}]` (i = index v coords, t = typ Valhalla, s = text, n = ulica).
- Jazda: `startRide()`, `onPos(p)` → `navOnPos` → `dashCalc` → `extOnPos` (radary, limity, hlásenia, skupina, hranice, zákruty) → `hudUpdate`. `leaveRide()`, `rideEnd(id)`.
- Navigácia bez plánu: `quickNav()` (výlet s `quick:true`, deň podľa dátumu), `navSearch(qid,bid)`, `navTo(lat,lng,name)` → náhľad `NAV.preview` → `navStart()`. Prepočítanie `navReroute`.
- Profi obrazovka: `rideFull(on)`, `proLayout()` (otáčanie mapy: #map zväčšená a otočená cez CSS), `proCam()`, `hudFollow(f)`, horný pruh `#hTop`, spodný panel `.hsheet`, Moto panel `#hdash` (`dashHtml`, na šírku pravý stĺpec).
- Výstrahy: `showXA(cls,html)`, `timedXA()`. Poradie priority v `extOnPos`: **radar → úsekové meranie → hlásenie → ostrá zákruta → hranica/skupina**.
- Komunita: `C`, `CDB()` (Firestore adaptér, `where` aj 3-prvkové `[f,op,v]`), `ensureFB()`, kolekcie routes, routeGeo, comments, posts, events, users, reports, admins, ridepos, hazards, helpers, places.
- Nastavenia výstrah: `XS` (`xsSet(k,v)`), garáž `GAR`.

- Plynulý pohyb v jazde: `smoothFix()`/`smoothTick()` – predikcia polohy medzi GPS bodmi, kamera `setView(...,{animate:false})` ~15×/s; **nepoužívať animované panTo/setView na každý GPS bod** (spôsobovalo oneskorenie). Zoom rieši `PRO.z`.
- Firebase: jediný vstup `ensureFB()` (zdieľaný sľub `FB_P`), `CDB_FIRE.init` čaká na prvý `onAuthStateChanged`. Pri redirecte sa stav uloží (`saveNow`) a po návrate sa obnoví komunita (`sessionStorage mv_after_login`). Kto sa už prihlásil (`lsGet('fbUsed')`), tomu sa Firebase načíta po štarte na pozadí.
- Ukladanie: `save()` (oneskorené) + `saveNow()` aj pri `pagehide`/skrytí. Výlet „🧭 Voľné jazdy“ (`quick`) sa po štarte nikdy neotvorí – otvorí sa `S.lastTripId`.

## Nemeniteľné rozhodnutia používateľa
- **Radary nechať zapnuté vo všetkých krajinách** (aj DE/AT/CH). Nepridávať varovania ani vypínanie podľa krajiny.
- Výstrahy sú **vizuálne a veľké** (nepoužíva hands-free); hlas je len doplnok.
- Upozornenie na odbočenie výrazne **od 300 m** (nastaviteľné `XS.turnDist`).
- Skupina: výstraha pri zaostaní o **10 km** (nastaviteľné).
- Garáž: intervaly podľa **km aj dátumu**, km z nahraných jázd sa pripočítavajú samé.
- Bez turn-by-turn 3D videí a bez mobilných radarov od ľudí.

## Pravidlá pri úpravách
1. Veľké zmeny píš ako samostatný blok JS a vlož ho pred `/* ================= Štart ================= */`. Existujúce funkcie meň **presnými náhradami reťazcov** (Python skript, `assert s.count(old)==1`), nie ručným prepisovaním veľkých častí.
2. Po každej zmene: vytiahni posledný `<script>` a spusti `node --check`.
3. **Nikdy `confirm()`/`prompt()`/`alert()`** – vstavaný prehliadač ich neukáže. Používaj `await uiConfirm(msg)` a `await uiPrompt(msg,def)` (funkcia musí byť async). Pri každom nasadení zvýš aj „verzia N“ v hlavičke (`#appVer`) spolu so SHELL v sw.js.
4. Všetok text od používateľov cez `esc()`; obrázky cez `safeImg`, odkazy cez `safeUrl`.
4. Mobil je hlavný cieľ: skontroluj 390×844 a aj na šírku 844×390.
5. Po zmene `#map` štýlov vždy vráť `position:relative` (Leaflet ho nastavuje inline; jeho odstránenie rozbije celú mapu – už sa raz stalo).

## Test
```bash
python3 tests/smoke.py      # z koreňa repozitára; screenshoty v tests/out/
```
Mockuje Valhalla, OSRM, Overpass, Nominatim, Open-Meteo a Firebase (`tests/mock.js` sa vkladá hneď za `<body>`, **nie** pred posledný `<script>`). Pri novej funkcii doplň do smoke.py kontrolu a pozri screenshoty (Read). Mapové dlaždice sa v sandboxe nenačítajú (sivé pozadie je OK).
Simulácia GPS: `onPos({coords:{latitude,longitude,speed,heading,accuracy,altitude},timestamp:Date.now()})`, pred tým `navigator.geolocation.watchPosition=()=>1`.

## Nasadenie
```bash
cd /home/claude/moto-v-let   # klon repa (add_repo s access push)
# zvýš SHELL v sw.js, potom:
git add -A && git commit -m "…" && git -c push.negotiate=true push origin main
```
GitHub Pages sa obnoví do ~1–2 min. Over živú verziu vo vstavanom prehliadači (Claude_Browser: `request_access` pre https://milanhesko-beep.github.io → `preview_start` → `javascript_tool` napr. `typeof novaFunkcia`). Shell sa na externé API nedostane, živé volania API (Valhalla, Overpass…) skúšaj cez `javascript_tool` na živej stránke.
Používateľovi napíš: appku zavrieť a otvoriť (alebo „Obnoviť“ v zelenom pruhu novej verzie).

## Poučenia z najlepších komunitných skills
**Leaflet (mapsnippets/leaflet-skill, TerminalSkills/leaflet):**
- Poradie súradníc [lat,lng] vs GeoJSON [lng,lat] – najčastejšia chyba.
- Sivé/rozbité dlaždice po zmene veľkosti kontajnera → `map.invalidateSize()`; appka má `ResizeObserver` na `#map`.
- Ovládacie prvky nad mapou: `L.DomEvent.disableClickPropagation`, inak klik prejde do mapy.
- Vrstvy cez panes (tile 200, overlay 400, marker 600, tooltip 650, popup 700); vlastný pane s textom → `pointerEvents:'none'`.
- Stovky značiek → `leaflet.markercluster` (vložený inline). V appke cez `cluLayer()` (trasy komunity, legendy, moto miesta); čistí sa v `drawMap()` pred `drawMap0`.
- Pri odchode zo zobrazenia zruš časovače a `watchPosition`.

**PWA (pwa-expert):**
- Verzovaná cache + v `activate` mazať staré `mv-shell-*` (hotové).
- Aktualizácia: `reg.update()` pri návrate do appky a každých 30 min; pri `controllerchange` zelený pruh „Nová verzia – Obnoviť“, **nikdy počas jazdy** (hotové: `updBanner`, `UPD_PENDING`).
- Shell = network-first, dlaždice = cache-first. Stiahnuté offline mapy sú v `tiles-v1` (bez limitu), automaticky uložené pri prezeraní v `tiles-auto` (max 4000, najstaršie sa mažú). Vymazanie v ⚙️ (`tilesClear`).
- Inštalácia: manifest + ikony 192/512 (+ ideálne maskable ikona).

**webapp-testing (Anthropic):**
- Najprv prieskum (screenshot, DOM), potom akcie podľa nájdených selektorov.
- Vždy zachytávaj `pageerror` a console, test musí skončiť jasným OK/FAIL.

## Odpoveď používateľovi
Krátko po slovensky: čo pribudlo/opravené, ako to použiť (kroky), čo bolo overené a čo nie (simulácia vs. reálna jazda), pripomenúť zavrieť/otvoriť appku. Pri zmene pravidiel Firestore priložiť celý text pravidiel.
