'会话表面。布局计算交给停靠套件，这里只记一条意图'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from ...ui_停靠套件 import 空历史,记录,后退一步,前进一步
lazy from ...ui_停靠套件 import 回放
lazy from ...ui_停靠套件 import 创建初始状态
lazy from ...ui_停靠套件 import 取窗格,查找标签窗格,停靠窗格标识列表
lazy from ...ui_停靠套件 import (
    查找内容标签,
    查找窗格内容标签,
    活动停靠窗格标识,
    规划设展开,
    规划设模式,
    规划分窗格,
    规划打开内容,
    规划复制标签,
    规划安置标签,
    规划投放标签,
    规划浮出标签,
    规划收回浮窗,
    规划调整分割,
    规划落定,
)
lazy from ..约定.种子 import 向导种类,页面地址
if 仅类型检查:
    from ....依赖.cordis import 上下文
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['可关闭标签','独一停靠标签','创建表面','右侧侧栏存储','右栏状态','右栏表面','页签变了']

页签变了='sidebar-right/changed'#右侧侧栏存储广播


@数据类(frozen=True)
class 右栏表面:
    '''一个会话的右栏表面。
    布局与历史归停靠套件所有，这里只带它们的引用；动作换整份表面，不改里面的字典。'''
    布局:dict
    历史:dict
    铸造数:int


@数据类
class 右栏状态:
    '全部会话的表面。键是会话标识，这类运行时标识只在这里当键用'
    按会话:dict[str,右栏表面]=字段(default_factory=dict)


def 计数铸造(起点:int)->dict:
    '从已用次数接着铸造。第一次调用得到起点加一'
    计数=[起点]

    def 铸造(前缀:str)->str:
        '下一标识'
        计数[0]+=1
        return 前缀+str(计数[0])

    def 已用()->int:
        '当前计数'
        return 计数[0]

    return {'mint':铸造,'used':已用}


def 创建表面()->右栏表面:
    '折叠、单窗、无签。默认页等展开后再种'
    计数=计数铸造(0)
    return 右栏表面(
        布局=创建初始状态({'next':计数['mint']}),
        历史={'entries':[],'cursor':空历史['cursor']},
        铸造数=计数['used'](),
    )


def 窗内页面(状态:dict,窗格标识:str,种类:str)->str|None:
    '这个窗里该种类的页面签'
    return 查找窗格内容标签(状态,窗格标识,页面地址(种类),种类)


def 页面种类(状态:dict,标签标识:str)->str|None:
    '页面签返回种类，资源签返回 None'
    签=状态['tabs'].get(标签标识)
    if 签 is None:
        return None
    if 签['contentId']==页面地址(签['kind']):
        return 签['kind']
    return None


def 独一停靠标签(状态:dict,标签标识:str)->bool:
    '停靠树只剩这一格、这一签'
    窗=查找标签窗格(状态,标签标识)
    return 窗['host']=='dock' and len(窗['tabs'])==1 and len(停靠窗格标识列表(状态))==1


def 可关闭标签(表面:右栏表面,标签标识:str)->bool:
    '没有这张签，或独一停靠向导，都不能关'
    签=表面.布局['tabs'].get(标签标识)
    if 签 is None:
        return False
    if 签['kind']==向导种类 and 独一停靠标签(表面.布局,标签标识):
        return False
    return True


def 抵达(状态:dict,标签标识:str,到窗:str,否则:可调用)->list:
    '页面抵达已有同种页面的窗时，关掉到达的签并聚焦原签'
    种类=页面种类(状态,标签标识)
    if 种类 is None:
        return 否则()
    已有=窗内页面(状态,到窗,种类)
    if 已有 is None or 已有==标签标识:
        return 否则()
    return [{'type':'closeTab','tabId':标签标识},{'type':'focusTab','tabId':已有}]


def 推进(表面:右栏表面,规划:可调用,种子:可调用)->右栏表面:
    '规划、落定、记成一条历史。没有操作就原样返回'
    计数=计数铸造(表面.铸造数)

    def 新建签(标识:str)->dict:
        '按当前默认页新建签'
        初始=种子()
        return {'id':标识,'kind':初始['kind'],'title':初始['title'],'contentId':页面地址(初始['kind'])}

    已规划=规划(表面.布局,计数['mint'],新建签)
    if len(已规划)==0:
        return 表面
    之后=回放(表面.布局,已规划)
    落定建签=新建签 if 之后['expanded'] else None
    已落定=规划落定(之后,计数['mint'],落定建签)
    步进=记录(表面.历史,表面.布局,list(已规划)+list(已落定))
    return 右栏表面(
        布局=步进['state'],
        历史=步进['history'],
        铸造数=计数['used'](),
    )


