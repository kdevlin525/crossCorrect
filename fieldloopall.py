
import os, glob
from osgeo import gdal
import cv2
import numpy as np
import scipy
import pandas as pd
from datetime import datetime
import time

start = time.time()
print('start')

datadir = '/mnt/data/krd86/Sentinel/D144_SJV/cropped_5000_2000_30000_3500'
workdir = '/mnt/data/krd86/VV-VH/SJV'
# load in dates
dates = [os.path.basename(x) for x in glob.glob(f'{datadir}/VV/merged/SLC/2*')]
dates = sorted(dates)
nd = len(dates)
# nd = 10

# all dates
datesdt = []
for date in dates:
    datesdt.append(datetime.strptime(date,'%Y%m%d'))

# size of entire SLC
az0 = 0
daz= 3500
rg0 = 0
drg = 30000

# for finding the center of fields
caz = 100
crg = 1000

cohlim = .3

# setup field and road arrays
ds = gdal.Open(f'{datadir}/CDL/arrays/onlyroadarray.r4', gdal.GA_ReadOnly)
allroadarray = ds.ReadAsArray()

ds = gdal.Open(f'{datadir}/CDL/arrays/fieldccarray.r4', gdal.GA_ReadOnly)
allfieldccarray = ds.ReadAsArray()

nf = int(np.max(allfieldccarray)) # number of fields


# Modified after https://github.com/opera-adt/dolphin/blob/4289be10e019da9c8da6c659370601ea96e63fe9/src/dolphin/interferogram.py#L509-L552
def moving_window_mean(image, size) -> np.ndarray:
    """Calculate the mean of a moving window of size `size`.

    Parameters
    ----------
    image : ndarray
        input image
    size : int or tuple of int
        Window size. If a single int, the window is square.
        If a tuple of (row_size, col_size), the window can be rectangular.

    Returns
    -------
    ndarray
        image the same size as `image`, where each pixel is the mean
        of the corresponding window.
    """
    if isinstance(size, int):
        size = (size, size)
    if len(size) != 2:
        raise ValueError("size must be a single int or a tuple of 2 ints")
    if size[0] % 2 == 0 or size[1] % 2 == 0:
        size = tuple(map(sum, zip(size, (1,1))))

    row_size, col_size = size
    row_pad = row_size // 2
    col_pad = col_size // 2

    # Pad the image with zeros
    image_padded = np.pad(
        image, ((row_pad + 1, row_pad), (col_pad + 1, col_pad)), mode="constant"
    )

    # Calculate the cumulative sum of the image
    integral_img = np.cumsum(np.cumsum(image_padded, axis=0), axis=1)
    if not np.iscomplexobj(integral_img):
        integral_img = integral_img.astype(float)

    # Calculate the mean of the moving window
    # Uses the algorithm from https://en.wikipedia.org/wiki/Summed-area_table
    window_mean = (
        integral_img[row_size:, col_size:]
        - integral_img[:-row_size, col_size:]
        - integral_img[row_size:, :-col_size]
        + integral_img[:-row_size, :-col_size]
    )
    window_mean /= row_size * col_size
    
    return window_mean


# setup empty dataframes to save
roadpixel_df = pd.DataFrame()
fieldpixel_df = pd.DataFrame()
fieldampVV_df = pd.DataFrame(data=datesdt,columns=['date'])
fieldampVVstd_df = pd.DataFrame(data=datesdt,columns=['date'])
fieldampVH_df = pd.DataFrame(data=datesdt,columns=['date'])
fieldampVHstd_df = pd.DataFrame(data=datesdt,columns=['date'])
roadn_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldn_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
roadphs_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldphsVV_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldphsVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
diffphsVV_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
diffphsVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
diffphsVVVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
roadskew_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldskewVV_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldskewVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
roadvar_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldvarVV_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldvarVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
fieldvarVVVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
diffstdVV_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
diffstdVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])
diffstdVVVH_df = pd.DataFrame(data=datesdt[1:],columns=['date'])

