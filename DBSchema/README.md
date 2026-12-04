# DBSchema

MBook 数据库建表脚本，按文件名顺序执行。

| 文件 | 内容 | 依赖 |
|---|---|---|
| `000_schema_version.sql` | 版本记录表 | — |
| `001_users.sql` | 用户 | 000 |
| `002_categories.sql` | 分类字典 | 000 |
| `003_tags.sql` | 标签 | 001 |
| `004_transactions.sql` | 流水 | 001、002 |
| `005_transaction_tags.sql` | 流水↔标签 | 003、004 |
| `006_seed_categories.sql` | 初始分类 | 002 |

顺序不能乱：外键要求被引用的表先存在。

## 执行

```bash
cat DBSchema/*.sql | mysql -u mbook -p mbook
```

## 验证

```bash
mysql -u mbook -p mbook -e "SHOW TABLES;"
mysql -u mbook -p mbook -e "SELECT * FROM schema_version;"
mysql -u mbook -p mbook -e "SELECT type, COUNT(*) n FROM categories GROUP BY type;"
```

预期：6 张表、7 行版本记录、支出 11 条 + 收入 5 条。

## 注意

- 脚本**不幂等**，重复执行 `CREATE TABLE` 会报错。
- 重置开发库：

  ```sql
  SET FOREIGN_KEY_CHECKS = 0;
  DROP TABLE IF EXISTS transaction_tags, transactions, tags, categories, users, schema_version;
  SET FOREIGN_KEY_CHECKS = 1;
  ```

- 改表不改旧文件，新增 `007_xxx.sql`。
- MySQL 5.7 的 `CHECK` 只解析不执行，业务校验放应用层。
