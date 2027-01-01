#!/usr/bin/env bash
# Runs INSIDE the manylinux_2_28 container: tools/ci/linux_wheel.sh <out-dir>
# Expects /src/exo-boltccl (this repository) and /src/boltccl (the BoltCCL core at the commit being released against). Builds the CUDA 13 core archive (its static CUDA
# runtime means the wheel has no libcudart dependency), then builds the wheel twice with the release recipe (build, auditwheel repair against manylinux_2_28,
# inspect) and compares the two; one wheel is left in <out-dir>.
set -euo pipefail
OUT=${1:?output directory}
SRC=/src
git config --global --add safe.directory '*'
HERE=$(cd "$(dirname "$0")" && pwd)
# The system bundle of the image still lists the emSign root revoked in October 2026 (emSign ECC Root CA - G3)
bash "$HERE/distrust_emsign.sh"
bash "$HERE/bootstrap_pip.sh" /opt/python/cp313-cp313/bin/python
dnf config-manager --add-repo https://developer.download.nvidia.com/compute/cuda/repos/rhel8/x86_64/cuda-rhel8.repo
dnf install -y -q cuda-nvcc-13-0-13.0.88-1 cuda-cudart-devel-13-0-13.0.96-1 cuda-driver-devel-13-0-13.0.96-1
export PATH=/usr/local/cuda-13.0/bin:/opt/python/cp313-cp313/bin:$PATH
pip install -q "build==1.6.1" "auditwheel==6.8.2" "patchelf==0.17.2.4" "scikit-build-core==0.11.6" ninja
mkdir -p "$OUT/inputs" /w
pip freeze > "$OUT/build-environment.txt"; rpm -qa 'cuda*' 'libnv*' | sort >> "$OUT/build-environment.txt"
# Two BoltCCL cores: a TCP-only one for exo_boltccl._native and one with the native Verbs transport for exo_boltccl._native_rdma. The wheel records libibverbs.so.1 as a
# dependency of _native_rdma only (never bundled: the provider must match the host's rdma-core); exo_boltccl/_loader.py loads that module only where the library loads.
dnf install -y -q rdma-core-devel
(cd "$SRC/boltccl" && scripts/package_native.sh --cuda --out /w/core)
(cd "$SRC/boltccl" && scripts/package_native.sh --cuda --native --out /w/core-native)
cp /w/core/boltccl-*.tar.gz /w/core-native/boltccl-*.tar.gz "$OUT/inputs/"
mkdir -p /w/pfx /w/pfx-native && tar -xzf /w/core/boltccl-*.tar.gz -C /w/pfx && tar -xzf /w/core-native/boltccl-*.tar.gz -C /w/pfx-native
export BOLTCCL_ROOT=$(ls -d /w/pfx/boltccl-*)
export BOLTCCL_NATIVE_ROOT=$(ls -d /w/pfx-native/boltccl-*)
for n in 1 2; do
    rm -rf "$SRC/exo-boltccl/build"
    (cd "$SRC/exo-boltccl" && tools/build_release_wheel.sh /w/wheel$n)
done
W1=$(ls /w/wheel1/*.whl); W2=$(ls /w/wheel2/*.whl)
[ "$(basename "$W1")" = "$(basename "$W2")" ] || { echo "the two builds produced different file names" >&2; exit 1; }
python "$SRC/exo-boltccl/tools/release_metadata.py" compare "$W1" "$W2" | tee "$OUT/reproducibility.txt"
cp "$W1" "$OUT/"
cp /w/wheel1/inspect.json "$OUT/inspect.json"
