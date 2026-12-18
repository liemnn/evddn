\set etl_pw `echo "$ETL_WRITER_PASSWORD"`
\set api_pw `echo "$API_READER_PASSWORD"`
\set bi_pw `echo "$BI_READER_PASSWORD"`

-- 1. Tạo các schema chuẩn cho DWH
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mdm;
CREATE SCHEMA IF NOT EXISTS mart;

-- 2. Tạo các tài khoản theo vai trò
CREATE ROLE etl_writer LOGIN PASSWORD :'etl_pw';
CREATE ROLE api_reader LOGIN PASSWORD :'api_pw';
CREATE ROLE bi_reader  LOGIN PASSWORD :'bi_pw';

-- Thu hồi quyền mặc định trên schema public
REVOKE ALL ON SCHEMA public FROM PUBLIC;

-- 3. Phân quyền cho etl_writer (đọc/ghi staging, mdm, mart)
GRANT USAGE, CREATE ON SCHEMA staging, mdm, mart TO etl_writer;
ALTER DEFAULT PRIVILEGES IN SCHEMA staging, mdm, mart
  GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON TABLES TO etl_writer;
ALTER DEFAULT PRIVILEGES IN SCHEMA staging, mdm, mart
  GRANT USAGE, SELECT ON SEQUENCES TO etl_writer;

-- 4. Phân quyền cho api_reader (chỉ đọc mdm và mart)
GRANT USAGE ON SCHEMA mdm, mart TO api_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA mdm, mart
  GRANT SELECT ON TABLES TO api_reader;

-- 5. Phân quyền cho bi_reader (chỉ đọc mart)
GRANT USAGE ON SCHEMA mart TO bi_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA mart
  GRANT SELECT ON TABLES TO bi_reader;

-- 6. Bảng master data mẫu cho endpoint /api/v1/master-data/units
CREATE TABLE IF NOT EXISTS mdm.dim_units (
    unit_id       BIGSERIAL PRIMARY KEY,
    unit_code     VARCHAR(50) NOT NULL UNIQUE,
    unit_name     VARCHAR(255) NOT NULL,
    parent_code   VARCHAR(50),
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON TABLE mdm.dim_units TO api_reader;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE mdm.dim_units TO etl_writer;
GRANT USAGE, SELECT ON SEQUENCE mdm.dim_units_unit_id_seq TO etl_writer;

INSERT INTO mdm.dim_units (unit_code, unit_name, parent_code)
VALUES
    ('ROOT', 'Tổng công ty', NULL),
    ('KHOI_CN', 'Khối Công nghệ thông tin', 'ROOT'),
    ('KHOI_TC', 'Khối Tài chính - Kế toán', 'ROOT')
ON CONFLICT (unit_code) DO NOTHING;