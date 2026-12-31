'一轮改动：单文件卡片，或多文件抬头加折叠列表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,li,span,ul
lazy from ..ui_基础界面组件 import 描边图标工具,描边图标集
lazy from ..ui_基础界面组件 import 锚名工具
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from .改动 import 读改动摘要
lazy from .已呈现 import 路径末段
lazy from .样式_改动文件 import 样式模块
lazy from .改动文件部件 import (
    所有样式,
    读抬头规格,
    读行规格,
    读预览规格,
    改动抬头,
    改动行,
    改动文件预览,
)

__all__=[
    '改动文件规格','行条目','读改动文件规格','改动卡',
    '改动对比坐标','上箭头','样式模块','所有样式',
]

折叠行数=4
路径序=[0]#描述标识的页内序号，同一页的 id 必须唯一


@数据类(frozen=True)
class 行条目:
    '改动列表里的一条，下标决定打开审阅时落到哪个文件'
    下标:int
    文件:object


@数据类(frozen=True)
class 改动文件规格:
    '''一轮改动卡的只读形状。
    摘要读不出来时整张卡不画；
    单文件是总数为 1 且文件表非空的那一条，
    可折表示完整文件表超过折叠上限，
    行表只含这一轮真正画出来的行。'''
    摘要:object
    会话标识:object
    序号:int|None
    目录:str|None
    展开:bool
    单文件:object
    行表:tuple
    可折:bool
    打开:object
    切换展开:object
    对比:object
    读取对比:object


