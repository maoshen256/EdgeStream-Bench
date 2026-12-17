# Where this audit fits / 工具分工

| Question / 要回答的问题 | Useful evidence / 建议使用的证据 |
|---|---|
| How fast does a model run? 模型推理有多快？ | [OpenVINO Benchmark Tool](https://docs.openvino.ai/2025/get-started/learn-openvino/openvino-samples/benchmark-tool.html) measures model throughput and latency. 可查看模型吞吐与延迟。 |
| What is happening in a live pipeline? 实时管线状态如何？ | [DeepStream](https://docs.nvidia.com/deepstream/text/DS_ref_app_deepstream) provides performance measurements in a running application. 可结合应用中的性能统计。 |
| Where does latency accumulate? 延迟在哪里累积？ | [GStreamer latency tracer](https://gstreamer.freedesktop.org/documentation/coretracers/latency.html) can trace pipelines and elements. 可查管线与组件延迟。 |
| Did every intended job meet its budget? 每个计划点是否按时完成？ | EdgeStream-Bench reconciles an independently recorded plan and final events after the run. 逐路核对事前计划与终态记录，保留未出现的计划点。 |

These tools can complement one another. A throughput counter alone may miss a silent stream. Other systems can also implement deadline checks. The portable plan and reproducible offline report are the focus here. A native log needs a mapping to [the event format](metrics.md) before it can be audited. This comparison covers documented capabilities, with no performance ranking.

各工具可以配合使用。逐路截止时间统计已有其他实现。本工具聚焦于可携带的独立计划与离线复核。不同后端的原始日志需先转换为约定格式。上表没有比较硬件性能。
