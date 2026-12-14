# ---------- Category 1: multi-turn context ----------
M = "multi_turn"
pv = view("transport", bw("date", d(14), d(20)))
add("nur die von morgen", P(view("transport", eq("date", TOM))), [M, "followup_filter", "date"],
    screen="transport_list", prev=[("zeig mir alle Touren diese Woche", pv)],
    acc=[view("transport", bw("date", d(14), d(20)), eq("date", TOM))])

pv = view("transport", eq("destination", "Hamburg"), eq("date", TOM))
add("und nach Bremen?", P(view("transport", eq("destination", "Bremen"), eq("date", TOM))), [M, "followup_replace", "place"],
    screen="transport_list", prev=[("welche Touren gehen morgen nach Hamburg", pv)])

pv = view("shipment", bw("pickup_date", d(14), d(20)))
add("ohne die stornierten", P(view("shipment", bw("pickup_date", d(14), d(20)), F("status", "ne", "cancelled"))),
    [M, "followup_filter", "negation"], screen="shipment_list", prev=[("Sendungen diese Woche", pv)],
    acc=[view("shipment", bw("pickup_date", d(14), d(20)), F("status", "not_in", ["cancelled"]))])

pv = view("order", eq("customer", "K-2001"))
add("sortier die mal nach Datum", P(view("order", eq("customer", "K-2001"), sort=[("order_date", "asc")])),
    [M, "followup_sort"], screen="order_list", prev=[("alle Aufträge von REWE", pv)])

pv = view("driver", eq("status", "available"))
add("wie viele sind das?", P(count("driver", eq("status", "available"))), [M, "followup_count"],
    screen="driver_list", prev=[("welche Fahrer sind verfügbar", pv)])

add("gib die dem Becker", P(assign(T(10012), "D-101")), [M, "reference", "assign_driver"],
    screen="transport_detail", sel=T(10012), prev=[("öffne Tour 10012", open_("transport", T(10012)))])

add("verschieb sie auf Mittwoch", P(update("transport", T(10019), date=UEB)), [M, "reference", "reschedule", "weekday"],
    screen="transport_detail", sel=T(10019), prev=[("zeig mir die 10019", open_("transport", T(10019)))])

add("der zweite Stopp soll ein Foto machen", P(task(T(10012), 2, "photo")), [M, "reference", "add_task"],
    screen="transport_detail", sel=T(10012))

add("storniere den", P(cancel("order", A(40010))), [M, "reference", "cancel"],
    screen="order_detail", sel=A(40010), prev=[("öffne Auftrag 40010", open_("order", A(40010)))])

add("und wann kommt die an?", P(q("eta", shipment=S(500022))), [M, "reference", "question", "eta"],
    screen="shipment_detail", sel=S(500022), prev=[("zeig Sendung 500022", open_("shipment", S(500022)))])

pv = status("D-105", "sick", TODAY)
add("nicht Müller Klaus, Sabine", P(status("D-106", "sick", TODAY)), [M, "correction", "set_driver_status", "name"],
    prev=[("Klaus Müller ist ab heute krank", pv)])

pv = view("transport", eq("status", "running"))
add("welche Fahrer haben eigentlich einen ADR-Schein?", P(view("driver", eq("adr_cert", True))), [M, "topic_switch"],
    screen="transport_list", prev=[("laufende Touren", pv)])

pv = view("transport", eq("date", TODAY))
add("und welche davon sind verspätet?", P(view("transport", eq("date", TODAY), eq("delayed", True))), [M, "followup_filter"],
    screen="transport_list", prev=[("was fahren wir heute", pv)])

pv = view("transport", eq("driver", "D-101"))
add("und von Bauer?", P(view("transport", eq("driver", "D-116"))), [M, "followup_replace", "name_customer_homonym"],
    screen="transport_list", prev=[("zeig mir die Touren von Becker", pv)])

pv = view("shipment", eq("customer", "K-2001"))
add("und für Becker?", P(view("shipment", eq("customer", "K-2024"))), [M, "followup_replace", "name_customer_homonym"],
    screen="shipment_list", prev=[("alle Sendungen für REWE", pv)])

