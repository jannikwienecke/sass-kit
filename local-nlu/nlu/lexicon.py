"""Vocabulary of the recogniser. All keys are folded with text.fold(). Built by hand from the catalogue
plus the seed data (names, places, ids). Nothing here is learned."""
import json
import os
from .text import fold, koelner

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = json.load(open(os.path.join(ROOT, "data", "seed.json")))


def F(*words):
    return [fold(w) for w in words]


# --- entity nouns -------------------------------------------------------------------------------
ENTITY_WORDS = {}
for ent, words in {
    "transport": ["tour", "touren", "transport", "transporte", "transports", "fahrt", "fahrten", "trip", "trips",
                  "auftragsfahrt", "tours", "tourn", "transporten", "tourne", "tr", "trsp"],
    "shipment": ["sendung", "sendungen", "lieferung", "lieferungen", "shipment", "shipments", "ladung", "ladungen",
                 "sendg", "sendungn", "sdg", "sdgn", "sdgs"],
    "order": ["auftrag", "auftrage", "auftrags", "auftragen", "order", "orders", "bestellung", "bestellungen"],
    "driver": ["fahrer", "fahrerin", "fahrerinnen", "fahrern", "fahrers", "driver", "drivers", "kraftfahrer", "chauffeur"],
    "vehicle": ["fahrzeug", "fahrzeuge", "fahrzeugen", "lkw", "lkws", "laster", "truck", "trucks", "wagen", "flotte"],
    "customer": ["kunde", "kunden", "kundin", "customer", "customers", "auftraggeber"],
    "stop": ["stopp", "stopps", "stop", "stops", "halt", "station", "abladestelle", "abladestellen",
             "ladestelle", "ladestellen", "entladestelle", "entladestellen", "haltestelle", "haltestellen"],
}.items():
    for w in words:
        ENTITY_WORDS[fold(w)] = ent

PLURAL_HINT = set(F("touren", "transporte", "fahrten", "sendungen", "lieferungen", "auftrage", "fahrzeuge", "lkws",
                    "kunden", "fahrerinnen", "orders", "shipments", "trucks", "trips", "tours", "drivers", "stopps"))

