'任务生命周期和输出通道。这是协议值，不是字段名清单。另含注册表交来的任务投影'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 任务错误

任务状态=frozenset(('running','stopping','completed','killed','failed'))
任务通道=frozenset(('stdout','stderr','log'))
终态=frozenset(('completed','killed','failed'))


@数据类(frozen=True)
class 任务输出摘要:
    '一份任务快照里的输出环位置'
    总量:int
    最早:int
    溢出路径:tuple=()

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={'total':自身.总量,'earliest':自身.最早}
        if len(自身.溢出路径)>0:
            结果['spillPaths']=list(自身.溢出路径)
        return 结果


@数据类(frozen=True)
class 任务投影:
    '注册表交出的一份任务快照'
    标识:str
    种类:str
    标签:str
    状态名:str
    开始毫秒:int
    输出:任务输出摘要
    所有者:str|None=None
    输出上限字节:int|None=None
    进度:str|None=None
    细节:str|None=None
    结束毫秒:int|None=None
    附着:bool=False#前台调用方仍在等待时为 True，转入后台名册后为 False

    @classmethod
    def 从原始(类,快照:dict)->任务投影:
        '从仍按字典交出的快照构造。只留在尚未改完的边界'
        if type(快照) is not dict:
            raise 任务错误('任务快照必须是对象')
        输出字典=快照['output']
        溢出=tuple(输出字典['spillPaths']) if 'spillPaths' in 输出字典 else ()
        return 类(
            快照['id'],快照['kind'],快照['label'],快照['status'],快照['startedAt'],
            任务输出摘要(输出字典['total'],输出字典['earliest'],溢出),
            快照['owner'] if 'owner' in 快照 else None,
            快照['outputLimitBytes'] if 'outputLimitBytes' in 快照 else None,
            快照['progress'] if 'progress' in 快照 else None,
            快照['detail'] if 'detail' in 快照 else None,
            快照['finishedAt'] if 'finishedAt' in 快照 else None,
            快照['attached'] is True if 'attached' in 快照 else False,
        )

    def 转字典(自身)->dict:
        '写成线路字典。没有的字段不写键'
        结果={
            'id':自身.标识,
            'kind':自身.种类,
            'label':自身.标签,
            'status':自身.状态名,
            'startedAt':自身.开始毫秒,
            'output':自身.输出.转字典(),
        }
        if 自身.所有者 is not None:
            结果['owner']=自身.所有者
        if 自身.输出上限字节 is not None:
            结果['outputLimitBytes']=自身.输出上限字节
        if 自身.附着:#附着时写出该标记，读方据此把任务挡在名册之外
            结果['attached']=True
        if 自身.进度 is not None:
            结果['progress']=自身.进度
        if 自身.细节 is not None:
            结果['detail']=自身.细节
        if 自身.结束毫秒 is not None:
            结果['finishedAt']=自身.结束毫秒
        return 结果

    def 是否未结算(自身)->bool:
        '运行中或停止中：归档要等的正是这两种'
        return 自身.状态名=='running' or 自身.状态名=='stopping'

    def 属于(自身,所有者:object)->bool:
        '有主任务只算给它自己的会话；同一次列举里无主任务不属于任何人'
        return 自身.所有者==所有者


@数据类(frozen=True)
class 任务输出分块:
    '环里读出的一块'
    偏移:int
    文本:str
    通道:str|None=None
    缺口在前:bool=False

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={'at':自身.偏移,'text':自身.文本}
        if 自身.通道 is not None:
            结果['channel']=自身.通道
        if 自身.缺口在前 is True:
            结果['gapBefore']=True
        return 结果


@数据类(frozen=True)
class 任务读取结果:
    '模型游标消费后的增量与任务快照'
    分块:tuple
    有损:bool
    任务:任务投影
    结果:object=None

    def 转字典(自身)->dict:
        '写成线路字典'
        返回={'chunks':[块.转字典() for 块 in 自身.分块],'lossy':自身.有损,'job':自身.任务.转字典()}
        if 自身.结果 is not None:
            返回['result']=自身.结果
        return 返回


@数据类(frozen=True)
class 任务偏移读取:
    '不移动模型游标的保留输出'
    分块:tuple
    下一:int
    有损:bool

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'chunks':[块.转字典() for 块 in 自身.分块],'next':自身.下一,'lossy':自身.有损}


@数据类(frozen=True)
class 任务事件:
    '一次任务生命周期或输出事件'
    种类:str
    任务:任务投影|None=None
    标识:str|None=None
    总量:int|None=None
    所有者:str|None=None
    起因:str|None=None
    已等待:bool|None=None


@数据类(frozen=True)
class 任务事件入口:
    '注册表交回的事件订阅入口'
    订阅:object


__all__=['任务状态','任务通道','终态','任务输出摘要','任务投影','任务输出分块','任务读取结果','任务偏移读取','任务事件','任务事件入口']
