'团队任务的类型化形状。持久化仍是 JSON 字典，字段名与线协议一致，只在进出投影时互转'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from ....工具.值 import 解析数据类,字段,字段要求工具

__all__=['团队任务','团队任务视图','创建任务请求','更新任务请求']

可删除状态='deleted'
状态表=('pending','in_progress','completed','deleted')


class 任务校验工具:
    '任务字段的闭集与形状校验'

    @staticmethod
    def 是团队状态(值:object)->object:
        '任务状态闭集'
        if 值 not in 状态表:
            raise ValueError('任务状态非法')
        return 值

    @staticmethod
    def 是字符串元组(值:object)->object:
        '字符串数组，收成元组'
        if not isinstance(值,list) or any(not isinstance(项,str) for 项 in 值):
            raise ValueError('必须是字符串数组')
        return tuple(值)

    @staticmethod
    def 是会话标识(值:object)->object:
        '非空字符串的会话身份'
        if not isinstance(值,str) or len(值)<1:
            raise ValueError('会话标识非法')
        return 值


@解析数据类(错误=ValueError)
class 团队任务:
    '一条 Team 任务的不可变快照。改一条就造一份新的'
    标识:str=字段(键名='id',校验=任务校验工具.是会话标识)
    修订:int=字段(键名='revision',校验=字段要求工具.是正整数)
    标题:str=字段(键名='subject')
    详情:str=字段(键名='description')
    状态:str=字段(键名='status',校验=任务校验工具.是团队状态)
    阻塞:tuple[str,...]=字段(键名='blockedBy',默认值=(),校验=任务校验工具.是字符串元组)
    写范围:tuple[str,...]=字段(键名='writeScopes',默认值=(),校验=任务校验工具.是字符串元组)
    所有者标识:str|None=字段(键名='ownerId',默认值=None,校验=任务校验工具.是会话标识)
    所有者名:str|None=字段(键名='ownerName',默认值=None)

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


团队任务.从原始=staticmethod(团队任务.解析)


@解析数据类(错误=ValueError)
class 团队任务视图:
    '带就绪性与写入范围重叠警告的任务视图'
    标识:str=字段(键名='id',校验=任务校验工具.是会话标识)
    修订:int=字段(键名='revision',校验=字段要求工具.是正整数)
    标题:str=字段(键名='subject')
    详情:str=字段(键名='description')
    状态:str=字段(键名='status',校验=任务校验工具.是团队状态)
    就绪:bool=字段(键名='ready')
    阻塞:tuple[str,...]=字段(键名='blockedBy',默认值=(),校验=任务校验工具.是字符串元组)
    写范围:tuple[str,...]=字段(键名='writeScopes',默认值=(),校验=任务校验工具.是字符串元组)
    写范围警告:tuple[str,...]=字段(键名='writeScopeWarnings',默认值=(),校验=任务校验工具.是字符串元组)
    所有者标识:str|None=字段(键名='ownerId',默认值=None,校验=任务校验工具.是会话标识)
    所有者名:str|None=字段(键名='ownerName',默认值=None)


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