# --- status words per entity ----------------------------------------------------------------------
STATUS = {
    "transport": {
        "draft": ["offen", "offene", "offenen", "offener", "ungeplant", "ungeplante", "ungeplanten", "unverplant",
                  "unverplante", "entwurf", "entwurfe", "nicht geplant", "nicht disponiert", "undisponiert",
                  "undisponierte", "noch nicht geplant", "noch offen", "noch offene"],
        "planned": ["geplant", "geplante", "geplanten", "disponiert", "disponierte", "disponierten", "eingeplant",
                    "eingeplante", "verplant"],
        "running": ["laufend", "laufende", "laufenden", "unterwegs", "aktiv", "aktive", "aktiven", "gestartet",
                    "gestartete", "gestarteten", "in fahrt", "on the road", "rollend", "rollende",
                    "aktuell laufende", "gerade laufende", "running"],
        "completed": ["abgeschlossen", "abgeschlossene", "abgeschlossenen", "erledigt", "erledigte", "erledigten",
                      "fertig", "fertige", "fertigen", "beendet", "beendete", "beendeten", "geschlossen",
                      "geschlossene", "geschlossenen", "abgeschlossener", "completed", "done",
                      "gefahrene", "gefahrenen", "durchgefuhrt", "durchgefuhrte", "durchgefuhrten", "durch"],
        "cancelled": ["storniert", "stornierte", "stornierten", "abgesagt", "abgesagte", "abgesagten", "gecancelt",
                      "gecancelte", "gecancelten", "cancelled", "annulliert", "gestrichen", "gestrichene"],
    },
    "shipment": {
        "created": ["neu", "neue", "neuen", "angelegt", "angelegte", "angelegten", "erfasst", "erfasste", "erfassten",
                    "offen", "offene", "offenen", "unverplant", "ungeplant", "ungeplante", "ungeplanten"],
        "scheduled": ["geplant", "geplante", "geplanten", "eingeplant", "eingeplante", "eingeplanten", "disponiert",
                      "disponierte", "disponierten", "verplant"],
        "picked_up": ["abgeholt", "abgeholte", "abgeholten", "geladen", "geladene", "geladenen", "verladen",
                      "aufgeladen"],
        "in_transit": ["unterwegs", "im transit", "in transit", "in zustellung", "auf dem weg", "laufend", "laufende",
                       "laufenden", "rollend", "rollende", "in der zustellung", "transit"],
        "delivered": ["zugestellt", "zugestellte", "zugestellten", "geliefert", "gelieferte", "gelieferten",
                      "ausgeliefert", "ausgelieferte", "ausgelieferten", "angekommen", "angekommene",
                      "angekommenen", "erledigt", "erledigte", "erledigten", "abgeschlossen", "abgeschlossene",
                      "abgeschlossenen", "delivered", "fertig"],
        "cancelled": ["storniert", "stornierte", "stornierten", "abgesagt", "abgesagte", "abgesagten", "gecancelt",
                      "gecancelte", "gecancelten", "cancelled", "annulliert"],
    },
    "order": {
        "new": ["neu", "neue", "neuen", "neuer", "eingegangen", "eingegangene", "eingegangenen", "unbearbeitet", "unbearbeitete", "unbearbeiteten"],
        "confirmed": ["bestatigt", "bestatigte", "bestatigten", "angenommen", "angenommene", "angenommenen",
                      "freigegeben", "freigegebene"],
        "in_progress": ["in bearbeitung", "laufend", "laufende", "laufenden", "aktiv", "aktive", "aktiven",
                        "in arbeit"],
        "done": ["abgeschlossen", "abgeschlossene", "abgeschlossenen", "erledigt", "erledigte", "erledigten",
                 "fertig", "fertige", "fertigen", "beendet", "beendete", "beendeten"],
        "cancelled": ["storniert", "stornierte", "stornierten", "abgesagt", "abgesagte", "abgesagten", "gecancelt",
                      "gecancelte", "gecancelten", "annulliert"],
    },
    "driver": {
        "available": ["verfugbar", "verfugbare", "verfugbaren", "frei", "freie", "freien", "freier", "einsatzbereit",
                      "einsatzbereite", "einsatzbereiten", "available", "ohne tour", "nicht verplant",
                      "unverplant", "unverplante", "unverplanten", "offen", "offene", "offenen", "im dienst"],
        "on_tour": ["unterwegs", "im einsatz", "auf tour", "on tour", "beschaftigt", "fahrend", "fahrende"],
        "sick": ["krank", "kranke", "kranken", "krankgemeldet", "krankgemeldete", "krankgemeldeten",
                 "krank gemeldet", "krankgeschrieben", "arbeitsunfahig", "sick"],
        "vacation": ["urlaub", "im urlaub", "in urlaub", "urlauber", "beurlaubt", "vacation"],
        "off": ["dienstfrei", "ruhetag", "frei haben", "off", "abwesend"],
    },
    "vehicle": {
        "available": ["verfugbar", "verfugbare", "verfugbaren", "frei", "freie", "freien", "freier", "einsatzbereit",
                      "einsatzbereite", "einsatzbereiten", "available", "ungenutzt", "ungenutzte", "unbenutzt"],
        "in_use": ["im einsatz", "unterwegs", "belegt", "belegte", "belegten", "in use", "verplant", "verplante",
                   "aktiv", "aktive", "aktiven"],
        "maintenance": ["werkstatt", "in der werkstatt", "wartung", "in wartung", "defekt", "defekte", "defekten",
                        "kaputt", "kaputte", "kaputten", "reparatur", "in reparatur", "maintenance", "ausser betrieb"],
    },
}
STATUS_F = {e: {fold(w): v for v, ws in d.items() for w in ws} for e, d in STATUS.items()}
ALL_STATUS_WORDS = set(w for d in STATUS_F.values() for w in d)

