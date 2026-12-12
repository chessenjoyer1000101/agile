import sqlite3

import pytest

from app import eav


@pytest.fixture()
def ctx(app):
    with app.test_request_context():
        yield


def test_hybrid_values_are_typed(ctx):
    room = eav.get_db().execute("SELECT id FROM room WHERE code='S-LAB1'").fetchone()[0]
    values = eav.get_values("room", room)
    assert values["has_smart_board"] is True
    assert values["computer_count"] == 30
    assert ("Number of computers", "30") in eav.get_display("room", room)


def test_define_attribute_at_runtime_without_ddl(ctx):
    db = eav.get_db()
    tables_before = db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    eav.define_attribute("room", "floor_area_m2", "Floor area (m²)", "decimal", min_value=1, max_value=5000)
    eav.define_attribute("room", "av_level", "AV level", "select", options=["Basic", "Standard", "Premium"])
    room = db.execute("SELECT id FROM room WHERE code='M-101'").fetchone()[0]
    clean, errors = eav.validate("room", {"eav__floor_area_m2": "85.5", "eav__av_level": str(
        next(a for a in eav.attributes("room") if a["code"] == "av_level")["options"][2]["id"])}, room)
    assert not errors
    eav.save_values("room", room, clean)
    assert eav.get_values("room", room)["floor_area_m2"] == 85.5
    assert db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0] == tables_before


def test_validation_rules(ctx):
    _, errors = eav.validate("room", {"eav__computer_count": "abc"})
    assert "computer_count" in errors
    _, errors = eav.validate("room", {"eav__computer_count": "9999"})
    assert "must be <=" in errors["computer_count"]
    _, errors = eav.validate("staff", {"eav__orcid": "1234"})
    assert "invalid format" in errors["orcid"]
    _, errors = eav.validate("staff", {"eav__linkedin": "not a url"})
    assert "http" in errors["linkedin"]
    # unique licence key already used by MATLAB licence
    _, errors = eav.validate("resource", {"eav__license_key": "MLB-2026-CAMPUS-7781"}, entity_id=-5)
    assert "already used" in errors["license_key"]
    # required attribute on pure-EAV type
    _, errors = eav.validate("student_club", {"eav__name": ""})
    assert "required" in errors["name"]


def test_database_enforces_eav_integrity(ctx):
    db = eav.get_db()
    a_varchar = db.execute("SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id=a.entity_type_id"
                           " WHERE t.code='resource' AND a.code='license_key'").fetchone()[0]
    a_bool = db.execute("SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id=a.entity_type_id"
                        " WHERE t.code='room' AND a.code='has_smart_board'").fetchone()[0]
    a_select = db.execute("SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id=a.entity_type_id"
                          " WHERE t.code='course' AND a.code='language'").fetchone()[0]
    a_club = db.execute("SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id=a.entity_type_id"
                        " WHERE t.code='student_club' AND a.code='members'").fetchone()[0]
    cases = [
        ("EAV-02", "INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?, 1, 5)", (a_varchar,)),
        ("EAV-03", "INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?, 999, 7)", (a_bool,)),
        ("EAV-04", "INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?, 999, 123456)", (a_select,)),
        ("EAV-06", "INSERT INTO eav_value_varchar(attribute_id, entity_id, value) VALUES (?, 999, 'MLB-2026-CAMPUS-7781')", (a_varchar,)),
        ("EAV-07", "INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?, 424242, 3)", (a_club,)),
        ("EAV-08", "UPDATE eav_attribute SET backend_type='text', frontend_input='textarea' WHERE id = ?", (a_varchar,)),
    ]
    for rule, sql, args in cases:
        with pytest.raises(sqlite3.IntegrityError) as exc:
            db.execute(sql, args)
        assert rule in str(exc.value)
    with pytest.raises(sqlite3.IntegrityError):  # EAV-01: widget/storage mismatch
        db.execute("INSERT INTO eav_attribute(entity_type_id, code, label, backend_type, frontend_input) VALUES (1,'bad','Bad','varchar','boolean')")