print('start loop')
for f in np.arange(1,nf+1):
    print(f'start field {f}')
    # setup empty variables for appending
    roadpixeltemp = np.array([])
    fieldpixeltemp = np.array([])
    fieldampVVtemp = np.array([])
    fieldampVVstdtemp = np.array([])
    fieldampVHtemp = np.array([])
    fieldampVHstdtemp = np.array([])
    roadntemp = np.array([])
    fieldntemp = np.array([])
    roadphstemp = np.array([])
    fieldphsVVtemp = np.array([])
    fieldphsVHtemp = np.array([])
    diffphsVVtemp = np.array([])
    diffphsVHtemp = np.array([])
    diffphsVVVHtemp = np.array([])
    roadskewtemp = np.array([])
    fieldskewVVtemp = np.array([])
    fieldskewVHtemp = np.array([])
    roadvartemp = np.array([])
    fieldvarVVtemp = np.array([])
    fieldvarVHtemp = np.array([])
    fieldvarVVVHtemp = np.array([])
    diffstdVVtemp = np.array([])
    diffstdVHtemp = np.array([])
    diffstdVVVHtemp = np.array([])

    # center smaller array over field of interest
    fieldarray = np.zeros([daz,drg])
    fieldarray[allfieldccarray==f] = 1
    nonzero_indices = np.nonzero(fieldarray)
    
    # Calculate the center of the nonzero elements
    center = np.mean(np.array(nonzero_indices), axis=1).astype(int)
    if center[0]<caz:
        id1 = 0
    else:
        id1 = int(center[0]-caz)
    if center[0]>(daz-caz):
        id2 = int(daz)
    else:
        id2 = center[0]+caz
    if center[1]<crg:
        id3 = 0
    else:
        id3 = int(center[1]-crg)
    if center[1]>(drg-crg):
        id4 = int(drg)
    else:
        id4 = int(center[1]+crg)
    
    # crop arrays
    roadarray = allroadarray[id1:id2,id3:id4]
    fieldccarray = allfieldccarray[id1:id2,id3:id4]
    fieldarray = fieldarray[id1:id2,id3:id4]
    
    # count number of pixels within roads and field
    roadpixel = np.count_nonzero(roadarray)
    fieldpixel = np.count_nonzero(fieldarray)
    roadpixeltemp = np.append(roadpixeltemp,roadpixel)
    fieldpixeltemp = np.append(fieldpixeltemp,fieldpixel)
    
    # open first VV SLC
    ds1 = gdal.Open(f'{datadir}/VV/merged/SLC/{dates[0]}/{dates[0]}.slc.full', gdal.GA_ReadOnly)
    slc1 = ds1.GetRasterBand(1).ReadAsArray(id3,id1,int(id4-id3),int(id2-id1))

    # amplitude for first date in pair
    fieldmaskVVamp = np.zeros([int(id2-id1),int(id4-id3)],'complex')
    mask = (fieldccarray==f)
    fieldmaskVVamp[mask] = slc1[mask]
    fieldampVV = np.mean(np.abs(fieldmaskVVamp[np.nonzero(np.abs(fieldmaskVVamp))]))
    fieldampVVstd = np.std(np.abs(fieldmaskVVamp[np.nonzero(np.abs(fieldmaskVVamp))]))
    fieldampVVtemp = np.append(fieldampVVtemp,fieldampVV)
    fieldampVVstdtemp = np.append(fieldampVVstdtemp, fieldampVVstd)

    # open first VH SLC
    ds1 = gdal.Open(f'{datadir}/VH/merged/SLC/{dates[0]}/{dates[0]}.slc.full', gdal.GA_ReadOnly)
    slc1 = ds1.GetRasterBand(1).ReadAsArray(id3,id1,int(id4-id3),int(id2-id1))

    # amplitude for first date in pair
    fieldmaskVHamp = np.zeros([int(id2-id1),int(id4-id3)],'complex')
    mask = (fieldccarray==f)
    fieldmaskVHamp[mask] = slc1[mask]
    fieldampVH = np.mean(np.abs(fieldmaskVHamp[np.nonzero(np.abs(fieldmaskVHamp))]))
    fieldampVHstd = np.std(np.abs(fieldmaskVHamp[np.nonzero(np.abs(fieldmaskVHamp))]))
    fieldampVHtemp = np.append(fieldampVHtemp,fieldampVH)
    fieldampVHstdtemp = np.append(fieldampVHstdtemp, fieldampVHstd)
    
    for k in np.arange(nd-1):
        print(f'start field {f} ifg {k}')
       # open first SLC
        ds1 = gdal.Open(f'{datadir}/VV/merged/SLC/{dates[k]}/{dates[k]}.slc.full', gdal.GA_ReadOnly)
        slc1 = ds1.GetRasterBand(1).ReadAsArray(id3,id1,int(id4-id3),int(id2-id1))
        # open second SLC
        ds2 = gdal.Open(f'{datadir}/VV/merged/SLC/{dates[k+1]}/{dates[k+1]}.slc.full', gdal.GA_ReadOnly)
        slc2 = ds2.GetRasterBand(1).ReadAsArray(id3,id1,int(id4-id3),int(id2-id1))
        VVifg = slc1*np.conj(slc2)

        # amplitude for second date in pair
        fieldmaskVVamp = np.zeros([int(id2-id1),int(id4-id3)],'complex')
        mask = (fieldccarray==f)
        fieldmaskVVamp[mask] = slc2[mask]
        fieldampVV = np.mean(np.abs(fieldmaskVVamp[np.nonzero(np.abs(fieldmaskVVamp))]))
        fieldampVVstd = np.std(np.abs(fieldmaskVVamp[np.nonzero(np.abs(fieldmaskVVamp))]))
        fieldampVVtemp = np.append(fieldampVVtemp,fieldampVV)
        fieldampVVstdtemp = np.append(fieldampVVstdtemp,fieldampVVstd)

        # calculate coherence
        abs1VV = moving_window_mean(slc1*np.conj(slc1), 10)
        abs2VV = moving_window_mean(slc2*np.conj(slc2), 10)
        coh_cpx = moving_window_mean(VVifg, 10)/(np.sqrt(abs1VV*abs2VV))
        coh = np.clip(np.abs(coh_cpx), 0, 1)
        nan_mask = np.isnan(VVifg)
        zero_mask = VVifg == 0
        coh[nan_mask] = np.nan
        coh[zero_mask] = 0

        # VH ifg
        ds1 = gdal.Open(f'{datadir}/VH/merged/SLC/{dates[k]}/{dates[k]}.slc.full', gdal.GA_ReadOnly)
        slc1 = ds1.GetRasterBand(1).ReadAsArray(id3,id1,int(id4-id3),int(id2-id1))
        # open second SLC
        ds2 = gdal.Open(f'{datadir}/VH/merged/SLC/{dates[k+1]}/{dates[k+1]}.slc.full', gdal.GA_ReadOnly)
        slc2 = ds2.GetRasterBand(1).ReadAsArray(id3,id1,int(id4-id3),int(id2-id1))
        VHifg = slc1*np.conj(slc2)

        # amplitude for second date in pair
        fieldmaskVHamp = np.zeros([int(id2-id1),int(id4-id3)],'complex')
        mask = (fieldccarray==f)
        fieldmaskVHamp[mask] = slc2[mask]
        fieldampVH = np.mean(np.abs(fieldmaskVHamp[np.nonzero(np.abs(fieldmaskVHamp))]))
        fieldampVHstd = np.std(np.abs(fieldmaskVHamp[np.nonzero(np.abs(fieldmaskVHamp))]))
        fieldampVHtemp = np.append(fieldampVHtemp,fieldampVH)
        fieldampVHstdtemp = np.append(fieldampVHstdtemp,fieldampVHstd)

        # calculate coherence
        abs1VH = moving_window_mean(slc1*np.conj(slc1), 10)
        abs2VH = moving_window_mean(slc2*np.conj(slc2), 10)
        coh_cpx = moving_window_mean(VHifg, 10)/(np.sqrt(abs1VH*abs2VH))
        cohVH = np.clip(np.abs(coh_cpx), 0, 1)
        nan_mask = np.isnan(VHifg)
        zero_mask = VVifg == 0
        cohVH[nan_mask] = np.nan
        cohVH[zero_mask] = 0

        # calculate VVVH coherence
        VVVHifg = VVifg*np.conj(VHifg)
        coh_cpx = moving_window_mean(VVVHifg, 10)/(np.sqrt(abs1VV*abs2VV*abs1VH*abs2VH))
        cohVVVH = np.clip(np.abs(coh_cpx), 0, 1)
        nan_mask = np.isnan(VVVHifg)
        zero_mask = VVifg == 0
        cohVVVH[nan_mask] = np.nan
        cohVVVH[zero_mask] = 0
        
        # mask to separate roads and field
        roadmaskVV = np.zeros([int(id2-id1),int(id4-id3)],dtype='complex')
        mask = (roadarray==1)
        roadmaskVV[mask]= VVifg[mask]
        fieldmaskVV = np.zeros([int(id2-id1),int(id4-id3)],dtype='complex')
        mask = (fieldarray==1)
        fieldmaskVV[mask]= VVifg[mask]
        fieldmaskVH = np.zeros([int(id2-id1),int(id4-id3)],dtype='complex')
        fieldmaskVH[mask]= VHifg[mask]
        fieldmaskVVVH = np.zeros([int(id2-id1),int(id4-id3)],dtype='complex')
        fieldmaskVVVH[mask]= VVVHifg[mask]
        
        # apply coherence threshold
        mask = (coh<cohlim)
        roadmaskVV[mask]= 0
        fieldmaskVV[mask]= 0
        fieldmaskVH[mask]= 0
        fieldmaskVVVH[mask]= 0

        # get coherence of roads and fields
        roadcoh = np.zeros([int(id2-id1),int(id4-id3)])
        mask = (roadarray==1)
        roadcoh[mask]= coh[mask]
        fieldcoh = np.zeros([int(id2-id1),int(id4-id3)])
        mask = (fieldarray==1)
        fieldcoh[mask]= coh[mask]
        fieldcohVH = np.zeros([int(id2-id1),int(id4-id3)])
        fieldcohVH[mask]= cohVH[mask]
        fieldcohVVVH = np.zeros([int(id2-id1),int(id4-id3)])
        fieldcohVVVH[mask]= cohVVVH[mask]
        
        # count number of coherent pixels
        roadn = np.count_nonzero(roadmaskVV)
        fieldn = np.count_nonzero(fieldmaskVV)
        roadntemp = np.append(roadntemp,roadn)
        fieldntemp = np.append(fieldntemp,fieldn)

        # expand array to include road pixels near road
        ckernel = cv2.getStructuringElement(cv2.MORPH_RECT,(40,8))
        dilate = cv2.dilate(fieldarray,ckernel,iterations=5)
        mask = (dilate==0)
        roadmaskVV[mask]= 0
        fieldmaskVV[mask]= 0
        fieldmaskVH[mask]= 0
        
        # calculate average phase difference
        roadavg = np.mean(roadmaskVV[np.nonzero(roadmaskVV)])
        fieldavgVV = np.mean(fieldmaskVV[np.nonzero(fieldmaskVV)])
        fieldavgVH = np.mean(fieldmaskVH[np.nonzero(fieldmaskVH)])
        diffphsVV = np.angle(fieldavgVV*np.conj(roadavg))
        diffphsVH = np.angle(fieldavgVH*np.conj(roadavg))
        fieldavgVVVH = np.mean(fieldmaskVVVH[np.nonzero(fieldmaskVVVH)])
        diffphsVVVH = np.angle(fieldavgVVVH)
        roadphstemp = np.append(roadphstemp,np.angle(roadavg))
        fieldphsVVtemp = np.append(fieldphsVVtemp,np.angle(fieldavgVV))
        fieldphsVHtemp = np.append(fieldphsVHtemp,np.angle(fieldavgVH))
        diffphsVVtemp = np.append(diffphsVVtemp,diffphsVV)
        diffphsVHtemp = np.append(diffphsVHtemp,diffphsVH)
        diffphsVVVHtemp = np.append(diffphsVVVHtemp,diffphsVVVH)

        # calculate skewness
        roadskew = scipy.stats.skew(np.angle(roadmaskVV[np.nonzero(roadmaskVV)]*np.conj(roadavg))) 
        fieldskewVV = scipy.stats.skew(np.angle(fieldmaskVV[np.nonzero(fieldmaskVV)]*np.conj(fieldavgVV)))
        fieldskewVH = scipy.stats.skew(np.angle(fieldmaskVH[np.nonzero(fieldmaskVH)]*np.conj(fieldavgVH)))  
        roadskewtemp = np.append(roadskewtemp,roadskew)
        fieldskewVVtemp = np.append(fieldskewVVtemp,fieldskewVV)
        fieldskewVHtemp = np.append(fieldskewVHtemp,fieldskewVH)

        # calculate errors
        roadvar = np.nanmean(-2*np.log(np.abs(roadcoh[np.nonzero(roadmaskVV)])))
        fieldvarVV = np.nanmean((-2*np.log(np.abs(fieldcoh[np.nonzero(fieldmaskVV)]))))
        fieldvarVH = np.nanmean((-2*np.log(np.abs(fieldcohVH[np.nonzero(fieldmaskVH)]))))
        diffstdVV = np.sqrt((roadvar/roadn)+(fieldvarVV/fieldn))
        diffstdVH = np.sqrt((roadvar/roadn)+(fieldvarVH/fieldn))
        fieldvarVVVH = np.nanmean(-2*np.log(np.abs(fieldcohVVVH[np.nonzero(fieldmaskVVVH)])))
        diffstdVVVH = np.sqrt(fieldvarVVVH)
        roadvartemp = np.append(roadvartemp,roadvar)
        fieldvarVVtemp = np.append(fieldvarVVtemp,fieldvarVV)
        fieldvarVHtemp = np.append(fieldvarVHtemp,fieldvarVH)
        fieldvarVVVHtemp = np.append(fieldvarVVVHtemp,fieldvarVVVH)
        diffstdVVtemp = np.append(diffstdVVtemp,diffstdVV)
        diffstdVHtemp = np.append(diffstdVHtemp,diffstdVH)
        diffstdVVVHtemp = np.append(diffstdVVVHtemp,diffstdVVVH)
        end = time.time()
        print(f'time elapsed: {(end - start)} sec')
    # write to dataframes
    column = f'field_{f}'
    roadpixel_df[column] = roadpixeltemp
    fieldpixel_df[column] = fieldpixeltemp
    fieldampVV_df[column] = fieldampVVtemp 
    fieldampVVstd_df[column] = fieldampVVstdtemp
    fieldampVH_df[column] = fieldampVHtemp 
    fieldampVHstd_df[column] = fieldampVHstdtemp  
    roadn_df[column] = roadntemp 
    fieldn_df[column] = fieldntemp  
    roadphs_df[column] = roadphstemp 
    fieldphsVV_df[column] = fieldphsVVtemp
    fieldphsVH_df[column] = fieldphsVHtemp  
    diffphsVV_df[column] = diffphsVVtemp
    diffphsVH_df[column] = diffphsVHtemp 
    diffphsVVVH_df[column] = diffphsVVVHtemp
    roadskew_df[column] = roadskewtemp
    fieldskewVV_df[column] = fieldskewVVtemp
    fieldskewVH_df[column] = fieldskewVHtemp
    roadvar_df[column] = roadvartemp 
    fieldvarVV_df[column] = fieldvarVVtemp 
    fieldvarVH_df[column] = fieldvarVHtemp 
    fieldvarVVVH_df[column] = fieldvarVVVHtemp 
    diffstdVV_df[column] = diffstdVVtemp
    diffstdVH_df[column] = diffstdVHtemp
    diffstdVVVH_df[column] = diffstdVVVHtemp   
