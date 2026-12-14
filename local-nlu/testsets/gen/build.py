import json, collections
src = "".join(open(f"/tmp/claude-0/s/935342147568/scratchpad/w3_part{i}.py").read() for i in range(1,6))
g = {}; exec(src, g)
DROP=['nur die ab Hamburg', 'welche sind frei?', 'und übermorgen?', 'nee, die mit CE', 'Fahrzeug runter', 'zähl die mal', 'nur Kühler', 'und welche sind das?', 'doch lieber diese Woche', 'und die nach Frankfurt am Main', 'nach Datum absteigend bitte', 'nur die bestätigten', 'neuer Kunde: Schulz Transporte aus Bremen', 'neuen Fahrer anlegen: Jan Peters, Klasse CE', 'für die 10034 nehmen wir den DO-DK 211', '10011 in Jena fertig entladen', 'Sendung 500111 ist zugestellt', 'der H-CH 174 muss in die Werkstatt', 'die 10034 einen Tag vorziehen', 'für die 10061 den Sattelzug L-EN 248', 'Yılmaz ist wieder gesund', 'setz Klaus Müller ab übermorgen auf Urlaub', 'Vorschlag für einen Fahrer für die Tour 10037?', 'wann ist die Tour 10013 fertig?', 'wer ist gerade im Urlaub?', 'Touren ohne Fahrzeug', 'geh zurück', 'storniere die 10019', 'Touren aus Hannover', 'Touren in KW 52', 'Aufträge unter 1000 Euro', 'Sendungen mit genau 12 Paletten', 'alle Kunden aus Hamburg', 'öffne Fahrer Wolf', 'Touren letzten Freitag', 'Fahrer, die nicht in Bremen stationiert sind', 'der Walter soll die 10078 fahren', 'Richter soll die 10037 nehmen', 'Sendungen nach Halle', 'zurück zur Startseite', 'Touren, die nicht Becker fährt']
found=[it["utterance"] for it in g["ITEMS"] if it["utterance"] in DROP]
assert sorted(set(found))==sorted(DROP) and len(found)==len(DROP), set(DROP)-set(found)
items=[it for it in g["ITEMS"] if it["utterance"] not in DROP]
print("total", len(items))
c = collections.Counter(it["tags"][0] for it in items); print(c)
k = collections.Counter(it["gold"]["kind"] for it in items); print(k)
utts = collections.Counter((it["utterance"], json.dumps(it["context"])) for it in items)
print("dups", [u for u,n in utts.items() if n>1])
with open("/home/user/sass-kit/local-nlu/testsets/W3.jsonl","w") as f:
    for i, it in enumerate(items, 1):
        it = {"id": f"W3-{i:04d}", **it}
        f.write(json.dumps(it, ensure_ascii=False) + "\n")
