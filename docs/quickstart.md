# Quick start / 快速入门

## 1. Run from source / 从源码运行

Use Python 3.10+ from the project root. No installation or downloads. Windows can use `py -3` and Linux can use `python3` instead of `python`. The flags disable bytecode writes and automatic site package loading.

在工程根目录运行。无需安装和下载。`-B` 禁止写入字节码，`-S` 禁止自动加载 site 包。Windows 可以换用 `py -3`，Linux 可以换用 `python3`。

```sh
python -B -S -m edgestream_bench --version
python -B -S -m edgestream_bench audit examples/skew/plan.json examples/skew/events.jsonl --out-dir runs/first-audit
```

Expect FAIL, 32/40 on time, slowest channel 3. The default command still exits 0. An existing output directory is refused. Choose a new name for each invocation.

预期得到 FAIL，按时数 32/40，最慢通道 3。默认生成有效报告就返回 0。工具拒绝向已有目录写入，请为每轮选择新名称。

## 2. Check a deliberately incomplete trace / 验证漏采

```sh
python -B -S -m edgestream_bench demo runs/input-gaps --case gaps
python -B -S -m edgestream_bench audit runs/input-gaps/plan.json runs/input-gaps/events.jsonl --check --out-dir runs/result-gaps
```

The second command intentionally exits **1**. Channel 2 has no events. Channel 1 shows leading, internal and trailing gaps. Missing = 15 absent records + 1 dropped + 1 error. Channel 0 has one late completion.

第二条命令应返回 **1**。通道 2 完全没有记录。通道 1 在开头、中段和末尾都缺失。共缺失 17 个计划点，其中 15 个无记录、1 个主动丢弃、1 个执行错误。通道 0 有 1 个超时结果。

## 3. Export and compare / 导出与比较

```sh
python -B -S -m edgestream_bench demo runs/input-ok --case clean
python -B -S -m edgestream_bench audit runs/input-ok/plan.json runs/input-ok/events.jsonl --format json --check
python -B -S -m edgestream_bench audit examples/skew/plan.json examples/skew/events.jsonl --format csv
```

| File / 文件 | Use / 用途 |
|---|---|
| report.txt | Compact verdict with first 12 exception intervals / 结论、各路摘要及前 12 个异常区间 |
| report.json | Full plan, totals, all lanes, all reasons / 计划、总计、逐路指标与全部异常 |
| summary.csv | ALL row then one row per channel / 总计行和逐通道行 |
| exceptions.csv | All failing ranges by channel and reason / 分路、分原因的异常区间 |

Use file outputs for exact UTF-8 and LF bytes. A failed write may leave an incomplete output directory. Discard it and choose a fresh directory. Never interpret an I/O failure as a timing verdict.

需要严格比对字节时请使用工具写出的文件。写盘失败可能留下不完整目录，应换新目录重跑。遇到 I/O 错误不能据此判定性能。

## 4. Integrate an existing workload / 接入已有任务

1. Freeze the plan before the run. Generate an anonymous ID locally with `secrets.token_hex(8)`. Keep the plan immutable. / 先固定计划，生成匿名运行编号，保存原计划。
2. Assign the channel and planned slot **before** queueing. Preserve skipped sequence numbers. / 先分配通道号和计划序号，再入队。跳过的序号不能重排。
3. Capture relative monotonic nanoseconds at analysis start and completion. Emit a single final event per key. / 用同一单调时钟记录分析开始和完成的相对纳秒数，每个键只写一条终态记录。
4. Close the trace after all intended completions or timeouts. Audit the frozen plan against the final trace. / 在完成或超时后封存记录，使用原计划对账。日志截断和真实漏采可能表现相同。
5. Keep paths, stream addresses, images, labels, identities, model outputs and exception details out of the trace. / 输入不应包含路径、流地址、图像、标签、身份、检测结果或原始错误文本。

See [Metrics / 指标与契约](metrics.md) before adapting a backend. No native importers are included.
