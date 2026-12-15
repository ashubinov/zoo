-- Проект связей, только на время транзакции P03.
CREATE TEMP TABLE employee (
    id bigint PRIMARY KEY, full_name text NOT NULL, login text UNIQUE NOT NULL,
    password_hash text NOT NULL, role text NOT NULL CHECK (role IN ('keeper','zootechnician'))
);
CREATE TEMP TABLE auth_session (
    token_hash text PRIMARY KEY, employee_id bigint NOT NULL REFERENCES employee
);
CREATE TEMP TABLE animal (
    id bigint PRIMARY KEY, species text NOT NULL, name text NOT NULL, enclosure text NOT NULL
);
CREATE TEMP TABLE feed (
    id bigint PRIMARY KEY, name text NOT NULL, unit text NOT NULL
);
CREATE TEMP TABLE ration (
    id bigint PRIMARY KEY, animal_id bigint NOT NULL REFERENCES animal,
    UNIQUE (id, animal_id)
);
CREATE TEMP TABLE ingredient (
    id bigint PRIMARY KEY, ration_id bigint NOT NULL REFERENCES ration,
    feed_id bigint NOT NULL REFERENCES feed, quantity numeric NOT NULL CHECK (quantity > 0)
);
CREATE TEMP TABLE task (
    id bigint PRIMARY KEY, date date NOT NULL, animal_id bigint NOT NULL,
    enclosure text NOT NULL, ration_id bigint NOT NULL,
    keeper_id bigint NOT NULL REFERENCES employee, planned_time time NOT NULL,
    composition jsonb NOT NULL,
    FOREIGN KEY (ration_id, animal_id) REFERENCES ration (id, animal_id)
);
CREATE TEMP TABLE completion (
    task_id bigint PRIMARY KEY REFERENCES task, completed_at timestamptz NOT NULL,
    performer_id bigint NOT NULL REFERENCES employee, comment text
);

INSERT INTO animal VALUES (2, 'Слон', 'Боня', 'В-2');
INSERT INTO employee VALUES (1, 'Иванов', 'ivanov', 'fixture', 'keeper');
INSERT INTO feed VALUES (1, 'Сено', 'кг'), (2, 'Овощи', 'кг');
INSERT INTO ration VALUES (3, 2);
INSERT INTO ingredient VALUES (1, 3, 1, 10), (2, 3, 2, 1);

INSERT INTO task
SELECT v.id, '2026-12-02', a.id, a.enclosure, r.id, e.id, v.planned_time,
       jsonb_agg(jsonb_build_object('feed_id', f.id, 'name', f.name,
                 'unit', f.unit, 'quantity', i.quantity) ORDER BY i.id)
FROM (VALUES (6, TIME '11:00'), (7, TIME '15:00')) v(id, planned_time)
JOIN employee e ON e.id = 1 AND e.role = 'keeper'
JOIN animal a ON a.id = 2
JOIN ration r ON r.animal_id = a.id AND r.id = 3
JOIN ingredient i ON i.ration_id = r.id
JOIN feed f ON f.id = i.feed_id
GROUP BY v.id, v.planned_time, a.id, r.id, e.id;

INSERT INTO completion VALUES (6, '2026-12-02 12:00+05', 1, 'Без замечаний');
UPDATE ingredient SET quantity = 12 WHERE id = 1;
