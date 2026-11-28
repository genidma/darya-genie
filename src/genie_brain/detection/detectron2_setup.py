import re
import shutil
import subprocess  # nosec B404 - used only to invoke sys.executable/package tools; never shell=True
import sys
import platform

_FALLBACK_CUDA = "11.8"


def _digits(value: str) -> str:
    """Keep only ASCII digits (defence against shell/URL injection via tool output)."""
    return re.sub(r"\D", "", value or "")


def detect_cuda_version() -> str:
    """Best-effort CUDA version from nvidia-smi; sanitized digits; safe fallback.

    NOTE: output is NOT trusted; only digits are kept. Callers must still trust
    the configured package index / find-links source for pip.
    """
    nvidia_smi = shutil.which("nvidia-smi")  # absolute path (B607)
    if nvidia_smi:
        try:
            output = subprocess.check_output(  # nosec B603 - no shell; trusted exe; list args
                [nvidia_smi, "--query-gpu=driver_version", "--format=csv,noheader"],
                text=True,
            ).strip()
            major = _digits(output.split(".")[0])
            if major:
                return major
        except Exception:
            return _FALLBACK_CUDA
    return _FALLBACK_CUDA


def install_ultralytics():
    subprocess.check_call(  # nosec B603 - no shell; sys.executable; list args
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "ultralytics"],
    )


def install_detectron2():
    cuda_version = _digits(detect_cuda_version()) or _digits(_FALLBACK_CUDA)
    torch_version = subprocess.check_output(  # nosec B603 - no shell; sys.executable; list args
        [sys.executable, "-c", "import torch; print(torch.__version__)"],
        text=True,
    ).strip()
    parts = torch_version.split(".")
    major = _digits(parts[0]) or "0"
    minor = _digits(parts[1]) if len(parts) > 1 else "0"
    minor = _digits(minor) or "0"
    wheel_url = f"https://dl.fbaipublicfiles.com/detectron2/wheels/cu{cuda_version}/torch{major}.{minor}/index.html"
    # NOTE: pip is pointed at a constructed find-links URL; trust of the
    # configured index/find-links source remains. Sanitized components above.
    subprocess.check_call(  # nosec B603 - no shell; sys.executable; list args
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "detectron2", "-f", wheel_url],
    )


def install_pytorch():
    subprocess.check_call(  # nosec B603 - no shell; sys.executable; list args
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "torch", "torchvision"],
    )


def install_all():
    install_pytorch()
    install_ultralytics()
    install_detectron2()


if __name__ == "__main__":
    install_all()