pv = count("transport", eq("date", TOM), eq("status", "draft"))
add("zeig sie mir", P(view("transport", eq("date", TOM), eq("status", "draft"))), [M, "count_to_view"],
    prev=[("wie viele offene Touren haben wir morgen?", pv)])

pv = view("transport", eq("status", "draft"))
add("nur die ersten drei", P(view("transport", eq("status", "draft"), limit=3)), [M, "followup_limit", "number_not_id"],
    screen="transport_list", prev=[("ungeplante Touren", pv)],
    acc=[view("transport", eq("status", "draft"), sort=[("date", "asc")], limit=3)])

pv = view("transport", bw("date", d(14), d(20)))
add("nach Datum absteigend bitte", P(view("transport", bw("date", d(14), d(20)), sort=[("date", "desc")])), [M, "followup_sort"],
    screen="transport_list", prev=[("Touren diese Woche", pv)])

pv = view("order", eq("status", "confirmed"))
add("welche davon liegen über 5000 Euro?", P(view("order", eq("status", "confirmed"), F("value_eur", "gt", 5000))),
    [M, "followup_filter", "comparison", "number_not_id"], screen="order_list", prev=[("bestätigte Aufträge", pv)])

add("warum ist die so spät dran?", P(q("delay_reason", transport=T(10053))), [M, "reference", "question"],
    screen="transport_detail", sel=T(10053), prev=[("öffne T-10053", open_("transport", T(10053)))])

add("wer übernimmt morgen für ihn?", P(q("replacement", driver="D-122", date=TOM)), [M, "reference", "question", "replacement"],
    screen="driver_detail", sel="D-122")

add("wie viel hat sie nächste Woche zu tun?", P(q("workload", driver="D-101", date=NEXTW)), [M, "reference", "question", "workload"],
    screen="driver_detail", sel="D-101", prev=[("öffne Anna Becker", open_("driver", "D-101"))])

pv = view("vehicle", eq("status", "available"))
add("nur Kühler", P(view("vehicle", eq("status", "available"), eq("vehicle_type", "reefer"))), [M, "followup_filter"],
    screen="vehicle_list", prev=[("freie Fahrzeuge", pv)])

pv1 = view("vehicle", eq("status", "available"))
pv2 = view("vehicle", eq("status", "available"), eq("vehicle_type", "reefer"))
add("und welche Kühler stehen in der Werkstatt?", P(view("vehicle", eq("status", "maintenance"), eq("vehicle_type", "reefer"))),
    [M, "followup_replace", "status"], screen="vehicle_list", prev=[("freie Fahrzeuge", pv1), ("nur Kühler", pv2)])

pv1 = view("shipment", eq("delivery_date", TOM))
pv2 = view("shipment", eq("delivery_date", TOM), eq("adr", True))
add("wie viele?", P(count("shipment", eq("delivery_date", TOM), eq("adr", True))), [M, "followup_count", "two_prev"],
    screen="shipment_list", prev=[("was wird morgen zugestellt", pv1), ("nur Gefahrgut", pv2)])

pv = view("transport", eq("destination", "München"))
add("ach nein, ich meinte von München", P(view("transport", eq("origin", "München"))), [M, "correction", "place"],
    screen="transport_list", prev=[("Touren nach München", pv)])

pv = view("transport", eq("stop_place", "Leipzig"), bw("date", d(14), d(20)))
add("und über Dresden?", P(view("transport", eq("stop_place", "Dresden"), bw("date", d(14), d(20)))), [M, "followup_replace", "place"],
    screen="transport_list", prev=[("welche Touren laufen diese Woche über Leipzig", pv)])

pv = view("shipment", eq("transport", T(10054)))
add("die nach Darmstadt mal öffnen", P(open_("shipment", S(500107))), [M, "reference", "resolve_by_place"],
    screen="shipment_list", prev=[("zeig die Sendungen der 10054", pv)])

pv = view("stop", eq("transport", T(10012)))
add("beim letzten soll unterschrieben werden", P(task(T(10012), 6, "signature")), [M, "reference", "add_task"],
    screen="transport_detail", sel=T(10012), prev=[("Stopps der Tour 10012", pv)])

