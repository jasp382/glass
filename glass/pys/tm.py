"""
Date and time helpers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import datetime


import datetime as dt


def now_as_int(utc: bool | None = None) -> int:
    """
    Return the current date and time as an integer ``YYYYMMDDhhmmss``.

    Parameters
    ----------
    utc : bool, optional
        If True, use UTC instead of local time.

    Returns
    -------
    int
        E.g. ``20261129143015``.
    """
    
    _now = dt.datetime.now() if not utc else \
        dt.datetime.utcnow()
    
    now = int(_now.strftime('%Y%m%d%H%M%S'))
    
    return now


def now_as_str(utc: bool | None = None) -> str:
    """
    Return a short, mostly alphabetic code for the current date and time.

    Each pair of digits of ``YYMMDDhhmmss`` is mapped to one or two characters.
    Useful for unique names of temporary files, tables or GRASS locations.

    Parameters
    ----------
    utc : bool, optional
        If True, use UTC instead of local time.

    Returns
    -------
    str
        Code such as ``'_a_lcb_c_e'`` (lower-case letters, digits and ``_``).
    """
    
    mapDic = {
        '00' : 'a',
        '01' : 'b', '02' : 'c', '03' : 'd', '04' : 'e', '05' : 'f', 
        '06' : 'g', '07' : 'h', '08' : 'i', '09' : 'j', '10' : 'k',
        '11' : 'l', '12' : 'm', '13' : 'n', '14' : 'o', '15' : 'p',
        '16' : 'q', '17' : 'r', '18' : 's', '19' : 't', '20' : 'u',
        '21' : 'v', '22' : 'w', '23' : 'x', '24' : 'y', '25' : 'z',
        '26' : '1', '27' : '2', '28' : '3', '29' : '4', '30' : '5',
        '31' : '6', '32' : '7', '33' : '8', '34' : '9', '35' : '0',
        '36' : '_a', '37' : '_c', '38' : '_d', '39' : '_e', '40' : '_f',
        '41' : '_g', '42' : '_h', '43' : '_i', '44' : '_j', '45' : '_k',
        '46' : '_l', '47' : '_m', '48' : '_n', '49' : '_o', '50' : '_p',
        '51' : '_q', '52' : '_r', '53' : '_s', '54' : '_t', '55' : '_u',
        '56' : '_v', '57' : '_w', '58' : '_x', '59' : '_y', '60' : '_z',
    }
    
    N = str(now_as_int(utc=utc))[2:]
    L = ''
    for c in range(0, len(N), 2):
        n = N[c:c+2]
        L += mapDic[n]
    
    return L


def now_as_unix(utc: bool | None = None, retnotunix: bool | None = None) -> int | tuple[int, str]:
    """
    Return the current time as a Unix timestamp (seconds).

    Parameters
    ----------
    utc : bool, optional
        If True, use UTC instead of local time.
    retnotunix : bool, optional
        If True, also return the time as ``'YYYY-MM-DD hh:mm:ss'``.

    Returns
    -------
    int or tuple of (int, str)
        Timestamp, or ``(timestamp, formatted_time)``.
    """

    import time

    now = dt.datetime.now().replace(microsecond=0) \
        if not utc else dt.datetime.utcnow().replace(microsecond=0)
    
    unix = int(time.mktime(now.timetuple()))

    r = unix if not retnotunix else (unix, now.strftime('%Y-%m-%d %H:%M:%S'))

    return r


def day_to_intervals(interval_period: int) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """
    Split a day into consecutive intervals of a given number of minutes.

    Parameters
    ----------
    interval_period : int
        Interval length in minutes; should divide 1440.

    Returns
    -------
    list of tuple
        ``[((h0, m0), (h1, m1)), ...]`` with the lower and upper bound of each
        interval as ``(hour, minutes)``.
    """
    
    MINUTES_FOR_DAY = 24 * 60
    NUMBER_INTERVALS = MINUTES_FOR_DAY // interval_period
    
    INTERVALS = []
    
    for i in range(NUMBER_INTERVALS):
        start = i * interval_period
        end   = start + interval_period
        
        INTERVALS.append((divmod(start, 60), divmod(end, 60)))
    
    return INTERVALS


def day_to_intervals2(intervaltime: str) -> list[tuple[str, str]]:
    """
    Split a day into consecutive intervals given as ``'hh:mm:ss'`` strings.

    Parameters
    ----------
    intervaltime : str
        Interval length as ``'hh:mm:ss'``, e.g. ``'01:00:00'``.

    Returns
    -------
    list of tuple of (str, str)
        ``[('00:00:00', '01:00:00'), ..., ('23:00:00', '23:59:59')]``. The last
        interval always ends at ``'23:59:59'``.
    """
    
    from datetime import datetime, timedelta
    
    TIME_OF_DAY = timedelta(hours=23, minutes=59, seconds=59)
    DURATION    = datetime.strptime(intervaltime, "%H:%M:%S")
    DURATION    = timedelta(
        hours=DURATION.hour, minutes=DURATION.minute,
        seconds=DURATION.second
    )
    
    PERIODS = []
    
    upperInt = timedelta(hours=0, minutes=0, seconds=0)
    
    while upperInt < TIME_OF_DAY:
        if not PERIODS:
            lowerInt = timedelta(hours=0, minutes=0, seconds=0)
        
        else:
            lowerInt = upperInt
        
        upperInt = lowerInt + DURATION
        
        PERIODS.append((
            "0" + str(lowerInt) if len(str(lowerInt)) == 7 else str(lowerInt),
            "0" + str(upperInt) if len(str(upperInt)) == 7 else str(upperInt)
        ))
    
    PERIODS[-1] = (PERIODS[-1][0], '23:59:59')
    
    return PERIODS


def daysrange(firstday: str, lastday: str) -> list[str]:
    """
    List all days between two dates, both included.

    Parameters
    ----------
    firstday : str
        First day as ``'YYYY-MM-DD'``.
    lastday : str
        Last day as ``'YYYY-MM-DD'``.

    Returns
    -------
    list of str
        Days as ``'YYYY-MM-DD'``.
    """

    import datetime as dt

    f_year, f_month, f_day = firstday.split("-")
    l_year, l_month, l_day = lastday.split("-")

    # String to datetime
    fday = dt.date(int(f_year), int(f_month), int(f_day))
    lday = dt.date(int(l_year), int(l_month), int(l_day))

    # Days of difference
    ndays = lday - fday

    # Get days between 
    all_days = [fday] + [fday + dt.timedelta(
        days=i+1) for i in range(ndays.days)]
    
    # Convert days to string
    all_days = ["{}-{}-{}".format(
        str(d.year),
        str(d.month) if len(str(d.month)) == 2 else "0" + str(d.month),
        str(d.day) if len(str(d.day)) == 2 else "0" + str(d.day)
    ) for d in all_days]

    return all_days


def intervals_in_timerange(min_hour: int, max_hour: int, interval_duration: int) -> list[datetime.time]:
    """
    List the start times of fixed-length intervals between two hours of the day.

    Parameters
    ----------
    min_hour : int
        First hour (0-23).
    max_hour : int
        Last hour (0-23); times after ``max_hour:00`` are dropped.
    interval_duration : int
        Interval length in minutes.

    Returns
    -------
    list of datetime.time
        Times from ``min_hour:00`` to ``max_hour:00`` every ``interval_duration``
        minutes.
    """

    import datetime as dt

    now = dt.datetime.now()

    intervals = [dt.datetime(now.year, now.month, now.day, min_hour, 0, 0)]
    last_dt = dt.datetime(now.year, now.month, now.day, max_hour, 0, 0)

    tst_dt = intervals[0]
    i  = 0

    while tst_dt < last_dt:
        intervals.append(intervals[i] + dt.timedelta(minutes=interval_duration))

        i += 1

        tst_dt = intervals[i]
    
    if intervals[-1] > last_dt:
        intervals = intervals[:-1]
    
    intervals = [t.time() for t in intervals]

    return intervals

