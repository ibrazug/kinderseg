import sys
import os
import nibabel as nib
import numpy as np
from fsl.wrappers import fslreorient2std
import logging
import re
import json
import base64

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Get the argument passed from the bash script
sub = sys.argv[1]  # The first argument (subject directory)

# Get the exported environment variables
dest_dir = os.environ.get('dest_dir')
src_dir = os.environ.get('src_dir')
freesurfer_dir = os.environ.get('FREESURFER_HOME')


# Define Regions of Interest (ROIs)
sumroi = {
    'Frontal': ['ctx.lh.caudalmiddlefrontal', 'ctx.rh.caudalmiddlefrontal', 'ctx.lh.lateralorbitofrontal',
                'ctx.rh.lateralorbitofrontal', 'ctx.lh.medialorbitofrontal', 'ctx.rh.medialorbitofrontal',
                'ctx.lh.parsopercularis', 'ctx.rh.parsopercularis', 'ctx.lh.parsorbitalis', 'ctx.rh.parsorbitalis',
                'ctx.lh.parstriangularis', 'ctx.rh.parstriangularis', 'ctx.lh.precentral', 'ctx.rh.precentral',
                'ctx.lh.rostralmiddlefrontal', 'ctx.rh.rostralmiddlefrontal', 'ctx.lh.superiorfrontal',
                'ctx.rh.superiorfrontal'],
    'Hippocampus': ['Left.Hippocampus', 'Right.Hippocampus'],
    'Frontal_Parietal': ['ctx.lh.paracentral', 'ctx.rh.paracentral'],
    'Parietal': ['ctx.lh.inferiorparietal', 'ctx.rh.inferiorparietal', 'ctx.lh.postcentral', 'ctx.rh.postcentral',
                 'ctx.lh.precuneus', 'ctx.rh.precuneus', 'ctx.lh.superiorparietal', 'ctx.rh.superiorparietal',
                 'ctx.lh.supramarginal', 'ctx.rh.supramarginal'],
    'Insula': ['ctx.lh.insula', 'ctx.rh.insula'],
    'Cingulate': ['ctx.lh.caudalanteriorcingulate', 'ctx.rh.caudalanteriorcingulate', 'ctx.lh.isthmuscingulate',
                  'ctx.rh.isthmuscingulate', 'ctx.lh.posteriorcingulate', 'ctx.rh.posteriorcingulate',
                  'ctx.lh.rostralanteriorcingulate', 'ctx.rh.rostralanteriorcingulate'],
    'Occipital': ['ctx.lh.cuneus', 'ctx.rh.cuneus', 'ctx.lh.lateraloccipital', 'ctx.rh.lateraloccipital',
                  'ctx.lh.lingual', 'ctx.rh.lingual', 'ctx.lh.pericalcarine', 'ctx.rh.pericalcarine'],
    'BasalGanglia': ['Left.Caudate', 'Right.Caudate', 'Left.Putamen', 'Right.Putamen', 'Left.Pallidum',
                     'Right.Pallidum', 'Left.Accumbens.area', 'Right.Accumbens.area'],
    'Thalamus': ['Left.Thalamus', 'Right.Thalamus'],
    'Cerebellum': ['Left.Cerebellum.White.Matter', 'Right.Cerebellum.White.Matter', 'Left.Cerebellum.Cortex',
                   'Right.Cerebellum.Cortex'],
    'Ventricles': ['Left.Lateral.Ventricle', 'Right.Lateral.Ventricle', 'Left.Inf.Lat.Vent',
                   'Right.Inf.Lat.Vent', 'Left.choroid.plexus', 'Right.choroid.plexus', '3rd.Ventricle',
                   '4th.Ventricle', 'CSF'],
    'VentralDC': ['Left.VentralDC', 'Right.VentralDC'],
    'WM': ['Left.Cerebral.White.Matter', 'Right.Cerebral.White.Matter', 'CC_Posterior', 'CC_Mid_Posterior', 'CC_Central', 'CC_Mid_Anterior', 'CC_Anterior'],
    'Brainstem': ['Brain.Stem'],
    'Temporal': ['Left-Amygdala', 'Right-Amygdala', 'ctx-lh-entorhinal', 'ctx-lh-fusiform', 'ctx-lh-inferiortemporal',
                 'ctx-lh-middletemporal', 'ctx-lh-parahippocampal', 'ctx-lh-superiortemporal',
                 'ctx-lh-transversetemporal', 'ctx-rh-entorhinal', 'ctx-rh-fusiform', 'ctx-rh-inferiortemporal',
                 'ctx-rh-middletemporal', 'ctx-rh-parahippocampal', 'ctx-rh-superiortemporal',
                 'ctx-rh-transversetemporal']
}


