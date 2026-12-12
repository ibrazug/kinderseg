# Extend FastSurfer's CUDA image
FROM deepmi/fastsurfer:cuda-v2.4.2

# Switch to root to perform installations and copy files
USER root

# Create nonroot user if it doesn't exist
RUN id -u nonroot &>/dev/null || useradd -m -s /bin/bash nonroot

# === Kinderseg Scripts & Data ===
# Copy kinderseg scripts and set execute permission
COPY scripts /fastsurfer/kinderseg/scripts
RUN chmod +x /fastsurfer/kinderseg/scripts/run_kinderseg.sh

# Copy the GrowthCharts' data and license file
COPY Percetilcurves_LR_mov.rds /fastsurfer/kinderseg/
COPY license.txt /fastsurfer/kinderseg/.license

# Include asegstats2table and mri_segstats in FreeSurfer:
RUN chmod +x /fastsurfer/kinderseg/scripts/install_asegstats_segstats.sh && \
    /fastsurfer/kinderseg/scripts/install_asegstats_segstats.sh

# === Python Environment Extension ===
# Upgrade pip and install additional Python packages required for KinderSeg
RUN /venv/bin/pip install --upgrade pip && \
    /venv/bin/pip install fslpy nibabel numpy

# === Install Miniconda and Create Conda Environment ===
# Install dependencies required for Miniconda installation
RUN apt-get update && apt-get install -y wget bzip2 && rm -rf /var/lib/apt/lists/*

# Download and install Miniforge into /opt/miniconda
# Miniforge (conda-forge only): avoids the Anaconda 'defaults' channel Terms-of-Service prompt that
# breaks non-interactive builds. Installed to the same path, so conda.sh stays at /opt/miniconda.
RUN wget https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh -O /miniconda.sh && \
    bash /miniconda.sh -b -p /opt/miniconda && \
    rm /miniconda.sh

# Add conda to the PATH
ENV PATH="/opt/miniconda/bin:${PATH}"

# Set working directory for environment creation 
WORKDIR /fastsurfer/kinderseg

# Copy the R environment file 
COPY R_environment.yml .

# Create the Conda environment from the YAML file
RUN conda env create -f R_environment.yml

# === Apple Silicon (Docker + Rosetta) compatibility ===
# Some FreeSurfer binaries in the base image are UPX-compressed (e.g. analyzeto4dfp,
# imgreg_4dfp, mri_info). UPX's self-unpacking stub segfaults under Rosetta, which
# breaks talairach_avi (needed for eTIV). Decompressing them changes nothing on
# native x86_64 but lets the image run on Apple Silicon Macs.
RUN apt-get update && apt-get install -y --no-install-recommends upx-ucl && \
    cd /opt/freesurfer/bin && \
    for f in *; do \
      if [ -f "$f" ] && head -c 4096 "$f" | grep -aq 'UPX!'; then \
        upx -d -q "$f" >/dev/null && echo "unpacked $f"; \
      fi; \
    done && \
    apt-get purge -y upx-ucl && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*

# === Switch Back to FastSurfer's Default User ===
USER nonroot

# === Keep FastSurfer's Original Workdir and Entrypoint ===
WORKDIR "/fastsurfer"

ENTRYPOINT ["/fastsurfer/Docker/entrypoint.sh", "/fastsurfer/kinderseg/scripts/run_kinderseg.sh"]
CMD ["--help"]
