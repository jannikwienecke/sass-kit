# ---------- Category 4: traps ----------
X = "trap"
# negation
add("zeig alle Touren außer den stornierten", P(view("transport", F("status", "ne", "cancelled"))), [X, "negation"],
    acc=[view("transport", F("status", "not_in", ["cancelled"]))])
add("Sendungen ohne Gefahrgut morgen", P(view("shipment", eq("adr", False), eq("pickup_date", TOM))), [X, "negation"],
    acc=[view("shipment", F("adr", "ne", True), eq("pickup_date", TOM))])
add("zeig die Fahrer, die keinen ADR-Schein haben", P(view("driver", eq("adr_cert", False))), [X, "negation"],
    acc=[view("driver", F("adr_cert", "ne", True))])
add("alle Touren heute, aber nicht nach Hamburg", P(view("transport", eq("date", TODAY), F("destination", "ne", "Hamburg"))),
    [X, "negation", "place"], acc=[view("transport", eq("date", TODAY), F("destination", "not_in", ["Hamburg"]))])
add("Touren, die nicht Becker fährt", P(view("transport", F("driver", "ne", "D-101"))), [X, "negation", "name"])
add("Fahrzeuge, die nicht ADR-tauglich sind", P(view("vehicle", eq("adr_approved", False))), [X, "negation"],
    acc=[view("vehicle", F("adr_approved", "ne", True))])
add("Aufträge, die weder storniert noch erledigt sind", P(view("order", F("status", "not_in", ["cancelled", "done"]))),
    [X, "negation"], acc=[view("order", F("status", "in", ["new", "confirmed", "in_progress"]))])
add("Sendungen von morgen, die keine Kühlung brauchen", P(view("shipment", eq("pickup_date", TOM), eq("reefer", False))),
    [X, "negation"], acc=[view("shipment", eq("pickup_date", TOM), F("reefer", "ne", True))])
add("Touren ohne Fahrzeug", P(view("transport", F("vehicle", "is_null"))), [X, "negation"])
add("Touren mit Fahrer, aber noch ohne LKW", P(view("transport", F("driver", "not_null"), F("vehicle", "is_null"))), [X, "negation"])
add("Sendungen, die noch auf keiner Tour sind", P(view("shipment", F("transport", "is_null"))), [X, "negation"])
add("Fahrer, die nicht in Bremen stationiert sind", P(view("driver", F("home_base", "ne", "Bremen"))), [X, "negation"],
    acc=[view("driver", F("home_base", "not_in", ["Bremen"]))])
# near-miss words
add("öffne die 10012", P(open_("transport", T(10012))), [X, "near_miss", "open_vs_offen"])
add("offene Touren nächste Woche", P(view("transport", eq("status", "draft"), bw("date", d(21), d(27)))), [X, "near_miss", "open_vs_offen"])
add("wie viele Touren sind noch offen?", P(count("transport", eq("status", "draft"))), [X, "near_miss", "open_vs_offen"])
add("die offenen Aufträge bitte", P(view("order", F("status", "in", ["new", "confirmed", "in_progress"]))),
    [X, "near_miss", "open_vs_offen"], acc=[view("order", F("status", "not_in", ["done", "cancelled"]))])
add("Fahrer für die 10034?", P(q("suggest_driver", transport=T(10034))), [X, "near_miss", "fahrer_vs_fahren"])
add("welche Fahrer fahren morgen?", P(view("transport", eq("date", TOM))), [X, "near_miss", "fahrer_vs_fahren"])
add("zeig die Stopps der 10012", P(view("stop", eq("transport", T(10012)))), [X, "near_miss", "stopp"])
add("stopp, das war falsch, mach rückgängig", P(UNDO), [X, "near_miss", "stopp"])
add("Halt in Mainz bei der 10012: Foto machen", P(task(T(10012), seq(T(10012), "Mainz"), "photo")), [X, "near_miss", "stopp"])
add("storniere die 10019", P(cancel("transport", T(10019))), [X, "near_miss", "stopp"])
add("welche Aufträge sind schon zu?", P(view("order", eq("status", "done"))), [X, "near_miss", "zu_closed"],
    acc=[view("order", F("status", "in", ["done", "cancelled"]))])
add("Touren zu Lidl diese Woche", P(view("transport", eq("shipment.customer", "K-2004"), bw("date", d(14), d(20)))),
    [X, "near_miss", "zu_to"])
