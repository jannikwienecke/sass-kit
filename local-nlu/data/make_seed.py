"""Deterministic seed data for the synthetic tenant. Shared by test writers and the recogniser."""
import json, random
random.seed(7)
drivers = [
 ("Anna","Becker"),("Thomas","Maier"),("Stefan","Meier"),("Jürgen","Mayer"),("Klaus","Müller"),("Sabine","Müller"),
 ("Peter","Schmidt"),("Frank","Schmitt"),("Markus","Schneider"),("Andreas","Fischer"),("Michael","Weber"),
 ("Tobias","Wagner"),("Daniel","Hoffmann"),("Sven","Schäfer"),("Uwe","Koch"),("Dirk","Bauer"),("Ralf","Richter"),
 ("Holger","Klein"),("Jens","Wolf"),("Oliver","Schröder"),("Kai","Neumann"),("Mehmet","Yılmaz"),("Ali","Kaya"),
 ("Piotr","Nowak"),("Tomasz","Kowalski"),("Ivan","Petrov"),("Dragan","Jovanović"),("Lukas","Zimmermann"),
 ("Marco","Braun"),("Heike","Krüger"),("Rene","Hartmann"),("Patrick","Lange"),("Sandra","Schmitz"),
 ("Nico","Krause"),("Bernd","Lehmann"),("Erik","Köhler"),("Timo","Herrmann"),("Florian","König"),
 ("Dennis","Walter"),("Mario","Franke"),
]
statuses = ["available"]*20+["on_tour"]*12+["sick"]*3+["vacation"]*3+["off"]*2
random.shuffle(statuses)
lic = ["CE"]*28+["C"]*6+["C1E"]*3+["B"]*3
random.shuffle(lic)
places = ["Hamburg","Berlin","München","Köln","Frankfurt am Main","Stuttgart","Düsseldorf","Dortmund","Essen","Leipzig",
 "Bremen","Dresden","Hannover","Nürnberg","Duisburg","Bochum","Wuppertal","Bielefeld","Bonn","Münster","Mannheim",
 "Karlsruhe","Augsburg","Wiesbaden","Mönchengladbach","Gelsenkirchen","Aachen","Braunschweig","Kiel","Chemnitz",
 "Halle (Saale)","Magdeburg","Freiburg im Breisgau","Krefeld","Mainz","Lübeck","Erfurt","Oberhausen","Rostock",
 "Kassel","Hagen","Hamm","Saarbrücken","Potsdam","Ludwigshafen am Rhein","Oldenburg","Osnabrück","Leverkusen",
 "Heidelberg","Darmstadt","Regensburg","Ingolstadt","Würzburg","Ulm","Wolfsburg","Göttingen","Bremerhaven",
 "Koblenz","Trier","Jena","Neustadt an der Weinstraße","Neustadt bei Coburg","Frankfurt (Oder)","Offenbach am Main",
 "Fulda","Siegen","Paderborn","Hildesheim","Salzgitter","Cottbus","Schwerin","Flensburg","Neuss","Rheine","Lingen"]
home_bases = ["Hamburg","Bremen","Hannover","Dortmund","Leipzig"]
D=[]
for i,(fn,ln) in enumerate(drivers):
    D.append(dict(id=f"D-{101+i}", first_name=fn, last_name=ln, status=statuses[i], license_class=lic[i],
                  adr_cert=(i%3==0), home_base=home_bases[i%5],
                  license_expiry=f"202{7+(i%3)}-0{1+(i%9)}-15", code95_expiry=f"202{7+(i%4)}-1{i%3}-01", phone=f"+49 151 {1000000+i*7919}"))
customers = ["REWE Group","EDEKA Zentrale","ALDI Nord","Lidl Logistik","Müller Logistik GmbH","Hansa Baustoffe GmbH",
 "Robert Bosch GmbH","BASF SE","Henkel AG","Otto Group","Hermes Germany","Würth Handelsgesellschaft","Hornbach Baumarkt",
 "OBI Logistik","Dachser Kontraktlogistik","Krombacher Brauerei","Haribo GmbH","Bahlsen GmbH","Miele & Cie.","Stihl AG",
 "Nordsee Fisch GmbH","Schmidt Möbelhandel","Meyer Werft","Becker Getränke","Fischer Elektro","Bauer Agrar","Kühne Feinkost",
 "Wagner Stahlbau","Neumann Papier","Zimmermann Holz"]
