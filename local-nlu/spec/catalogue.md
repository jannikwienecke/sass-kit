# Catalogue: domain, actions, plan format, conventions

This file defines what a dispatcher can do in the system and how every request is written as a **plan**. Test writers
label requests with plans in this format; the local recogniser must output the same plans. Seed data (all names, ids,
places) is in `../data/seed.json`. **Today is Monday 2026-12-14 (ISO week 51), Europe/Berlin.**

## 1. Domain

| Entity | German words a dispatcher uses (examples, not exhaustive) | Id format | Key fields |
|---|---|---|---|
| `order` | Auftrag | `A-2026-40001` | customer, status (new, confirmed, in_progress, done, cancelled), order_date, value_eur, transports |
| `transport` | Transport, Tour, Fahrt | `T-10001` | date, status (draft, planned, running, completed, cancelled), driver, vehicle, origin, destination, stop_place, delayed, distance_km, shipments, stops |
| `shipment` | Sendung, Lieferung | `S-500001` | transport, customer, origin, destination, pickup_date, delivery_date, weight_kg, pallets, adr, reefer, status (created, scheduled, picked_up, in_transit, delivered, cancelled) |
| `stop` | Stopp, Halt, Ladestelle, Entladestelle | transport id + `seq` | type (pickup, delivery), place, actions, tasks |
| `driver` | Fahrer, Fahrerin | `D-101` | first_name, last_name, status (available, on_tour, sick, vacation, off), license_class (B, C1E, C, CE), adr_cert, home_base, license_expiry, code95_expiry, phone |
| `vehicle` | Fahrzeug, LKW, Sattelzug | `V-301`, plate `HH-AB 100` | plate, vehicle_type (tractor, rigid, van, reefer, tanker), status (available, in_use, maintenance), adr_approved, next_service |
| `customer` | Kunde | `K-2001` | name, city |

A transport has one or more shipments. Each shipment has a pickup stop and a delivery stop; the transport's stops are
ordered by `seq`. `origin` = place of the first stop, `destination` = place of the last stop, `stop_place` = any stop.
Each stop has **actions** (events the driver records: `arrival`, `departure`, `loading_start`, `loading_end`,
`unloading_start`, `unloading_end`) and **tasks** (work the driver must do there: `photo`, `signature`,
`scan_barcode`, `temperature_check`, `pallet_exchange`, `check_documents`, `call_customer`).

## 2. Plan format

A plan is JSON. Field values are canonical: ids for entities (`"D-104"`), canonical place names exactly as in
`seed.json` (`"Frankfurt am Main"`), enum ids (`"running"`), ISO dates.

### 2.1 Filter