def 落座(状态:右栏状态,会话标识:str,下一步:可调用)->dict:
    '只换这一个会话的表面'
    已有=状态.按会话.get(会话标识)
    更新=下一步(已有 if 已有 is not None else 创建表面())
    if 更新 is 已有:
        return 状态.按会话
    下一=dict(状态.按会话)
    下一[会话标识]=更新
    return 下一


def 历史步进(表面:右栏表面,步进:可调用)->右栏表面:
    '按一个方向走历史'
    移动=步进(表面.历史,表面.布局)
    if 移动 is None:
        return 表面
    return 右栏表面(
        布局=移动['state'],
        历史=移动['history'],
        铸造数=表面.铸造数,
    )


class 右侧侧栏存储:
    '一个状态值装全部会话的表面。动作只换指定的那一格'
    def __init__(自身,上下文:上下文,种子:可调用):
        自身.上下文=上下文
        自身.种子=种子
        自身.状态=右栏状态()

    def 读快照(自身)->右栏状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 订(自身,监听:可调用)->object:
        '表面变了就通知。广播不带载荷，监听不收参数'
        return 自身.上下文.监听(页签变了,监听)

    def _落座(自身,会话标识:str,下一步:可调用):
        '这一格写回后广播页签变了'
        落座写入(自身.状态,会话标识,下一步)
        自身.上下文.广播(页签变了)

    def _推进(自身,会话标识:str,规划:可调用):
        '套用一次规划，记一条历史'
        def 下一步(表面:右栏表面)->右栏表面:
            return 推进(表面,规划,自身.种子)
        自身._落座(会话标识,下一步)

    def 打开(自身,会话标识:str):
        '确保这个会话有表面'
        def 下一步(表面:右栏表面)->右栏表面:
            '已经有了就原样交回'
            return 表面
        自身._落座(会话标识,下一步)

    def 设展开(自身,会话标识:str,展开:bool):
        '设置展开并记一条历史'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            return 规划设展开(状态,展开)
        自身._推进(会话标识,规划)

    def 切换展开(自身,会话标识:str):
        '翻转展开'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '按当前展开位取反'
            return 规划设展开(状态,not 状态['expanded'])
        自身._推进(会话标识,规划)

    def 设模式(自身,会话标识:str,模式:str):
        '设置推挤或全屏'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            return 规划设模式(状态,模式)
        自身._推进(会话标识,规划)

    def 分窗格(自身,会话标识:str,窗格标识:str|None=None,落定:可调用|None=None):
        '分出新窗格'
        分窗格动作(自身.状态,会话标识,自身.种子,窗格标识,落定)
        自身.上下文.广播(页签变了)

    def 打开内容(自身,会话标识:str,意图:dict,落定:可调用):
        '打开一份内容'
        打开内容动作(自身.状态,会话标识,自身.种子,意图,落定)
        自身.上下文.广播(页签变了)

    def 复制标签(自身,会话标识:str,标签标识:str):
        '复制一张签'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '页面签不复制，资源签才复制'
            if 页面种类(状态,标签标识) is not None:
                return []
            return 规划复制标签(状态,铸造,标签标识)['ops']
        自身._推进(会话标识,规划)

    def 关闭标签(自身,会话标识:str,标签标识:str):
        '关掉一张签'
        def 下一步(表面:右栏表面)->右栏表面:
            '能不能关由这一份表面决定'
            def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
                '不能关就空'
                return 关闭规划(表面,状态,标签标识)
            return 推进(表面,规划,自身.种子)
        自身._落座(会话标识,下一步)

    def 聚焦标签(自身,会话标识:str,标签标识:str):
        '聚焦一张签'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '已经是活动窗的活动签就不动'
            return 聚焦标签规划(状态,标签标识)
        自身._推进(会话标识,规划)

    def 聚焦窗格(自身,会话标识:str,窗格标识:str):
        '聚焦一个窗格'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '已经是活动窗就不动'
            return 聚焦窗格规划(状态,窗格标识)
        自身._推进(会话标识,规划)

    def 安置标签(自身,会话标识:str,标签标识:str,到窗:str,下标:int):
        '把签挪到另一个窗'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '页面已在该窗就合并'
            def 否则()->list:
                '套件自己的安置'
                return 规划安置标签(状态,标签标识,到窗,下标)
            return 抵达(状态,标签标识,到窗,否则)
        自身._推进(会话标识,规划)

    def 投放标签(自身,会话标识:str,标签标识:str,窗格标识:str,区:str):
        '拖放投放'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '按区位决定怎么投'
            return 投放规划(状态,铸造,新建签,标签标识,窗格标识,区)
        自身._推进(会话标识,规划)

    def 浮出标签(自身,会话标识:str,标签标识:str,矩形:dict|None=None):
        '浮出一张签'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '套件给的浮出操作'
            return 规划浮出标签(状态,铸造,标签标识,矩形)['ops']
        自身._推进(会话标识,规划)

    def 收回浮窗(自身,会话标识:str,窗格标识:str):
        '收回浮动窗'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '页面签收回时合并'
            return 收回规划(状态,窗格标识)
        自身._推进(会话标识,规划)

    def 移动浮动(自身,会话标识:str,窗格标识:str,横:object,纵:object):
        '移动浮动窗'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            return [{'type':'moveFloat','paneId':窗格标识,'x':横,'y':纵}]
        自身._推进(会话标识,规划)

    def 缩放浮动(自身,会话标识:str,窗格标识:str,矩形:dict):
        '缩放浮动窗'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            return [{'type':'resizeFloat','paneId':窗格标识,'rect':矩形}]
        自身._推进(会话标识,规划)

    def 调整分割(自身,会话标识:str,分割标识:str,尺寸表:list):
        '调整分割比例'
        def 规划(状态:dict,铸造:可调用,新建签:可调用)->list:
            '下限 0.2 与面板的 minPaneFraction 一致'
            return 规划调整分割(分割标识,尺寸表,0.2)
        自身._推进(会话标识,规划)

    def 撤销(自身,会话标识:str):
        '历史后退一步'
        def 下一步(表面:右栏表面)->右栏表面:
            return 历史步进(表面,后退一步)
        自身._落座(会话标识,下一步)

    def 重做(自身,会话标识:str):
        '历史前进一步'
        def 下一步(表面:右栏表面)->右栏表面:
            return 历史步进(表面,前进一步)
        自身._落座(会话标识,下一步)