# --- boolean flags -----------------------------------------------------------------------------------
FLAG_WORDS = {
    "adr": ["adr", "gefahrgut", "gefahrguter", "gefahrguttransport", "gefahrguttransporte", "hazmat", "adr-pflichtig",
            "adr-ware", "gefahrstoff", "gefahrstoffe"],
    "reefer": ["kuhl", "kuhlware", "gekuhlt", "gekuhlte", "gekuhlten", "kuhltransport", "kuhltransporte", "reefer",
               "temperaturgefuhrt", "temperaturgefuhrte", "kuhlung", "kuhlsendung", "kuhlsendungen", "kuhlgut",
               "frische", "frischware", "kuhltour", "kuhltouren", "tiefkuhl", "tk"],
    "delayed": ["verspatet", "verspatete", "verspateten", "verspatung", "zu spat", "spat", "spate", "spaten", "delayed",
                "late", "verzogert", "verzogerte", "verzogerten", "verzug", "im verzug", "hinter plan"],
    "adr_cert": ["adr-schein", "adr schein", "adr-bescheinigung", "gefahrgutschein", "adr-fahrer"],
}
FLAG_F = {fold(w): f for f, ws in FLAG_WORDS.items() for w in ws}

# --- field nouns for comparisons and sorting -------------------------------------------------------------
NUM_FIELDS = {  # folded word -> (field, unit-scale to canonical)
    "tonnen": ("weight_kg", 1000), "t": ("weight_kg", 1000), "to": ("weight_kg", 1000), "tonne": ("weight_kg", 1000),
    "kg": ("weight_kg", 1), "kilo": ("weight_kg", 1), "kilogramm": ("weight_kg", 1),
    "paletten": ("pallets", 1), "palette": ("pallets", 1), "pal": ("pallets", 1), "stellplatze": ("pallets", 1),
    "palettenstellplatze": ("pallets", 1), "europaletten": ("pallets", 1), "pal.": ("pallets", 1),
    "km": ("distance_km", 1), "kilometer": ("distance_km", 1),
    "euro": ("value_eur", 1), "eur": ("value_eur", 1), "€": ("value_eur", 1),
}
FIELD_NOUNS = {
    "gewicht": "weight_kg", "paletten": "pallets", "entfernung": "distance_km", "strecke": "distance_km",
    "kilometer": "distance_km", "km": "distance_km", "wert": "value_eur", "auftragswert": "value_eur",
    "umsatz": "value_eur", "betrag": "value_eur", "datum": "date", "termin": "date", "status": "status",
    "lieferdatum": "delivery_date", "liefertermin": "delivery_date", "abholdatum": "pickup_date",
    "ladedatum": "pickup_date", "ladetermin": "pickup_date", "abholung": "pickup_date", "zustellung": "delivery_date",
    "name": "name", "nachname": "last_name", "kunde": "customer", "fahrer": "driver", "ziel": "destination",
    "zielort": "destination", "start": "origin", "startort": "origin", "abholort": "origin", "ladeort": "origin",
    "entladeort": "destination", "lieferort": "destination",
}
COMPARATORS = {  # folded phrase -> op
    "uber": "gt", "mehr als": "gt", "grosser als": "gt", "schwerer als": "gt", "weiter als": "gt", "langer als": "gt",
    "hoher als": "gt", ">": "gt", "mindestens": "gte", "ab": "gte", "min": "gte", "minimum": "gte",
    "unter": "lt", "weniger als": "lt", "kleiner als": "lt", "leichter als": "lt", "kurzer als": "lt",
    "niedriger als": "lt", "<": "lt", "hochstens": "lte", "maximal": "lte", "max": "lte", "bis": "lte",
    "bis zu": "lte", "nicht mehr als": "lte", "nicht uber": "lte", "zwischen": "between", "genau": "eq",
}
SORT_ADJ = {  # folded -> (field-kind, dir)
    "schwerste": ("weight_kg", "desc"), "schwersten": ("weight_kg", "desc"), "leichteste": ("weight_kg", "asc"),
    "leichtesten": ("weight_kg", "asc"), "langste": ("distance_km", "desc"), "langsten": ("distance_km", "desc"),
    "kurzeste": ("distance_km", "asc"), "kurzesten": ("distance_km", "asc"), "neueste": ("date", "desc"),
    "neuesten": ("date", "desc"), "neusten": ("date", "desc"), "alteste": ("date", "asc"), "altesten": ("date", "asc"),
    "letzte": ("date", "desc"), "letzten": ("date", "desc"), "nachste": ("date", "asc"), "nachsten": ("date", "asc"),
    "ersten": ("date", "asc"), "teuerste": ("value_eur", "desc"), "teuersten": ("value_eur", "desc"),
    "grosste": ("value_eur", "desc"), "grossten": ("value_eur", "desc"), "weiteste": ("distance_km", "desc"),
    "weitesten": ("distance_km", "desc"), "fruhste": ("date", "asc"), "fruhesten": ("date", "asc"),
    "spateste": ("date", "desc"), "spatesten": ("date", "desc"),
}
SORT_DIR = {"aufsteigend": "asc", "absteigend": "desc", "abwarts": "desc", "aufwarts": "asc"}