# Modify ROIs for mapping
for roi_category in sumroi:
    sumroi[roi_category] += [i.replace('.', '-') for i in sumroi[roi_category]]

# Create mapping dictionaries (label value in seg_mask -> ROI name): 1..15
our_map = {roi: idx + 1 for idx, roi in enumerate(sumroi.keys())}
our_map_inv = {v: k for k, v in our_map.items()}

# Colours per ROI (R, G, B). The corpus callosum is part of 'WM', so there is no separate label for it.
roi_colors = {
    'Frontal': (70, 130, 180),
    'Hippocampus': (245, 245, 245),
    'Frontal_Parietal': (205, 62, 78),
    'Parietal': (120, 18, 134),
    'Insula': (196, 58, 250),
    'Cingulate': (0, 148, 0),
    'Occipital': (220, 248, 164),
    'BasalGanglia': (230, 148, 34),
    'Thalamus': (0, 118, 14),
    'Cerebellum': (230, 220, 70),
    'Ventricles': (236, 13, 176),
    'VentralDC': (12, 48, 255),
    'WM': (204, 182, 142),
    'Brainstem': (42, 204, 164),
    'Temporal': (119, 159, 176),
}
LABEL_COLORMAP_NAME = 'Kinderseg ROIs'

# Load FreeSurfer LUT file and create label dictionaries
fs_labels_path = os.path.join(freesurfer_dir, 'FreeSurferColorLUT.txt')
d, d_inv = {}, {}

with open(fs_labels_path, 'r') as fin:
    for row in fin:
        src = re.search(r'([0-9]{1,4}) *([^ ]*) *[0-9]{1,3} *[0-9]{1,3} *[0-9]{1,3} *[0-9].*', row)
        if src and src[2]:
            d[int(src[1])] = src[2]
            d_inv[src[2]] = int(src[1])

# Map the sumroi to corresponding FreeSurfer numbers
sumroi_num = {roi: [d_inv[j.replace('.', '-')] for j in sumroi[roi]] for roi in sumroi}

# Function to convert MGZ to NIfTI
def convert_mgz_to_nii(sub_dir):
    t1w_mgz = nib.load(os.path.join(sub_dir, 'mri/orig.mgz'))
    t1w_nii = nib.Nifti1Image(t1w_mgz.get_fdata(), header=t1w_mgz.header, affine=t1w_mgz.affine)
    sid = os.path.basename(os.path.normpath(sub_dir))
    dest_fullpath = os.path.join(dest_dir, sid,'masks', 'T1.nii.gz')
    os.makedirs(os.path.dirname(dest_fullpath), exist_ok=True)
    nib.save(t1w_nii, dest_fullpath)
    logging.info(f"Converted T1.mgz to NIfTI: {dest_fullpath}")

def save_label_nifti(arr, affine, path):
    # Save as exact uint8 integers (no scl_slope/scl_inter), flagged as a label map.
    img = nib.Nifti1Image(arr.astype(np.uint8), affine)
    img.header.set_data_dtype(np.uint8)
    img.header.set_intent('label')
    nib.save(img, path)

