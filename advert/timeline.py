FPS=24
TOTAL=840                      # 35 s
CUTS=[204,360,480,588,696]     # bubble-burst transitions
# (first frame, end frame, recording, from s, to s, crop x,y,w,h in the 1280x720 recording)
SEGMENTS=[
 (204,252,'project-build', 1.5, 6.5,(195,130,900,420)),
 (252,288,'project-build',10.0,12.5,(155,30,972,600)),
 (288,360,'project-build',15.0,18.0,(780,38,345,545)),
 (360,420,'specialist-work',7.5,10.8,(152,30,720,560)),
 (420,480,'specialist-work',12.2,15.0,(155,90,660,430)),
 (480,588,'automation-run',45.0,50.5,(330,215,700,300)),
 (588,696,'ad-main',10.6,13.6,(205,155,880,305)),
]
