-- 000_schema_version.sql  数据库版本记录，必须最先执行
CREATE TABLE IF NOT EXISTS schema_version (
  version    VARCHAR(32)  NOT NULL,
  note       VARCHAR(255) NULL,
  applied_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO schema_version (version, note) VALUES ('000', 'create schema_version');
