-- 006_seed_categories.sql  初始分类字典
INSERT INTO categories (name, type, icon, sort) VALUES
('餐饮', 'expense', 'food',          10),
('交通', 'expense', 'transport',     20),
('购物', 'expense', 'shopping',      30),
('居家', 'expense', 'home',          40),
('娱乐', 'expense', 'entertainment', 50),
('医疗', 'expense', 'medical',       60),
('学习', 'expense', 'education',     70),
('通讯', 'expense', 'telecom',       80),
('人情', 'expense', 'gift',          90),
('旅行', 'expense', 'travel',       100),
('其他', 'expense', 'other',        110);

INSERT INTO categories (name, type, icon, sort) VALUES
('工资', 'income', 'salary',     10),
('奖金', 'income', 'bonus',      20),
('理财', 'income', 'investment', 30),
('兼职', 'income', 'parttime',   40),
('其他', 'income', 'other',      50);

INSERT IGNORE INTO schema_version (version, note) VALUES ('006', 'seed categories');
