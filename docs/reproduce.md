# Reproduce the release checks / 复现验收

Use an activated, clean Python 3.10+ virtual environment. Run from a source checkout. The install command may fetch the build backend. Auditing needs no network.

在新虚拟环境中从项目根目录执行。构建工具可能需要下载，审计本身离线运行。

```sh
python -B -S -m unittest discover -s tests -v
python -m pip install .
python -I tests/verify_install.py
```

The final command finds the installed console entry point and runs it in a new temporary directory with no source checkout on its import path. The script checks all five conditions below. Exit 0 from the script means that every expected outcome, including intentional failures, matched.

最后一条命令从临时空目录调用已安装的命令行程序，验证以下五种情况。脚本返回 0 表示包含预期失败在内的全部检查通过。

| Check / 检查 | Generated input / 输入 | Expected result / 预期 | CLI exit |
|---|---|---|---:|
| Normal / 正常 | clean | 40/40 on time | 0 |
| Invalid / 非法输入 | generated invalid JSONL object | rejected, no report directory / 拒绝并且不写报告 | 2 |
| Overrun / 执行超时 | gaps | one service overrun on stream 0 / 0 号通道 1 个执行超时 | 1 |
| Missing / 漏采 | gaps | 17 missing including all 10 slots on stream 2 / 17 个未完成，其中 2 号通道整路静默 | 1 |
| Starvation / 单路饥饿 | skew | 40 complete, 32 on time, stream 3 at 0.2 effective FPS / 3 号通道只有 2 个按时 | 1 |

Exit codes above use `audit --check`. Each fixture contributes two input and four output files. Run `python -B -S -m tests.reproduce` to inspect individual hashes. The combined SHA-256 for version 0.1.0 is

```text
1bc4e9289d8d1ccbb35cc5c6ead991654072bd8849b624b9fc7e175a264a4db7
```

For a reproducibility report, share the Python version, OS family, digest and any synthetic case that differs. Avoid sharing real traces. These examples establish accounting behavior only. / 反馈时提供 Python 版本、系统类型、校验值和出错的合成案例。请勿附带真实日志。