C=[dict(id=f"K-{2001+i}", name=n, city=places[(i*7)%40]) for i,n in enumerate(customers)]
vtypes=["tractor"]*14+["rigid"]*6+["van"]*4+["reefer"]*5+["tanker"]*1
vstat=["available"]*14+["in_use"]*12+["maintenance"]*4
random.shuffle(vstat)
plates_prefix=["HH","HB","H","DO","L"]
V=[dict(id=f"V-{301+i}", plate=f"{plates_prefix[i%5]}-{chr(65+i%26)}{chr(66+(i*3)%24)} {100+i*37}", vehicle_type=vtypes[i],
        status=vstat[i], adr_approved=(i%4==0), next_service=f"2027-0{1+i%9}-10") for i in range(30)]
import datetime as dt
TODAY = dt.date(2026,12,14)  # Monday, KW 51
T=[]; S=[]; O=[]
tstat_by_offset = lambda off: ("completed" if off<0 else ("running" if off==0 else "planned"))
sid=500001
for i in range(80):
    off = (i%21)-10
    date = TODAY+dt.timedelta(days=off)
    st = tstat_by_offset(off)
    if i%9==0 and off>0: st="draft"         # not yet planned, no driver
    if i%17==0: st="cancelled"
    if off==0 and i%2==1: st="planned"
    drv = None if st in ("draft",) or i%11==0 else D[(i*3)%40]["id"]
    if drv is None and st in ("planned","running"): st="draft"
    veh = None if drv is None else V[(i*5)%30]["id"]
    tid=f"T-{10001+i}"
    ships=[]
    for k in range(1+(i%3)):
        cust=C[(i+k*5)%30]
        o=places[(i*3+k)%len(places)]; d=places[(i*5+k*2+7)%len(places)]
        if o==d: d=places[(i*5+k*2+8)%len(places)]
        sst={"completed":"delivered","running":"in_transit","planned":"scheduled","draft":"created","cancelled":"cancelled"}[st]
        S.append(dict(id=f"S-{sid}", transport=tid, customer=cust["id"], origin=o, destination=d,
                      pickup_date=str(date), delivery_date=str(date+dt.timedelta(days=(k%2))),
                      weight_kg=500+((i*37+k*11)%24)*1000, pallets=1+((i+k)%33), adr=((i+k)%7==0), reefer=((i+k)%6==0),
                      status=sst))
        ships.append(f"S-{sid}"); sid+=1
    stops=[]
    for j,s in enumerate(S[-len(ships):]):
        stops.append(dict(seq=2*j+1, type="pickup", place=s["origin"], shipment=s["id"]))
        stops.append(dict(seq=2*j+2, type="delivery", place=s["destination"], shipment=s["id"]))
    for n,stp in enumerate(stops):
        stp["actions"]=["arrival","departure"]+(["loading_start","loading_end"] if stp["type"]=="pickup" else ["unloading_start","unloading_end"])
        stp["tasks"]=(["signature"] if stp["type"]=="delivery" else [])+(["photo"] if n%2==0 else [])+(["temperature_check"] if S[-len(ships)+(n//2)]["reefer"] else [])
    T.append(dict(id=tid, date=str(date), status=st, driver=drv, vehicle=veh, shipments=ships, stops=stops,
                  origin=stops[0]["place"], destination=stops[-1]["place"], delayed=(st=="running" and i%4==0),
                  distance_km=120+(i*53)%780))
for i in range(40):
    ts=[T[(2*i)%80]["id"]]+([T[(2*i+1)%80]["id"]] if i%3==0 else [])
    st={"completed":"done","running":"in_progress","planned":"confirmed","draft":"new","cancelled":"cancelled"}[T[(2*i)%80]["status"]]
    O.append(dict(id=f"A-2026-{40001+i}", customer=C[i%30]["id"], transports=ts, status=st, value_eur=800+(i*313)%9000,
                  order_date=str(TODAY-dt.timedelta(days=(i%20)))))
seed=dict(today=str(TODAY), drivers=D, customers=C, vehicles=V, transports=T, shipments=S, orders=O, places=places)
json.dump(seed, open("data/seed.json","w"), ensure_ascii=False, indent=1)
print(len(D),len(C),len(V),len(T),len(S),len(O))
