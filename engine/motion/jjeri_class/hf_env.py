"""Filter the environment for HyperFrames and its package/browser setup."""

import subprocess
import sys

from engine.hf_render import _env as hyperframes_env   # 차단 목록은 hf_render 한 곳(값 두 벌 방지)


if __name__ == "__main__":
    raise SystemExit(subprocess.run(sys.argv[1:], env=hyperframes_env()).returncode)
