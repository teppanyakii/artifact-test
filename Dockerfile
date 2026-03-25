FROM ubuntu:24.04
ARG DEBIAN_FRONTEND=noninteractive

# Update Ubuntu Software repository
RUN apt-get update && apt-get upgrade -y && apt-get install -y \
    software-properties-common \
    git \
    vim \
    sudo \
    maven \
    make \
    opam \
    openjdk-17-jdk \
    openjdk-17-jre \
    python3 \
    python3-pip \
    python-is-python3 && \
    rm -rf /var/lib/apt/lists/*

ENV DAT3M_HOME=/home/Dat3M
ENV DAT3M_OUTPUT=$DAT3M_HOME/output
ENV _JAVA_OPTIONS="-Xmx4g"
ENV OPAMROOT=/home/.opam
ENV PATH=/home/.opam/ocaml-4.00.1/bin:$PATH

# Install OCaml 4.00.1 using opam (closest patch release to OCaml 4.00)
RUN opam init --disable-sandboxing --bare -y && \
    opam switch create ocaml-4.00.1 ocaml-base-compiler.4.00.1 -y && \
    opam exec --switch=ocaml-4.00.1 -- ocaml -version

# Install Dat3M
WORKDIR /home
RUN git clone --branch opencl-ma --shallow-since 2026-01-01 https://github.com/tonghaining/Dat3M && \
    cd Dat3M && \
    git checkout 5fb78bfff4b02e69f38b8c3316a719a5f8854c66 && \
    mvn clean install -DskipTests

# Install Herd
WORKDIR /home
RUN git clone --branch master https://github.com/herd/legacy.git && \
    cd legacy && \
    git checkout 88ff189 && \
    cd herd/ && \
    make

# Install artifact
WORKDIR /home
RUN git clone https://github.com/teppanyakii/artifact-test.git

# Copy scripts and configuration
RUN cp -r /home/dat3m-opencl-artifact/scripts /home
RUN cp -r /home/dat3m-opencl-artifact/templates /home

# Delete artifact folder
RUN rm -rf /home/dat3m-opencl-artifact

# Install python tools to generate tables
RUN pip3 install -r /home/scripts/requirements.txt

# Generate benchmarks
RUN python3 /home/scripts/generate-scalability-plots.py --generate
RUN python3 /home/scripts/generate-spirv-table.py --generate