# Function to create summary and individual masks; returns the ROI label array (uint8)
def create_masks(sub_dir):
    sid = os.path.basename(os.path.normpath(sub_dir))
    mask_mgz = nib.load(os.path.join(sub_dir, 'mri/aparc.DKTatlas+aseg.deep.mgz'))
    fs_arr = np.asarray(mask_mgz.dataobj).astype(np.int64)

    # Lookup table: FreeSurfer label -> Kinderseg ROI label (0 = not part of any ROI)
    lookup = np.zeros(max(int(fs_arr.max()), max(d) ) + 1, dtype=np.uint8)
    for roi, values in sumroi_num.items():
        lookup[values] = our_map[roi]
    mask_arr = lookup[fs_arr]

    seg_mask_path = os.path.join(dest_dir, sid,'masks','seg_mask.nii.gz')
    os.makedirs(os.path.dirname(seg_mask_path), exist_ok=True)
    save_label_nifti(mask_arr, mask_mgz.affine, seg_mask_path)
    logging.info(f"Created summary mask: {seg_mask_path}")

    # Create individual masks
    roi_nii_path = os.path.join(dest_dir, sid,'masks', 'individual masks')
    os.makedirs(roi_nii_path, exist_ok=True)
    for v in np.unique(mask_arr):
        v = int(v)
        if v != 0:
            roi_mask = np.where(mask_arr == v, v, 0)
            roi_nii_name = os.path.join(roi_nii_path, f'seg_{our_map_inv[v]}.nii.gz')
            save_label_nifti(roi_mask, mask_mgz.affine, roi_nii_name)
            logging.info(f"Created individual mask for ROI {our_map_inv[v]}: {roi_nii_name}")

    return mask_mgz, mask_arr

def label_colormap():
    # NiiVue label colormap: index 0 transparent, 1..15 = ROIs
    names = ['Unknown'] + [our_map_inv[i] for i in range(1, len(our_map) + 1)]
    rgb = [(0, 0, 0)] + [roi_colors[n] for n in names[1:]]
    return {
        'R': [c[0] for c in rgb], 'G': [c[1] for c in rgb], 'B': [c[2] for c in rgb],
        'A': [0] + [255] * (len(rgb) - 1),
        'I': list(range(len(rgb))),
        'labels': names,
    }

def create_freesurfer_color_lut(filename):
    # Generated from our_map/roi_colors so it always matches the values in seg_mask.nii.gz
    lines = ["# No. Label Name                          R    G    B    A"]
    lines.append(f"{0:>2}   {'Unknown':<32}{0:>4} {0:>4} {0:>4}    0")
    for v in range(1, len(our_map) + 1):
        r, g, b = roi_colors[our_map_inv[v]]
        lines.append(f"{v:>2}   {our_map_inv[v]:<32}{r:>4} {g:>4} {b:>4}    0")
    with open(filename, 'w') as file:
        file.write("\n".join(lines) + "\n")

