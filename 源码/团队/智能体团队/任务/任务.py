'团队任务的类型化形状。持久化仍是 JSON 字典，字段名与线协议一致，只在进出投影时互转'
from __future__ import annotations
from dataclasses import dataclass as 数据类,replace as 替换

__all__=['团队任务','团队任务视图','创建任务请求','更新任务请求']

可删除状态='deleted'


@数据类(frozen=True)
class 团队任务:
    '一条 Team 任务的不可变快照。改一条就造一份新的'
    标识:str
    修订:int
    标题:str
    详情:str
    状态:str
    阻塞:tuple
    写范围:tuple
    所有者标识:str|None=None
    所有者名:str|None=None

    @classmethod
    def 从原始(类,载荷:dict)->团队任务:
        '把一份持久化任务字典读成任务对象。所有者名只在有所有者标识时带上'
        阻塞=()
        if 'blockedBy' in 载荷 and 载荷['blockedBy'] is not None:
            阻塞=tuple(载荷['blockedBy'])
        写范围=()
        if 'writeScopes' in 载荷 and 载荷['writeScopes'] is not None:
            写范围=tuple(载荷['writeScopes'])
        所有者标识=None
        if 'ownerId' in 载荷:
            所有者标识=载荷['ownerId']
        所有者名=None
        if 'ownerName' in 载荷:
            所有者名=载荷['ownerName']
        return 类(
            载荷['id'],载荷['revision'],载荷['subject'],载荷['description'],载荷['status'],
            阻塞,写范围,所有者标识,所有者名,
        )

    def 转字典(自身)->dict:
        '把任务对象写回持久化字典。缺席的可选字段不写键'
        载荷={
            'id':自身.标识,
            'revision':自身.修订,
            'subject':自身.标题,
            'description':自身.详情,
            'status':自身.状态,
            'blockedBy':list(自身.阻塞),
            'writeScopes':list(自身.写范围),
        }
        if 自身.所有者标识 is not None:
            载荷['ownerId']=自身.所有者标识
        if 自身.所有者名 is not None:
            载荷['ownerName']=自身.所有者名
        return 载荷

    def 改(自身,**变化:object)->团队任务:
        '造一份改了若干字段的新快照。所有者名只随所有者标识一起出现'
        下一=替换(自身,**变化)
        if 下一.所有者标识 is None and 下一.所有者名 is not None:
            raise ValueError(f'任务归属组合不合法：{下一!r}')
        return 下一

    def 去所有者(自身)->团队任务:
        '清掉所有者，回到无主状态'
        return 自身.改(所有者标识=None,所有者名=None)

    def 是删除(自身)->bool:
        '这条任务是否已删除'
        return 自身.状态==可删除状态


@数据类(frozen=True)
class 团队任务视图:
    '带就绪性与写入范围重叠警告的任务视图'
    标识:str
    修订:int
    标题:str
    详情:str
    状态:str
    阻塞:tuple
    写范围:tuple
    就绪:bool
    写范围警告:tuple
    所有者标识:str|None=None
    所有者名:str|None=None

    def 转字典(自身)->dict:
        '写成工具与投影出口的线路字典'
        视图={
            'id':自身.标识,
            'revision':自身.修订,
            'subject':自身.标题,
            'description':自身.详情,
            'status':自身.状态,
            'blockedBy':list(自身.阻塞),
            'writeScopes':list(自身.写范围),
            'ready':自身.就绪,
            'writeScopeWarnings':list(自身.写范围警告),
        }
        if 自身.所有者标识 is not None:
            视图['ownerId']=自身.所有者标识
        if 自身.所有者名 is not None:
            视图['ownerName']=自身.所有者名
        return 视图


@数据类(frozen=True)
class 创建任务请求:
    '创建一条无主待办的请求'
    标题:str
    详情:str
    阻塞:tuple=()
    写范围:tuple=()

    @classmethod
    def 从原始(类,请求:dict)->创建任务请求:
        '从工具或服务入口的字典读出创建请求'
        阻塞=()
        if 'blockedBy' in 请求 and 请求['blockedBy'] is not None:
            阻塞=tuple(请求['blockedBy'])
        写范围=()
        if 'writeScopes' in 请求 and 请求['writeScopes'] is not None:
            写范围=tuple(请求['writeScopes'])
        return 类(请求['subject'],请求['description'],阻塞,写范围)


@数据类(frozen=True)
class 更新任务请求:
    '一次比较交换的任务变更请求'
    任务标识:str
    期望修订:int
    动作:str
    标题:str|None=None
    详情:str|None=None
    所有者:str|None=None
    阻塞:tuple|None=None
    写范围:tuple|None=None

    @classmethod
    def 从原始(类,请求:dict)->更新任务请求:
        '从工具或服务入口的字典读出更新请求'
        标题=请求['subject'] if 'subject' in 请求 else None
        详情=请求['description'] if 'description' in 请求 else None
        所有者=请求['owner'] if 'owner' in 请求 else None
        阻塞=None
        if 'blockedBy' in 请求:
            阻塞=tuple(请求['blockedBy']) if 请求['blockedBy'] is not None else ()
        写范围=None
        if 'writeScopes' in 请求:
            写范围=tuple(请求['writeScopes']) if 请求['writeScopes'] is not None else ()
        return 类(请求['taskId'],请求['expectedRevision'],请求['action'],标题,详情,所有者,阻塞,写范围)
