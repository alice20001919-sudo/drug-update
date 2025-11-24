# Drug regulatory tracker

自动化跟踪 FDA、EMA、PMDA、NMPA 的药物申报/批准信息，落地到 SQLite 并生成每日中文摘要。

## 快速开始

1. 安装依赖：

```bash
pip install -r requirements.txt
```

2. 运行一次收集与日报生成（默认使用昨天作为起始日期，今天作为日报日期）：

```bash
python -m drug_update.main --db data/regulatory.db
```

生成的日报默认写入 `reports/report-YYYY-MM-DD.md`。

可选参数：

- `--since YYYY-MM-DD` 指定抓取起始日期。
- `--target-date YYYY-MM-DD` 指定日报日期。
- `--report PATH` 指定日报输出路径。

## 生成 Word 日报（.docx）

- 新增依赖：`python-docx`（已写入 `requirements.txt`）。如果之前安装过依赖，请再次执行：

  ```bash
  pip install -r requirements.txt
  ```

- 使用 SQLite 中的历史数据生成 Word 日报：

  ```bash
  python -m drug_update.make_report \
    --db data/regulatory.db \
    --since 2024-06-01 \
    --target-date 2024-06-07 \
    --out reports/reg_report_2024-06-07.docx
  ```

- Windows PowerShell 示例命令：

  ```powershell
  python -m drug_update.make_report `
    --db data\regulatory.db `
    --since 2024-06-01 `
    --target-date 2024-06-07 `
    --out reports\reg_report_2024-06-07.docx
  ```

## 目录结构

- `src/drug_update/sources/`：按监管机构实现的采集器（FDA openFDA、EMA 新闻 RSS、日本 PMDA 批准列表、中国 NMPA 监管动态）。
- `src/drug_update/database.py`：SQLite 表结构与去重入库逻辑（基于 `source` + `source_id` 唯一索引）。
- `src/drug_update/pipeline.py`：拉取-存储-生成日报的流水线封装。
- `src/drug_update/reporter.py`：按地区分组生成中文 Markdown 日报。
- `tests/`：基础单元测试，验证去重与日报格式。

## 调度建议

- 将命令写入 cron 或 CI 计划任务，例如：

```cron
0 8 * * * /usr/bin/python -m drug_update.main --db /data/regulatory.db --target-date $(date +\%F) --since $(date -d 'yesterday' +\%F)
```

- 报告可通过邮件、IM 机器人或静态站点进一步分发。

## 说明

各官方站点的页面结构与数据字段可能变化，采集器采用保守的解析与容错日志，若发现字段缺失或结构调整，可在对应 `source` 类中调整解析逻辑或改用新的官方 API/RSS。