def _nv_volume(name, arr, affine, zooms, colormap, opacity, cal_min, cal_max, label=False):
    # One embedded uint8 volume in NiiVue document (format version 11) layout
    arr = np.ascontiguousarray(arr.astype(np.uint8))
    nx, ny, nz = arr.shape[:3]
    hdr = {
        'littleEndian': True, 'dim_info': 0,
        'dims': [3, nx, ny, nz, 1, 1, 1, 1],
        'pixDims': [1, float(zooms[0]), float(zooms[1]), float(zooms[2]), 1, 1, 1, 1],
        'intent_p1': 0, 'intent_p2': 0, 'intent_p3': 0,
        'intent_code': 1002 if label else 0,
        'datatypeCode': 2, 'numBitsPerVoxel': 8,
        'slice_start': 0, 'vox_offset': 352, 'scl_slope': 1, 'scl_inter': 0,
        'slice_end': 0, 'slice_code': 0, 'xyzt_units': 0,
        'cal_max': cal_max, 'cal_min': cal_min, 'slice_duration': 0, 'toffset': 0,
        'description': '', 'aux_file': '', 'qform_code': 0, 'sform_code': 1,
        'quatern_b': 0, 'quatern_c': 0, 'quatern_d': 0,
        'qoffset_x': 0, 'qoffset_y': 0, 'qoffset_z': 0,
        'affine': [[float(x) for x in row] for row in affine],
        'intent_name': LABEL_COLORMAP_NAME if label else '', 'magic': 'n+1',
    }
    return {
        'url': name, 'name': name, 'colormap': colormap, 'colormapNegative': '',
        'opacity': opacity, 'calMin': cal_min, 'calMax': cal_max,
        'calMinNeg': {'$num': 'NaN'}, 'calMaxNeg': {'$num': 'NaN'},
        'colormapType': 0, 'isTransparentBelowCalMin': True, 'modulateAlpha': 0,
        'isColorbarVisible': not label, 'isLegendVisible': True, 'frame4D': 0,
        'data': {
            'hdr': hdr,
            # NIfTI voxel order: x fastest (Fortran order)
            'img': {'$ta': 'Uint8Array', 'b64': base64.b64encode(arr.tobytes(order='F')).decode('ascii')},
            'datatypeCode': 2,
        },
    }

# NiiVue document: T1 (orig.mgz) with the ROI mask as labelled overlay.
# Opens in NiiVue (e.g. the NiiVue VS Code extension) with region names and a legend.
def create_niivue_document(sub_dir, mask_mgz, mask_arr):
    sid = os.path.basename(os.path.normpath(sub_dir))
    t1 = nib.load(os.path.join(sub_dir, 'mri/orig.mgz'))
    t1_arr = np.asarray(t1.dataobj)
    if t1_arr.dtype != np.uint8:
        t1_arr = np.clip(np.rint(t1_arr), 0, 255)
    t1_max = float(np.percentile(t1_arr[t1_arr > 0], 99.5)) if np.any(t1_arr > 0) else 255.0
    doc = {
        'version': 11,
        'scene': {}, 'layout': {}, 'ui': {}, 'volume': {'matcap': 'cortex'},
        'mesh': {}, 'draw': {}, 'interaction': {},
        'clipPlanes': [0, 0, 0, 2] * 6,
        'colormaps': {LABEL_COLORMAP_NAME: label_colormap()},
        'volumes': [
            _nv_volume('orig.mgz', t1_arr, t1.affine, t1.header.get_zooms(), 'gray', 1, 0, t1_max),
            _nv_volume('seg_mask.nii.gz', mask_arr, mask_mgz.affine, mask_mgz.header.get_zooms(),
                       LABEL_COLORMAP_NAME, 0.6, 0, len(our_map), label=True),
        ],
        'meshes': [], 'annotationConfig': {},
    }
    nvd_path = os.path.join(dest_dir, sid, 'Kinderseg_labels.nvd')
    with open(nvd_path, 'w') as f:
        json.dump(doc, f)
    logging.info(f"Created NiiVue document: {nvd_path}")

# Main workflow
def process_subject(sub_dir):
    convert_mgz_to_nii(sub_dir)
    mask_mgz, mask_arr = create_masks(sub_dir)
    create_niivue_document(sub_dir, mask_mgz, mask_arr)




# Run the script for one subject
masks_path = os.path.join(dest_dir,sub,'masks')
if os.path.exists(masks_path):
        logging.info(f"Skipping {sub}: 'masks' folder exists")
else:
    logging.info(f"creating 'masks' folder")
    process_subject(os.path.join(dest_dir,sub))
    create_freesurfer_color_lut(os.path.join(dest_dir,sub,'masks', 'modified_FreeSurferColorLUT_16ROI.txt'))
