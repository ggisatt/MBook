-- users表 插入admin账户
INSERT INTO users (email, password_hash, username, status)
VALUES ('liur2143@gmail.com', '$argon2id$v=19$m=65536,t=3,p=4$2QC5XN8PaJM9jq098V9whw$NPQfAFJ/iKfen6nHB+zm6qdl0NGhRdsTAGYopBAgpzo', 'admin', 1);

-- categories表 插入类别信息
INSERT INTO categories (name, type, icon, sort) VALUES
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

INSERT INTO categories (name, type, icon, sort) VALUES
('工资', 'income', 'salary',     10),
('奖金', 'income', 'bonus',      20),
('理财', 'income', 'investment', 30),
('兼职', 'income', 'parttime',   40),
('其他', 'income', 'other',      50);

INSERT IGNORE INTO schema_version (version, note) VALUES ('006', 'seed categories');