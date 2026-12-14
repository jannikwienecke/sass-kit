# ---------- Category 2: writes / workflows phrased indirectly ----------
W = "write"
add("statt Herrmann soll Becker die 10013 fahren", P(assign(T(10013), "D-101")), [W, "change_driver"])
add("Becker übernimmt morgen die Tour von Richter", P(assign(T(10033), "D-101")), [W, "change_driver", "resolve_by_driver"])
add("Becker übernimmt die Tour von Klein", C(assign(T(10020), "D-101"), assign(T(10060), "D-101")),
    [W, "change_driver", "clarify", "name_homonym"])
add("Kaya übernimmt Frankes Tour am Donnerstag", P(assign(T(10014), "D-123")), [W, "change_driver", "resolve_by_driver", "weekday"])
add("Wagner soll am Mittwoch die Tour von Petrov machen", P(assign(T(10076), "D-112")), [W, "change_driver", "resolve_by_driver"])
add("Schneiders Freitagstour geht an Zimmermann", P(assign(T(10057), "D-128")), [W, "change_driver", "resolve_by_driver"])
add("tausch mal: Krüger fährt die 10041 statt Becker", P(assign(T(10041), "D-130")), [W, "change_driver"])
add("nimm Hartmann von der 10011 runter", P(unassign(T(10011))), [W, "unassign_driver"])
add("das Fahrzeug von der 10032 wieder freigeben", P(unassignv(T(10032))), [W, "unassign_vehicle"])
add("die 10019 mit dem Kühler HB-AH 1062", P(assignv(T(10019), "V-327")), [W, "assign_vehicle", "plate"])
add("für die 10034 nehmen wir den DO-DK 211", P(assignv(T(10034), "V-304")), [W, "assign_vehicle", "plate"])
add("in Leipzig soll bei der 10054 unterschrieben werden", P(task(T(10054), seq(T(10054), "Leipzig"), "signature")),
    [W, "add_task", "stop_by_place"])
add("bei der 10012 in Lübeck bitte Barcode scannen lassen", P(task(T(10012), seq(T(10012), "Lübeck"), "scan_barcode")),
    [W, "add_task", "stop_by_place"])
add("Tour 10021: in Erfurt muss die Temperatur geprüft werden", P(task(T(10021), seq(T(10021), "Erfurt"), "temperature_check")),
    [W, "add_task", "stop_by_place"])
add("bei der 10021 in Neustadt ein Foto machen lassen",
    C(task(T(10021), seq(T(10021), "Neustadt an der Weinstraße"), "photo"), task(T(10021), seq(T(10021), "Neustadt bei Coburg"), "photo")),
    [W, "add_task", "stop_by_place", "clarify", "place_ambiguous"])
add("bei der 10036 in Freiburg die Papiere checken",
    C(task(T(10036), 2, "check_documents"), task(T(10036), 5, "check_documents")), [W, "add_task", "stop_by_place", "clarify"])
add("bei der 10036 in Magdeburg die Papiere checken", P(task(T(10036), seq(T(10036), "Magdeburg"), "check_documents")),
    [W, "add_task", "stop_by_place"])
add("Foto bei der Entladung in Düsseldorf, Tour 10015", P(task(T(10015), seq(T(10015), "Düsseldorf"), "photo")),
    [W, "add_task", "stop_by_place"])
add("bei der 10075 in Rheine brauchen wir kein Foto mehr", P(task(T(10075), seq(T(10075), "Rheine"), "photo", remove=True)),
    [W, "remove_task", "stop_by_place", "negation"])
add("Tour 10053 hat Dortmund gerade verlassen", P(action(T(10053), seq(T(10053), "Dortmund"), "departure")),
    [W, "record_action", "stop_by_place"])
add("die 10053 ist in Ludwigshafen, die fangen jetzt mit dem Entladen an",
    P(action(T(10053), seq(T(10053), "Ludwigshafen am Rhein"), "unloading_start")), [W, "record_action", "stop_by_place"])
add("10011 in Jena fertig entladen", P(action(T(10011), seq(T(10011), "Jena"), "unloading_end")), [W, "record_action", "casual"])
add("Hartmann ist in Halle losgefahren", P(action(T(10011), seq(T(10011), "Halle (Saale)"), "departure")),
    [W, "record_action", "resolve_by_driver"])