# --- places -------------------------------------------------------------------------------------------------
PLACES = SEED["places"]
PLACE_KEYS = {}
for p in PLACES:
    PLACE_KEYS[fold(p)] = p
ALIASES = {
    "frankfurt": "Frankfurt am Main", "ffm": "Frankfurt am Main", "frankfurt main": "Frankfurt am Main",
    "frankfurt/main": "Frankfurt am Main", "frankfurt oder": "Frankfurt (Oder)", "frankfurt/oder": "Frankfurt (Oder)",
    "halle": "Halle (Saale)", "freiburg": "Freiburg im Breisgau", "ludwigshafen": "Ludwigshafen am Rhein",
    "offenbach": "Offenbach am Main", "gladbach": "Mönchengladbach", "mgladbach": "Mönchengladbach",
    "munich": "München", "cologne": "Köln", "koln": "Köln", "hamburch": "Hamburg", "hannover": "Hannover",
    "hanover": "Hannover",
}
for a, p in ALIASES.items():
    PLACE_KEYS[fold(a)] = p
AMBIGUOUS_PLACES = {"neustadt": ["Neustadt an der Weinstraße", "Neustadt bei Coburg"]}
PLATE_CODES = {"hh": "Hamburg", "hb": "Bremen", "muc": "München", "dd": "Dresden", "ffm": "Frankfurt am Main",
               "dus": "Düsseldorf", "ka": "Karlsruhe", "mg": "Mönchengladbach", "ma": "Mannheim", "ki": "Kiel",
               "hro": "Rostock", "dtm": "Dortmund", "ber": "Berlin", "ham": "Hamburg", "cgn": "Köln", "str": "Stuttgart",
               "nbg": "Nürnberg", "lpz": "Leipzig", "bs": "Braunschweig", "os": "Osnabrück", "ol": "Oldenburg",
               "hd": "Heidelberg", "da": "Darmstadt", "wi": "Wiesbaden", "mz": "Mainz", "ac": "Aachen",
               "du": "Duisburg", "bo": "Bochum", "ge": "Gelsenkirchen", "ob": "Oberhausen", "hl": "Lübeck",
               "ef": "Erfurt", "md": "Magdeburg", "pot": "Potsdam", "ks": "Kassel", "wob": "Wolfsburg"}
# single-letter codes are only accepted directly after a place preposition
SINGLE_PLATE = {"b": "Berlin", "m": "München", "k": "Köln", "f": "Frankfurt am Main", "s": "Stuttgart",
                "d": "Düsseldorf", "h": "Hannover", "l": "Leipzig", "n": "Nürnberg", "e": "Essen"}

