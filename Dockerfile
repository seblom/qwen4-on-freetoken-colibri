FROM nvidia/cuda:13.0.2-devel-ubuntu24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV CUDA_HOME=/usr/local/cuda
ENV PATH=/usr/local/cuda/bin:${PATH}

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.12 \
    python3.12-venv \
    python3-pip \
    python3.12-dev \
    g++ \
    gcc \
    git \
    curl \
    ca-certificates \
    ninja-build \
    && rm -rf /var/lib/apt/lists/*

RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH=/root/.local/bin:${PATH}

RUN uv venv --python python3.12 /opt/freetoken-venv

ENV PATH=/opt/freetoken-venv/bin:${PATH}
ENV VIRTUAL_ENV=/opt/freetoken-venv

RUN uv pip install "freetoken[accel]==0.2.5"

WORKDIR /workspace

CMD ["/bin/bash"]
