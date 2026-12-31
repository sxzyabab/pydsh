'页面共用的小构件：描述树、图标与预览地址'
from __future__ import annotations
lazy import base64
lazy from collections.abc import Callable as 可调用
lazy from pathlib import Path as 路径
lazy from pywebbridge.元素 import span
lazy from .常量 import 样式模块

__all__=['画稿座','图标工具','预览资产']


class 画稿座(span):
    '卡片头与详情顶共用的画稿座。没有画稿时留一个空座，保持对齐'
    def __init__(自身,画稿:object=None):
        super().__init__({'data-dsh-css':样式模块,'class':'cardIcon','aria-hidden':'true'},画稿)


class 图标工具:
    '图标的描述：类名、隐藏与样式前缀都在同一次创建里写定'

    @staticmethod
    def 画(工厂:可调用,尺寸:object=None,类名:str|None=None,隐藏:bool=False,模块:bool=False)->object|None:
        '交出图标描述。类名写进同一次创建，不再落地后再改'
        属性={}
        if 尺寸 is not None:
            属性['size']=尺寸
        描述=工厂(属性)
        if 描述 is None:
            return None
        if 类名 is not None:
            描述.属性['class']=类名
        if 隐藏 is True:
            描述.属性['aria-hidden']='true'
        if 模块 is True:
            描述.属性['data-dsh-css']=样式模块
        return 描述


class 预览资产:
    '迁移来的中文预览图，读成可直接放进 img 的数据地址'

    @staticmethod
    def 地址(文件名:str)->str:
        '把迁移来的中文预览图读成数据地址'
        文件路径=str(路径(__file__).parent/'静态资产'/文件名)
        句柄=open(文件路径,'rb')
        try:
            数据=句柄.read()
        finally:
            句柄.close()
        return 'data:image/svg+xml;base64,'+base64.b64encode(数据).decode('ascii')
