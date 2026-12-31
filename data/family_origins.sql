PRAGMA foreign_keys = ON;

BEGIN IMMEDIATE;

CREATE TABLE schema_version (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    version INTEGER NOT NULL,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO schema_version (singleton, version) VALUES (1, 1);

CREATE TABLE locations (
    location_id TEXT PRIMARY KEY
        CHECK (location_id GLOB 'L[0-9][0-9][0-9][0-9][0-9][0-9]'),
    place_name TEXT NOT NULL CHECK (length(trim(place_name)) > 0),
    historical_name TEXT,
    modern_name TEXT,
    country TEXT,
    region TEXT,
    latitude REAL,
    longitude REAL,
    valid_from TEXT,
    valid_to TEXT,
    notes TEXT
);

CREATE TABLE sources (
    source_id TEXT PRIMARY KEY
        CHECK (source_id GLOB 'S[0-9][0-9][0-9][0-9][0-9][0-9]'),
    source_type TEXT NOT NULL CHECK (length(trim(source_type)) > 0),
    title_or_description TEXT NOT NULL
        CHECK (length(trim(title_or_description)) > 0),
    creator_or_archive TEXT,
    collection TEXT,
    reference_number TEXT,
    record_date TEXT,
    repository_or_url TEXT,
    access_date TEXT,
    original_file_reference TEXT,
    page_or_image_reference TEXT,
    transcription_status TEXT,
    reliability_notes TEXT
);

CREATE TABLE people (
    person_id TEXT PRIMARY KEY
        CHECK (person_id GLOB 'P[0-9][0-9][0-9][0-9][0-9][0-9]'),
    primary_name TEXT NOT NULL CHECK (length(trim(primary_name)) > 0),
    given_names TEXT,
    surname TEXT,
    name_variants TEXT,
    sex_or_recorded_gender TEXT,
    birth_date TEXT,
    birth_date_precision TEXT
        CHECK (
            birth_date_precision IS NULL
            OR birth_date_precision IN (
                'exact', 'year', 'month', 'circa', 'before', 'after', 'range'
            )
        ),
    birth_place_id TEXT REFERENCES locations(location_id) ON DELETE RESTRICT,
    death_date TEXT,
    death_date_precision TEXT
        CHECK (
            death_date_precision IS NULL
            OR death_date_precision IN (
                'exact', 'year', 'month', 'circa', 'before', 'after', 'range'
            )
        ),
    death_place_id TEXT REFERENCES locations(location_id) ON DELETE RESTRICT,
    notes TEXT,
    research_status TEXT NOT NULL
        CHECK (
            research_status IN (
                'Verified', 'Probable', 'Possible', 'Disputed', 'Rejected'
            )
        ),
    created_at TEXT,
    updated_at TEXT,
    CHECK (
        (birth_date IS NULL AND birth_date_precision IS NULL)
        OR (birth_date IS NOT NULL AND birth_date_precision IS NOT NULL)
    ),
    CHECK (
        (death_date IS NULL AND death_date_precision IS NULL)
        OR (death_date IS NOT NULL AND death_date_precision IS NOT NULL)
    )
);

CREATE TABLE events (
    event_id TEXT PRIMARY KEY
        CHECK (event_id GLOB 'E[0-9][0-9][0-9][0-9][0-9][0-9]'),
    person_id TEXT NOT NULL REFERENCES people(person_id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL CHECK (length(trim(event_type)) > 0),
    event_date TEXT,
    date_precision TEXT
        CHECK (
            date_precision IS NULL
            OR date_precision IN (
                'exact', 'year', 'month', 'circa', 'before', 'after', 'range'
            )
        ),
    location_id TEXT REFERENCES locations(location_id) ON DELETE RESTRICT,
    description TEXT,
    research_status TEXT NOT NULL
        CHECK (
            research_status IN (
                'Verified', 'Probable', 'Possible', 'Disputed', 'Rejected'
            )
        ),
    CHECK (
        (event_date IS NULL AND date_precision IS NULL)
        OR (event_date IS NOT NULL AND date_precision IS NOT NULL)
    )
);

CREATE TABLE relationships (
    relationship_id TEXT PRIMARY KEY
        CHECK (relationship_id GLOB 'R[0-9][0-9][0-9][0-9][0-9][0-9]'),
    person_1_id TEXT NOT NULL REFERENCES people(person_id) ON DELETE RESTRICT,
    person_2_id TEXT NOT NULL REFERENCES people(person_id) ON DELETE RESTRICT,
    relationship_type TEXT NOT NULL CHECK (length(trim(relationship_type)) > 0),
    start_date TEXT,
    end_date TEXT,
    research_status TEXT NOT NULL
        CHECK (
            research_status IN (
                'Verified', 'Probable', 'Possible', 'Disputed', 'Rejected'
            )
        ),
    notes TEXT,
    CHECK (person_1_id <> person_2_id)
);

CREATE TABLE person_sources (
    person_id TEXT NOT NULL REFERENCES people(person_id) ON DELETE RESTRICT,
    source_id TEXT NOT NULL REFERENCES sources(source_id) ON DELETE RESTRICT,
    locator TEXT NOT NULL DEFAULT '',
    notes TEXT,
    PRIMARY KEY (person_id, source_id, locator)
);

CREATE TABLE event_sources (
    event_id TEXT NOT NULL REFERENCES events(event_id) ON DELETE RESTRICT,
    source_id TEXT NOT NULL REFERENCES sources(source_id) ON DELETE RESTRICT,
    locator TEXT NOT NULL DEFAULT '',
    notes TEXT,
    PRIMARY KEY (event_id, source_id, locator)
);

CREATE TABLE relationship_sources (
    relationship_id TEXT NOT NULL
        REFERENCES relationships(relationship_id) ON DELETE RESTRICT,
    source_id TEXT NOT NULL REFERENCES sources(source_id) ON DELETE RESTRICT,
    locator TEXT NOT NULL DEFAULT '',
    notes TEXT,
    PRIMARY KEY (relationship_id, source_id, locator)
);

CREATE INDEX events_person_id_idx ON events(person_id);
CREATE INDEX events_location_id_idx ON events(location_id);
CREATE INDEX relationships_person_1_id_idx ON relationships(person_1_id);
CREATE INDEX relationships_person_2_id_idx ON relationships(person_2_id);

COMMIT;
