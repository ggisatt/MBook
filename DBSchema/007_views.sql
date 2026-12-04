-- 007_views.sql
-- 报表视图 + 金额非负检查
-- 依赖：004_transactions.sql、005_transaction_tags.sql
-- 说明：使用 CREATE OR REPLACE VIEW，可重复执行

-- ------------------------------------------------------------
-- 1. 流水明细：流水 + 分类名 + 标签列表
-- 标签用相关子查询聚合，避免 GROUP BY 触发 ONLY_FULL_GROUP_BY
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW v_transaction_detail AS
SELECT
  t.id,
  t.user_id,
  t.type,
  t.amount,
  t.occurred_day,
  t.note,
  t.category_id,
  c.name AS category_name,
  c.icon AS category_icon,
  (SELECT GROUP_CONCAT(tg.name ORDER BY tg.name SEPARATOR ',')
     FROM transaction_tags tt
     JOIN tags tg ON tg.id = tt.tag_id
    WHERE tt.transaction_id = t.id) AS tag_names,
  t.created_at,
  t.updated_at,
  t.deleted_at
FROM transactions t
JOIN categories c ON c.id = t.category_id;

-- ------------------------------------------------------------
-- 2. 月度汇总：月份 × 类型 × 分类
-- 已排除软删除记录
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW v_monthly_summary AS
SELECT
  t.user_id,
  DATE_FORMAT(t.occurred_day, '%Y-%m') AS month,
  t.type,
  t.category_id,
  c.name        AS category_name,
  COUNT(*)      AS tx_count,
  SUM(t.amount) AS total_amount
FROM transactions t
JOIN categories c ON c.id = t.category_id
WHERE t.deleted_at IS NULL
GROUP BY t.user_id, month, t.type, t.category_id, c.name;

-- ------------------------------------------------------------
-- 3. 标签使用情况：使用次数 + 最近使用日期
-- 用于"最近使用"排序
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW v_tag_usage AS
SELECT
  tg.id,
  tg.user_id,
  tg.name,
  COUNT(t.id)         AS usage_count,
  MAX(t.occurred_day) AS last_used_day
FROM tags tg
LEFT JOIN transaction_tags tt ON tt.tag_id = tg.id
LEFT JOIN transactions t
       ON t.id = tt.transaction_id
      AND t.deleted_at IS NULL
GROUP BY tg.id, tg.user_id, tg.name;

-- ------------------------------------------------------------
-- 4. 金额必须为正
-- 注意：MySQL 5.7 会解析但忽略 CHECK，不报错也不存储；
--       升级到 8.0 后需要重新添加一次才会生效。
-- ------------------------------------------------------------
ALTER TABLE transactions
  ADD CONSTRAINT chk_tx_amount_positive CHECK (amount > 0);

INSERT IGNORE INTO schema_version (version, note) VALUES ('007', 'create views');
