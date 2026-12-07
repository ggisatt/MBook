-- 008_user_categories.sql
-- 支持用户自定义分类
-- 约定：user_id = 0 表示系统分类；其它值为用户私有分类
-- 说明：不加外键到 users，因为 0 不对应任何真实用户

ALTER TABLE categories
  ADD COLUMN user_id BIGINT UNSIGNED NOT NULL DEFAULT 0 AFTER id,
  ADD COLUMN created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ADD COLUMN updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
             ON UPDATE CURRENT_TIMESTAMP,
  ADD KEY idx_cat_owner (user_id, type, archived),
  DROP INDEX uk_cat_name,
  ADD UNIQUE KEY uk_cat_name (type, user_id, name);

INSERT IGNORE INTO schema_version (version, note) VALUES ('008', 'user custom categories');

-- ============================================================
-- 回滚（仅在开发环境使用；若已有跨用户同名分类会失败）
-- ============================================================
-- ALTER TABLE categories
--   DROP INDEX uk_cat_name,
--   ADD UNIQUE KEY uk_cat_name (type, name),
--   DROP INDEX idx_cat_owner,
--   DROP COLUMN user_id,
--   DROP COLUMN created_at,
--   DROP COLUMN updated_at;