def test_search_and_history(ctx):
    db = eav.get_db()
    smart = eav.search("room", "has_smart_board", "eq", "yes")
    assert len(smart) == 3
    room = db.execute("SELECT id FROM room WHERE code='S-LAB2'").fetchone()[0]
    eav.set_value("room", room, "has_smart_board", "1")
    assert room in eav.search("room", "has_smart_board", "eq", "yes")
    hist = eav.history("room", room)
    assert hist[0]["old_value"] == "0" and hist[0]["new_value"] == "1"
    assert eav.search("resource", "license_key", "like", "CAMPUS")


def test_pure_eav_entity_lifecycle(ctx):
    db = eav.get_db()
    db.execute("INSERT INTO eav_entity_type(code, name) VALUES ('scholarship', 'Scholarship')")
    eav.define_attribute("scholarship", "title", "Title", "text", is_required=True)
    eav.define_attribute("scholarship", "amount", "Amount", "decimal", min_value=0)
    eav.define_attribute("scholarship", "deadline", "Deadline", "date")
    eid = eav.create_entity("scholarship")
    clean, errors = eav.validate("scholarship", {"eav__title": "Merit award", "eav__amount": "5000", "eav__deadline": "2027-03-01"})
    assert not errors
    eav.save_values("scholarship", eid, clean)
    attrs, rows = eav.list_entities("scholarship")
    assert rows[0]["values"]["title"] == "Merit award"
    eav.delete_entity("scholarship", eid)
    assert db.execute("SELECT COUNT(*) FROM v_eav_value WHERE entity_type='scholarship'").fetchone()[0] == 0


def test_unified_view(ctx):
    rows = eav.get_db().execute("SELECT * FROM v_eav_value WHERE entity_type='student_club' AND attribute_code='category'").fetchall()
    assert {r["value_text"] for r in rows} == {"Academic", "Cultural"}


def test_eav_admin_ui_and_api(as_user):
    client = as_user("admin")
    r = client.post("/admin/eav/room", data={"action": "create", "code": "projector_model", "label": "Projector model",
                                             "frontend_input": "text", "is_visible_in_list": "1", "is_searchable": "1"},
                    follow_redirects=True)
    assert b"live immediately" in r.data
    r = client.get("/facilities/rooms")
    assert b"Projector model" in r.data
    r = client.put("/api/eav/room/1", json={"projector_model": "Epson EB-X51", "has_smart_board": True})
    assert r.status_code == 200 and r.get_json()["values"]["projector_model"] == "Epson EB-X51"
    r = client.put("/api/eav/room/1", json={"computer_count": 100000})
    assert r.status_code == 400
    r = client.put("/api/eav/room/1", json={"nope": 1})
    assert r.status_code == 400
    assert client.get("/api/eav/room/search?attribute=projector_model&op=like&value=Epson").get_json()["entity_ids"] == [1]
    # new pure EAV type through the UI
    r = client.post("/admin/eav", data={"code": "alumni_story", "name": "Alumni story"}, follow_redirects=True)
    assert b"No database change" in r.data
    client.post("/admin/eav/alumni_story", data={"action": "create", "code": "headline", "label": "Headline",
                                                 "frontend_input": "text", "is_required": "1", "is_visible_in_list": "1"})
    client.post("/admin/records/alumni_story/new", data={"eav__headline": "From UMS to Mars"})
    assert b"From UMS to Mars" in client.get("/admin/records/alumni_story").data


def test_catalogue_filters_by_dropdown_name(app, as_user):
    with app.test_request_context():
        db = eav.get_db()
        lang = next(a for a in eav.attributes("course") if a["code"] == "language")
        arabic = next(o["id"] for o in lang["options"] if o["code"] == "ar")
        cs340 = db.execute("SELECT id FROM course WHERE code='CS340'").fetchone()[0]
        db.execute("UPDATE eav_value_int SET value = ? WHERE attribute_id = ? AND entity_id = ?", (arabic, lang["id"], cs340))
        db.commit()
        assert eav.search("course", "language", "eq", "arabic") == [cs340]
        assert eav.search("course", "language", "eq", "AR") == [cs340]
        assert eav.search("course", "language", "like", "arab") == [cs340]
        with pytest.raises(eav.EAVError):
            eav.search("course", "language", "eq", "German")

    page = as_user("student.sara").get("/curriculum/catalog?attr=language&op=eq&val=Arabic").get_data(as_text=True)
    assert "CS340" in page and "CS101" not in page
