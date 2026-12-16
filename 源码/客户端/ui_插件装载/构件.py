'页面共用的小构件：描述树、图标与预览地址'
import base64
from pathlib import Path as 路径
from pywebbridge.元素 import span
from .常量 import 样式模块

__all__=['画稿座','画图标','预览地址']


class 画稿座(span):
    '卡片头与详情顶共用的画稿座。没有画稿时留一个空座，保持对齐'
    def __init__(自身,画稿=None):
        super().__init__({'data-dsh-css':样式模块,'class':'cardIcon','aria-hidden':'true'},画稿)


def 画图标(工厂,尺寸=None,类名=None,隐藏=False,模块=False):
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


def 预览地址(文件名):
    '把迁移来的中文预览图读成数据地址'
    文件路径=str(路径(__file__).parent/'静态资产'/文件名)
    句柄=open(文件路径,'rb')
    数据=句柄.read()
    句柄.close()
    return 'data:image/svg+xml;base64,'+base64.b64encode(数据).decode('ascii')
