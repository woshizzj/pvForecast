# 07 Credentials Security

## 设计目标

定义 Tablestore AccessKey 的加载顺序、存放位置和泄露防护，保证真实凭证只在真实运行阶段被安全读取。

## 具体方案

凭证加载优先级：

1. 环境变量：
   - `TABLESTORE_ACCESS_KEY_ID`
   - `TABLESTORE_ACCESS_KEY_SECRET`
2. CSV 文件：
   - `config/secrets/aliyun_tablestore_credentials.csv`

CSV header 兼容：

- `AccessKey ID`, `AccessKey Secret`
- `AccessKeyId`, `AccessKeySecret`
- `access_key_id`, `access_key_secret`

解析器需要兼容：

- UTF-8 BOM
- leading/trailing spaces
- case differences
- underscores or spaces in column names

## 关键约束

- 不得把 AccessKey ID 或 AccessKey Secret 写入 YAML。
- 不得把 AccessKey 写入源码、README、测试、fixture、异常详情或日志。
- 不得打印 CSV 内容或完整环境变量。
- dry-run 不得要求密钥存在，不得读取真实 credential CSV。
- 单元测试只能使用临时 fake CSV。
- `config/secrets/` 必须通过 `.gitignore` 忽略真实文件，仅保留 `.gitkeep` 和 README。

## 边界情况

- 环境变量只提供一个字段时，应视为凭证缺失。
- CSV 文件不存在时，真实运行报清晰错误；dry-run 不报错。
- CSV header 无法识别时，真实运行报清晰错误，但错误信息不得包含凭证值。
- 真实密钥文件即使存在，也不应被测试自动读取。

## 待人工确认的问题

- 是否在 Phase 1 之前复制真实 AccessKey CSV；如复制，应仅放入 `config/secrets/aliyun_tablestore_credentials.csv` 并先确保 `.gitignore` 生效。
