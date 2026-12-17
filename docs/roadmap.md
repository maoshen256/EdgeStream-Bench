# Towards 0.2.0 / 开发路线

These are proposals. No simulation or scheduler ships in 0.1.0. Dates depend on test results and maintainer capacity.

| Proposed work / 计划 | Acceptance test / 验收方式 |
|---|---|
| Deterministic workload simulator / 可复现的负载模拟 | Specify a seed, service times, burst lengths, worker count and per-stream phases. Repeated runs must produce byte-identical events. 同参数同种子逐字节复现，模拟输出显式标记。 |
| Scheduling comparisons / 调度策略对比 | Replay identical demand with FIFO, round robin and earliest-deadline-first. Compare worst-stream effective FPS and lateness under both light load and overload. 用相同负载比较最慢路有效帧率、超时与连续失败，不预设赢家。 |
| Pluggable adapters / 可插拔适配器 | Define an explicit adapter contract for one frozen plan and anonymous terminal events. Test two independent fixture importers for missing keys, clock mismatch and duplicate slots. 用两种独立合成输入验证缺键、时钟冲突和重复点的处理。 |
| Scale and regression / 大规模验证 | Measure peak memory with long traces. Compare any incremental implementation against exact 0.1.0 results, including gaps spanning chunk boundaries. 先测内存，逐项对照当前精确结果，检查跨段漏采。 |

Keep synthetic results separate from device measurements. Publish a hardware example only if the input, measurement boundaries and distribution rights can be independently checked.