def 落座写入(状态:右栏状态,会话标识:str,下一步:可调用):
    '动作共用的落座。只换这一个会话的那一格'
    状态.按会话=落座(状态,会话标识,下一步)


def 聚焦标签规划(状态:dict,标签标识:str)->list:
    '已经是活动窗的活动签就不动'
    窗=查找标签窗格(状态,标签标识)
    if 窗['activeTabId']==标签标识 and 状态['activePaneId']==窗['id']:
        return []
    return [{'type':'focusTab','tabId':标签标识}]


def 聚焦窗格规划(状态:dict,窗格标识:str)->list:
    '已经是活动窗就不动'
    if 状态['activePaneId']==窗格标识:
        return []
    return [{'type':'focusPane','paneId':窗格标识}]


def 关闭规划(表面:右栏表面,状态:dict,标签标识:str)->list:
    '不能关就空。独一停靠签关掉后收起，并退出全屏'
    if not 可关闭标签(表面,标签标识):
        return []
    if not 独一停靠标签(状态,标签标识):
        return [{'type':'closeTab','tabId':标签标识}]
    return [{'type':'closeTab','tabId':标签标识}]+list(规划设模式(状态,'push'))+list(规划设展开(状态,False))


def 分窗格动作(状态:右栏状态,会话标识:str,种子:可调用,窗格标识:str|None,落定:可调用|None):
    '已有两格或目标窗没有签时不分。分成功后把新窗告诉落定'
    def 下一步(表面:右栏表面)->右栏表面:
        '对照分栏前后的停靠窗'
        def 规划(布局:dict,铸造:可调用,新建签:可调用)->list:
            '两格已满或空窗则空'
            目标=窗格标识 if 窗格标识 is not None else 活动停靠窗格标识(布局)
            if len(停靠窗格标识列表(布局))>=2 or len(取窗格(布局,目标)['tabs'])==0:
                return []
            return 规划分窗格(布局,铸造,窗格标识,新建签)

        下一=推进(表面,规划,种子)
        if 落定 is not None and 下一 is not 表面:
            之前=set(停靠窗格标识列表(表面.布局))
            for 标识 in 停靠窗格标识列表(下一.布局):
                if 标识 not in 之前:
                    落定(标识)
        return 下一

    状态.按会话=落座(状态,会话标识,下一步)


