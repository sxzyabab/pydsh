'服务端写入授权物化'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 聚合错误
lazy from .acl import ACL工具
lazy from .ffi import Win32指针工具
if 仅类型检查:
    from .ffi import Win32绑定表

class ACL写入授权:
    '常驻路径的 ACE 跨会话留下。dispose 只撤可撤销路径并释放 SID'
    def __init__(自身,接口:Win32绑定表,sid指针:object,写入SID:str):
        '保存绑定、指针与 SID'
        自身.api=接口
        自身._sidPtr=sid指针
        自身.writeSid=写入SID
        自身._revocablePaths=[]#dispose 会撤
        自身._standingPaths=[]#dispose 不撤

    @staticmethod
    def 创建(写入SID:str,接口:Win32绑定表|None=None)->ACL写入授权:
        """解析 SID 字符串并打开绑定表。
        失败即关闭
        """
        绑定=接口 if 接口 is not None else Win32指针工具.同步解析绑定()
        sid槽=Win32指针工具.分配指针槽()
        if 绑定.convertStringSidToSidW(写入SID,sid槽)==0:
            Win32指针工具.抛上次错误(绑定,'ConvertStringSidToSidW',写入SID)
        sid指针=Win32指针工具.解码指针(sid槽)
        if sid指针 is None:
            Win32指针工具.抛上次错误(绑定,'ConvertStringSidToSidW','空 SID：'+写入SID)
        return ACL写入授权(绑定,sid指针,写入SID)

    def 添加(自身,路径:str,常驻:bool=False):
        '在一个目录上授予写入 ACE，并记下路径供拆除使用'
        (自身._standingPaths if 常驻 else 自身._revocablePaths).append(路径)#先记下，失败后仍能撤
        ACL工具.授予写入(自身.api,路径,自身._sidPtr)

    @property
    def paths(自身)->list:
        '当前携带该授权的每个目录，按授予顺序'
        return [*自身._standingPaths,*自身._revocablePaths]

    def 拆除(自身):
        '撤销每份可撤销授权并释放 SID；报告每次清理失败'
        失败列表=[]
        for 路径 in 自身._revocablePaths:
            try:
                ACL工具.撤销写入(自身.api,路径,自身._sidPtr)
            except BaseException as 错误:
                失败列表.append(错误)#这一条失败不打断其余路径
        try:
            释放=自身.api.localFree(自身._sidPtr)
            if not Win32指针工具.是否空指针(释放):#LocalFree 成功才返回空
                Win32指针工具.抛上次错误(自身.api,'LocalFree','write SID')
        except BaseException as 错误:
            失败列表.append(错误)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'AclWriteGrant 拆除完成，另有 '+str(len(失败列表))+' 项清理失败')
