"""
Fire detection on images with YOLOv4 custom model to consider two classes: Fire and Smoke

"""

from __future__ import annotations

def img_firedetectv1(imgLoc: str) -> tuple[str, str]:
    """
    Detect fire and smoke in an image with a custom YOLOv4 model (Darknet).

    Parameters
    ----------
    imgLoc : str
        Image file.

    Returns
    -------
    tuple of str
        (Darknet output, ``"yes"``/``"no"``).

    Notes
    -----
    Needs Darknet with the model weights and config in the folder given by
    :func:`glass.fire.cons.photocls.darkpath`.
    """

    import subprocess
    from glass.fire.cons.photocls import darkpath

    dpath = darkpath()

    #command
    bashCommand = (
        './darknet detect yolov4_treino_416.cfg '
        'yolov4_treino_maisteste_final.weights '
        f'{imgLoc} -thresh 0.3 -dont_show'
    )

    proc = subprocess.Popen(
        bashCommand.split(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        cwd=dpath
    )

    output, error = proc.communicate()

    # digest results for final information, 
    # if Smoke or Fire in output string then it was detected:
    if str(output).find('Smoke') == -1 and str(output).find('Fire') == -1:
        res= 'No fire or smoke in the image'

    else:

        res = 'Smoke or Fire detected in the image.'


    return output, res


def img_firedetect(imgLoc: str, outimg: str | None = None) -> dict[str, list[int]]:
    """
    Detect fire and smoke in an image with a custom YOLOv4 model and return the
    confidence of each detection.

    Parameters
    ----------
    imgLoc : str
        Image file.
    outimg : str, optional
        Copy the image with the predictions to this file.

    Returns
    -------
    dict
        ``{'fire': [confidences], 'smoke': [confidences]}``.
    """

    import subprocess
    import os
    from glass.fire.cons.photocls import darkpath
    from glass.pys.oss   import copy_file

    dpath = darkpath()

    #command
    bashCommand = (
        './darknet detect yolov4_treino_416.cfg '
        'yolov4_treino_maisteste_final.weights '
        f'{imgLoc} -thresh 0.3 -dont_show'
    )

    proc = subprocess.Popen(
        bashCommand.split(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        cwd=dpath
    )

    output, error = proc.communicate()

    # digest results for final information, 
    outstr = output.decode()

    outlst = outstr.split(' \n ')
    results = outlst[-1].split('\n')[2:-1]

    outp = {"fire": [], "smoke" : []}

    for r in results:
        if r.startswith('Fire'):
            outp["fire"].append(int(r.replace('Fire: ', '').replace('%', '')))
    
        elif r.startswith('Smoke'):
            outp["smoke"].append(int(r.replace('Smoke: ', '').replace('%', '')))
    
    # Copy prediciton image if outimg
    if outimg:
        copy_file(os.path.join(dpath, 'predictions.jpg'), outimg)

    return outp