add("in Dresden bitte Paletten tauschen", P(task(T(10054), seq(T(10054), "Dresden"), "pallet_exchange")),
    [M, "stop_by_place", "add_task"], screen="transport_detail", sel=T(10054))

add("in Karlsruhe soll ein Foto gemacht werden",
    C(task(T(10033), 1, "photo"), task(T(10033), 6, "photo")), [M, "stop_by_place", "add_task", "clarify"],
    screen="transport_detail", sel=T(10033))

add("ist jetzt in Koblenz angekommen", P(action(T(10011), seq(T(10011), "Koblenz"), "arrival")), [M, "record_action", "stop_by_place"],
    screen="transport_detail", sel=T(10011), prev=[("öffne die 10011", open_("transport", T(10011)))])

add("der Fahrer hat in Magdeburg mit dem Laden angefangen", P(action(T(10011), seq(T(10011), "Magdeburg"), "loading_start")),
    [M, "record_action", "stop_by_place"], screen="transport_detail", sel=T(10011))

add("der ist ab morgen bis Freitag krank", P(status("D-119", "sick", TOM, d(18))), [M, "reference", "set_driver_status", "date_range"],
    screen="driver_detail", sel="D-119", prev=[("öffne Fahrer Wolf", open_("driver", "D-119"))])

pv = view("driver", eq("home_base", "Leipzig"))
add("welche davon sind krank?", P(view("driver", eq("home_base", "Leipzig"), eq("status", "sick"))), [M, "followup_filter"],
    screen="driver_list", prev=[("Fahrer mit Standort Leipzig", pv)])

pv = view("driver", eq("home_base", "Hannover"))
add("ohne die Kranken und die im Urlaub",
    P(view("driver", eq("home_base", "Hannover"), F("status", "not_in", ["sick", "vacation"]))), [M, "followup_filter", "negation"],
    screen="driver_list", prev=[("zeig alle Fahrer aus Hannover", pv)])

pv = view("transport", eq("date", TOM))
add("und übermorgen?", P(view("transport", eq("date", UEB))), [M, "followup_replace", "date"],
    screen="transport_list", prev=[("Touren morgen", pv)])

pv = view("transport", eq("date", TODAY))
add("alle außer denen nach Duisburg", P(view("transport", eq("date", TODAY), F("destination", "ne", "Duisburg"))),
    [M, "followup_filter", "negation"], screen="transport_list", prev=[("heutige Touren", pv)],
    acc=[view("transport", eq("date", TODAY), F("destination", "not_in", ["Duisburg"]))])

pv = view("order", eq("customer", "K-2001"))
add("leg einen neuen für die an", P(create("order", customer="K-2001")), [M, "reference", "create"],
    screen="order_list", prev=[("Aufträge von REWE", pv)])

add("zeig mal deren Aufträge", P(view("order", eq("customer", "K-2013"))), [M, "reference", "screen"],
    screen="customer_detail", sel="K-2013")

add("gib die Tour 10012 an Becker", P(assign(T(10012), "D-101")), [M, "name_customer_homonym", "screen_misleading"],
    screen="customer_detail", sel="K-2024", prev=[("öffne Becker Getränke", open_("customer", "K-2024"))])

add("zeig die Sendungen von ihm", P(view("shipment", eq("transport.driver", "D-116"))), [M, "reference", "two_entities"],
    screen="driver_detail", sel="D-116", prev=[("Fahrer Bauer öffnen", open_("driver", "D-116"))])

pv = count("transport", eq("driver", "D-101"), bw("date", d(14), d(20)))
add("und nächste?", P(count("transport", eq("driver", "D-101"), bw("date", d(21), d(27)))), [M, "followup_replace", "date"],
    prev=[("wie viele Touren hat Becker diese Woche?", pv)])

pv = assign(T(10012), "D-101")
add("nee, doch lieber Fischer", P(assign(T(10012), "D-110")), [M, "correction", "assign_driver"],
    screen="transport_detail", sel=T(10012), prev=[("gib die 10012 an Becker", pv)])

add("mach das rückgängig", P(UNDO), [M, "undo"], screen="transport_detail", sel=T(10012),
    prev=[("gib die 10012 an Becker", assign(T(10012), "D-101"))])

