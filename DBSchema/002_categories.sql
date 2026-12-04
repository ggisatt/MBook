-- 002_categories.sql  分类字典（全局共用，单层）
CREATE TABLE categories (
  id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name     VARCHAR(32)     NOT NULL,
  type     ENUM('expense','income') NOT NULL,
  icon     VARCHAR(32)     NULL,
  sort     INT             NOT NULL DEFAULT 0,
  archived TINYINT(1)      NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uk_cat_name (type, name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO schema_version (version, note) VALUES ('002', 'create categories');