# --- people -------------------------------------------------------------------------------------------------
DRIVERS = SEED["drivers"]
CUSTOMERS = SEED["customers"]
VEHICLES = SEED["vehicles"]
TRANSPORTS = {t["id"]: t for t in SEED["transports"]}
SHIPMENTS = {s["id"]: s for s in SEED["shipments"]}
ORDERS = {o["id"]: o for o in SEED["orders"]}

DRIVER_LAST = {}
DRIVER_FIRST = {}
for d in DRIVERS:
    DRIVER_LAST.setdefault(fold(d["last_name"]), []).append(d["id"])
    DRIVER_FIRST.setdefault(fold(d["first_name"]), []).append(d["id"])
DRIVER_PHON = {}
for d in DRIVERS:
    DRIVER_PHON.setdefault(koelner(d["last_name"]), set()).add(d["id"])

CUST_GENERIC = set(F("gmbh", "ag", "se", "group", "zentrale", "nord", "logistik", "kontraktlogistik", "handelsgesellschaft",
                     "baumarkt", "baustoffe", "brauerei", "germany", "&", "cie", "cie.", "werft", "getranke",
                     "elektro", "agrar", "feinkost", "stahlbau", "papier", "holz", "mobelhandel", "fisch"))
CUST_TOKENS = {}  # folded distinctive token -> customer ids
for c in CUSTOMERS:
    toks = [fold(t) for t in c["name"].replace("&", " ").replace(".", " ").split()]
    for t in toks:
        if t and t not in CUST_GENERIC:
            CUST_TOKENS.setdefault(t, set()).add(c["id"])
CUST_FULL = {}
for c in CUSTOMERS:
    toks = [fold(t) for t in c["name"].replace("&", " ").replace(".", " ").split()]
    for n in range(1, len(toks) + 1):
        CUST_FULL[" ".join(toks[:n])] = c["id"]

PLATES = {}
for v in VEHICLES:
    PLATES[fold(v["plate"]).replace(" ", "").replace("-", "")] = v["id"]

# --- intents ----------------------------------------------------------------------------------------------------
VIEW_VERBS = set(F("zeig", "zeige", "zeigen", "zeigt", "anzeigen", "liste", "listen", "auflisten", "list", "show",
                   "such", "suche", "suchen", "find", "finde", "finden", "filter", "filtere", "filtern", "gib", "gebe",
                   "welche", "welcher", "welches", "hol", "hole", "brauche", "brauch", "ubersicht", "aufrufen",
                   "anzeige", "darstellen", "listung", "sehen", "seh", "check", "checken", "schau", "schauen",
                   "guck", "gucken", "was", "hab", "haben", "habt", "gibts", "gibt's"))
COUNT_CUES = ["wie viele", "wieviele", "wie viel", "wieviel", "anzahl", "zahl der", "zahle", "zahlen", "zahl", "count"]
OPEN_VERBS = set(F("offne", "offnen", "offen", "auf", "aufmachen", "aufrufen", "details", "detail", "detailansicht",
                   "open", "anzeigen", "oeffne"))
CREATE_VERBS = set(F("anlegen", "leg", "lege", "erstellen", "erstelle", "erstell", "erfassen", "erfasse", "erfass",
                     "neu", "neue", "neuer", "neues", "neuen", "hinzufugen", "anlege", "create", "aufnehmen", "eintragen",
                     "eingeben"))
CANCEL_VERBS = set(F("storniere", "stornieren", "storno", "stornier", "absagen", "sag", "cancel", "canceln",
                     "cancle", "annullieren", "abbestellen", "streich", "streiche", "streichen", "stornierung"))
DELETE_VERBS = set(F("losch", "losche", "loschen", "entferne", "entfernen", "entfern", "weg", "delete", "wegmachen",
                     "raus", "rausnehmen", "rauswerfen"))