add("Sendungen, die unterwegs sind", P(view("shipment", eq("status", "in_transit"))), [X, "near_miss", "status_by_entity"])
add("laufende Aufträge", P(view("order", eq("status", "in_progress"))), [X, "near_miss", "status_by_entity"])
add("welche Fahrer sind unterwegs?", P(view("driver", eq("status", "on_tour"))), [X, "near_miss", "status_by_entity"])
add("Sendungen, die morgen ankommen", P(view("shipment", eq("delivery_date", TOM))), [X, "date_field"])
add("Sendungen von morgen", P(view("shipment", eq("pickup_date", TOM))), [X, "date_field"])
add("geh zurück", P(nav("back")), [X, "navigate"])
add("zurück zur Startseite", P(nav("dashboard")), [X, "navigate", "near_miss"])
# two entities in one sentence
add("Sendungen der Touren von Becker", P(view("shipment", eq("transport.driver", "D-101"))), [X, "two_entities", "name_customer_homonym"])
add("Touren mit Sendungen von Becker Getränke", P(view("transport", eq("shipment.customer", "K-2024"))), [X, "two_entities"])
add("Touren für Becker", C(view("transport", eq("driver", "D-101")), view("transport", eq("shipment.customer", "K-2024"))),
    [X, "name_customer_homonym", "clarify"])
add("Aufträge von Becker", P(view("order", eq("customer", "K-2024"))), [X, "name_customer_homonym"])
add("zeig die Aufträge von Schmidt", P(view("order", eq("customer", "K-2022"))), [X, "name_customer_homonym"])
add("Sendungen von Müller", C(view("shipment", eq("customer", "K-2005")), view("shipment", eq("transport.driver", "D-105")),
                              view("shipment", eq("transport.driver", "D-106"))), [X, "name_customer_homonym", "clarify"])
add("Touren von Fischer", P(view("transport", eq("driver", "D-110"))), [X, "name_customer_homonym"])
add("Lieferungen an Fischer Elektro", P(view("shipment", eq("customer", "K-2025"))), [X, "name_customer_homonym"])
add("Bauer-Sendungen nächste Woche", C(view("shipment", eq("customer", "K-2026"), bw("pickup_date", d(21), d(27))),
                                      view("shipment", eq("transport.driver", "D-116"), bw("pickup_date", d(21), d(27)))),
    [X, "name_customer_homonym", "clarify"])
add("zeig mir Neumann", C(open_("driver", "D-121"), open_("customer", "K-2029")), [X, "name_customer_homonym", "clarify"])
add("zeig mir den Fahrer Neumann", P(open_("driver", "D-121")), [X, "name_customer_homonym"])
add("Touren mit Fahrern aus Bremen", P(view("transport", eq("driver.home_base", "Bremen"))), [X, "two_entities", "place"])
add("Touren mit CE-Fahrern und ADR-Ladung", P(view("transport", eq("driver.license_class", "CE"), eq("shipment.adr", True))),
    [X, "two_entities"])
add("Touren, die mit einem Kühlfahrzeug fahren", P(view("transport", eq("vehicle.vehicle_type", "reefer"))), [X, "two_entities"])
add("Sendungen auf Touren, die gerade laufen", P(view("shipment", eq("transport.status", "running"))), [X, "two_entities"])
# name homonyms with common words
add("wie lange dauert die 10053 noch?", P(q("eta", transport=T(10053))), [X, "name_homonym"])
add("zeig die Touren von Lange", P(view("transport", eq("driver", "D-132"))), [X, "name_homonym"])
add("Touren, die länger als 600 km sind", P(view("transport", F("distance_km", "gt", 600))), [X, "comparison", "name_homonym"])
add("der kleine Transporter HB-VQ 877 muss in die Werkstatt", P(update("vehicle", "V-322", status="maintenance")),
    [X, "name_homonym", "plate"])
add("was fährt Klein nächste Woche?", P(view("transport", eq("driver", "D-118"), bw("date", d(21), d(27)))), [X, "name_homonym"],
    acc=[q("workload", driver="D-118", date=NEXTW)])
