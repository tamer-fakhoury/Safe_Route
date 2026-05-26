#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE EXTENSION IF NOT EXISTS postgis;
    CREATE EXTENSION IF NOT EXISTS postgis_topology;
    CREATE EXTENSION IF NOT EXISTS pgcrypto;

    CREATE TABLE IF NOT EXISTS organizations (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        name VARCHAR(255) NOT NULL,
        domain VARCHAR(255) UNIQUE,
        settings JSONB DEFAULT '{}',
        created_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS users (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        org_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
        full_name VARCHAR(255) NOT NULL,
        phone VARCHAR(20) UNIQUE NOT NULL,
        email VARCHAR(255) UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        role VARCHAR(20) NOT NULL CHECK (role IN ('system_admin','school_admin','driver','supervisor','parent')),
        fcm_token TEXT,
        is_active BOOLEAN DEFAULT TRUE,
        locale VARCHAR(10) DEFAULT 'ar',
        created_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS students (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        org_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
        parent_id UUID REFERENCES users(id) ON DELETE SET NULL,
        full_name VARCHAR(255) NOT NULL,
        grade VARCHAR(50),
        rfid_tag VARCHAR(50) UNIQUE,
        photo_url TEXT,
        home_location GEOGRAPHY(POINT, 4326),
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW()
    );

    CREATE INDEX idx_students_org ON students(org_id);
    CREATE INDEX idx_students_parent ON students(parent_id);
    CREATE INDEX idx_students_rfid ON students(rfid_tag);
    CREATE INDEX idx_students_location ON students USING GIST(home_location);

    CREATE TABLE IF NOT EXISTS buses (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        org_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
        plate_number VARCHAR(50) NOT NULL,
        capacity INT NOT NULL DEFAULT 30,
        driver_id UUID REFERENCES users(id) ON DELETE SET NULL,
        supervisor_id UUID REFERENCES users(id) ON DELETE SET NULL,
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS routes (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        org_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
        bus_id UUID REFERENCES buses(id) ON DELETE SET NULL,
        name VARCHAR(255) NOT NULL,
        status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active','inactive')),
        created_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS route_stops (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        route_id UUID REFERENCES routes(id) ON DELETE CASCADE,
        student_id UUID REFERENCES students(id) ON DELETE CASCADE,
        sequence INT NOT NULL,
        location GEOGRAPHY(POINT, 4326),
        estimated_minutes_from_start INT DEFAULT 0,
        created_at TIMESTAMPTZ DEFAULT NOW(),
        UNIQUE(route_id, student_id)
    );

    CREATE INDEX idx_route_stops_route ON route_stops(route_id);
    CREATE INDEX idx_route_stops_location ON route_stops USING GIST(location);

    CREATE TABLE IF NOT EXISTS trips (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        route_id UUID REFERENCES routes(id) ON DELETE CASCADE,
        trip_date DATE NOT NULL DEFAULT CURRENT_DATE,
        status VARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled','in_progress','completed','cancelled')),
        started_at TIMESTAMPTZ,
        ended_at TIMESTAMPTZ,
        current_stop_index INT DEFAULT 0,
        created_at TIMESTAMPTZ DEFAULT NOW()
    );

    CREATE INDEX idx_trips_route_date ON trips(route_id, trip_date);

    CREATE TABLE IF NOT EXISTS attendance_logs (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        trip_id UUID REFERENCES trips(id) ON DELETE CASCADE,
        student_id UUID REFERENCES students(id) ON DELETE CASCADE,
        action VARCHAR(10) NOT NULL CHECK (action IN ('check_in','check_out')),
        timestamp TIMESTAMPTZ DEFAULT NOW(),
        location GEOGRAPHY(POINT, 4326),
        scanned_by UUID REFERENCES users(id) ON DELETE SET NULL,
        method VARCHAR(20) DEFAULT 'rfid' CHECK (method IN ('rfid','manual','face'))
    );

    CREATE INDEX idx_attendance_trip ON attendance_logs(trip_id);
    CREATE INDEX idx_attendance_student ON attendance_logs(student_id);

    CREATE TABLE IF NOT EXISTS geofence_events (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        trip_id UUID REFERENCES trips(id) ON DELETE CASCADE,
        student_id UUID REFERENCES students(id) ON DELETE CASCADE,
        parent_id UUID REFERENCES users(id) ON DELETE SET NULL,
        triggered_at TIMESTAMPTZ DEFAULT NOW(),
        acknowledged BOOLEAN DEFAULT FALSE,
        distance_meters NUMERIC(10,2)
    );

    CREATE TABLE IF NOT EXISTS absences (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        student_id UUID REFERENCES students(id) ON DELETE CASCADE,
        trip_id UUID REFERENCES trips(id) ON DELETE SET NULL,
        date DATE NOT NULL DEFAULT CURRENT_DATE,
        reported_by UUID REFERENCES users(id) ON DELETE SET NULL,
        reason VARCHAR(255),
        created_at TIMESTAMPTZ DEFAULT NOW(),
        UNIQUE(student_id, date)
    );

    INSERT INTO organizations (name, domain) VALUES ('Demo School', 'demo.saferoute.app')
        ON CONFLICT DO NOTHING;

    INSERT INTO users (org_id, full_name, phone, email, password_hash, role)
    VALUES (
        (SELECT id FROM organizations WHERE domain='demo.saferoute.app'),
        'Admin',
        '+966500000000',
        'admin@saferoute.app',
        'PLACEHOLDER_HASH',
        'system_admin'
    ) ON CONFLICT DO NOTHING;
EOSQL