ASSIGN_VERBS = set(F("zuweisen", "weise", "weis", "zuordnen", "ordne", "einteilen", "teile", "teil", "einplanen",
                     "plane", "plan", "setz", "setze", "setzen", "geben", "gib", "gebe", "gebmer", "packen", "pack",
                     "fahrt", "fahren", "fahre", "ubernimmt", "ubernehmen", "zuteilen", "drauf", "assign",
                     "disponieren", "disponiere", "dispo", "legen", "zu", "bekommt", "kriegt", "tausch", "tausche",
                     "tauschen", "wechseln", "wechsel", "wechsle"))
UNASSIGN_CUES = set(F("abziehen", "runter", "runternehmen", "entfernen", "entferne", "raus", "rausnehmen", "abmelden",
                      "freigeben", "loschen", "wegnehmen", "weg", "unassign"))
UPDATE_VERBS = set(F("verschieb", "verschiebe", "verschieben", "verleg", "verlege", "verlegen", "andere", "andern",
                     "aendere", "anpassen", "pass", "korrigiere", "korrigieren", "setz", "setze", "setzen", "mach",
                     "mache", "umbuchen", "buche", "aktualisiere", "aktualisieren", "update", "trag", "trage", "legen", "leg", "lege", "korrigiere", "korrigieren", "markiere", "markieren", "wiegt", "wiegen",
                     "eintragen", "vorziehen", "zieh", "ziehe", "schieb", "schiebe", "schieben", "umstellen",
                     "stelle", "stell", "markiere", "markieren", "ist", "sind"))
UNDO_CUES = ["ruckgangig", "undo", "zuruck nehmen", "zurucknehmen", "mach das zuruck", "letzte aktion", "ruckgangig machen",
             "nimm das zuruck", "vergiss das", "war falsch"]
NAV_TARGETS = {
    "dashboard": ["dashboard", "startseite", "start", "home", "ubersichtsseite", "cockpit"],
    "transport_list": ["tourenliste", "transportliste", "tourenubersicht", "transportubersicht", "touren liste"],
    "shipment_list": ["sendungsliste", "sendungsubersicht", "sendungen liste"],
    "order_list": ["auftragsliste", "auftragsubersicht", "auftrage liste"],
    "driver_list": ["fahrerliste", "fahrerubersicht", "fahrer liste"],
    "vehicle_list": ["fahrzeugliste", "fuhrpark", "fahrzeugubersicht", "flotte", "lkw liste"],
    "customer_list": ["kundenliste", "kundenubersicht", "kunden liste"],
    "planning_board": ["plantafel", "dispo-tafel", "dispotafel", "planungstafel", "planung", "disposition", "dispo",
                       "planboard", "plan tafel", "gantt"],
    "map": ["karte", "map", "kartenansicht", "landkarte"],
    "settings": ["einstellungen", "settings", "konfiguration", "optionen"],
    "back": ["zuruck", "back", "vorherige seite", "eine seite zuruck"],
}
NAV_F = {fold(w): t for t, ws in NAV_TARGETS.items() for w in ws}
NAV_VERBS = set(F("geh", "gehe", "gehen", "wechsel", "wechsle", "wechseln", "spring", "springe", "navigiere", "bring",
                  "zum", "zur", "nach"))

