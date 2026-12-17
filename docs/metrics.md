# Metrics and format v1 / 指标与数据格式 v1

## Wire contract / 输入契约

A UTF-8 JSON plan and a UTF-8 JSON Lines trace. No BOM, comments, duplicate properties, unknown keys, non-finite numbers or blank records. LF and CRLF work. Each plan and each trace line must fit in 16,384 bytes including line endings. A valid last object may omit the final newline. An empty trace is a valid audit with all slots missing.

计划为一个 UTF-8 JSON 对象。事件文件每行一个 UTF-8 JSON 对象。禁止 BOM、注释、重复属性、未登记字段、非有限数和空白行。接受 LF 与 CRLF，末行可无换行。计划文件与单条事件各限 16384 字节，含换行。空事件文件意味着全缺失。

```json
{"schema_version":1,"run_id":"00000000000000ab","channels":2,"slots":3,"period_ns":1000000000,"deadline_ns":200000000,"stagger":true}
```

```jsonl
{"run_id":"00000000000000ab","channel":0,"slot":0,"status":"done","start_ns":0,"finish_ns":200000000}
{"run_id":"00000000000000ab","channel":1,"slot":0,"status":"done","start_ns":600000000,"finish_ns":700000001}
{"run_id":"00000000000000ab","channel":0,"slot":1,"status":"dropped"}
{"run_id":"00000000000000ab","channel":1,"slot":2,"status":"error"}
```

This example plans 6, completes 2, has 1 on time, 1 late, 4 missing. The second job is late by 1 ns. / 上例计划 6 个，完成 2 个，按时 1 个、超时 1 个、缺失 4 个。第二个任务晚了 1 纳秒。

- All schema fields shown are required for their status. All counts and times are integers, excluding booleans. Schema version must be 1. / 按终态严格要求相应字段，计数和时间仅接受整数，布尔值不能当整数使用。
- `run_id` is an opaque 16-character lowercase hex identifier, shared by the plan and all events. It detects mismatched IDs but does not authenticate or hash the plan. / 运行编号为 16 位小写十六进制。编号一致不能证明计划未被修改。
- `channels` C ranges from 1 to 4096, `slots` S from 1 to 1,000,000,000 **per channel**. All lanes share one period P and budget B, both positive ns. The duration, last deadline and timestamps must fit in nonnegative signed 64-bit nanoseconds. / 每路计划数相同，周期与预算均为正整数纳秒。时长、末次截止时刻与记录时间均须在 64 位有符号非负范围内。
- `stagger` is boolean. For channel c and slot k, both zero-based, due = k × P + floor(c × P / C) when staggered and k × P when aligned. Deadline = due + B. / 错峰时每路相位为通道号乘周期除以路数向下取整。对齐模式相位为零。截止时刻等于计划时刻加预算。
- Execution order is unrestricted. Each (channel, slot) has at most one terminal event. Duplicate, out-of-range or mismatched keys invalidate the entire input. / 输入可乱序。每一通道与序号组合只允许一个终态。重复、越界或编号错配使整份输入无效。
- `done` requires due ≤ start_ns ≤ finish_ns. Time is relative to one shared monotonic origin. Prefetch is outside the analysis interval. `dropped` and `error` have no timing fields. / 完成记录必须满足计划时刻不晚于开始，开始不晚于完成。预取不计为分析开始。主动丢弃与错误不带时间字段。同一批次必须对齐时间基准。

## Counting / 统计规则

| Output | Definition / 定义 |
|---|---|
| planned | C × S overall, S per lane / 全局路数乘每路计划数，逐路为 S |
| completed | done events including late results / 含超时的所有完成结果 |
| on_time | finish_ns ≤ due + B, inclusive / 刚好在边界完成也算按时 |
| late | completed − on_time / 有完成结果但超过预算 |
| missing | no_record + dropped + errors / 无记录、主动丢弃和错误之和 |
| no_record | No terminal event, including silent lanes and tails / 整路静默和首尾空段都按计划计入 |
| on_time_rate | on_time / planned, fraction from 0 to 1 / 分母包括所有计划点 |
| completed_fps | completed / T, normalized by planned duration T = S × P / 1e9 seconds / 按计划时长归一的完成帧率 |
| effective_fps | on_time / T / 按时的有效分析帧率 |
| longest_missing | Longest consecutive slots without completion / 连续没有完成结果的最大计划点数 |
| longest_failed | Longest consecutive late or missing slots / 连续超时或缺失的最大计划点数 |
| slowest_channels | All lanes tied for minimum effective FPS / 有效帧率最低的全部通道，含并列 |
| passed | Every scheduled job completed on time / 所有计划点均按时完成 |

The ALL row sums counts and FPS, uses pooled completed samples for percentiles, and takes the largest per-lane streak. Streaks never cross lanes. Exception intervals are inclusive and coalesced by lane and reason. A single streak can span several reasons.

ALL 行对计数和帧率求和，延迟使用合并后的完成样本，连续长度取各路最大值。不同通道不拼接。异常区间首尾均包含，按通道和原因合并。一个连续失败段可跨多个原因。

## Timing and diagnosis / 计时与诊断

Latency = finish_ns − due. Start lag = start_ns − due. Service = finish_ns − start_ns. Percentiles use completed slots, including late ones. Sort nanoseconds, evaluate rank (n − 1) × q / 100, interpolate between neighboring observations, then convert to milliseconds. A single value is its own percentile. No results gives JSON null, empty CSV cells or a dash in text. The verdict uses integer timestamps before display rounding.

延迟从计划时刻算至完成。开始滞后从计划时刻算至开始。执行耗时从开始算至完成。P50、P95、P99 取所有已完成样本，按上面的秩做线性插值，再转换为毫秒。没有观测值时不报零。显示舍入不影响纳秒级判定。

Each late slot enters exactly one category, in priority order. / 超时按以下优先顺序归入唯一一类。

1. `late_start` — start lag > B. Check upstream or dispatch delays. / 开始时已超时，可检查上游与排队。
2. `late_work` — otherwise service > B. Check the timed processing steps. / 否则执行自身超过预算，可检查处理过程。
3. `late_combined` — otherwise the sum exceeds B. / 两段分别未超过预算，合计超时。

**Limits / 局限**　Missing telemetry and missing work can look identical. Completion after the nominal run duration is counted against its original slot, so normalized completion FPS can differ from observed wall-clock throughput. Compare backends only with equivalent measurement boundaries, input load and plans. The tool indexes recorded events in memory, not all planned slots. Very large traces may require external partitioning with boundary-aware aggregation.

日志中断与真实漏采可能表现相同。跨出计划时长的完成项仍归原序号，完成帧率不能代替墙钟吞吐。跨后端比较须保持相同的测量边界、输入负载和计划。内存用量随实际记录和异常区间增长。大文件未实现流式精确分位数，直接将切片分位数平均或忽略切片边界均不正确。
