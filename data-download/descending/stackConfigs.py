#!/usr/bin/env python3

import numpy as np
#
targetNumDates = 3 #may be able to increase this if you are using less than a full frame (<9-10 bursts, <3 swaths)
workdir  ='/path/to/your/dir/D144_SJV' #make sure this exists
dem      ='/path/to/your/dir/D144_SJV/dem/demLat_N34_N37_Lon_W118_W121.dem.wgs84' #make sure this exists too!

polygon = "&intersectsWith=POLYGON((-120.22 35.74,-119.25 35.74,-119.25 36.24,-120.22 36.24,-120.22 35.74))"
track   = "&relativeOrbit=144" #also referred to as "relative orbit" 

# now adding more dates to start on making a FULL stack 
date1   = '&start=2019-08-14'  #start of search date period
date2   = '&end=2023-09-22'    #end of search date period
pltdate = '20211014_20211020' #pair that you will plot in a later step. Needs to be real dates from your stack!   

rlooks     = 10 #range looks
alooks     = 3  #azimuth looks
nconnect   = 3  #how many int. connections to make
noverlap   = 1  #used in ESD
looks      = ' -r '+str(rlooks)+' -z '+str(alooks)+' ' #final looks of your large-area interferograms
swaths     = ' -n \'2 3\''    #list of swaths if you know you only need one or two, otherwise all.
connects   = ' -c '+str(nconnect)+' ' #number of interferogram connections
nESD       = ' -O '+str(noverlap)+' ' #number overlaps used in ESD

#this is the area you want to use to select bursts but may need be adjusted after your first iter of stackSentinel_VH
narrowpoly = ' -b \'35.74 36.24 -120.22 -119.25 \' '

#This is what you will eventually crop your image to.  
croppoly = np.array([[5000, 2000, 30000, 3500]])