add("Herrmann ist in Saarbrücken angekommen", P(action(T(10053), seq(T(10053), "Saarbrücken"), "arrival")),
    [W, "record_action", "resolve_by_driver"])
add("Abfahrt in Bonn für die Tour von Schäfer melden", P(action(T(10032), seq(T(10032), "Bonn"), "departure")),
    [W, "record_action", "resolve_by_driver"])
add("Maier ist ab morgen bis Freitag im Urlaub", P(status("D-102", "vacation", TOM, d(18))), [W, "set_driver_status", "date_range"])
add("Lange ist ab nächstem Montag wieder einsatzbereit", P(status("D-132", "available", d(21))),
    [W, "set_driver_status", "name_homonym"])
add("Wolf hat vom 21. bis 23. frei", P(status("D-119", "off", d(21), d(23))), [W, "set_driver_status", "date_range", "name_homonym"])
add("Koch ist die ganze nächste Woche krankgeschrieben", P(status("D-115", "sick", d(21), d(27))),
    [W, "set_driver_status", "date_range", "name_homonym"])
add("Krüger ist heute krank", P(status("D-130", "sick", TODAY, TODAY)), [W, "set_driver_status"],
    acc=[status("D-130", "sick", TODAY)])
add("Yılmaz ist wieder gesund", P(status("D-122", "available", TODAY)), [W, "set_driver_status"])
add("Braun bis einschließlich Mittwoch krank melden", P(status("D-129", "sick", TODAY, UEB)),
    [W, "set_driver_status", "date_range", "name_homonym"])
add("setz Klaus Müller ab übermorgen auf Urlaub", P(status("D-105", "vacation", UEB)), [W, "set_driver_status"])
add("Müller ist krank", C(status("D-105", "sick", TODAY), status("D-106", "sick", TODAY)), [W, "set_driver_status", "clarify", "name"])
add("verschieb die 10019 um zwei Tage nach hinten", P(update("transport", T(10019), date=d(24))), [W, "reschedule", "relative_date"])
add("die 10034 einen Tag vorziehen", P(update("transport", T(10034), date=TOM)), [W, "reschedule", "relative_date"])
add("die 10037 auf nächsten Dienstag legen", P(update("transport", T(10037), date=d(22))), [W, "reschedule", "weekday"])
add("10056 auf den 21.", P(update("transport", T(10056), date=d(21))), [W, "reschedule", "day_of_month", "casual"])
add("Sendung 500067 soll erst am Freitag zugestellt werden", P(update("shipment", S(500067), delivery_date=d(18))),
    [W, "update", "delivery_date"])
add("die Abholung der 500109 auf morgen vorziehen", P(update("shipment", S(500109), pickup_date=TOM)), [W, "update", "pickup_date"])
add("Auftrag 40019 ist jetzt bestätigt", P(update("order", A(40019), status="confirmed")), [W, "update", "status"])
add("HH-KH 470 ist aus der Werkstatt zurück", P(update("vehicle", "V-311", status="available")), [W, "update", "plate"])
add("der H-CH 174 muss in die Werkstatt", P(update("vehicle", "V-303", status="maintenance")), [W, "update", "plate"])
add("Beckers neue Handynummer ist 0151 2345678", P(update("driver", "D-101", phone="0151 2345678")), [W, "update", "number_not_id"],
    acc=[update("driver", "D-101", phone="+49 151 2345678")])
add("storniere die Tour nach Augsburg am Mittwoch", P(cancel("transport", T(10034))), [W, "cancel", "resolve_by_place"])
add("storniere die Tour nach Augsburg", C(cancel("transport", T(10034)), cancel("transport", T(10079)), cancel("transport", T(10019))),
    [W, "cancel", "clarify", "resolve_by_place"])
add("lösch die Haribo-Sendung von morgen", P(delete("shipment", S(500023))), [W, "delete", "resolve_by_customer"])
add("neue Tour morgen von Hamburg nach Berlin", P(create("transport", date=TOM, origin="Hamburg", destination="Berlin")), [W, "create"])
add("leg eine Sendung für Bahlsen an, 12 Paletten, Abholung Freitag",
    P(create("shipment", customer="K-2018", pallets=12, pickup_date=d(18))), [W, "create", "number_not_id"])
