-- 001_users.sql  用户表
CREATE TABLE users (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  email         VARCHAR(255)    NOT NULL COMMENT '登录邮箱，小写存储',
  password_hash VARCHAR(255)    NOT NULL COMMENT 'argon2id 哈希',
  username      VARCHAR(32)     NOT NULL COMMENT '昵称',
  status        TINYINT         NOT NULL DEFAULT 1 COMMENT '1=正常 0=禁用',
  created_at    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO schema_version (version, note) VALUES ('001', 'create users');