`{"field": "<field>", "op": "<op>", "value": <value>}`, ops: `eq`, `ne`, `in`, `not_in` (value = list), `gt`, `gte`,
`lt`, `lte`, `between` (value = `{"from": d1, "to": d2}`, inclusive), `is_null`, `not_null` (no value).
Fields of related entities use a dot: `driver.license_class`, `shipment.customer`, `shipment.adr` (on transport: "a
transport with at least one ADR shipment").

### 2.2 Intents

| Intent | Shape | Example |
|---|---|---|
| `view` | `{"intent":"view","entity":E,"filters":[…],"sort":[{"field":F,"dir":"asc"/"desc"}],"limit":n}` (sort, limit optional) | "zeig alle laufenden Transporte" |
| `count` | like view, without sort/limit | "wie viele Sendungen gehen morgen nach Berlin?" |
| `open` | `{"intent":"open","entity":E,"id":ID}` — opens the detail view / modal | "öffne Auftrag 40003" |
| `create` | `{"intent":"create","entity":E,"fields":{…}}` — opens the create form, prefilled | "neuer Auftrag für REWE" |
| `update` | `{"intent":"update","entity":E,"id":ID,"set":{field: value}}` — preview, then confirm | "verschieb T-10005 auf Mittwoch" |
| `assign_driver` | `{"intent":"assign_driver","transport":ID,"driver":ID}` — also used to change the driver | "gib die Tour 10012 an Becker" |
| `unassign_driver` | `{"intent":"unassign_driver","transport":ID}` | "nimm den Fahrer von T-10012 runter" |
| `assign_vehicle` / `unassign_vehicle` | `{"intent":"assign_vehicle","transport":ID,"vehicle":ID}` / `{"intent":"unassign_vehicle","transport":ID}` | "T-10012 mit HH-AB 100 fahren" |
| `add_task` / `remove_task` | `{"intent":"add_task","transport":ID,"stop":seq,"task":T}` | "beim zweiten Stopp ein Foto machen lassen" |
| `record_action` | `{"intent":"record_action","transport":ID,"stop":seq,"action":A}` | "Tour 10003 ist in Leipzig angekommen" |
| `cancel` | `{"intent":"cancel","entity":E,"id":ID}` | "storniere Auftrag 40007" |
| `delete` | `{"intent":"delete","entity":E,"id":ID}` | "lösch die Sendung S-500020" |
| `set_driver_status` | `{"intent":"set_driver_status","driver":ID,"status":S,"from":d,"to":d}` (to optional) | "Maier ist ab morgen im Urlaub" |
| `question` | `{"intent":"question","type":Q,"slots":{…}}` | see §2.3 |
| `navigate` | `{"intent":"navigate","target":P}` P ∈ dashboard, transport_list, shipment_list, order_list, driver_list, vehicle_list, customer_list, planning_board, map, back, settings | "geh zur Plantafel" |
| `undo` | `{"intent":"undo"}` | "mach das rückgängig" |
| `out_of_scope` | `{"intent":"out_of_scope"}` | "wie wird das Wetter?" |

### 2.3 Open questions (`question`)

| type | slots | Example |
|---|---|---|
| `replacement` | `driver`, `date` (default today) | "Maier ist krank, wer übernimmt?" |
| `suggest_driver` | `transport` | "wer kann T-10015 fahren?" |
| `eta` | `transport` or `shipment` | "wann kommt Sendung 500044 an?", "wo ist Tour 10011?" |
| `delay_reason` | `transport` or `shipment` | "warum ist T-10011 zu spät?" |
| `workload` | `driver`, `date` or `{"from","to"}` | "wie viel hat Becker diese Woche zu fahren?" |
| `capacity` | `date` | "schaffen wir morgen noch drei Touren?" |

## 3. Conventions (how to label)

Dates (today Monday 14.12.2026): heute 14.12; morgen 15.12; übermorgen 16.12; gestern 13.12; vorgestern 12.12.
A bare weekday means its next occurrence including today ("Montag" = 14.12, "Freitag" = 18.12). "diese Woche" =
14.–20.12; "nächste Woche" = 21.–27.12; "letzte Woche" = 7.–13.12; "am Wochenende" = 19.–20.12; "KW 52" = 21.–27.12;
"bis Freitag" = 14.–18.12; "seit Montag" = 14.12–today. Date ranges are `between`.

Date fields: on transports, a date is `date`. On shipments, a plain date is `pickup_date`; words about delivering or
arriving ("zugestellt", "Lieferung am", "ankommen", "Liefertermin") mean `delivery_date`. On orders, `order_date`.

Places: "nach X" = destination; "von X", "ab X", "aus X" = origin; a bare place or "in X", "über X" = `stop_place`.
Plate area codes used as places ("HH", "M") map to the city. Status words map to the entity's status enum ("laufend",
"unterwegs" on a transport = running; "offen", "ungeplant", "ohne Fahrer" on a transport = draft or `driver is_null`:
use `{"field":"driver","op":"is_null"}` for "ohne Fahrer" and `status eq draft` for "offen"/"ungeplant"). "frei",
"verfügbar" on drivers/vehicles = available.

Names: a person name resolves to the driver id; a company name to the customer id. If a name fits more than one record
(two Müller, Maier/Meier/Mayer when spelled unclearly), the gold is a clarification (§4). Numbers alone: "Tour 10005",
"10005" in a transport context = T-10005; "Auftrag 40003" = A-2026-40003; "Sendung 500044" = S-500044.

Follow-ups use the context: "nur die von morgen" adds a filter to the previous view; "und nach Berlin?" replaces the
destination; "sortier nach Datum" adds a sort; "dem" / "ihm" / "die Tour" refer to the selected or last mentioned
record. The gold is always the complete resulting plan, not a diff.

Default sort is none; "die neuesten" = sort by the entity's date desc; "die ersten 5" = limit 5.

## 4. Test item format (JSONL, one item per line)

```json
{"id": "W1-0001",
 "utterance": "zeig mir alle laufenden touren nach hamburg",
 "context": {"screen": "dashboard", "selected": null, "prev": []},
 "gold": {"kind": "plan", "plan": {"intent":"view","entity":"transport","filters":[{"field":"status","op":"eq","value":"running"},{"field":"destination","op":"eq","value":"Hamburg"}]}},
 "acceptable": [],
 "tags": ["view", "status", "place"]}
```

- `context.screen` ∈ the navigate targets, or `transport_detail` / `order_detail` / … with `selected` = the id shown.
- `context.prev` = earlier turns of the conversation: `[{"utterance": "...", "plan": {...}}]`, oldest first.
- `gold.kind`: `plan` (one correct plan); `clarify` (genuinely ambiguous: `"options": [plan, plan, …]` lists every
  reading a careful dispatcher would accept); `out_of_scope`.
- `acceptable`: other plans that are also fully correct (e.g. a different but equivalent filter).
- Filter order does not matter. Omit sort/limit when the request has none.