add("und den HH-AB 100 dazu", P(assignv(T(10012), "V-301")), [M, "reference", "assign_vehicle"],
    screen="transport_detail", sel=T(10012), prev=[("gib die 10012 an Becker", assign(T(10012), "D-101"))])

pv = view("transport", eq("status", "draft"))
add("sortier nach Datum und zeig nur die ersten fünf",
    P(view("transport", eq("status", "draft"), sort=[("date", "asc")], limit=5)), [M, "followup_sort", "followup_limit"],
    screen="transport_list", prev=[("offene Touren", pv)])

pv = view("shipment", eq("customer", "K-2019"))
add("welche davon müssen gekühlt werden?", P(view("shipment", eq("customer", "K-2019"), eq("reefer", True))), [M, "followup_filter"],
    screen="shipment_list", prev=[("Sendungen von Miele", pv)])

pv = view("transport", eq("date", TOM))
add("welche davon haben noch keinen Fahrer?", P(view("transport", eq("date", TOM), F("driver", "is_null"))), [M, "followup_filter"],
    screen="transport_list", prev=[("Touren morgen", pv)])

pv = view("transport", eq("date", TOM), F("driver", "is_null"))
add("gib die dem Neumann", P(assign(T(10012), "D-121")), [M, "reference", "assign_driver", "resolve_by_list"],
    screen="transport_list", prev=[("Touren morgen ohne Fahrer", pv)])

pv = view("transport", eq("date", UEB), F("driver", "is_null"))
add("gib die dem Neumann", C(assign(T(10034), "D-121"), assign(T(10055), "D-121")),
    [M, "reference", "assign_driver", "clarify"], screen="transport_list", prev=[("Touren übermorgen ohne Fahrer", pv)])

pv = view("driver", eq("status", "available"), eq("license_class", "CE"))
add("und mit ADR", P(view("driver", eq("status", "available"), eq("license_class", "CE"), eq("adr_cert", True))),
    [M, "followup_filter"], screen="driver_list", prev=[("freie CE-Fahrer", pv)])

add("ruf die mal an", OOS, [M, "reference", "out_of_scope"], screen="driver_detail", sel="D-101",
    prev=[("zeig Becker", open_("driver", "D-101"))])

add("lösch die", P(delete("shipment", S(500044))), [M, "reference", "delete"], screen="shipment_detail", sel=S(500044),
    prev=[("öffne Sendung 500044", open_("shipment", S(500044)))])

pv = view("transport", eq("date", TODAY))
add("die von Schäfer öffnen", P(open_("transport", T(10032))), [M, "reference", "resolve_by_driver"],
    screen="transport_list", prev=[("Touren heute", pv)])

add("auf übermorgen verschieben", P(update("transport", T(10032), date=UEB)), [M, "reference", "reschedule"],
    screen="transport_detail", sel=T(10032), prev=[("öffne die Tour von Schäfer heute", open_("transport", T(10032)))])

add("Fahrzeug runter", P(unassignv(T(10032))), [M, "reference", "unassign_vehicle"],
    screen="transport_detail", sel=T(10032))

pv = view("transport", eq("driver", "D-109"))
add("die am Freitag gib Kaya", P(assign(T(10057), "D-123")), [M, "reference", "resolve_by_date", "assign_driver"],
    screen="transport_list", prev=[("Touren von Schneider", pv)])

pv = view("shipment", eq("delivery_date", TODAY))
add("und gestern?", P(view("shipment", eq("delivery_date", GEST))), [M, "followup_replace", "date"],
    screen="shipment_list", prev=[("welche Sendungen werden heute zugestellt", pv)])

add("wer könnte die fahren?", P(q("suggest_driver", transport=T(10056))), [M, "reference", "question"],
    screen="planning_board", sel=T(10056))

add("wo ist die gerade?", P(q("eta", transport=T(10011))), [M, "reference", "question", "eta"], screen="map", sel=T(10011))

pv = view("transport", eq("origin", "Köln"))
add("und die aus Düsseldorf, aber nur abgeschlossene", P(view("transport", eq("origin", "Düsseldorf"), eq("status", "completed"))),
    [M, "followup_replace", "followup_filter"], screen="transport_list", prev=[("Touren ab Köln", pv)])