TASK_WORDS = {
    "photo": ["foto", "fotos", "bild", "bilder", "photo", "fotografieren", "fotografiert", "foto machen", "aufnahme"],
    "signature": ["unterschrift", "unterschreiben", "unterschrieben", "signatur", "unterzeichnen", "pod", "quittung", "abliefernachweis"],
    "scan_barcode": ["scannen", "scan", "barcode", "barcodes", "einscannen", "gescannt", "scanner"],
    "temperature_check": ["temperatur", "temperaturkontrolle", "temperatur prufen", "temperaturcheck", "temperaturmessung",
                          "temperatur messen", "temp"],
    "pallet_exchange": ["palettentausch", "paletten tauschen", "tausch paletten", "palettenaustausch", "lademitteltausch",
                        "paletten tausch"],
    "check_documents": ["dokumente", "papiere", "lieferschein", "lieferscheine", "frachtbrief", "cmr", "dokumentenprufung",
                        "papiere prufen", "dokumente prufen", "papiere checken", "dokumente checken"],
    "call_customer": ["anrufen", "kunde anrufen", "kunden anrufen", "avisieren", "avis", "telefonieren", "anruf"],
}
TASK_F = {fold(w): t for t, ws in TASK_WORDS.items() for w in ws}
ACTION_WORDS = {
    "arrival": ["angekommen", "ankunft", "eingetroffen", "ist da", "erreicht", "angelangt", "arrived", "vor ort"],
    "departure": ["abgefahren", "losgefahren", "abfahrt", "ist weg", "departed", "ist los", "weggefahren"],
    "loading_start": ["beladung startet", "beladung beginnt", "beladen begonnen", "fangt an zu beladen", "beladung begonnen", "ladebeginn", "beladen angefangen", "fangt an zu laden", "ladestart",
                      "beginnt mit beladen", "beladung gestartet", "mit dem beladen angefangen", "beladen hat begonnen"],
    "loading_end": ["beladen", "beladung beendet", "beladen fertig", "geladen", "beladung fertig", "ladeende", "fertig beladen", "beladung abgeschlossen",
                    "verladen", "aufgeladen", "ladung fertig"],
    "unloading_start": ["entladen hat begonnen", "entladung startet", "entladung beginnt", "entladen begonnen", "entladung begonnen", "entladebeginn", "entladen angefangen", "beginnt mit entladen",
                        "entladung gestartet", "mit dem entladen angefangen", "mit entladen angefangen"],
    "unloading_end": ["entladen", "entladung beendet", "entladen fertig", "abgeladen", "entladung fertig", "entladeende", "fertig entladen",
                      "entladung abgeschlossen", "ausgeladen"],
}
ACTION_F = {fold(w): a for a, ws in ACTION_WORDS.items() for w in ws}

QUESTION_PATTERNS = {  # folded phrases -> question type (matched as substrings of the folded utterance)
    "replacement": ["vertreten", "vertritt", "wer ersetzt", "ersetzen", "ausfall von", "wer fahrt fur ihn", "wer fahrt fur sie", "wer ubernimmt", "wer kann ubernehmen", "wer springt ein", "ersatz fur", "ersatzfahrer",
                    "wer fahrt fur", "wer kann fur", "vertretung fur", "wer vertritt", "wer kann einspringen",
                    "wer macht seine", "wer macht ihre", "wer fahrt statt", "ersatz", "wer kann seine", "wer kann ihre",
                    "wer ubernimmt seine", "wer ubernimmt ihre", "wer kann die touren", "springt ein"],
    "suggest_driver": ["fahrervorschlag", "eignet sich", "geeignet", "am besten geeignet", "wer kann", "welcher fahrer kann", "welcher fahrer passt", "wer passt", "wen kann ich",
                       "wen nehme ich", "wen soll ich", "welchen fahrer", "vorschlag fahrer", "fahrer vorschlagen",
                       "schlag mir einen fahrer", "schlag einen fahrer", "wer konnte", "wer hat zeit fur",
                       "wer ist frei fur", "wen kann ich nehmen"],
    "eta": ["wann kommt", "wann ist", "wann wird", "wo ist", "wo sind", "wo steht", "wo befindet", "ankunftszeit",
            "eta", "wann ankunft", "wann da", "wann trifft", "wie weit ist", "wann erreicht", "wann geliefert",
            "wann zugestellt", "wo bleibt", "wann kommen", "wie lange dauert", "noch rechtzeitig", "rechtzeitig an",
            "schon in"],
    "delay_reason": ["warum", "wieso", "weshalb", "grund fur", "was ist los mit", "woran liegt"],
    "workload": ["wie viel fahrt", "wieviel fahrt", "wie viel muss", "wieviel muss", "wie voll", "auslastung",
                 "wie viel hat", "wieviel hat", "wie voll ist", "wie ausgelastet", "arbeitsbelastung",
                 "wie viel zu tun", "wieviel zu tun", "wie viel ist", "wieviel ist", "zu tun hat"],
    "capacity": ["reichen die leute", "reicht das personal", "reichen die fahrer", "schaffen wir", "kapazitat", "kapazitaten", "haben wir noch platz", "noch platz", "packen wir",
                 "konnen wir noch", "reicht unsere", "reichen unsere", "genug fahrer", "genug lkw", "freie kapazitat"],
}

