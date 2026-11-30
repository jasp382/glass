"""
Raster Charts
"""

from __future__ import annotations


def rst_histogram(rst: str, bins: int, png: str, xaxis: list[float] | None = None, figdim: tuple[float, float] = (10, 6)) -> str:
    """
    Save the histogram of a raster as an image (seaborn).

    Parameters
    ----------
    rst : str
        Raster.
    bins : int
        Number of bins.
    png : str
        Output image.
    xaxis : list of float, optional
        X ticks.
    figdim : tuple of float, default (10, 6)
        Figure size (inches).

    Returns
    -------
    str
        ``png``.
    """

    import matplotlib.pyplot as plt
    import seaborn as sns
    import rioxarray as rxr

    from glass.pys.oss import fprop

    sns.set(font_scale=1.5, style="whitegrid")

    # Open data 
    src = rxr.open_rasterio(rst, masked=True)

    fn = fprop(rst, 'fn')

    # Plot a histogram
    f, ax = plt.subplots(figsize=figdim)

    src.plot.hist(ax=ax, color="purple", bins=bins)

    if not xaxis:
        ax.set(
            title=f"Distribution of {fn} Raster",
            xlabel=fn, ylabel='Frequency'
        )
    else:
        ax.set(
            title=f"Distribution of {fn} Raster",
            xlabel=fn, ylabel='Frequency',
            xticks=xaxis
        )
    plt.savefig(png)

    return png