p1 = view("transport", bw("date", d(21), d(27)))
p2 = view("transport", bw("date", d(21), d(27)), eq("status", "planned"))
p3 = view("transport", bw("date", d(21), d(27)), eq("status", "planned"), sort=[("date", "asc")])
add("und davon die mit Kühlware",
    P(view("transport", bw("date", d(21), d(27)), eq("status", "planned"), eq("shipment.reefer", True), sort=[("date", "asc")])),
    [M, "three_prev", "followup_filter"], screen="transport_list",
    prev=[("Touren nächste Woche", p1), ("nur geplante", p2), ("sortier nach Datum", p3)])

pv = view("transport", bw("date", d(21), d(27)), eq("status", "planned"))
add("doch lieber diese Woche", P(view("transport", bw("date", d(14), d(20)), eq("status", "planned"))), [M, "correction", "date"],
    screen="transport_list", prev=[("geplante Touren nächste Woche", pv)])

pv = view("driver", eq("home_base", "Hamburg"))
add("wer davon ist gerade auf Tour?", P(view("driver", eq("home_base", "Hamburg"), eq("status", "on_tour"))), [M, "followup_filter"],
    screen="driver_list", prev=[("Fahrer aus Hamburg", pv)])

pv = view("order", bw("order_date", d(7), d(13)))
add("nur die bestätigten", P(view("order", bw("order_date", d(7), d(13)), eq("status", "confirmed"))), [M, "followup_filter"],
    screen="order_list", prev=[("Aufträge von letzter Woche", pv)])

pv = view("order", bw("order_date", d(7), d(13)))
add("und die von EDEKA?", P(view("order", bw("order_date", d(7), d(13)), eq("customer", "K-2002"))), [M, "followup_filter"],
    screen="order_list", prev=[("Aufträge letzte Woche", pv)])

pv = view("shipment", eq("adr", True))
add("ok, geh mal zur Plantafel", P(nav("planning_board")), [M, "topic_switch", "navigate"],
    screen="shipment_list", prev=[("alle Gefahrgutsendungen", pv)])

add("nur die kranken", P(view("driver", eq("status", "sick"))), [M, "screen", "followup_filter"],
    screen="driver_list", prev=[("Fahrerliste", nav("driver_list"))])

add("nur die von heute", P(view("transport", eq("date", TODAY))), [M, "screen"], screen="transport_list")
add("nur die ab Hamburg", P(view("shipment", eq("origin", "Hamburg"))), [M, "screen", "place"], screen="shipment_list")
add("welche sind frei?", P(view("vehicle", eq("status", "available"))), [M, "screen"], screen="vehicle_list")
add("wie viele sind storniert?", P(count("order", eq("status", "cancelled"))), [M, "screen", "count"], screen="order_list")

pv = view("transport", eq("delayed", True))
add("warum ist die zu spät?", P(q("delay_reason", transport=T(10053))), [M, "reference", "resolve_by_list", "question"],
    screen="transport_list", prev=[("welche Touren sind verspätet", pv)])

pv = q("eta", transport=T(10011))
add("und die 10053?", P(q("eta", transport=T(10053))), [M, "followup_replace", "question"],
    prev=[("wann kommt die 10011 an?", pv)])

pv = q("suggest_driver", transport=T(10012))
add("ok, nimm Zimmermann", P(assign(T(10012), "D-128")), [M, "reference", "assign_driver", "name_customer_homonym"],
    prev=[("wer kann die 10012 fahren?", pv)])

pv = q("replacement", driver="D-129", date=d(17))
add("gut, dann fährt Petrov die Tour", P(assign(T(10077), "D-126")), [M, "reference", "assign_driver", "resolve_by_driver"],
    prev=[("Braun ist krank, wer übernimmt am Donnerstag?", pv)])

pv = q("workload", driver="D-101", date=WEEK)
add("und Sabine Müller?", P(q("workload", driver="D-106", date=WEEK)), [M, "followup_replace", "question"],
    prev=[("wie viel hat Becker diese Woche zu fahren?", pv)])

