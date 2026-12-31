'轨迹快照构建器：按锚点折叠贡献，交出轨迹快照值对象'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..异常 import 轨迹错误
lazy from .复制代码 import 压缩中断错误#写进被打断的压缩请求
lazy from .轨迹记录 import 轨迹键工具,运行态,请求记录
lazy from .轨迹节点 import (
    轨迹快照,请求头,工具块,
    系统提示贡献,请求头贡献,消息贡献,助手贡献,工具贡献,压缩贡献,
    会话结束贡献,回合结束贡献,
)

__all__=['空轨迹快照','轨迹快照构建器','快照折叠']

空轨迹快照=轨迹快照()#目标还没起时的空快照


class 快照折叠:
    '把一串按锚点排好的贡献折成一份快照。请求按开始序号排，会话结束把在跑的压缩标成中断'
    def __init__(自身,贡献列表:list):
        '先按步收请求头与已代表的提示序号'
        自身.贡献列表=贡献列表
        自身.按步请求头=自身.收按步请求头()
        自身.已代表提示=自身.收已代表提示()
        自身.系统提示=[]
        自身.定稿=[]
        自身.事件位置={}
        自身.请求列表=[]
        自身.边界=[]
        自身.回合结束=[]
        自身.调用模式={}
        自身.上一请求头=None
        自身.上一工具={}
        自身.流式=None
        自身.运行中=[]
        自身.已消费变更=set()

    @staticmethod
    def 读贡献头(贡献:dict)->请求头|None:
        '贡献数据里的请求头；不是请求头贡献时是 None'
        数据=贡献.get('data')
        if isinstance(数据,请求头贡献):
            return 数据.头
        return None

    @staticmethod
    def 节点序号(节点:object)->object:
        '定稿排序键。序号缺席的排最前'
        return 节点.序号 or 0

    @staticmethod
    def 请求起始序号(请求:请求记录)->object:
        '请求列表的排序键'
        return 请求.起始序号 or 0

    def 收按步请求头(自身)->dict:
        '按步收请求头；后到的变更沿用先前那一条'
        按步={}
        for 贡献 in 自身.贡献列表:
            头=快照折叠.读贡献头(贡献)
            if 头 is None:
                continue
            if not isinstance(头.位置,dict) or 头.位置.get('kind')!='step':
                continue
            回合=头.位置.get('turn') or {}
            步=头.位置.get('step') or {}
            键=轨迹键工具.步键(回合.get('turn'),步.get('step'))
            先前=按步.get(键)
            条目={'latest':头}
            if 头.变更 is not None:
                条目['change']=头.变更
            elif isinstance(先前,dict) and 先前.get('change') is not None:
                条目['change']=先前['change']
            按步[键]=条目
        return 按步

    def 收已代表提示(自身)->set:
        '已被请求头变更代表过的系统提示序号'
        已代表=set()
        for 贡献 in 自身.贡献列表:
            头=快照折叠.读贡献头(贡献)
            if 头 is None:
                continue
            if isinstance(头.变更,dict):
                已代表.add(头.变更.get('seq'))
        return 已代表

    def 结果(自身)->轨迹快照:
        '逐条收贡献，再收尾并交出快照'
        for 贡献 in 自身.贡献列表:
            自身.收一条(贡献)
        自身.标压缩中断()
        自身.标回合错误()
        自身.定稿.sort(key=快照折叠.节点序号)
        return 轨迹快照(
            事件节点=tuple(自身.定稿),
            事件位置=自身.事件位置,
            请求列=tuple(自身.请求列表),
            调用模式=自身.调用模式,
            流式=自身.流式,
            运行中=tuple(自身.运行中),
            系统提示=tuple(自身.系统提示),
        )

    def 收一条(自身,贡献:dict):
        '按贡献的数据种类分派'
        数据=贡献.get('data')
        if isinstance(数据,系统提示贡献):
            自身.收系统提示(数据)
        elif isinstance(数据,请求头贡献):
            自身.收请求头(数据)
        elif isinstance(数据,消息贡献):
            自身.收消息(数据,贡献)
        elif isinstance(数据,助手贡献):
            自身.收助手(数据,贡献)
        elif isinstance(数据,工具贡献):
            自身.收工具(数据,贡献)
        elif isinstance(数据,压缩贡献):
            自身.收压缩(数据)
        elif isinstance(数据,会话结束贡献):
            自身.边界.append(数据)
        elif isinstance(数据,回合结束贡献):
            自身.回合结束.append(数据)
        else:
            raise 轨迹错误('轨迹贡献里出现了认不出的数据：'+type(数据).__name__)

    def 收系统提示(自身,数据:系统提示贡献):
        '没被请求头代表过的系统提示才单独记一条'
        提示=数据.提示
        if 提示 is None:
            return
        序号=提示.get('seq') if isinstance(提示,dict) else None
        if 序号 in 自身.已代表提示:
            return
        自身.系统提示.append(提示)

    def 收请求头(自身,数据:请求头贡献):
        '记下最新请求头与它带的工具表'
        头=数据.头
        if 头 is None:
            return
        自身.上一请求头=头
        工具=头.提示.get('tools') if isinstance(头.提示,dict) else None
        自身.上一工具={}
        for 项 in 工具 or []:
            if isinstance(项,dict) and 项.get('name') is not None:
                自身.上一工具[项['name']]=项

    def 收消息(自身,数据:消息贡献,贡献:dict):
        '定稿节点按序号收，位置单独记'
        节点=数据.节点
        if 节点 is None:
            return
        自身.定稿.append(节点)
        自身.事件位置[节点.序号]=贡献.get('location')

    def 收助手(自身,数据:助手贡献,贡献:dict):
        '定稿、流式与请求三样各自收'
        头=自身.找头(数据.请求)
        if 数据.节点 is not None:
            节点=数据.节点
            提示=None if 头 is None else (头.get('latest') or {}).提示
            if isinstance(提示,dict):
                节点=节点.带请求配置(提示.get('config'))
            自身.定稿.append(节点)
        if 数据.流式 is not None:
            自身.流式=数据.流式
        if 数据.请求 is not None:
            自身.收请求(数据.请求,头)

    def 找头(自身,请求:请求记录|None)->dict|None:
        '先按回合与步找精确请求头，否则退到序号更早的上一份'
        if 请求 is None:
            return None
        精确=自身.按步请求头.get(轨迹键工具.步键(请求.回合,请求.步号))
        if 精确 is not None:
            return 精确
        上一=自身.上一请求头
        if 上一 is None:
            return None
        if (上一.序号 or 0)>=(请求.起始序号 or 0):
            return None
        条目={'latest':上一}
        if 上一.变更 is not None:
            条目['change']=上一.变更
        return 条目

    def 收请求(自身,请求:请求记录,头:dict|None):
        '叠上这次请求的提示与变更，再收进请求列表'
        变更=None if 头 is None else 头.get('change')
        带变更=isinstance(变更,dict) and 变更.get('seq') not in 自身.已消费变更
        提示=None
        请求选项=请求.请求选项
        if 头 is not None:
            最新=头.get('latest') or {}
            提示=最新.提示
            if isinstance(提示,dict):
                请求选项=提示.get('config')
        自身.请求列表.append(请求.叠提示(提示,变更 if 带变更 else None,请求选项))
        if 带变更:
            自身.已消费变更.add(变更.get('seq'))

    def 收工具(自身,数据:工具贡献,贡献:dict):
        '定稿根进定稿，运行中根进运行中；都按请求头记下调用时的 schema'
        根=数据.根
        if 根 is None:
            return
        if 根.已结算:
            自身.定稿.append(根)
        else:
            自身.运行中.append(根)
        上一=自身.上一请求头
        if 上一 is not None and (上一.序号 or 0)<(贡献.get('anchorSeq') or 0):
            自身.采集模式(根)

    def 采集模式(自身,根:工具块):
        '按工具名把调用时可见的 schema 记到调用标识上，并递归子调用'
        模式=None if 根.名称 is None else 自身.上一工具.get(根.名称)
        if 模式 is not None and 根.调用标识 is not None:
            自身.调用模式[根.调用标识]=模式
        for 子 in 根.子调用:
            自身.采集模式(子)

    def 收压缩(自身,数据:压缩贡献):
        '压缩请求直接收进请求列表'
        if 数据.请求 is not None:
            自身.请求列表.append(数据.请求)

    def 标压缩中断(自身):
        '会话结束把还在跑的压缩标成中断'
        自身.请求列表.sort(key=快照折叠.请求起始序号)
        下一请求=0
        运行压缩=[]
        for 界 in 自身.边界:
            界序号=界.序号 or 0
            while 下一请求<len(自身.请求列表):
                请求=自身.请求列表[下一请求]
                if (请求.起始序号 or 0)>=界序号:
                    break
                if 请求.是否压缩 and 请求.状态==运行态.等待:
                    运行压缩.append(下一请求)
                下一请求+=1
            下标=运行压缩.pop() if len(运行压缩)>0 else None
            while 下标 is not None and 自身.请求列表[下标].状态!=运行态.等待:
                下标=运行压缩.pop() if len(运行压缩)>0 else None
            if 下标 is None:
                continue
            请求=自身.请求列表[下标]
            if not 请求.是否压缩:
                continue
            自身.请求列表[下标]=请求.改状态(运行态.错误,界.时刻,压缩中断错误,None)

    def 标回合错误(自身):
        '回合出错则标到该轮最后一次助手请求上'
        末助手={}
        for 下标,请求 in enumerate(自身.请求列表):
            if not 请求.是否压缩:
                末助手[请求.回合]=下标
        for 结束 in 自身.回合结束:
            if 结束.错误 is None:
                continue
            下标=末助手.get(结束.回合)
            if 下标 is None:
                continue
            请求=自身.请求列表[下标]
            if 请求.是否压缩:
                continue
            改=请求.补完成(结束.时刻).改状态(运行态.错误,结束.时刻,结束.错误,结束.错误码)
            自身.请求列表[下标]=改


