-- 006_insert_data.sql
-- 初始数据：admin 账号、17 个分类、4 个标签
-- 可重复执行（幂等）
-- 注意：password_hash 是真实密码的哈希，仓库请保持 private

-- ============================================================
-- 1. admin 账号 password:liurui
-- ============================================================
INSERT INTO users (email, password_hash, username, status)
SELECT 'liur2143@gmail.com',
       '$argon2id$v=19$m=65536,t=3,p=4$2QC5XN8PaJM9jq098V9whw$NPQfAFJ/iKfen6nHB+zm6qdl0NGhRdsTAGYopBAgpzo',
       'admin', 1
WHERE NOT EXISTS (
  SELECT 1 FROM users WHERE email = 'liur2143@gmail.com'
);

-- ============================================================
-- 2. 分类（user_id = 0 表示系统分类）
-- ============================================================
INSERT IGNORE INTO categories (name, type, icon, sort) VALUES
('餐饮', 'expense', 'food',          10),
('交通', 'expense', 'transport',     20),
('购物', 'expense', 'shopping',      30),
('住房', 'expense', 'housing',       40),
('娱乐', 'expense', 'entertainment', 50),
('医疗', 'expense', 'medical',       60),
('学习', 'expense', 'education',     70),
('通讯', 'expense', 'telecom',       80),
('人情', 'expense', 'gift',          90),
('旅行', 'expense', 'travel',       100),
('宠物', 'expense', 'pet',          110),
('其他', 'expense', 'other',        120);

INSERT IGNORE INTO categories (name, type, icon, sort) VALUES
('工资', 'income', 'salary',     10),
('奖金', 'income', 'bonus',      20),
('理财', 'income', 'investment', 30),
('兼职', 'income', 'parttime',   40),
('其他', 'income', 'other',      50);

-- ============================================================
-- 3. 标签（user_id 用查询得到，不写死自增 id）
-- ============================================================
INSERT IGNORE INTO tags (user_id, name)
SELECT id, '出差' FROM users WHERE email = 'liur2143@gmail.com'
UNION ALL SELECT id, '报销' FROM users WHERE email = 'liur2143@gmail.com'
UNION ALL SELECT id, '家庭' FROM users WHERE email = 'liur2143@gmail.com'
UNION ALL SELECT id, '朋友' FROM users WHERE email = 'liur2143@gmail.com';

-- ============================================================
-- 4. 开发用示例流水（当前已注释）
--    启用：删除本行下方紧邻的斜杠星号 与 结尾的星号斜杠
--    清理：DELETE FROM transactions WHERE note LIKE '[dev]%';
-- ============================================================
/*
DROP TEMPORARY TABLE IF EXISTS _dev_rows;

CREATE TEMPORARY TABLE _dev_rows (
  type   VARCHAR(8)  NOT NULL,
  amount BIGINT      NOT NULL,
  cat    VARCHAR(32) NOT NULL,
  days   INT         NOT NULL,
  note   VARCHAR(32) NOT NULL
);

INSERT INTO _dev_rows (type, amount, cat, days, note) VALUES
('expense',   3200, '餐饮',  3, '午饭'),
('expense',   2800, '餐饮',  2, '晚饭'),
('expense',   1800, '餐饮',  1, '早饭'),
('expense',   6000, '餐饮',  6, '外卖'),
('expense',   4200, '餐饮', 40, '外卖'),
('expense',   3100, '餐饮', 55, '聚餐'),
('expense',    600, '交通',  2, '地铁'),
('expense',   2400, '交通',  6, '打车'),
('expense',   5600, '交通', 60, '高铁'),
('expense',  12900, '购物',  8, '日用品'),
('expense',  39900, '购物', 15, '运动鞋'),
('expense', 250000, '住房', 20, '房租'),
('expense',   8800, '住房', 20, '水电'),
('expense',   4500, '娱乐',  9, '电影'),
('expense',   3000, '娱乐', 25, '游戏'),
('expense',  15000, '医疗', 12, '门诊'),
('expense',   6800, '医疗', 12, '药品'),
('expense',   5900, '学习', 30, '技术书'),
('expense',  39900, '学习', 35, '网课'),
('expense',   9900, '通讯', 30, '话费'),
('expense',  20000, '人情', 18, '朋友生日'),
('expense',  66600, '旅行', 45, '酒店'),
('expense', 120000, '旅行', 46, '机票'),
('expense',   8900, '宠物', 22, '猫粮'),
('expense',   2100, '其他', 70, '罚单'),
('income',   850000, '工资', 30, '月薪'),
('income',   850000, '工资', 60, '月薪'),
('income',   120000, '奖金', 25, '季度奖'),
('income',     3500, '理财', 15, '利息'),
('income',    50000, '兼职', 50, '外快');

INSERT INTO transactions
  (user_id, type, amount, category_id, occurred_day, note, client_uuid)
SELECT
  u.id,
  r.type,
  r.amount,
  c.id,
  DATE_SUB(CURDATE(), INTERVAL r.days DAY),
  CONCAT('[dev] ', r.note),
  UUID()
FROM users u
JOIN _dev_rows r
JOIN categories c
  ON c.name = r.cat
 AND c.type = r.type
 AND c.user_id = 0
WHERE u.email = 'liur2143@gmail.com'
  AND NOT EXISTS (
    SELECT 1 FROM transactions WHERE note LIKE '[dev]%'
  );

DROP TEMPORARY TABLE _dev_rows;
*/

-- ============================================================
-- 5. 版本记录
-- ============================================================
INSERT IGNORE INTO schema_version (version, note)
VALUES ('006', 'seed admin, categories, tags');
