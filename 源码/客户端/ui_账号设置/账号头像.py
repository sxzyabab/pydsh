'账号身份旁边的头像。没有图片或加载失败时用缺省图标'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import img,元素
from ..ui_基础界面组件 import 具名图标
from .样式_账号头像 import 样式模块,所有样式

__all__=['账号头像','账号头像规格','读账号头像规格','所有样式']


@数据类(frozen=True)
class 账号头像规格:
    '''头像这一轮的只读形状。
    avatar 缺席或不是 dict 时按没有头像；
    status 为 ready 且 url 非空才算就绪，其余情况画缺省图标；
    avatarFailed 缺席或不可调用时，加载失败不上报。
    '''
    就绪:bool=False
    地址:object=None
    快照:object=None
    失败:object=None


def 读账号头像规格(属性:dict)->账号头像规格:
    '外部份额只在这里读一次，渲染只读字段'
    头像=属性['avatar'] if 'avatar' in 属性 else None
    快照=None
    地址=None
    就绪=False
    if type(头像) is dict:
        快照=头像
        状态=头像['status'] if 'status' in 头像 else None
        候选=头像['url'] if 'url' in 头像 else None
        if 状态=='ready' and 候选 != None and 候选 != '':
            地址=候选
            就绪=True
    失败=属性['avatarFailed'] if 'avatarFailed' in 属性 else None
    if 失败 == None or not callable(失败):
        失败=None
    return 账号头像规格(就绪=就绪,地址=地址,快照=快照,失败=失败)


def 账号头像(属性:dict)->元素:
    '按份额交出头像描述。就绪画图片，其余画用户图标'
    规格=读账号头像规格(属性)

    def 出错(_事件:object=None):
        '图片没加载出来时把这一份快照报给业主'
        if 规格.失败 is not None:
            规格.失败(规格.快照)

    if 规格.就绪:
        return img({
            'class':'image',
            'data-dsh-css':样式模块,
            'src':规格.地址,
            'alt':'',
            'referrerPolicy':'no-referrer',
            '出错时':出错,
        })
    return 具名图标.用户16({'size':16})