pv = q("capacity", date=TOM)
add("und am Mittwoch?", P(q("capacity", date=UEB)), [M, "followup_replace", "question"],
    prev=[("schaffen wir morgen noch zwei Touren?", pv)])

pv = view("shipment", F("weight_kg", "gt", 20000))
add("und die unter einer Tonne?", P(view("shipment", F("weight_kg", "lt", 1000))), [M, "followup_replace", "comparison"],
    screen="shipment_list", prev=[("Sendungen über 20 Tonnen", pv)])

pv = view("shipment", F("pallets", "gte", 30))
add("zähl die mal", P(count("shipment", F("pallets", "gte", 30))), [M, "followup_count"],
    screen="shipment_list", prev=[("Sendungen mit 30 Paletten oder mehr", pv)])

add("zeig die Touren dazu", P(view("transport", F("id", "in", [T(10013), T(10014)]))), [M, "reference", "two_entities"],
    screen="order_detail", sel=A(40007), prev=[("öffne Auftrag 40007", open_("order", A(40007)))])

add("die zweite Tour davon öffnen", P(open_("transport", T(10014))), [M, "reference", "ordinal"],
    screen="order_detail", sel=A(40007), prev=[("öffne Auftrag 40007", open_("order", A(40007)))])

add("Becker soll die fahren", P(assign(T(10014), "D-101")), [M, "reference", "assign_driver", "change_driver"],
    screen="transport_detail", sel=T(10014), prev=[("öffne T-10014", open_("transport", T(10014)))])

pv = view("transport", eq("driver", "D-140"))
add("die von morgen soll Becker übernehmen", P(assign(T(10054), "D-101")), [M, "reference", "resolve_by_date", "change_driver"],
    screen="transport_list", prev=[("Touren von Franke", pv)])

pv = view("transport", eq("stop_place", "Freiburg im Breisgau"))
add("nur die, die noch nicht gefahren sind",
    P(view("transport", eq("stop_place", "Freiburg im Breisgau"), F("status", "in", ["draft", "planned"]))),
    [M, "followup_filter", "negation"], screen="transport_list", prev=[("Touren über Freiburg", pv)])

pv = view("driver", eq("license_class", "B"))
add("nee, die mit CE", P(view("driver", eq("license_class", "CE"))), [M, "correction"],
    screen="driver_list", prev=[("Fahrer mit Klasse B", pv)])

add("der Kunde will, dass in Hildesheim vorher angerufen wird", P(task(T(10013), seq(T(10013), "Hildesheim"), "call_customer")),
    [M, "stop_by_place", "add_task"], screen="transport_detail", sel=T(10013))

add("Unterschrift in Hildesheim brauchen wir doch nicht", P(task(T(10013), 2, "signature", remove=True)),
    [M, "stop_by_place", "remove_task", "negation"], screen="transport_detail", sel=T(10013))

pv = view("transport", bw("date", d(14), d(20)))
add("wie viele davon laufen gerade?", P(count("transport", bw("date", d(14), d(20)), eq("status", "running"))),
    [M, "followup_count", "followup_filter"], screen="transport_list", prev=[("Touren diese Woche", pv)])

pv = count("transport", eq("status", "running"))
add("und welche sind das?", P(view("transport", eq("status", "running"))), [M, "count_to_view"],
    prev=[("wie viele Touren sind gerade unterwegs?", pv)])

pv = view("shipment", eq("customer", "K-2005"))
add("und die, die Sabine Müller fährt?", P(view("shipment", eq("transport.driver", "D-106"))),
    [M, "followup_replace", "name_customer_homonym", "two_entities"], screen="shipment_list",
    prev=[("Sendungen von Müller Logistik", pv)])

pv = view("transport", eq("destination", "Frankfurt (Oder)"))
add("und die nach Frankfurt am Main", P(view("transport", eq("destination", "Frankfurt am Main"))), [M, "followup_replace", "place"],
    screen="transport_list", prev=[("Touren nach Frankfurt Oder", pv)])

pv = view("transport", eq("destination", "Köln"), eq("date", TOM))
add("und nach Frankfurt?", C(view("transport", eq("destination", "Frankfurt am Main"), eq("date", TOM)),
                             view("transport", eq("destination", "Frankfurt (Oder)"), eq("date", TOM))),
    [M, "followup_replace", "place", "clarify"], screen="transport_list", prev=[("was geht morgen nach Köln", pv)])