class 轨迹快照构建器:
    '保留轨迹贡献并按锚点折叠成快照。引擎只认 replace 与 apply'
    def __init__(自身):
        '初始化节点表与贡献列表'
        自身.节点={}#键到视图节点
        自身.位置={}#键到贡献下标
        自身.贡献=[]#按锚点排好的贡献

    @staticmethod
    def 贡献序(项:dict)->tuple:
        '排序键：锚点序号，其次键名'
        return (项.get('anchorSeq') or 0,str(项.get('key') or ''))

    def replace(自身,输入:dict)->轨迹快照:
        '整表替换后返回新快照'
        自身.节点.clear()
        for 节点 in 输入.get('nodes') or []:
            自身.节点[节点['key']]=节点
        自身.重建贡献()
        return 自身.快照()

    def apply(自身,输入:dict)->轨迹快照:
        '按锚点是否变化决定就地替换或重排，返回新快照'
        结构变了=False
        for 节点 in 输入.get('upserts') or []:
            先前=自身.节点.get(节点['key'])
            自身.节点[节点['key']]=节点
            if 先前 is None or 先前.get('anchorSeq')!=节点.get('anchorSeq'):
                结构变了=True
                continue
            位置=自身.位置.get(节点['key'])
            if 位置 is None:
                结构变了=True
            else:
                自身.贡献[位置]=节点
        if 结构变了:
            自身.重建贡献()
        return 自身.快照()

    def 快照(自身)->轨迹快照:
        '按锚点序折叠贡献'
        return 快照折叠(自身.贡献).结果()

    def 重建贡献(自身):
        '锚点优先，同锚点按 key'
        自身.贡献=sorted(自身.节点.values(),key=轨迹快照构建器.贡献序)
        自身.位置.clear()
        for 下标,贡献 in enumerate(自身.贡献):
            自身.位置[贡献['key']]=下标

    def get(自身,键名:str,默认:object=None)->可调用|object:
        '组装器按上游构建器协议取 replace、apply'
        if 键名 in ('replace','apply'):
            return getattr(自身,键名)
        return 默认

    def __getitem__(自身,键名:str)->可调用:
        '组装器按键调用构建器方法'
        方法=自身.get(键名)
        if 方法 is None:
            raise KeyError(键名)
        return 方法
