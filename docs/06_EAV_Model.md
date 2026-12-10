# The EAV (Entity–Attribute–Value) Model

The **EAV model** lets the system store new attributes, and even whole new kinds of records, without changing the database schema. UMS uses it in every module. This document covers what it is, how it is implemented, the rules that keep it safe, and how to use it.

---

## 1. Why EAV in a university system

Universities change their data requirements constantly:
- A faculty wants an extra field on admission forms.
- IT needs licence keys on software.
- Accreditation needs a teaching language per course.
- HR wants ORCID iDs.
- Student Affairs wants a register of clubs.

In a purely relational design, each of these needs an `ALTER TABLE`, code changes, new forms and a release. With EAV, an administrator defines the attribute at runtime and it appears on forms, lists, filters and the API immediately.

## 2. Architecture: hybrid + pure EAV

```
                   ┌───────────────────────── metadata ─────────────────────────┐
                   │ eav_entity_type ──< eav_attribute ──< eav_attribute_option │
                   │        │                 │  (type, widget, rules)           │
                   │        │            eav_attribute_group                     │
                   └────────┼─────────────────┼───────────────────────────────────┘
       storage='table'      │                 │ one row per (attribute, entity)
   (HYBRID: room, course,   │                 ▼
    staff, student, …)      │   eav_value_varchar │ eav_value_text │ eav_value_int
   entity_id = base row id  │   eav_value_decimal │ eav_value_datetime
                            │                 │
       storage='eav'        │                 └──► eav_value_history (every change)
   (PURE: student_club,     └──► eav_entity (instances)        v_eav_value (unified view)
    lab_safety_check, …)
```

| Concept | Table | Notes |
|---|---|---|
| **Entity type** | `eav_entity_type` | `storage='table'` means **hybrid**: core columns live in a normal table (`base_table`) and EAV extends it. `storage='eav'` means **pure**: the entity exists only in EAV. |
| **Entity** | base table row, or `eav_entity` | Hybrid types use the base table's id as `entity_id`. Pure types get an `eav_entity` row. |
| **Attribute** | `eav_attribute` | `code`, `label`, `backend_type` (storage), `frontend_input` (widget), plus required, unique, searchable, visible-in-list, default, regex, min/max, help, sort order, active. |
| **Options** | `eav_attribute_option` | Allowed values for `select` attributes. |
| **Group** | `eav_attribute_group` | Optional grouping for long forms. |
| **Value** | `eav_value_<type>` | **Typed** tables, unique on `(attribute_id, entity_id)`. |
| **History** | `eav_value_history` | Old and new value for every update, written by triggers. |
| **Unified view** | `v_eav_value` | All values as text, with option labels and Yes/No resolved. Used for reports, exports and usage counts. |

### Why typed value tables?

A single `value TEXT` column is the classic EAV anti-pattern: numbers sort as text, dates cannot be compared, and nothing can be validated. UMS follows the "typed value tables" variant instead:
- Numbers are `INTEGER`/`REAL` and dates are ISO datetimes, so `>`, `<` and `BETWEEN` work, and they are indexed.
- The DB can enforce ranges, options and uniqueness (see §4).

| Widget (`frontend_input`) | Storage (`backend_type`) |
|---|---|
| text, email, url | varchar (≤ 255) |
| textarea | text |
| number, boolean, select | int (select stores the option id) |
| decimal | decimal |
| date, datetime | datetime |

## 3. Where EAV is used

| Entity type | Storage | Example attributes (seeded) | Screens |
|---|---|---|---|
| `room` | hybrid | Smart board, wheelchair accessible, number of computers | room form, list columns, availability filter, detail + history |
| `resource` | hybrid | Licence key (unique), licence expiry, asset tag (unique) | resource form, list, detail |
| `student` | hybrid | Emergency contact, scholarship holder | student form, list, record |
| `admission` | hybrid | Entrance exam score (0–100), interview date | **public** application form, review page |
| `course` | hybrid | Teaching language (select), accreditation code | course form, catalogue, detail |
| `assessment` | hybrid | (none yet; ready for rubric link, late policy…) | assessment form/detail |
| `staff` | hybrid | ORCID iD (regex + unique), LinkedIn (url) | staff form, profile |
| `event` | hybrid | Online meeting link (url) | event form, calendar |
| `student_club` | **pure** | name (required, unique), category (select), president e-mail, members, founded on, description | generic list/search/create/edit/delete |
| `lab_safety_check` | **pure** | lab code, inspection date, passed, safety score (0–100), findings | generic screens |

New entity types can be created from **Admin → EAV designer** at any time.

## 4. Integrity rules

EAV is often criticised for weak integrity. In UMS the database enforces the rules with triggers in `002_eav.sql`, so data entered through the API or by direct SQL is protected just as much as data entered through the UI.

