FROM ubuntu:24.04

# Install base compilation dependencies
RUN apt-get update && apt-get install -y wget build-essential g++ make python3

WORKDIR /workspace

# Download and extract Intel PIN toolkit (Linux)
# We use an established stable PIN release suitable for Ubuntu
RUN wget -q "https://software.intel.com/sites/landingpage/pintool/downloads/pin-3.30-98830-g1d7b601b3-gcc-linux.tar.gz" -O pin.tar.gz && \
    tar -xzf pin.tar.gz && \
    mv pin-3.* pin_root && \
    rm pin.tar.gz

ENV PIN_ROOT=/workspace/pin_root

# Setup the MyPinTool directory to inject our custom Taint script
COPY apx_taint.cpp /workspace/pin_root/source/tools/MyPinTool/apx_taint.cpp

# Compile the specific Pintool out of the box
RUN cd /workspace/pin_root/source/tools/MyPinTool && \
    make obj-intel64/apx_taint.so TARGET=intel64

CMD ["/bin/bash"]