add("kleine Sendungen unter einer Tonne", P(view("shipment", F("weight_kg", "lt", 1000))), [X, "name_homonym", "comparison"])
add("Braun ist wieder gesund", P(status("D-129", "available", TODAY)), [X, "name_homonym"])
add("Koch hat am Wochenende frei", P(status("D-115", "off", d(19), d(20))), [X, "name_homonym", "date_range"])
add("öffne Fahrer Wolf", P(open_("driver", "D-119")), [X, "name_homonym"])
add("König fährt die 10055", P(assign(T(10055), "D-138")), [X, "name_homonym"])
add("Weber ist morgen und übermorgen krank", P(status("D-111", "sick", TOM, UEB)), [X, "name_homonym", "date_range"])
add("Richter soll die 10037 nehmen", P(assign(T(10037), "D-117")), [X, "name_homonym"])
add("der Walter soll die 10078 fahren", P(assign(T(10078), "D-139")), [X, "name_homonym"])
add("Bauer ist ab morgen krank", P(status("D-116", "sick", TOM)), [X, "name_customer_homonym"])
add("alle Fahrer außer Müller", P(view("driver", F("last_name", "ne", "Müller"))), [X, "negation", "name"],
    acc=[view("driver", F("id", "not_in", ["D-105", "D-106"]))])
# numbers that are not ids, comparisons
add("Sendungen mit mehr als 25 Paletten", P(view("shipment", F("pallets", "gt", 25))), [X, "number_not_id", "comparison"])
add("Sendungen mit mindestens 20 Tonnen", P(view("shipment", F("weight_kg", "gte", 20000))), [X, "number_not_id", "comparison"])
add("Aufträge zwischen 2000 und 4000 Euro", P(view("order", F("value_eur", "between", {"from": 2000, "to": 4000}))),
    [X, "number_not_id", "range"], acc=[view("order", F("value_eur", "gte", 2000), F("value_eur", "lte", 4000))])
add("die 5 größten Aufträge", P(view("order", sort=[("value_eur", "desc")], limit=5)), [X, "number_not_id", "sort"])
add("die drei längsten Touren diese Woche", P(view("transport", bw("date", d(14), d(20)), sort=[("distance_km", "desc")], limit=3)),
    [X, "number_not_id", "sort"])
add("Sendungen mit genau 12 Paletten", P(view("shipment", eq("pallets", 12))), [X, "number_not_id"])
add("wie viele Sendungen mit mehr als 10 Paletten gehen morgen raus?",
    P(count("shipment", F("pallets", "gt", 10), eq("pickup_date", TOM))), [X, "number_not_id", "comparison"])
add("Aufträge unter 1000 Euro", P(view("order", F("value_eur", "lt", 1000))), [X, "number_not_id", "comparison"])
add("die neuesten Sendungen", P(view("shipment", sort=[("pickup_date", "desc")])), [X, "sort"])
add("die zehn ältesten Aufträge", P(view("order", sort=[("order_date", "asc")], limit=10)), [X, "sort", "number_not_id"])
# dates
add("Touren am 17.", P(view("transport", eq("date", d(17)))), [X, "day_of_month"])
add("Sendungen, die bis zum 18. zugestellt werden müssen", P(view("shipment", bw("delivery_date", d(14), d(18)))),
    [X, "bis_range", "date_field"], acc=[view("shipment", F("delivery_date", "lte", d(18)))])
add("Touren vom 21. bis 23.", P(view("transport", bw("date", d(21), d(23)))), [X, "bis_range"])
add("Touren nach dem 20.", P(view("transport", F("date", "gt", d(20)))), [X, "comparison", "near_miss"])
add("Aufträge seit Montag", P(view("order", bw("order_date", d(14), d(14)))), [X, "date"],
    acc=[view("order", eq("order_date", TODAY))])
add("Touren bis Ende der Woche", C(view("transport", bw("date", d(14), d(18))), view("transport", bw("date", d(14), d(20)))),
    [X, "bis_range", "clarify"])
add("Touren für nächsten Freitag", C(view("transport", eq("date", d(18))), view("transport", eq("date", d(25)))),
    [X, "weekday", "clarify"])
