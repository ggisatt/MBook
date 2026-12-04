-- 004_transactions.sql  流水表
CREATE TABLE transactions (
  id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id      BIGINT UNSIGNED NOT NULL,
  type         ENUM('expense','income') NOT NULL,
  amount       BIGINT          NOT NULL COMMENT '单位：分，恒为正',
  category_id  BIGINT UNSIGNED NOT NULL,
  occurred_day DATE            NOT NULL,
  note         VARCHAR(255)    NULL,
  client_uuid  CHAR(36)        NOT NULL COMMENT '幂等键',
  created_at   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at   DATETIME        NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_tx_client (client_uuid),
  KEY idx_tx_list (user_id, occurred_day, id),
  KEY idx_tx_cat  (user_id, category_id, occurred_day),
  KEY idx_tx_amt  (user_id, amount),
  CONSTRAINT fk_tx_user     FOREIGN KEY (user_id)     REFERENCES users (id),
  CONSTRAINT fk_tx_category FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO schema_version (version, note) VALUES ('004', 'create transactions');
