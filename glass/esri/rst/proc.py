
"""
Tools for Resampling
"""

def rst_resampling(inRst, outRst, outCell, template=None,
                   technique=None):
    """
    Change the spatial resolution of your raster dataset and set rules for
    aggregating or interpolating values across the new pixel sizes.
    
    technique options:
    * NEAREST
    * MAJORITY
    * BILINEAR
    * CUBIC
    """
    
    import os
    from glass.pys import obj_to_lst
    
    inRst = obj_to_lst(inRst)
    
    # Get outputs
    outRst = obj_to_lst(outRst)
    
    if len(inRst) != len(outRst):
        from glass.pys.oss import fprop
        
        OUT_FOLDER = outRst[0] if os.path.isdir(outRst[0]) else \
            os.path.dirname(outRst[0]) if os.path.isfile(outRst[0]) else \
            None
        
        if not OUT_FOLDER:
            raise ValueError('outRst value is not valid')
        
        outRst = [os.path.join(OUT_FOLDER, fprop(i, 'fn') + '.tif') for i in inRst]
        
        for i in range(len(inRst)):
            if inRst[i] == outRst[i]:
                outRst[i] = os.path.join(OUT_FOLDER, "res_{}.tif".format(
                    fprop(outRst[i], 'fn')))
    
    if template:
        tempEnvironment0 = arcpy.env.extent
        arcpy.env.extent = template
    
    technique = "NEAREST" if not technique else technique
    
    CELLSIZE = "{a} {a}".format(a=str(outCell))
    for i in range(len(inRst)):
        arcpy.Resample_management(
            inRst[i], outRst[i], CELLSIZE, technique
        )
    
    if template:
        arcpy.env.extent = tempEnvironment0
    
    return outRst
