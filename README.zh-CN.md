# EdgeStream-Bench

[English](README.md) · [快速入门](docs/quickstart.md) · [输入格式和指标](docs/metrics.md) · [复现实验](docs/reproduce.md)

**每一路都按时完成分析了吗？** 给出一份预先确定的周期采样计划和运行结束时的事件记录，EdgeStream-Bench 会逐路核对每个计划点。即便某一路没有留下任何记录，也能发现整路漏采。运行只需 Python 3.10 或以上版本的标准库。

## 总共完成 40 个任务，为什么仍有一路不合格？

以下是**合成演示**。4 路各每秒计划一次分析，持续 10 秒，单次预算 200 毫秒。40 个任务全部在窗口内完成，只有 32 个按时，按时率 80%。

| 通道 | 完成 | 按时 | 有效帧率 | 最长连续未按时 |
|---|---:|---:|---:|---:|
| 0 | 10 | 10 | 1.0 fps | 0 |
| 1 | 10 | 10 | 1.0 fps | 0 |
| 2 | 10 | 10 | 1.0 fps | 0 |
| **3** | **10** | **2** | **0.2 fps** | **8** |
| 合计 | 40 | 32 | 3.2 fps | 8 |

按完成量算有 4.0 fps，逐路验收却是 **FAIL**。通道 3 的前八个任务到期后 220 毫秒才开始，实际处理只用了 10 毫秒。可先查排队和调度延迟，再决定是否增购硬件。单看时序还无法锁定瓶颈。

## 从源码复现

在项目根目录执行。需要时把 `python` 换成 `python3`。

```sh
python -m edgestream_bench audit examples/skew/plan.json examples/skew/events.jsonl
```

默认生成有效报告就返回 0。加上 `--check` 后，出现超时或漏采返回 1。非法输入和读写失败返回 2。

在激活的独立虚拟环境里，可以用 pip 安装本地源码并验证正常案例。构建需要 setuptools 77.0.3 或更新版本。

```sh
python -m pip install .
edgestream-bench demo runs/clean --case clean
edgestream-bench audit runs/clean/plan.json runs/clean/events.jsonl --check --out-dir runs/clean-report
```

每次输出须使用新目录。报告包括文本、JSON、CSV 汇总及逐段异常清单。`gaps` 演示会同时出现整路静默和执行超时。[五项复现检查](docs/reproduce.md)列出了具体判据和退出码。

## 使用范围

采集前固定计划，在入队前分配通道和序号。所有时间使用同一单调时钟的相对纳秒数。只保留匿名编号。日志缺失与任务漏采可能产生相同记录。

可用于对比测量边界一致的后端，或作为性能回归测试的验收步骤。0.1.0 要求所有通道共用周期和截止预算，内存占用随实录事件增长。当前不采集视频、不执行推理、不调度实时任务，也不评价识别准确率。

[与其他工具的分工](docs/comparison.md) · [开发路线](docs/roadmap.md) · [版本说明](docs/release-0.1.0.md) · [贡献指南](CONTRIBUTING.md) · [安全反馈](SECURITY.md) · [MIT](LICENSE) · [第三方声明](THIRD_PARTY.md)
