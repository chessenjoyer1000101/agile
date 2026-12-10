-- =====================================================================
-- Migration 007 - Sprint 5 change requests absorbed WITHOUT any DDL
--
-- Every statement below is plain data (INSERT). No table was created or
-- altered: this demonstrates the change-anticipation design (EAV + lookups).
-- See docs/04_Change_Anticipation.md for the change request log.
-- =====================================================================

-- CR-01  Facilities wants to know which rooms have smart boards / accessibility features
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_visible_in_list, sort_order, help_text)
SELECT id, 'has_smart_board', 'Smart board installed', 'int', 'boolean', 1, 10, 'CR-01' FROM eav_entity_type WHERE code = 'room';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_visible_in_list, sort_order, help_text)
SELECT id, 'wheelchair_accessible', 'Wheelchair accessible', 'int', 'boolean', 1, 11, 'CR-01' FROM eav_entity_type WHERE code = 'room';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, min_value, max_value, sort_order, help_text)
SELECT id, 'computer_count', 'Number of computers', 'int', 'number', 0, 500, 12, 'CR-01 (labs only)' FROM eav_entity_type WHERE code = 'room';

-- CR-02  IT department: software licences need a licence key and an expiry date
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_unique, sort_order, help_text)
SELECT id, 'license_key', 'Licence key', 'varchar', 'text', 1, 10, 'CR-02' FROM eav_entity_type WHERE code = 'resource';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_visible_in_list, sort_order, help_text)
SELECT id, 'license_expiry', 'Licence expiry date', 'datetime', 'date', 1, 11, 'CR-02' FROM eav_entity_type WHERE code = 'resource';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_unique, sort_order, help_text)
SELECT id, 'asset_tag', 'Asset tag', 'varchar', 'text', 1, 12, 'CR-02' FROM eav_entity_type WHERE code = 'resource';

-- CR-03  Medicine program requires extra admission data (entrance-exam score, interview date)
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, min_value, max_value, sort_order, help_text)
SELECT id, 'entrance_exam_score', 'Entrance exam score', 'decimal', 'decimal', 0, 100, 10, 'CR-03' FROM eav_entity_type WHERE code = 'admission';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order, help_text)
SELECT id, 'interview_date', 'Interview date', 'datetime', 'date', 11, 'CR-03' FROM eav_entity_type WHERE code = 'admission';

-- CR-04  Accreditation: courses need a delivery language and accreditation code
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_visible_in_list, sort_order, help_text)
SELECT id, 'language', 'Teaching language', 'int', 'select', 1, 10, 'CR-04' FROM eav_entity_type WHERE code = 'course';
INSERT INTO eav_attribute_option (attribute_id, code, label, sort_order)
SELECT a.id, x.code, x.label, x.ord FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id,
       (SELECT 'en' AS code, 'English' AS label, 1 AS ord UNION ALL SELECT 'ar', 'Arabic', 2 UNION ALL SELECT 'fr', 'French', 3) x
 WHERE t.code = 'course' AND a.code = 'language';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order, help_text)
SELECT id, 'accreditation_code', 'Accreditation code', 'varchar', 'text', 11, 'CR-04' FROM eav_entity_type WHERE code = 'course';

-- CR-05  HR: staff ORCID id, LinkedIn and spoken languages
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_unique, validation_regex, sort_order, help_text)
SELECT id, 'orcid', 'ORCID iD', 'varchar', 'text', 1, '^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$', 10, 'CR-05 format 0000-0000-0000-0000' FROM eav_entity_type WHERE code = 'staff';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order, help_text)
SELECT id, 'linkedin', 'LinkedIn profile', 'varchar', 'url', 11, 'CR-05' FROM eav_entity_type WHERE code = 'staff';

-- CR-06  Students: emergency contact & scholarship flag
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order, help_text)
SELECT id, 'emergency_contact', 'Emergency contact', 'varchar', 'text', 10, 'CR-06' FROM eav_entity_type WHERE code = 'student';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_visible_in_list, sort_order, help_text)
SELECT id, 'scholarship', 'Scholarship holder', 'int', 'boolean', 1, 11, 'CR-06' FROM eav_entity_type WHERE code = 'student';

-- CR-07  Events: online meeting link & dress code
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order, help_text)
SELECT id, 'meeting_link', 'Online meeting link', 'varchar', 'url', 10, 'CR-07' FROM eav_entity_type WHERE code = 'event';

-- CR-08  Brand-new business objects with no table at all (pure EAV)
INSERT INTO eav_entity_type (code, name, storage, description) VALUES
 ('student_club',      'Student Club',          'eav', 'CR-08: clubs and societies registered by Student Affairs'),
 ('lab_safety_check',  'Lab Safety Inspection', 'eav', 'CR-08: periodic laboratory safety inspections');

INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_required, is_unique, is_visible_in_list, sort_order)
SELECT id, 'name', 'Club name', 'varchar', 'text', 1, 1, 1, 1 FROM eav_entity_type WHERE code = 'student_club';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_visible_in_list, sort_order)
SELECT id, 'category', 'Category', 'int', 'select', 1, 2 FROM eav_entity_type WHERE code = 'student_club';
INSERT INTO eav_attribute_option (attribute_id, code, label, sort_order)
SELECT a.id, x.code, x.label, x.ord FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id,
       (SELECT 'academic' AS code, 'Academic' AS label, 1 AS ord UNION ALL SELECT 'cultural', 'Cultural', 2
        UNION ALL SELECT 'sports', 'Sports', 3 UNION ALL SELECT 'volunteering', 'Volunteering', 4) x
 WHERE t.code = 'student_club' AND a.code = 'category';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order)
SELECT id, 'president_email', 'President e-mail', 'varchar', 'email', 3 FROM eav_entity_type WHERE code = 'student_club';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, min_value, is_visible_in_list, sort_order)
SELECT id, 'members', 'Number of members', 'int', 'number', 0, 1, 4 FROM eav_entity_type WHERE code = 'student_club';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order)
SELECT id, 'founded_on', 'Founded on', 'datetime', 'date', 5 FROM eav_entity_type WHERE code = 'student_club';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order)
SELECT id, 'description', 'Description', 'text', 'textarea', 6 FROM eav_entity_type WHERE code = 'student_club';

INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_required, is_visible_in_list, sort_order)
SELECT id, 'lab_code', 'Laboratory code', 'varchar', 'text', 1, 1, 1 FROM eav_entity_type WHERE code = 'lab_safety_check';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_required, is_visible_in_list, sort_order)
SELECT id, 'inspected_on', 'Inspection date', 'datetime', 'date', 1, 1, 2 FROM eav_entity_type WHERE code = 'lab_safety_check';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_visible_in_list, sort_order)
SELECT id, 'passed', 'Passed', 'int', 'boolean', 1, 3 FROM eav_entity_type WHERE code = 'lab_safety_check';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, min_value, max_value, is_visible_in_list, sort_order)
SELECT id, 'score', 'Safety score (%)', 'decimal', 'decimal', 0, 100, 1, 4 FROM eav_entity_type WHERE code = 'lab_safety_check';
INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, sort_order)
SELECT id, 'findings', 'Findings', 'text', 'textarea', 5 FROM eav_entity_type WHERE code = 'lab_safety_check';

-- CR-09  New room type & resource type requested by the Media department (lookup data only)
INSERT INTO lookup (category, code, label, sort_order) VALUES
 ('room_type',     'studio',       'Recording Studio', 5),
 ('resource_type', 'vehicle',      'Vehicle',          4);