add("Touren nächste Woche Mittwoch", P(view("transport", eq("date", d(23)))), [X, "weekday"])
add("was fahren wir am Montag?", P(view("transport", eq("date", TODAY))), [X, "weekday"])
add("Touren letzten Freitag", P(view("transport", eq("date", d(11)))), [X, "weekday"])
add("Touren in KW 52", P(view("transport", bw("date", d(21), d(27)))), [X, "date"])
add("am Wochenende Touren ohne Fahrer?", P(view("transport", bw("date", d(19), d(20)), F("driver", "is_null"))), [X, "date", "negation"])
add("fertige Touren von gestern", P(view("transport", eq("status", "completed"), eq("date", GEST))), [X, "date"])
add("gelieferte Sendungen letzte Woche", P(view("shipment", eq("status", "delivered"), bw("delivery_date", d(7), d(13)))),
    [X, "date_field"])
add("Fahrer, deren Führerschein im Januar abläuft", P(view("driver", bw("license_expiry", "2027-01-01", "2027-01-31"))), [X, "date"])
add("Fahrzeuge, die vor Jahresende noch zum Service müssen", P(view("vehicle", bw("next_service", d(14), d(31)))), [X, "date"],
    acc=[view("vehicle", F("next_service", "lte", d(31)))])
# places
add("Fahrer aus Hannover mit Klasse C", P(view("driver", eq("home_base", "Hannover"), eq("license_class", "C"))), [X, "place"])
add("Touren aus Hannover", P(view("transport", eq("origin", "Hannover"))), [X, "place"])
add("Touren über Hannover", P(view("transport", eq("stop_place", "Hannover"))), [X, "place"])
add("Sendungen nach HH", P(view("shipment", eq("destination", "Hamburg"))), [X, "place", "plate_code"])
add("Touren ab M", P(view("transport", eq("origin", "München"))), [X, "place", "plate_code"])
add("Touren nach Frankfurt", C(view("transport", eq("destination", "Frankfurt am Main")), view("transport", eq("destination", "Frankfurt (Oder)"))),
    [X, "place_ambiguous", "clarify"])
add("Touren ab Neustadt", C(view("transport", eq("origin", "Neustadt an der Weinstraße")), view("transport", eq("origin", "Neustadt bei Coburg"))),
    [X, "place_ambiguous", "clarify"])
add("Sendungen nach Halle", P(view("shipment", eq("destination", "Halle (Saale)"))), [X, "place"])
add("Touren nach Freiburg diese Woche", P(view("transport", eq("destination", "Freiburg im Breisgau"), bw("date", d(14), d(20)))), [X, "place"])
add("alle Kunden aus Hamburg", P(view("customer", eq("city", "Hamburg"))), [X, "place"])
add("wie viele Touren gehen nicht über Köln?", P(count("transport", F("stop_place", "ne", "Köln"))), [X, "negation", "place"],
    acc=[count("transport", F("stop_place", "not_in", ["Köln"]))])
# extra clauses (expressible)
add("zeig die Touren von morgen, ich muss gleich noch telefonieren", P(view("transport", eq("date", TOM))), [X, "extra_clause"])
add("wie viele Sendungen hat REWE diese Woche, der Kunde fragt nämlich", P(count("shipment", eq("customer", "K-2001"), bw("pickup_date", d(14), d(20)))),
    [X, "extra_clause"])
# out of scope
add("wie wird das Wetter morgen in Hamburg?", OOS, [X, "out_of_scope", "place"])
add("schick Becker eine SMS, dass sie später losfahren soll", OOS, [X, "out_of_scope", "name"])
add("schreib die Rechnung für Auftrag 40013", OOS, [X, "out_of_scope"])
add("was kostet der Diesel gerade?", OOS, [X, "out_of_scope"])
add("exportier die Touren von heute als Excel", OOS, [X, "out_of_scope"])
add("druck den Lieferschein für die 500062", OOS, [X, "out_of_scope"])
add("wie viele Stunden Lenkzeit hat Becker heute noch?", OOS, [X, "out_of_scope"])
add("was kostet die Maut für die 10015?", OOS, [X, "out_of_scope"])
add("erinner mich morgen früh an die 10012", OOS, [X, "out_of_scope"])
add("wie spät ist es?", OOS, [X, "out_of_scope", "near_miss"])
add("übersetz mir 'Rampe 4' ins Polnische für Nowak", OOS, [X, "out_of_scope", "name"])
add("erzähl mal einen Witz", OOS, [X, "out_of_scope"])
add("bestell bei der Werkstatt einen Termin für den H-HW 359", OOS, [X, "out_of_scope", "plate"])
add("buch Nowak ein Hotel in Lingen für die Nacht", OOS, [X, "out_of_scope", "place", "name"])
