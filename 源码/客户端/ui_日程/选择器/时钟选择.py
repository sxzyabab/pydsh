'时、分、秒三列的面板。光标与草稿由业主持有，这里只按它们交出描述'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ..任务.任务时刻 import 时刻文本工具
lazy from .选择器弹出 import 选择器面板
lazy from ..样式_时钟选择 import 样式模块,所有样式

__all__=['时钟面板','底时钟','时钟列项','时钟光标','所有样式']


@数据类(frozen=True)
class 时钟列项:
    '一列时钟选项：名字与格数'
    标签:str
    数量:int


@数据类(frozen=True)
class 时钟光标:
    '焦点落在哪一列的哪一格'
    列:int
    格:int

    def 换列(自身,列:int,总数:int)->时钟光标:
        '左右换列，格号夹在目标列长度里'
        return 时钟光标(列=列,格=min(自身.格,总数-1))


时钟列定义=(
    时钟列项(标签='时',数量=24),
    时钟列项(标签='分',数量=60),
    时钟列项(标签='秒',数量=60),
)


def 补选项(数量:int)->list:
    '从 00 排到数量减一'
    列=[]
    序=0
    while 序<数量:
        文=str(序)
        if len(文)<2:
            文='0'+文
        列.append(文)
        序=序+1
    return 列


def 底时钟(值:str|None)->str:
    '没有完整时钟就从午夜起'
    秒=时刻文本工具.秒精度(值 or '')
    if len(秒)==8 and 秒[2]==':' and 秒[5]==':':
        return 秒
    return '00:00:00'


def 时钟面板(值:str|None,锚名:str,光标:时钟光标,要秒:bool,改光标:可调用,选时间:可调用)->选择器面板:
    '三列选项，位置由业主写在触发钮上的锚名给出'
    列=时钟列定义 if 要秒 else 时钟列定义[:2]
    底=底时钟(值)
    已选=[底[0:2],底[3:5],底[6:8]]
    列节点=[]
    序=0
    for 项 in 列:
        选项=补选项(项.数量)
        行列表=[]
        下标=0
        for 文 in 选项:
            行列表.append(div({
                'role':'option',
                'class':'option selected' if 文==已选[序] else 'option',
                'data-dsh-css':样式模块,
                'aria-selected':'true' if 文==已选[序] else 'false',
                'tabIndex':0 if 光标.列==序 and 光标.格==下标 else -1,
                '被点击时':绑选(序,文,已选,选时间),
                '键按下时':绑键(序,文,下标,len(选项),列,已选,光标,改光标,选时间),
            },文))
            下标=下标+1
        列节点.append(div({
            'role':'listbox',
            'aria-label':项.标签,
            'class':'column',
            'data-dsh-css':样式模块,
        },*行列表))
        序=序+1
    return 选择器面板(锚名,'时间','clock',样式模块,*列节点)


def 绑选(序:int,文:str,已选:list,选时间:可调用)->可调用:
    '每一行配一个只认自己时刻的点击回调'
    def 点击_时钟项(事件:object|None=None):
        '选中这一格'
        下一=list(已选)
        下一[序]=文
        选时间(':'.join(下一))
    return 点击_时钟项


def 绑键(序:int,文:str,下标:int,总数:int,列:tuple,已选:list,光标:时钟光标,改光标:可调用,选时间:可调用)->可调用:
    '每一行配一个按键回调。回车选中，左右换列，上下移动'
    def 键(事件:object):
        '这一格的键盘处理'
        if 事件.key=='Enter' or 事件.key==' ':
            事件.preventDefault()
            下一=list(已选)
            下一[序]=文
            选时间(':'.join(下一))
            return
        if 事件.key=='ArrowLeft' or 事件.key=='ArrowRight':
            事件.preventDefault()
            目标=序+(1 if 事件.key=='ArrowRight' else -1)
            if 目标<0 or 目标>=len(列):
                return
            改光标(光标.换列(目标,列[目标].数量))
            return
        if 事件.key=='Home' or 事件.key=='End':
            事件.preventDefault()
            改光标(时钟光标(列=序,格=0 if 事件.key=='Home' else 总数-1))
            return
        if 事件.key!='ArrowDown' and 事件.key!='ArrowUp':
            return
        事件.preventDefault()
        步=1 if 事件.key=='ArrowDown' else -1
        改光标(时钟光标(列=序,格=min(max(下标+步,0),总数-1)))
    return 键
