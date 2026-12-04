-- 005_transaction_tags.sql  流水-标签多对多（每条流水最多 3 个标签由应用层限制）
CREATE TABLE transaction_tags (
  transaction_id BIGINT UNSIGNED NOT NULL,
  tag_id         BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (transaction_id, tag_id),
  KEY idx_tt_tag (tag_id),
  CONSTRAINT fk_tt_tx  FOREIGN KEY (transaction_id) REFERENCES transactions (id) ON DELETE CASCADE,
  CONSTRAINT fk_tt_tag FOREIGN KEY (tag_id)         REFERENCES tags (id)         ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO schema_version (version, note) VALUES ('005', 'create transaction_tags');
