[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.12773962.svg)](https://doi.org/10.5281/zenodo.12773962)


# KinderSeg Docker

This repository contains a Dockerfile for creating an environment to run KinderSeg, a processing pipeline for analyzing brain imaging data using FastSurfer and custom scripts. The environment is built on Ubuntu 20.04 and includes Miniconda for managing Python and R environments. It uses FastSurfer version 1.1.2 and a pruned version of FreeSurfer (the installation of a pruned version described [here](https://github.com/Deep-MI/FastSurfer/blob/v1.1.2/Docker/install_fs_pruned.sh)), in addition to the `asegstats2table` and `mri_segstats` utilities.


## Requirements

- At least 5 GB of RAM
- `License.txt` file in the same directory as the Dockerfile
- GPU 

 **_NOTE:_**  Ensure you have a valid FreeSurfer license. The license file should be placed in Docker folder next to the Dockerfile. You can get the license from [here](https://surfer.nmr.mgh.harvard.edu/registration.html)


## Directory Structure

The output of the KinderSeg pipeline is organized as follows:

```
<subject_id>
├── stats/
│   ├── eTIV.stats.csv
│   └── volume.stats.csv
├── GrowthChart.jpg
├── Kinderseg_labels.nvd
├── masks/
│   ├── T1.nii.gz
│   ├── seg_mask.nii.gz
│   ├── modified_FreeSurferColorLUT_16ROI.txt
│   └── individual_masks/
│       ├── seg_BasalGanglia.nii.gz
│       ├── seg_Brainstem.nii.gz
│       ├── seg_Cerebellum.nii.gz
│       ├── seg_Cingulate.nii.gz
│       ├── seg_Frontal.nii.gz
│       ├── seg_Frontal_Parietal.nii.gz
│       ├── seg_Hippocampus.nii.gz
│       ├── seg_Insula.nii.gz
│       ├── seg_Occipital.nii.gz
│       ├── seg_Parietal.nii.gz
│       ├── seg_Temporal.nii.gz
│       ├── seg_Thalamus.nii.gz
│       ├── seg_VentralDC.nii.gz
│       ├── seg_Ventricles.nii.gz
│       └── seg_WM.nii.gz
└── kinderseg_log_YYYYMMDD_HHMMSS.log
```

 **_IMPORTANT NOTE:_** in addition to the original files in the fastsurfer output

- <subject_id>: Folder for each subject processed.
- GrowthChart.jpg: Growth chart image for the subject.
- stats: Contains statistical output files. 16_Volumes.csv includes the absolute volume of each ROI.
- masks: New folder for storing generated mask files.
- kinderseglogYYYYMMDD_HHMMSS.log: Log file containing processing details and duration.
- modified_FreeSurferColorLUT_16ROI.txt: This can be used to name the masks correctly while viewing with [Freeview](https://surfer.nmr.mgh.harvard.edu/fswiki/FreeviewGuide/FreeviewGeneralUsage). It has 16 rows: 0 = Unknown and the 15 ROIs (1 Frontal … 15 Temporal). The corpus callosum is part of `WM`.
- Kinderseg_labels.nvd: [NiiVue](https://niivue.com) document with the T1 image and `seg_mask` as a labelled overlay (region names, colours, legend). Open it, e.g., with the NiiVue extension for VS Code.

## Usage
To run the KinderSeg pipeline, use the following command:
bash

```

docker run --gpus all --rm \
    -v </home/user/my_mri_data>:/data \
    -v </home/user/output>:/output \
    kinderseg \
    --age <age> \
    --threads <threads>




```
**_IMPORTANT NOTE:_** my_mri_data: a folder with a *.nii.gz file
- --gpus all (optional but highly recommended if a GPU is available): Use all available GPUs.
- --rm: Automatically remove the container when it exits.
- -v: Mounts host directories for input and output.
- - /home/user/my_mri_data:/data: Mounts the local directory containing the MRI data (*.nii.gz files) as /data in the container.
- - /home/user/documents/output:/output: Mounts the local output directory as /output in the container.

Parameters
<age>: The age of the subject (must be between 3 and 19).
<threads> (optional; default = 4): number of threads allocated for FastSurfer.

### Apple Silicon (M-series Macs)
The image is x86_64 and runs under Docker Desktop's Rosetta emulation (no GPU, so expect roughly 20–30 min per subject).
Add `--platform linux/amd64` and leave out `--gpus all`:

```
docker run --rm --platform linux/amd64 \
    -v </Users/me/my_mri_data>:/data \
    -v </Users/me/output>:/output \
    kinderseg \
    --age <age> \
    --threads <threads>
```

The Dockerfile decompresses FreeSurfer's UPX-packed binaries. Without that step, `talairach_avi` segfaults under Rosetta and no eTIV/stats are produced.



## TODO 
- specfiy conda version in RUN wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O miniconda.sh && \
- specfiy lapy version in environment.yml

