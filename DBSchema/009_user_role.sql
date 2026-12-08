-- 009_user_role.sql
-- 给用户表加角色字段，区分普通用户与管理员
-- 约定：role = 'admin' 可管理系统分类及所有用户分类；'user' 只能管理自己的

ALTER TABLE users
  ADD COLUMN role VARCHAR(16) NOT NULL DEFAULT 'user' AFTER status;

-- 将现有管理员账号提升为 admin（只需执行一次，重复执行无副作用）
UPDATE users SET role = 'admin'
WHERE email = 'liur2143@gmail.com' AND role <> 'admin';

INSERT IGNORE INTO schema_version (version, note)
VALUES ('009', 'add users.role');

-- ============================================================
-- 回滚（仅在开发环境使用）
-- ============================================================
-- ALTER TABLE users DROP COLUMN role;
-- DELETE FROM schema_version WHERE version = '009';