print('save dataframes')
# TODO add to when saving all dataframes
delta = (diffphsVV_df['date']-diffphsVV_df['date'][0]).dt.days
delta = np.array(delta)

deltaamp = (fieldampVV_df['date']-fieldampVV_df['date'][0]).dt.days
deltaamp = np.array(deltaamp)

fieldampVV_df['num_days'] = deltaamp
fieldampVVstd_df['num_days'] = deltaamp
fieldampVH_df['num_days'] = deltaamp
fieldampVHstd_df['num_days'] = deltaamp
roadn_df['num_days'] = delta
fieldn_df['num_days'] = delta
roadphs_df['num_days'] = delta
fieldphsVV_df['num_days'] = delta
fieldphsVH_df['num_days'] = delta
diffphsVV_df['num_days'] = delta
diffphsVH_df['num_days'] = delta
diffphsVVVH_df['num_days'] = delta
roadskew_df['num_days'] = delta
fieldskewVV_df['num_days'] = delta
fieldskewVH_df['num_days'] = delta
roadvar_df['num_days'] = delta
fieldvarVV_df['num_days'] = delta
fieldvarVH_df['num_days'] = delta
fieldvarVVVH_df['num_days'] = delta
diffstdVV_df['num_days'] = delta
diffstdVH_df['num_days'] = delta
diffstdVVVH_df['num_days'] = delta