DRIVER_STATUS_SET = {  # for set_driver_status
    "sick": ["krank", "krankgemeldet", "krank gemeldet", "krankgeschrieben", "fallt aus", "ausgefallen", "krankheit",
             "arbeitsunfahig"],
    "vacation": ["urlaub", "im urlaub", "in urlaub", "urlaubt"],
    "off": ["frei", "dienstfrei", "ruhetag", "hat frei", "nicht da", "abwesend"],
    "available": ["wieder da", "zuruck", "wieder gesund", "gesund", "wieder verfugbar", "verfugbar", "einsatzbereit",
                  "wieder fit"],
}
DSS_F = {fold(w): s for s, ws in DRIVER_STATUS_SET.items() for w in ws}

NEG = set(F("nicht", "kein", "keine", "keinen", "keiner", "keines", "ohne", "ausser", "ausgenommen", "nie", "not",
            "exklusive", "exkl"))

FILLER = set(F(
    "is", "wat", "de", "nen", "nem", "ne", "hammer", "hamma", "dispo", "gehen", "geht", "gehn", "isn", "alla", "gell",
    "bitte", "mal", "mir", "mich", "uns", "alle", "alles", "allen", "die", "der", "das", "den", "dem", "des", "ein", "eine",
    "einen", "einem", "einer", "ich", "du", "wir", "ihr", "sie", "kannst", "konntest", "konnen", "kann", "konnte",
    "willst", "will", "mochte", "mocht", "wurde", "wurdest", "hatte", "ja", "ok", "okay", "hey", "hallo", "hi", "moin",
    "servus", "danke", "dank", "jetzt", "gerade", "grad", "eben", "schnell", "kurz", "nochmal", "nochmals",
    "doch", "so", "nun", "also", "halt", "einfach", "sofort", "gleich", "dann", "da", "hier", "dort", "es", "liste",
    "list", "ubersicht", "an", "aus", "von", "vom", "zur", "zum", "und", "oder", "auch", "sowie", "plus",
    "bzw", "?", "!", "noch", "gibt", "mit", "fur", "im", "in", "am", "um", "bei", "beim", "ist", "sind", "sein",
    "werden", "wird", "war", "waren", "hat", "haben", "habe", "hab", "soll", "sollen", "muss", "mussen", "darf",
    "welche", "welcher", "welches", "denn", "eigentlich", "aktuell", "momentan", "derzeit", "zurzeit",
    "gerne", "gern", "lieber", "vielleicht", "anzeigen", "zeigen", "zeig", "zeige", "liste", "auf", "nach",
    "mein", "meine", "meinen", "unsere", "unser", "unseren", "dieser", "diese", "diesen", "dieses", "jene",
    "sachen", "zeug", "eintrage", "eintrag", "datensatz", "datensatze", "ruhig", "alter", "digga", "chef", "info",
    "infos", "details", "liste", "bitteschon", "bittesehr", "nummer", "nr", "nr.", "no", "mehr", "zuerst", "oben", "gabs", "gibts", "gibt's", "gab", "zeigmir", "zeigmal", "herrn", "herr", "frau", "wieder", "ah", "ah", "ahm", "aeh", "aehm", "sag", "nee", "ne", "pls", "plz", "please", "rein", "kamen", "reinkamen", "reingekommen", "eigentlich", "wohl", "insgesamt", "gesamt", "total", "derzeit",
))
