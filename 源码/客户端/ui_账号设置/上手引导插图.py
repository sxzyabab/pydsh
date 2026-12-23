'浅色和深色各一张装饰图'
from __future__ import annotations
import base64
from dataclasses import dataclass as 数据类
from pathlib import Path as 路径
from pywebbridge.元素 import div,img,元素
from .样式_桌面上手引导 import 样式模块,所有样式

__all__=['上手引导插图','图地址','所有样式']


def 图地址(文件名:str)->str:
    '把静态图读成数据地址'
    文件路径=str(路径(__file__).parent/'静态资产'/文件名)
    with open(文件路径,'rb') as 句柄:
        数据=句柄.read()
    if 文件名.endswith('.svg'):
        类型='image/svg+xml'
    elif 文件名.endswith('.webp'):
        类型='image/webp'
    else:
        类型='application/octet-stream'
    return 'data:'+类型+';base64,'+base64.b64encode(数据).decode('ascii')


@数据类(frozen=True)
class 插图规格:
    '一张叠图这一轮要显示的全部东西'
    浅地址:str=''
    深地址:str=''
    附加类:str|None=None

    def 合类名(自身)->str:
        '基础类加附加类'
        if 自身.附加类 is None:
            return 'illustration'
        return 'illustration '+自身.附加类


def 读插图规格(属性:dict)->插图规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    src、darkSrc 缺席或 None 时是空串。
    class 缺席、None 或空串时不加。
    页面、window 与其余键不进规格。
    '''
    if type(属性) is not dict:
        raise TypeError('上手引导插图份额必须是 dict')
    浅=属性.get('src')
    if 浅 is None:
        浅=''
    深=属性.get('darkSrc')
    if 深 is None:
        深=''
    附加=None
    值=属性.get('class')
    if type(值) is str and 值!='':
        附加=值
    return 插图规格(浅地址=浅,深地址=深,附加类=附加)


class 上手引导插图(元素):
    '浅色图和深色图叠在一起，由主题选择器决定显示哪张'
    def __init__(自身,属性:dict):
        '只把份额收成规格，不建节点'
        自身.规格=读插图规格(属性)
        super().__init__({})

    def 构建(自身)->元素:
        '两张图都在描述里，地址换了整棵跟着换'
        规格=自身.规格
        return div({
            'data-dsh-css':样式模块,
            'class':规格.合类名(),
            'aria-hidden':'true',
        },
            img({
                'data-dsh-css':样式模块,
                'class':'lightIllustration',
                'src':规格.浅地址,
                'alt':'',
            }),
            img({
                'data-dsh-css':样式模块,
                'class':'darkIllustration',
                'src':规格.深地址,
                'alt':'',
            }),
        )
