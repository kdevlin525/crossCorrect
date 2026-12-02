# Code to reproduce the results and figures in submitted manuscript Devlin and Lohman, 202X 
**"Combinations of co- and cross-polarized SAR observations to improve InSAR time series for agricultural areas in the San Joaquin Valley, CA"** by K. Devlin and R. Lohman. Submitted to EGU's *Earth Observation* on <mark>month day</mark>, 2026.

This study develops an empirical correction to mitigate the influence of crops on InSAR time series secular rates using both co- and cross-polarized Sentinel-1 imagery.
<br><br>

## Install dependencies

The following will clone the repository and create the necessary conda environment.

```bash
git clone https://github.com/kdevlin525/crossCorrect && cd crossCorrect
conda env create --file environment.yml
conda activate cross-correct
```
<br><br>
Conda environments can be used as Jupyter notebook processing kernels. [The authors recommend VSCode as a code editor](https://code.visualstudio.com/).
<br><br>

## Download and prepare data

Follow the steps in `/data_download` to download and process Sentinel-1 ascending and descending data.
<br><br>
For each orbit direction, configure `stackConfigs.py` with the chosen parameters. Then, run `run_all.ipynb`. This data download uses [ASF SearchAPI](https://www.earthdata.nasa.gov/data/tools/asf-searchapi) and requires a [free NASA Earthdata account](https://urs.earthdata.nasa.gov/).
<br><br>

## Prepare land cover pixel classification

Construct several arrays for land cover classification based on [USDA Cropland Data Layer](https://www.nass.usda.gov/research-and-science/cropland/release). Resample georeferenced files (such as CDL GeoTIFFs) to the desired radar coordinateswith `ungeocode_to_radar.ipynb`. It assumes radar files are in ISCE2 file format. Then, use `segment_fields.ipynb` to create several arrays used for land cover classification and masking: one of stable pixels, one for several crop types, and one with each individual field labelled with an ID.
<br><br>

## Calculate phase bias

Calculate phase bias for VV and VH polarizations (Eq. 2) and average VV-VH phase difference (Eq. 3-4) per field for all sequential interferograms for the study time period using `fieldloopall.py`.
<br><br>

## Recreate figures

All figures found in the paper can be found in `\figures-code`. Figure numbers are included in the filename.

### Distribution Statement A. Approved for Public Release. Distribution is Unlimited ###