def 打开内容动作(状态:右栏状态,会话标识:str,种子:可调用,意图:dict,落定:可调用):
    '展开、落签、替换，一次记完。落定在规划时同步调用'
    def 下一步(表面:右栏表面)->右栏表面:
        def 规划(布局:dict,铸造:可调用,新建签:可调用)->list:
            '算出这一次打开的操作'
            #展开，并沿用被替换签所在的停靠窗
            种类=意图['kind']
            内容标识=意图['contentId']
            标题=意图['title']
            替换=意图.get('replaceTab')
            操作=list(规划设展开(布局,True))
            被替换窗=None if 替换 is None else 查找标签窗格(布局,替换)
            借出=被替换窗 if 替换 is not None and 被替换窗 is not None and 被替换窗.get('host')=='dock' else None
            窗格标识=借出['id'] if 借出 is not None else 意图.get('paneId')
            下标=None
            if 借出 is not None and 替换 is not None:
                下标=借出['tabs'].index(替换)
            是页面=内容标识==页面地址(种类)
            已持=None
            if 是页面:
                目标窗=窗格标识 if 窗格标识 is not None else 活动停靠窗格标识(布局)
                已持=窗内页面(布局,目标窗,种类)
            if 是页面:
                揭示=已持
            elif 意图.get('revealIfOpened') is False:
                揭示=None
            else:
                揭示=查找内容标签(布局,内容标识,种类)
            #同窗已有页面就聚焦；要新窗且还没揭示就先分栏
            新窗签=[None]
            分裂=[]
            if 意图.get('preferNewPane') and 替换 is None and 揭示 is None:
                def 记下新签(标识:str)->dict:
                    '新窗里的这张签'
                    新窗签[0]=标识
                    return {'id':标识,'kind':种类,'contentId':内容标识,'title':标题}
                分裂=规划分窗格(布局,铸造,窗格标识,记下新签)
            if 揭示 is not None:
                已计划={'ops':[{'type':'focusTab','tabId':揭示}],'tabId':揭示}
            elif 新窗签[0] is not None:
                已计划={'ops':分裂,'tabId':新窗签[0]}
            else:
                入={'kind':种类,'contentId':内容标识,'title':标题}
                if 窗格标识 is not None:
                    入['paneId']=窗格标识
                if 下标 is not None:
                    入['index']=下标
                if 是页面:
                    入['revealIfOpened']=False
                elif 'revealIfOpened' in 意图:
                    入['revealIfOpened']=意图['revealIfOpened']
                已计划=规划打开内容(布局,铸造,入)
            #被替换签在新签确定后才关闭
            操作.extend(已计划['ops'])
            if 替换 is not None and 替换!=已计划['tabId']:
                操作.append({'type':'closeTab','tabId':替换})
            落定(已计划['tabId'])
            return 操作

        return 推进(表面,规划,种子)

    状态.按会话=落座(状态,会话标识,下一步)


def 投放规划(状态:dict,铸造:可调用,新建签:可调用,标签标识:str,窗格标识:str,区:str)->list:
    '上下投放不做。已有两格时边沿投放不做。中心投放走页面合并'
    if 区=='top' or 区=='bottom':
        return []
    if 区!='center' and len(停靠窗格标识列表(状态))>=2:
        return []

    def 否则()->list:
        '套件自己的投放'
        return 规划投放标签(状态,铸造,标签标识,窗格标识,区,新建签)

    if 区=='center':
        return 抵达(状态,标签标识,窗格标识,否则)
    return 否则()


def 收回规划(状态:dict,窗格标识:str)->list:
    '浮窗收回活动停靠窗。页面签要合并'
    窗=取窗格(状态,窗格标识)
    浮签=窗['tabs'][0] if len(窗['tabs'])>0 else None

    def 否则()->list:
        '套件收回'
        return 规划收回浮窗(状态,窗格标识)

    if 浮签 is None:
        return 否则()
    return 抵达(状态,浮签,活动停靠窗格标识(状态),否则)
