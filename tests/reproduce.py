"""Print a portable digest over the public synthetic fixtures and all output files."""

import hashlib

from edgestream_bench.audit import audit
from edgestream_bench.demo import CASES, inputs, synthetic
from edgestream_bench.report import bundle


def main():
    combined = hashlib.sha256()
    for case in sorted(CASES):
        outputs = bundle(audit(*synthetic(case)))
        for name, content in sorted({**inputs(case), **outputs}.items()):
            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
            line = f"{digest}  {case}/{name}"
            print(line)
            combined.update((line + "\n").encode("ascii"))
    print("combined", combined.hexdigest())


if __name__ == "__main__":
    main()