# save dataframes
roadpixel_df.to_pickle(f'{workdir}/dataframes/VV/roadpixel_df.pkl')
fieldpixel_df.to_pickle(f'{workdir}/dataframes/VV/fieldpixel_df.pkl')
fieldampVV_df.to_pickle(f'{workdir}/dataframes/VV/fieldamp_df.pkl')
fieldampVVstd_df.to_pickle(f'{workdir}/dataframes/VV/fieldampstd_df.pkl')
fieldampVH_df.to_pickle(f'{workdir}/dataframes/VH/fieldamp_df.pkl')
fieldampVHstd_df.to_pickle(f'{workdir}/dataframes/VH/fieldampstd_df.pkl')
roadn_df.to_pickle(f'{workdir}/dataframes/VV/roadn_df.pkl')
fieldn_df.to_pickle(f'{workdir}/dataframes/VV/fieldn_df.pkl')
roadphs_df.to_pickle(f'{workdir}/dataframes/VV/roadphs_df.pkl')
fieldphsVV_df.to_pickle(f'{workdir}/dataframes/VV/fieldphs_df.pkl')
fieldphsVH_df.to_pickle(f'{workdir}/dataframes/VH/fieldphs_df.pkl')
diffphsVV_df.to_pickle(f'{workdir}/dataframes/VV/diffphs_df.pkl')
diffphsVH_df.to_pickle(f'{workdir}/dataframes/VH/diffphs_df.pkl')
diffphsVVVH_df.to_pickle(f'{workdir}/dataframes/VV-VH/diffphs_df.pkl')
roadskew_df.to_pickle(f'{workdir}/dataframes/VV/roadskew_df.pkl')
fieldskewVV_df.to_pickle(f'{workdir}/dataframes/VV/fieldskew_df.pkl')
fieldskewVH_df.to_pickle(f'{workdir}/dataframes/VH/fieldskew_df.pkl')
roadvar_df.to_pickle(f'{workdir}/dataframes/VV/roadvar_df.pkl')
fieldvarVV_df.to_pickle(f'{workdir}/dataframes/VV/fieldvar_df.pkl')
fieldvarVH_df.to_pickle(f'{workdir}/dataframes/VH/fieldvar_df.pkl')
fieldvarVVVH_df.to_pickle(f'{workdir}/dataframes/VV-VH/fieldvar_df.pkl')
diffstdVV_df.to_pickle(f'{workdir}/dataframes/VV/diffstd_df.pkl')
diffstdVH_df.to_pickle(f'{workdir}/dataframes/VH/diffstd_df.pkl')
diffstdVVVH_df.to_pickle(f'{workdir}/dataframes/VV-VH/diffstd_df.pkl')

end = time.time()
print(f'time elapsed: {(end - start)/60} min')
print('done')