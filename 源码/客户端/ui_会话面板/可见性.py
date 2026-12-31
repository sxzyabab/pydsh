'会话面板可见性：钉住偏好、覆盖层、停靠探针与呈现判定'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['可见性工具','可见性状态','会话面板状态']


class 可见性工具:
    '一份会话当前该停靠、覆盖还是隐藏'

    @staticmethod
    def 呈现于(够宽:bool,可见性:dict,会话标识:object)->str:
        '''一份会话当前该停靠、覆盖还是隐藏。
        够宽为真才可能停靠；可见性缺 pinned 时按未钉住。
        overlay 只对同一会话生效，缺 overlay 时没有覆盖层。
        '''
        if 够宽 is True:
            if 可见性.get('pinned') is True:
                return 'docked'
            return 'hidden'
        if 'overlay' in 可见性 and 可见性['overlay']==会话标识:
            return 'overlay'
        return 'hidden'


@数据类
class 可见性状态:
    '钉住偏好、覆盖层与两份探针表'
    钉住:bool=True
    覆盖:object=None
    会话室:dict=字段(default_factory=dict)
    探针宽:dict=字段(default_factory=dict)


class 会话面板状态:
    '''各会话的开关与面板共用的可见性，以及每份探针是否够宽停靠。
    钉住偏好落在浏览器存储里，默认钉住，其它值都当作钉住。
    会话室按会话记「至少一份探针够宽」，没有条目表示还没有聊天视图。
    '''

    def __init__(自身,上下文:上下文,订状态:可调用):
        '建一份可见性状态、对内读法与订阅入口'
        自身.上下文=上下文
        自身.订状态=订状态
        自身.态=可见性状态()
        自身.属主={}
        自身.拆卸器=set()
        自身.当前={'pinned':True,'overlay':None}
        自身.停跟随退订=None

    def 读可见(自身)->dict:
        '钉住或覆盖变了才换对象'
        态=自身.态
        钉=态.钉住 is not False
        盖=态.覆盖
        if 钉!=自身.当前['pinned'] or 盖!=自身.当前['overlay']:
            自身.当前={'pinned':钉,'overlay':盖}
        return 自身.当前

    def 读会话室(自身)->dict:
        '各会话有没有可停靠的探针'
        return 自身.态.会话室

    def 读探针宽(自身)->dict:
        '每份探针是否够宽'
        return 自身.态.探针宽

    def 建探针引用(自身,会话标识:object,探针:object)->可调用:
        '''挂上探针元素才开始量宽，卸掉就撤回。
        同一个引用可以反复挂、反复卸，每次只留最后一次挂上的那一份。
        '''
        盒={'拆':None}

        def 引用(元素:object):
            '元素空则拆，否则先拆旧的再挂新的'
            if 盒['拆'] is not None:
                盒['拆']()
                盒['拆']=None
            if 元素 == None:
                return None
            盒['拆']=自身.挂上(会话标识,探针,元素)
            return None

        return 引用

    def 切换(自身,会话标识:object):
        '有停靠空间就翻钉住，否则翻覆盖层。没有聊天视图时不动'
        室=自身.读会话室()
        够=室.get(会话标识)
        if 够 == None:
            return None
        if 够 is True:
            态=自身.态
            态.钉住=态.钉住 is False
            自身.上下文.广播('session-panel/changed')
            自身.设覆盖(None)
            return None
        当前=自身.态.覆盖
        自身.设覆盖(None if 当前==会话标识 else 会话标识)
        return None

    def 关覆盖(自身,会话标识:object):
        '只关这一会话的覆盖'
        if 自身.态.覆盖==会话标识:
            自身.设覆盖(None)
        return None

    def 拆除(自身):
        '停跟随并卸掉全部探针'
        自身.停跟随()
        for 拆 in list(自身.拆卸器):
            拆()
        return None

    def 停跟随(自身):
        '停掉覆盖跟随的回调'
        if 自身.停跟随退订 is not None:
            自身.停跟随退订()
            自身.停跟随退订=None
        return None

    def 设覆盖(自身,会话标识:object):
        '打开覆盖后跟着会话室，够宽或没视图就关'
        自身.停跟随()
        自身.态.覆盖=会话标识
        自身.上下文.广播('session-panel/changed')
        if 会话标识 == None:
            return None

        def 检查():
            '室里这一会话不再是 false 就关'
            室=自身.读会话室()
            if 会话标识 not in 室 or 室[会话标识] is not False:
                自身.关覆盖(会话标识)

        自身.停跟随退订=自身.订状态(检查)
        return None

    def 挂上(自身,会话标识:object,探针:object,元素:object)->可调用:
        '''用 ResizeObserver 量 contentRect 宽是否到 1，并把这个探针记到会话名下。
        页面没有 ResizeObserver 时只按当前这一份「不够宽」记下，不量。
        返回拆卸函数；重复调用是空操作。
        '''
        自身.汇报(会话标识,探针,False)
        窗口=元素.ownerDocument.defaultView
        观察器=None
        if 窗口 != None and 窗口.ResizeObserver != None:

            def 量(条目列:list):
                '宽够才算有停靠空间'
                for 条目 in 条目列:
                    矩形=条目.contentRect
                    自身.汇报(会话标识,探针,矩形.width>=1)

            观察器=窗口.ResizeObserver(量)
            观察器.observe(元素)

        def 拆():
            '第一次拆才撤回探针'
            if 拆 not in 自身.拆卸器:
                return None
            自身.拆卸器.discard(拆)
            if 观察器 is not None:
                观察器.disconnect()
            自身.汇报(会话标识,探针,None)
            return None

        自身.拆卸器.add(拆)
        return 拆

    def 汇报(自身,会话标识:object,探针:object,够宽:bool|None):
        '探针宽或撤回，并汇总这一会话有没有任一份够宽'
        态=自身.态
        表=态.探针宽
        现有=表.get(探针)
        变了=False
        if 现有!=够宽:
            if 够宽 == None:
                表.pop(探针,None)
                自身.属主.pop(探针,None)
            else:
                表[探针]=够宽
                自身.属主[探针]=会话标识
            变了=True
        任一=None
        for 标识,所属 in 自身.属主.items():
            if 所属==会话标识:
                任一=任一 is True or 表[标识] is True
        室=态.会话室
        现值=室.get(会话标识)
        if 现值 is 任一:
            if 变了 is True:
                自身.上下文.广播('session-panel/changed')
            return None
        if 任一 == None:
            室.pop(会话标识,None)
        else:
            室[会话标识]=任一
        自身.上下文.广播('session-panel/changed')
        return None