pv = view("driver", eq("status", "available"))
add("gib die 10034 dem Müller", C(assign(T(10034), "D-105"), assign(T(10034), "D-106")),
    [M, "assign_driver", "clarify", "name"], screen="driver_list", prev=[("wer ist frei", pv)])

pv = view("transport", eq("date", UEB), eq("status", "draft"))
add("öffne die nach Würzburg", P(open_("transport", T(10055))), [M, "reference", "resolve_by_place"],
    screen="transport_list", prev=[("offene Touren übermorgen", pv)])

pv = view("transport", eq("date", UEB), eq("status", "draft"))
add("öffne die", C(open_("transport", T(10034)), open_("transport", T(10055))), [M, "reference", "clarify"],
    screen="transport_list", prev=[("offene Touren übermorgen", pv)])

pv1 = view("transport", eq("status", "running"))
pv2 = q("eta", transport=T(10011))
add("ist die andere auch pünktlich?", P(q("eta", transport=T(10053))), [M, "reference", "resolve_by_list", "two_prev"],
    screen="transport_list", prev=[("was läuft gerade", pv1), ("wann ist die 10011 in Jena?", pv2)])

pv = view("vehicle", eq("vehicle_type", "reefer"), eq("status", "available"))
add("den aus Bremen für die 10019", P(assignv(T(10019), "V-327")), [M, "reference", "resolve_by_list", "assign_vehicle"],
    screen="vehicle_list", prev=[("freie Kühlfahrzeuge", pv)])

pv1 = view("order", eq("status", "new"))
add("und wie viele davon sind von Wagner Stahlbau?", P(count("order", eq("status", "new"), eq("customer", "K-2028"))),
    [M, "followup_count", "name_customer_homonym"], screen="order_list", prev=[("neue Aufträge", pv1)])

pv = view("transport", eq("driver", "D-112"))
add("ohne die stornierten", P(view("transport", eq("driver", "D-112"), F("status", "ne", "cancelled"))),
    [M, "followup_filter", "negation"], screen="transport_list", prev=[("was fährt Wagner", pv)],
    acc=[view("transport", eq("driver", "D-112"), F("status", "not_in", ["cancelled"]))])

pv = open_("transport", T(10041))
add("und was fährt sonst noch an dem Tag?", P(view("transport", eq("date", d(23)))), [M, "reference", "date_from_context"],
    screen="transport_detail", sel=T(10041), prev=[("öffne 10041", pv)])

pv = view("shipment", eq("destination", "Chemnitz"))
add("nur die, die noch nicht zugestellt sind",
    P(view("shipment", eq("destination", "Chemnitz"), F("status", "not_in", ["delivered", "cancelled"]))),
    [M, "followup_filter", "negation"], screen="shipment_list", prev=[("Sendungen nach Chemnitz", pv)],
    acc=[view("shipment", eq("destination", "Chemnitz"), F("status", "in", ["created", "scheduled", "picked_up", "in_transit"]))])

add("setz ihn für den Rest der Woche auf frei", C(status("D-111", "off", TODAY, d(20)), status("D-111", "available", TODAY, d(20))), [M, "reference", "set_driver_status", "date_range", "clarify", "near_miss"],
    screen="driver_detail", sel="D-111")

add("verschieb die um einen Tag", P(update("transport", T(10037), date=d(20))), [M, "reference", "reschedule", "relative_date"],
    screen="transport_detail", sel=T(10037))

pv = view("shipment", eq("transport", T(10021)))
add("die mit Gefahrgut öffnen", P(open_("shipment", S(500041))), [M, "reference", "resolve_by_list"],
    screen="shipment_list", prev=[("was ist auf der 10021 drauf", pv)])

pv = open_("driver", "D-128")
add("wie viel ist der morgen unterwegs?", P(q("workload", driver="D-128", date=TOM)), [M, "reference", "question", "workload"],
    screen="driver_detail", sel="D-128", prev=[("zeig Zimmermann", pv)])
