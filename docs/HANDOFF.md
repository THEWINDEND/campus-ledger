# 交接记录

- 更新时间：2026-12-09 20:45
- 更新者（工具 + 模型）：Claude Code CLI + deepseek-flash
- 分支和所基于的提交：`feat/export`，基于 `2de845a`（M2 合并后），工作区干净

## 1. 现在做到哪

- M1（记账和查看）、M2（统计）、M3（导出）三个里程碑的代码都已完成。
- M2 已合并进 `main` 并打了 `m2` 标签。
- M3 在 `feat/export` 分支上完成，共两个提交：
  - `12904f4` 把 codearts 的交接技能配置搬进 `.codeartsdoer/skills/handoff/`；
  - `676fdd9` 实现 `ledger/exporter.py` 和 `export` 命令（任务 3.1），并勾掉 `docs/plan.md` 的 3.1。
- `export` 的行为：不给 `-m` 导出全部记录，给了就只导出该月；按日期从旧到新；列是日期、分类、金额(元)、说明；编码 `utf-8-sig`（带 BOM，Excel 打开中文不乱码）；文件已存在直接覆盖；成功后打印 `已导出 <N> 条记录到 <路径>`；写不进去时把 `OSError` 转成 `LedgerError`，退出码 2。
- `docs/plan.md` 的 3.2（README 使用说明）已在全新克隆里按 README 操作验证通过，已勾。
- 当前测试状态：`53 passed`。

## 2. 下一步（按顺序，写到能直接照做）

1. 把 `feat/export` 合并进 `main`、打 `v1.0.0` 标签：

   ```powershell
   git switch main
   git merge --no-ff feat/export -m "merge: M3 导出和文档（任务 3）"
   git tag v1.0.0
   ```

2. 从远端重新克隆一份，只照 README 跑一遍（`python -m venv` → `pip install -r requirements-dev.txt` → `pytest -q` → 三条用法命令）。
3. `git grep -n "sk-"` 确认仓库里没有 API Key。
4. 推送：`git push origin main`、`git push origin feat/export`、`git push origin feat/stats`、`git push origin --tags`。

## 3. 怎么验证

- `./.venv/Scripts/python -m pytest -q`：应显示 `53 passed`。
- 导出：

  ```powershell
  ./.venv/Scripts/python -m ledger --db demo.db add 12.5 午饭 -c 餐饮 -d 2026-12-01
  ./.venv/Scripts/python -m ledger --db demo.db export demo.csv
  ```

  应打印 `已导出 1 条记录到 demo.csv`，用 Excel 打开 `demo.csv` 中文正常、表头是"日期/分类/金额(元)/说明"。（Excel 打开这一步尚未亲手验证，只验证了文件以 BOM 开头、用 csv 模块读回内容正确。）

## 4. 已定的决定（不要推翻，有异议先问）

- 金额以"分"为单位存成整数（`ledger/money.py`），不用浮点数。
- 用户输入有误时一律抛 `LedgerError`，由 `cli.main()` 统一打印"错误：…"并返回退出码 2。不要在别处 `sys.exit()`。
- `stats.py`、`exporter.py` 里只放纯函数，不访问数据库；取数据用 `store.list_all()`。
- 日期和月份的校验写法：先 `strptime` 解析，再要求格式化回去和原文完全一致。这样 `2026-1-5`、`2026-13` 都会被拒绝。
- CSV 用带 BOM 的 UTF-8（`encoding="utf-8-sig"`），否则 Excel 打开中文会乱码。
- `export` 不给月份时导出全部记录，所以只在用户给了 `-m` 时才调用 `_parse_month()`（它没有输入时会抛错，不能顺手当默认值用）。
- 导出顺序在 `cmd_export()` 里用 `sorted(key=lambda r: (r.date, r.id))` 排，`write_csv()` 本身不排序，只负责写。
- 分类名同额排序用拼音序（`_pinyin_sort_key()`，借 GB2312 一级汉字的拼音排列），不是 Unicode 码点序。

## 5. 试过但不行的路

- `cli._parse_limit()` 最初用 `str.isdigit()` 判断条数是不是正整数：它会放过"²"这类字符，随后 `int()` 转换时程序直接崩溃。已改成先 `int()` 再捕获 `ValueError`。
- `cmd_stats()` 最初用 `args.month or 本月` 取月份，没有校验格式，非法月份被当成"没有记录"。凡是用户输入的日期、月份，都必须经过 `_parse_date()` 或 `_parse_month()`。
- 分类排序最初直接用 Python 默认的字符串比较，同额时"交通"排在"餐饮"前面，不符合中文习惯，改成拼音序。
- 导出最初想直接把 `write_csv()` 的返回值打印成"导出成功"，但需求要求带条数和路径，改成在 `cmd_export()` 里拼提示。

## 6. 已知问题

- `list` 没有分页，记录很多时只能靠 `-n` 控制条数。不在本期范围内。
- 没有修改和删除记录的命令，记错了只能直接改数据库。不在本期范围内。
- `export` 不做"目录不存在就自动创建"，路径写错会直接报"无法写入文件"。需求没要求创建目录。
- 没有在真正的 Excel 里打开过导出文件，只验证了 BOM 和内容。

## 7. 待确认的事

- 无。三个里程碑的需求都已实现，剩下的只是合并、打标签和推送。