def 读改动文件规格(属性:object)->改动文件规格|None:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    changes 缺席或读不成摘要时返回 None。
    cwd 缺席时为 None，展开只有真才算，
    openReview 与 切换展开 缺席时对应点击不生效，
    对比 与 loadChangesDiff 原样传给每份悬停预览。'''
    if type(属性) is not dict:
        raise TypeError('改动文件的份额必须是 dict')
    原文=属性.get('changes')
    摘要=读改动摘要(原文)
    if 摘要 is None:
        return None
    序号=原文.get('seq') if type(原文) is dict else None
    if type(序号) is not int:
        序号=None
    目录=属性.get('cwd')
    if type(目录) is not str:
        目录=None
    展开=属性.get('展开') is True
    单文件=None
    if 摘要.合计==1 and len(摘要.文件表)>0:
        单文件=摘要.文件表[0]
    可折=len(摘要.文件表)>折叠行数
    可见=摘要.文件表
    if 单文件 is None and 可折 is True and 展开 is not True:
        可见=摘要.文件表[:折叠行数]
    行表=[]
    if 单文件 is None:
        for 下标,文件 in enumerate(可见):
            行表.append(行条目(下标=下标,文件=文件))
    return 改动文件规格(
        摘要=摘要,
        会话标识=属性.get('sessionId'),
        序号=序号,
        目录=目录,
        展开=展开,
        单文件=单文件,
        行表=tuple(行表),
        可折=可折,
        打开=属性.get('openReview'),
        切换展开=属性.get('切换展开'),
        对比=属性['对比'],
        读取对比=属性.get('loadChangesDiff'),
    )


def 改动对比坐标(规格:改动文件规格)->list:
    '这张卡要读的对比坐标，按画出来的顺序'
    坐标=[]
    if 规格.单文件 is not None:
        坐标.append(0)
    for 条目 in 规格.行表:
        坐标.append(条目.下标)
    return 坐标


def 上箭头()->object:
    '上游 IconChevronUpOutlineRegular。基础界面组件还没有这个公开函数'
    return 描边图标工具.描边图标({'size':14},'0 0 16 16',[
        'M12 10L8.70711 6.70711C8.31658 6.31658 7.68342 6.31658 7.29289 6.70711L4 10',
    ],14,1)


################################ 改动卡 ################################

class 改动卡(div):
    '''一轮改动卡的整棵描述。
    单文件只有抬头，多文件是抬头加折叠列表；
    每份悬停预览贴在它那一行上，由 CSS 锚点定位置。'''

    def __init__(自身,属性:dict):
        规格=读改动文件规格(属性)
        if 规格 is None:
            super().__init__({
                'data-dsh-css':样式模块,
                'class':'card',
                'data-changed-files':'',
                'data-empty':'true',
            })
            return
        路径序[0]+=1
        路径标识='改动路径-'+str(路径序[0])
        根属性={
            'data-dsh-css':样式模块,
            'class':'card',
            'data-changed-files':'',
        }
        if 规格.单文件 is not None:
            根属性['data-single']='true'
        子=[]
        抬头锚名=锚名工具.新锚名('改动抬头')
        子.append(改动抬头(读抬头规格(抬头份额(规格,路径标识)),抬头锚名))
        if 规格.单文件 is not None:
            显示=工作区路径工具.解析工作区路径(规格.目录,规格.单文件.路径)
            子.append(改动文件预览(
                读预览规格({
                    '会话标识':规格.会话标识,
                    '序号':规格.序号,
                    '下标':0,
                    '显示':显示,
                }),规格.对比,计算重试回调(规格,0),抬头锚名))
            子.append(span({
                'data-dsh-css':样式模块,
                'id':路径标识,
                'hidden':True,
            },显示))
        else:
            项=[]
            for 条目 in 规格.行表:
                行锚名=锚名工具.新锚名('改动行')
                描述标识=路径标识+'-'+str(条目.下标)
                项.append(li({},
                    改动行(读行规格(行份额(规格,条目,路径标识)),行锚名),
                    改动文件预览(
                        读预览规格({
                            '会话标识':规格.会话标识,
                            '序号':规格.序号,
                            '下标':条目.下标,
                            '显示':工作区路径工具.解析工作区路径(规格.目录,条目.文件.路径),
                        }),规格.对比,计算重试回调(规格,条目.下标),行锚名),
                    span({
                        'data-dsh-css':样式模块,
                        'id':描述标识,
                        'hidden':True,
                    },工作区路径工具.解析工作区路径(规格.目录,条目.文件.路径))))
            if len(项)>0:
                子.append(ul({'data-dsh-css':样式模块,'class':'list'},*项))
        if 规格.可折 is True:
            子.append(折叠按钮(规格))
        super().__init__(根属性,*子)


def 抬头份额(规格:改动文件规格,路径标识:str)->dict:
    '抬头的图标、题文与计数'
    点下=计算打开回调(规格,0)
    if 规格.单文件 is not None:
        文件=规格.单文件
        return {
            '图标路径':文件.路径,
            '图标类别':None,
            '题文':'已编辑 '+路径末段(文件.路径),
            '增加':文件.增加,
            '删除':文件.删除,
            '二进制':文件.二进制,
            '过大':文件.过大,
            '无障碍':'查看 '+文件.展示名+' 的改动',
            '描述标识':路径标识,
            '点下':点下,
        }
    return {
        '图标路径':None,
        '图标类别':'code',
        '题文':'已编辑 '+str(规格.摘要.合计)+' 个文件',
        '增加':规格.摘要.增加,
        '删除':规格.摘要.删除,
        '二进制':False,
        '过大':False,
        '无障碍':'在侧边栏查看本轮改动',
        '描述标识':None,
        '点下':点下,
    }


def 行份额(规格:改动文件规格,条目:行条目,路径标识:str)->dict:
    '一行的展示名、计数与无障碍描述标识'
    return {
        '展示名':条目.文件.展示名,
        '增加':条目.文件.增加,
        '删除':条目.文件.删除,
        '二进制':条目.文件.二进制,
        '过大':条目.文件.过大,
        '描述标识':路径标识+'-'+str(条目.下标),
        '点下':计算打开回调(规格,条目.下标),
    }


class 折叠按钮(button):
    '展开或收起文件列表'

    def __init__(自身,规格:改动文件规格):
        总数=len(规格.摘要.文件表)
        if 规格.展开 is True:
            折文='收起'
            折标='收起改动文件列表'
            折图标=上箭头()
        else:
            折文='全部 '+str(总数)+' 个文件'
            折标='展开全部 '+str(总数)+' 个改动文件'
            折图标=描边图标集.下箭头({})
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'toggle',
            'type':'button',
            'aria-expanded':'true' if 规格.展开 else 'false',
            'aria-label':折标,
            '被点击时':计算切换折叠回调(规格),
        },span({},折文),折图标)


def 计算打开回调(规格:改动文件规格,下标:int)->可调用:
    '打开这一轮审阅并定位到这个文件'
    def 点击_文件项(事件:object=None):
        '交给审阅'
        回调=规格.打开
        if callable(回调):
            回调(下标)
    return 点击_文件项


def 计算切换折叠回调(规格:改动文件规格)->可调用:
    '展开或收起文件列表。状态归调用方，这里只转达'
    def 点击_折叠按钮(事件:object=None):
        '转达一次'
        切换=规格.切换展开
        if callable(切换):
            切换()
    return 点击_折叠按钮


def 计算重试回调(规格:改动文件规格,下标:int)->可调用:
    '再读这一份对比'
    def 点击_重试(事件:object=None):
        '重读一份'
        读=规格.读取对比
        if callable(读) and 规格.会话标识 is not None and 规格.序号 is not None:
            读(规格.会话标识,规格.序号,下标)
    return 点击_重试