add("neuen Fahrer anlegen: Jan Peters, Klasse CE", P(create("driver", first_name="Jan", last_name="Peters", license_class="CE")),
    [W, "create"])
add("neuer Kunde: Schulz Transporte aus Bremen", P(create("customer", name="Schulz Transporte", city="Bremen")), [W, "create"])
add("gib Bauer die 10055", P(assign(T(10055), "D-116")), [W, "assign_driver", "name_customer_homonym"])
add("die 10078 soll Fischer fahren", P(assign(T(10078), "D-110")), [W, "assign_driver", "name_customer_homonym"])
add("die Tour für Fischer Elektro am Freitag soll Fischer fahren", P(assign(T(10015), "D-110")),
    [W, "assign_driver", "name_customer_homonym", "resolve_by_customer"])
add("Zimmermann übernimmt die Zimmermann-Holz-Tour am 21.", P(assign(T(10060), "D-128")),
    [W, "assign_driver", "name_customer_homonym", "resolve_by_customer"])
add("Neumann soll am Sonntag die Tour für Neumann Papier fahren", P(assign(T(10059), "D-121")),
    [W, "assign_driver", "name_customer_homonym", "resolve_by_customer"])
add("für die 10061 den Sattelzug L-EN 248", P(assignv(T(10061), "V-305")), [W, "assign_vehicle", "plate"])
add("bei der 10041 den LKW tauschen, statt HH-UN 840 den HH-PW 655", P(assignv(T(10041), "V-316")),
    [W, "assign_vehicle", "change_vehicle"])
add("DO-IB 396 auf die 10056 setzen, da ist Gefahrgut drauf", P(assignv(T(10056), "V-309")), [W, "assign_vehicle", "extra_clause"])
add("Sendung 500111 ist zugestellt", P(update("shipment", S(500111), status="delivered")), [W, "update", "status"])
add("gib die 10012 dem Meyer", C(assign(T(10012), "D-102"), assign(T(10012), "D-103"), assign(T(10012), "D-104")),
    [W, "assign_driver", "clarify", "name_spelling"])
add("Mayer fährt die 10055", P(assign(T(10055), "D-104")), [W, "assign_driver", "name_spelling"])
add("schmid hat morgen frei", C(status("D-107", "off", TOM, TOM), status("D-108", "off", TOM, TOM)),
    [W, "set_driver_status", "clarify", "name_spelling", "casual"],
    acc=[])
add("verschieb die Tour von Klein auf Freitag", C(update("transport", T(10020), date=d(18)), update("transport", T(10060), date=d(18))),
    [W, "reschedule", "clarify", "name_homonym"])
add("storniere die Tour von Neumann", C(cancel("transport", T(10061)), cancel("transport", T(10021))), [W, "cancel", "clarify"])
add("an der zweiten Entladestelle der 10012 soll unterschrieben werden", P(task(T(10012), 4, "signature")),
    [W, "add_task", "ordinal", "stop_type"])
add("bei der 10057 am ersten Halt Paletten tauschen", P(task(T(10057), 1, "pallet_exchange")), [W, "add_task", "ordinal", "near_miss"])
add("storniere die 10037, der Kunde hat abgesagt", P(cancel("transport", T(10037))), [W, "cancel", "extra_clause"])
add("gib die 10055 dem König, der kennt die Strecke", P(assign(T(10055), "D-138")), [W, "assign_driver", "extra_clause", "name_homonym"])
add("Kowalski bis zum 3. Januar als Urlaub eintragen", P(status("D-125", "vacation", TODAY, "2027-01-03")),
    [W, "set_driver_status", "date_range"])
add("für Hornbach einen neuen Auftrag über 2500 Euro", P(create("order", customer="K-2013", value_eur=2500)), [W, "create", "number_not_id"])
add("Petrov hat morgen frei", P(status("D-126", "off", TOM, TOM)), [W, "set_driver_status", "near_miss"],
    acc=[status("D-126", "off", TOM)])
add("Tour 10033 ist in Karlsruhe angekommen",
    C(action(T(10033), 1, "arrival"), action(T(10033), 6, "arrival")), [W, "record_action", "stop_by_place", "clarify"])
add("verschieb die Tour von Schneider auf nächsten Montag",
    C(update("transport", T(10057), date=d(21)), update("transport", T(10017), date=d(21))), [W, "reschedule", "clarify"])
