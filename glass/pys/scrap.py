"""
Extract text from HTML pages.
"""

from __future__ import annotations

def get_text_in_html(url: str, tags: list[str] = ['h1', 'h2', 'h3', 'p']) -> dict[str, list[str]]:
    """
    Download a web page and return the text inside the given HTML tags.

    Parameters
    ----------
    url : str
        Address of the page.
    tags : list of str, default ['h1', 'h2', 'h3', 'p']
        Tags whose text is extracted.

    Returns
    -------
    dict of {str: list of str}
        For each tag, the text of every occurrence (inner markup removed).
    """
    
    import re
    from urllib.request import urlopen
    from bs4 import BeautifulSoup
    
    response = urlopen(url)
    
    html_doc = response.read()
    
    soup = BeautifulSoup(html_doc, 'html.parser')
    
    txtData = {
        tag : [re.sub(
            '<[^>]+>', '', str(x)
        ).strip('\n') for x in soup.find_all(tag)] for tag in tags
    }
    
    return txtData


def get_text_in_CssClass(url: str, classTag: str, cssCls: str,
                         texTags: str | list[str] = ['p']) -> dict[str, list[str]]:
    """
    Return the text of tags that are direct children of elements with a given
    tag and CSS class.

    Parameters
    ----------
    url : str
        Address of the page.
    classTag : str
        Tag of the container elements (e.g. ``'div'``).
    cssCls : str
        CSS class of the container elements.
    texTags : str or list of str, default ['p']
        Child tags whose text is extracted. Only direct children are searched.

    Returns
    -------
    dict of {str: list of str}
        For each tag in ``texTags``, the text of all matching children.
    """
    
    from urllib.request import urlopen
    import re
    from bs4  import BeautifulSoup
    from glass.pys import obj_to_lst
    
    resp = urlopen(url)
    
    html_doc = resp.read()
    
    soup = BeautifulSoup(html_doc, 'html.parser')
    
    data = soup.find_all(classTag, class_=cssCls)
    
    rslt = {}
    texTags = obj_to_lst(texTags)
    for node in data:
        for t in texTags:
            chld = node.findChildren(t, recursive=False)
            
            l = [re.sub('<[^>]+>', '', str(x)).strip('\n') for x in chld]
            
            if t not in rslt:
                rslt[t] = l
            
            else:
                rslt[t] += l
    
    return rslt