| Rule | Description | Enforcement |
|---|---|---|
| **EAV-01** | The widget must be compatible with the storage type (e.g. no `boolean` stored as `varchar`) | `CHECK` on `eav_attribute` |
| **EAV-02** | A value must be written into the table that matches its attribute's `backend_type` | `BEFORE INSERT` trigger on each value table |
| **EAV-03** | Boolean attributes accept only 0/1 | triggers on `eav_value_int` (insert + update) |
| **EAV-04** | A select value must be an option **of that attribute** | triggers on `eav_value_int` (insert + update) |
| **EAV-05** | Numeric values respect `min_value`/`max_value` | triggers on `eav_value_int` and `eav_value_decimal` |
| **EAV-06** | Attributes flagged `is_unique` never repeat a value | triggers on `eav_value_varchar` and `eav_value_int` |
| **EAV-07** | A pure-EAV value must belong to an existing `eav_entity` of the right type | trigger on every value table |
| **EAV-08** | An attribute's storage type cannot change once values exist | trigger on `eav_attribute` |
| (types) | `eav_value_int.value` is an integer, decimals are numeric, datetimes parse | column `CHECK`s |
| (cleanup) | Deleting an entity deletes its values; deleting an attribute cascades | `trg_eav_entity_cleanup`, `trg_<table>_eav_cleanup`, FK `ON DELETE CASCADE` |
| (history) | Every value change is recorded | `trg_eav_hist_*` |

The service layer (`app/eav.py::validate`) applies the same rules first, plus `is_required`, regex and e-mail/url formats, so users get friendly per-field error messages. The DB triggers are the safety net.

## 5. Service API (`app/eav.py`)

```python
eav.define_attribute("room", "floor_area_m2", "Floor area (m²)", "decimal", min_value=1, max_value=5000)
clean, errors = eav.validate("room", request.form, entity_id)   # form keys: eav__<code>
eav.save_values("room", room_id, clean)                         # typed upsert, None = delete
eav.get_values("room", room_id)        # {'has_smart_board': True, 'computer_count': 30, ...}
eav.get_display("room", room_id)       # [('Smart board installed', 'Yes'), ...]
eav.bulk_display("room", ids)          # list columns for a whole page in one query per attribute
eav.search("room", "has_smart_board", "eq", "yes")              # -> [entity ids]
eav.history("room", room_id)           # value audit trail
eid = eav.create_entity("student_club"); eav.list_entities("student_club"); eav.delete_entity(...)
```

Templates render any attribute set with one macro: `{{ eav_fields(attrs, values, errors) }}` (`app/templates/_macros.html`). The macro picks the right widget for each type, and also provides `eav_display` and `eav_filter`.

### REST endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/eav/types` | entity types with counts |
| GET | `/api/eav/<type>/attributes` | attribute metadata including options |
| GET | `/api/eav/<type>/<id>` | typed values of an entity |
| PUT | `/api/eav/<type>/<id>` | update values (JSON). Validated: returns 400 with per-field errors, or for unknown attributes |
| GET | `/api/eav/<type>/search?attribute=&op=&value=` | attribute search |

## 6. Walk-through (demo script)

1. Log in as `admin` and open **Admin → EAV designer → Room / Laboratory**.
2. Add the attribute `projector_model` (text, show in lists).
3. Open **Facilities → Rooms**. A new column *Projector model* is there. Edit a room: the field is on the form. Nothing was deployed and the schema is unchanged; Admin → Schema shows the same table count.
4. Filter rooms by *Smart board installed = yes* using the attribute filter.
5. Edit a room twice and open its detail page: **Attribute change history** lists old → new values.
6. In **EAV designer**, create a new entity type *Scholarship* and add attributes. **Custom data → records** gives full CRUD and search immediately.
7. Try to break a rule, for example `UPDATE eav_attribute SET backend_type='text' …` on an attribute that has values. The DB answers `EAV-08`.

## 7. Trade-offs and mitigations

| Known EAV weakness | Mitigation in UMS |
|---|---|
| No type safety | Typed value tables + `CHECK`s (§2) |
| No referential/semantic integrity | EAV-01…08 triggers (§4) |
| Slow, complex queries | Indexes on `(attribute_id, value)` and `entity_id`; bulk loading per page; `v_eav_value` for reports |
| Business rules on EAV data are hard | Data that takes part in rules (capacity, dates, scores, quantities) stays **relational**. EAV holds descriptive or volatile data (hybrid design). |
| Metadata sprawl | Admin-only designer, deactivate instead of delete, `help_text` showing the origin (e.g. "CR-02"), usage counts per attribute |

Tests: `tests/test_eav.py` has 8 tests covering typed values, runtime definition without DDL, validation, every DB rule, search, history, the pure-EAV lifecycle, the unified view, the admin UI and the API.
