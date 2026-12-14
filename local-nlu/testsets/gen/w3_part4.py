# ---------- Category 3: open questions (and look-alikes) ----------
Q = "question"
add("Maier fällt heute aus, wer kann einspringen?", P(q("replacement", driver="D-102", date=TODAY)), [Q, "replacement"],
    acc=[q("replacement", driver="D-102")])
add("Jovanović ist an Heiligabend nicht da – wer fährt für ihn?", P(q("replacement", driver="D-127", date=d(24))), [Q, "replacement"])
add("Yılmaz fällt aus. Ersatz für morgen?", P(q("replacement", driver="D-122", date=TOM)), [Q, "replacement", "casual"])
add("Krause hat sich krankgemeldet, wer springt ein?", P(q("replacement", driver="D-134", date=TODAY)), [Q, "replacement"],
    acc=[q("replacement", driver="D-134")])
add("Lehmann ist krank, wer fährt am Samstag für ihn?", P(q("replacement", driver="D-135", date=d(19))), [Q, "replacement"])
add("Becker ist krank – wer übernimmt ihre Tour am 23.?", P(q("replacement", driver="D-101", date=d(23))),
    [Q, "replacement", "day_of_month"])
add("wer könnte die 10019 übernehmen?", P(q("suggest_driver", transport=T(10019))), [Q, "suggest_driver"])
add("hast du einen Fahrer für die 10034?", P(q("suggest_driver", transport=T(10034))), [Q, "suggest_driver"])
add("welcher Fahrer wäre für die 10056 geeignet?", P(q("suggest_driver", transport=T(10056))), [Q, "suggest_driver"])
add("wer kann am Freitag die 10078 fahren, am besten jemand mit ADR?", P(q("suggest_driver", transport=T(10078))),
    [Q, "suggest_driver", "extra_clause"])
add("Vorschlag für einen Fahrer für die Tour 10037?", P(q("suggest_driver", transport=T(10037))), [Q, "suggest_driver"])
add("wann ist die 10053 in Ludwigshafen?", P(q("eta", transport=T(10053))), [Q, "eta"])
add("wo steckt die Sendung 500021?", P(q("eta", shipment=S(500021))), [Q, "eta"])
add("kommt die 500105 noch rechtzeitig an?", P(q("eta", shipment=S(500105))), [Q, "eta"])
add("wie lange braucht die 10011 noch?", P(q("eta", transport=T(10011))), [Q, "eta", "name_homonym"])
add("wann ist Hartmann in Jena?", P(q("eta", transport=T(10011))), [Q, "eta", "resolve_by_driver"])
add("wann kommt die Bosch-Sendung an, die heute in Münster geladen wird?", P(q("eta", shipment=S(500063))),
    [Q, "eta", "resolve_by_customer"])
add("ist die 10053 schon in Saarbrücken?", P(q("eta", transport=T(10053))), [Q, "eta"])
add("wann ist die Tour 10013 fertig?", P(q("eta", transport=T(10013))), [Q, "eta"])
add("warum hängt die 10053?", P(q("delay_reason", transport=T(10053))), [Q, "delay_reason", "casual"])
add("was ist mit der 500104 los, die ist doch überfällig", P(q("delay_reason", shipment=S(500104))), [Q, "delay_reason"])
add("Grund für die Verspätung bei Herrmann?", P(q("delay_reason", transport=T(10053))), [Q, "delay_reason", "resolve_by_driver"])
add("warum ist die 10011 zu spät?", P(q("delay_reason", transport=T(10011))), [Q, "delay_reason", "near_miss"])
add("wie ausgelastet ist Herrmann diese Woche?", P(q("workload", driver="D-137", date=WEEK)), [Q, "workload"])
add("hat Petrov am Mittwoch noch Luft?", P(q("workload", driver="D-126", date=UEB)), [Q, "workload"])
add("wie viel ist Zimmermann nächste Woche unterwegs?", P(q("workload", driver="D-128", date=NEXTW)),
    [Q, "workload", "name_customer_homonym"])
add("hat Fischer am Donnerstag schon was vor?", P(q("workload", driver="D-110", date=d(17))), [Q, "workload", "name_customer_homonym"])
add("packen wir am Freitag noch zwei Touren?", P(q("capacity", date=d(18))), [Q, "capacity", "number_not_id"])
add("haben wir übermorgen noch Kapazität frei?", P(q("capacity", date=UEB)), [Q, "capacity"])
add("wie voll ist der Mittwoch?", P(q("capacity", date=UEB)), [Q, "capacity", "casual"])
add("geht am 22. noch was rein?", P(q("capacity", date=d(22))), [Q, "capacity", "day_of_month", "casual"])
# look-alikes: question-sounding but view/count/open
add("wer fährt heute nach Ludwigshafen?", P(view("transport", eq("date", TODAY), eq("destination", "Ludwigshafen am Rhein"))),
    [Q, "view_not_question"])
add("zeig mir, wer morgen alles fährt", P(view("transport", eq("date", TOM))), [Q, "view_not_question"])
add("wer ist heute krank?", P(view("driver", eq("status", "sick"))), [Q, "view_not_question"])
add("wer ist gerade im Urlaub?", P(view("driver", eq("status", "vacation"))), [Q, "view_not_question"])
add("wie viele Touren haben wir morgen?", P(count("transport", eq("date", TOM))), [Q, "count_not_capacity"])
add("wie viele Fahrer sind gerade frei?", P(count("driver", eq("status", "available"))), [Q, "count_not_question"])
add("welche Touren sind verspätet?", P(view("transport", eq("delayed", True))), [Q, "view_not_question"])
add("wer ist der Fahrer der 10054?", P(open_("transport", T(10054))), [Q, "open_not_question"],
    acc=[view("transport", eq("id", T(10054)))])
add("wie viele Touren fährt Becker nächste Woche?", P(count("transport", eq("driver", "D-101"), bw("date", d(21), d(27)))),
    [Q, "count_not_workload"], acc=[q("workload", driver="D-101", date=NEXTW)])
add("welche Sendungen kommen heute noch an?", P(view("shipment", eq("delivery_date", TODAY))), [Q, "view_not_eta"],
    acc=[view("shipment", eq("delivery_date", TODAY), F("status", "ne", "delivered"))])
add("wer hat einen ADR-Schein und ist frei?", P(view("driver", eq("adr_cert", True), eq("status", "available"))),
    [Q, "view_not_suggest"])
add("welche LKW sind gerade in der Werkstatt?", P(view("vehicle", eq("status", "maintenance"))), [Q, "view_not_question"])
# view-looking but really a question
add("zeig mir, wer die 10012 fahren könnte", P(q("suggest_driver", transport=T(10012))), [Q, "question_not_view"])
add("liste mir auf, was Kaya diese Woche zu tun hat", P(q("workload", driver="D-123", date=WEEK)), [Q, "question_not_view"],
    acc=[view("transport", eq("driver", "D-123"), bw("date", d(14), d(20)))])
add("zeig mir, wo die 10053 gerade ist", P(q("eta", transport=T(10053))), [Q, "question_not_view"])
