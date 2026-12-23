from __future__ import annotations
from pywebbridge.元素.SVG import svg
from ..ui_基础界面组件 import path

__all__=['浏览器种类','浏览器标识','浏览器向导图','导航变了','控件变了']

浏览器种类='browser'
浏览器标识='@deepseek-ai/dsh-client-ui-sidebar-browser'
导航变了='sidebar-browser/changed'#浏览器存储广播
控件变了='sidebar-browser/controls-changed'#浏览器控制器广播

蓝='#539CFA'


def 浏览器向导图(尺寸:int=36,类名:str|None=None)->object:
    '固定配色的浏览器向导图。向导按尺寸、类名调用'
    属性={
        'width':str(尺寸),
        'height':str(尺寸),
        'viewBox':'0 0 36 36',
        'fill':'none',
        'xmlns':'http://www.w3.org/2000/svg',
        'aria-hidden':'true',
    }
    if isinstance(类名,str) and 类名!='':
        属性['class']=类名
    return svg(属性,
        path({'d':'M17.9995 28.1465C23.6034 28.1465 28.1461 23.6038 28.1461 18C28.1461 12.3963 23.6034 7.85352 17.9995 7.85352C12.3958 7.85352 7.85303 12.3963 7.85303 18C7.85303 23.6038 12.3958 28.1465 17.9995 28.1465Z','stroke':蓝,'strokeWidth':'2'}),
        path({'d':'M8.57764 18H27.4211','stroke':蓝,'strokeWidth':'2','strokeLinecap':'square'}),
        path({'d':'M17.999 28.1467C20.0576 28.1467 21.6228 23.6039 21.6228 18C21.6228 12.3963 20.0576 7.85352 17.999 7.85352','stroke':蓝,'strokeWidth':'2'}),
        path({'d':'M17.9992 28.1467C15.9407 28.1467 14.3755 23.6039 14.3755 18C14.3755 12.3963 15.9407 7.85352 17.9992 7.85352','stroke':蓝,'strokeWidth':'2'}),
    )
