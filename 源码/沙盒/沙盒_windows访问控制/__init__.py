'DeepSeek Harness 沙箱 seam 的 Windows ACL 写入限制沙箱后端'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
import os

from .acl import 授予写入,撤销写入
from .异常 import Win32错误,访问控制错误
from .ffi import 分配指针槽,解码指针,是否空指针,抛上次错误,解析绑定
from .路径边界 import 断言私有临时不相交,断言临时根在工作区外
from .spawn import 排空管道,隔离生成,隔离继承生成,等待退出,进程启动
from .令牌 import (
    创建受限令牌,
    查找登录SID,
    制作众所周知SID,
    打开当前进程令牌,
    设令牌默认DACL授予,
    已知身份,
)
from . import win32_abi as abi
from .工作区sid import 临时写入SID,工作区写入SID
from .授权 import ACL写入授权,聚合错误
from . import acl,异常,ffi,路径边界,spawn,令牌,win32_abi,工作区sid,授权
if 仅类型检查:
    from .ffi import Win32绑定表

@数据类(frozen=True)
class 子进程结果:
    '隔离子进程结算后的标准输出、标准错误和退出码'
    标准输出:bytes
    标准错误:bytes
    退出码:int

@数据类
class 已生成进程:
    '已经在受限令牌下创建、尚未等待的子进程'
    进程号:int
    等待:object

def 尽力释放SID(接口:Win32绑定表,sid指针:object,标签:str,失败列表:list):
    '释放一个可选 SID。失败记进列表，不打断兄弟清理'
    if sid指针 is None:
        return
    try:
        释放=接口.localFree(sid指针)
        if not 是否空指针(释放):
            抛上次错误(接口,'LocalFree',标签)
    except BaseException as 错误:
        失败列表.append(错误)

@数据类
class 访问控制选项:
    '打开 ACL 沙箱时的模式、可写目录和临时目录。带临时目录区分没给和显式空'
    模式:str
    可写目录:list
    带临时目录:bool
    临时目录:object=None
    管理访问控制:bool=True
    写入身份:object=None
    临时写入身份:object=None

@数据类
class 生成规格:
    '一次受限 spawn。没给标准流时走管道，没给工作目录时用进程当前目录'
    命令:str
    参数:list
    标准流:object=None
    带标准流:bool=False
    工作目录:object=None
    带工作目录:bool=False
    控制描述符:object=None
    带控制描述符:bool=False

class ACL沙箱:
    'init 失败即关。dispose 只撤临时授权，工作区 ACE 留下'
    def __init__(自身,选项:访问控制选项):
        '按模式收下可写目录、临时目录和写入 SID'
        #可写目录必须已经存在。带临时目录区分没给和显式空
        自身.mode=选项.模式
        自身._manageDacls=选项.管理访问控制
        自身.writableDirs=[]
        for 目录 in 选项.可写目录:
            绝对=os.path.abspath(目录)
            if not os.path.exists(绝对) or not os.path.isdir(绝对):
                raise 访问控制错误('AclSandbox 的可写目录不存在或不是目录')
            自身.writableDirs.append(绝对)
        自身._tempDirDefined=选项.带临时目录
        自身._tempDirOption=选项.临时目录 if 选项.带临时目录 else None
        自身.writeSid=选项.写入身份
        自身.tempWriteSid=选项.临时写入身份
        #workspace-write 必须有 SID；只读不能带临时目录或 SID
        if 自身.mode=='workspace-write' and 自身.writeSid is None:
            raise 访问控制错误('AclSandbox 的 workspace-write 需要一个写入 SID — 通过 workspaceWriteSid() 从工作区推导')
        if 自身.mode=='workspace-write' and not 自身._tempDirDefined:
            raise 访问控制错误('AclSandbox 的 workspace-write 需要显式的私有临时目录或 null')
        if 自身.mode=='read-only' and 自身._tempDirDefined and 自身._tempDirOption is not None:
            raise 访问控制错误('AclSandbox 的只读模式不接受临时目录')
        if 自身.mode=='read-only' and (自身.writeSid is not None or 自身.tempWriteSid is not None):
            raise 访问控制错误('AclSandbox 的只读模式不接受写入 SID')
        if 自身.mode=='workspace-write' and 自身._tempDirOption is not None and 自身.tempWriteSid is None:
            raise 访问控制错误('AclSandbox 的 workspace-write 带临时目录时需要一个临时写入 SID — 通过 tempWriteSid() 推导')
        if 自身._tempDirDefined and 自身._tempDirOption is None and 自身.tempWriteSid is not None:
            raise 访问控制错误('AclSandbox 的临时写入 SID 需要临时目录')
        if 自身.writeSid is not None and 自身.tempWriteSid==自身.writeSid:
            raise 访问控制错误('AclSandbox 的工作区写入 SID 与临时写入 SID 必须不同')
        #槽位等初始化再填
        自身._tempDirResolved=None
        自身._tempDirUnset=True
        自身._api=None
        自身._token=None
        自身._writeSidPtr=None
        自身._tempWriteSidPtr=None
        自身._sidAllocations=[]
        自身._grantedPaths=[]

    @property
    def tempDir(自身)->str|None:
        '已解析临时目录。init 之前，或关掉临时授予时，为 null'
        if 自身._tempDirUnset:
            return None#与 TS undefined 等价
        return 自身._tempDirResolved

    def 初始化(自身):
        '创建受限令牌并应用能力 SID。每个实例只能做一次'
        if 自身._api is not None:
            raise 访问控制错误('AclSandbox 已经初始化过了')
        接口=解析绑定()
        当前令牌=打开当前进程令牌(接口)
        当前令牌打开=True
        受限令牌=None
        try:
            def 解析SID(sid:str)->object:
                sid槽=分配指针槽()
                if 接口.convertStringSidToSidW(sid,sid槽)==0:
                    抛上次错误(接口,'ConvertStringSidToSidW',sid)
                解析出的指针=解码指针(sid槽)
                if 解析出的指针 is None:
                    raise Win32错误('ConvertStringSidToSidW',接口.getLastError(),sid)
                return 解析出的指针
            #解析 SID，并拒绝和可写目录重叠的临时目录
            自身._writeSidPtr=None if 自身.writeSid is None else 解析SID(自身.writeSid)
            自身._tempWriteSidPtr=None if 自身.tempWriteSid is None else 解析SID(自身.tempWriteSid)
            if 自身.mode=='read-only' or 自身._tempDirOption is None:
                临时目录=None
            else:
                临时目录=自身._tempDirOption
            if 临时目录 is not None:
                if not os.path.exists(临时目录) or not os.path.isdir(临时目录):
                    raise 访问控制错误('AclSandbox 的临时目录不存在或不是目录')
                断言私有临时不相交(自身.writableDirs,临时目录)
            自身._tempDirResolved=临时目录
            自身._tempDirUnset=False
            #自己管 DACL 时才授予；临时 ACE 记下来，失败才能撤
            if 自身._manageDacls:
                if 自身._writeSidPtr is not None:
                    for 路径 in 自身.writableDirs:
                        授予写入(接口,路径,自身._writeSidPtr)
                    if 临时目录 is not None and 自身._tempWriteSidPtr is not None:
                        自身._grantedPaths.append((临时目录,自身._tempWriteSidPtr))
                        授予写入(接口,临时目录,自身._tempWriteSidPtr)
            #造受限令牌，再把默认 DACL 收成能力 SID
            登录SID=查找登录SID(接口,当前令牌)
            自身._sidAllocations.append(登录SID)
            世界SID=制作众所周知SID(接口,abi.世界SID类型)
            自身._sidAllocations.append(世界SID)
            写入SID指针列表=[指针项 for 指针项 in [自身._writeSidPtr,自身._tempWriteSidPtr] if 指针项 is not None]
            受限令牌=创建受限令牌(接口,当前令牌,登录SID,写入SID指针列表,已知身份(世界SID),自身.mode)
            自身._token=受限令牌
            默认SID=自身._tempWriteSidPtr if 自身._tempWriteSidPtr is not None else (自身._writeSidPtr if 自身._writeSidPtr is not None else 世界SID)
            设令牌默认DACL授予(接口,受限令牌,默认SID)
            if 接口.closeHandle(当前令牌)==0:
                抛上次错误(接口,'CloseHandle','当前进程令牌')
            当前令牌打开=False
            自身._api=接口
        except BaseException as 错误:
            #失败即关：关令牌、撤临时 ACE、释放 SID；清理再失败则聚合
            清理失败=[]
            if 当前令牌打开 and 接口.closeHandle(当前令牌)==0:
                清理失败.append(Win32错误('CloseHandle',接口.getLastError(),'初始化失败后的当前进程令牌'))
            if 受限令牌 is not None and 接口.closeHandle(受限令牌)==0:
                清理失败.append(Win32错误('CloseHandle',接口.getLastError(),'初始化失败后的受限令牌'))
            for 路径,sid指针 in 自身._grantedPaths:
                try:
                    撤销写入(接口,路径,sid指针)
                except BaseException as 清理错误:
                    清理失败.append(清理错误)
            for 标签,sid指针 in (('工作区写入 SID',自身._writeSidPtr),('临时写入 SID',自身._tempWriteSidPtr)):
                尽力释放SID(接口,sid指针,标签,清理失败)
            for sid指针 in 自身._sidAllocations[:]:
                自身._sidAllocations.remove(sid指针)
                尽力释放SID(接口,sid指针,'初始化时的 SID 分配',清理失败)
            自身._token=None
            自身._writeSidPtr=None
            自身._tempWriteSidPtr=None
            自身._tempDirResolved=None
            自身._tempDirUnset=True
            自身._grantedPaths=[]
            if len(清理失败)>0:
                raise 聚合错误([错误,*清理失败],'AclSandbox 初始化失败，且另有 '+str(len(清理失败))+' 项清理也失败')
            raise 错误

    def 生成(自身,选项:生成规格)->已生成进程:
        '在受限令牌下 spawn。失败即关闭'
        接口=自身._api
        令牌=自身._token
        if 接口 is None or 令牌 is None:
            raise 访问控制错误('AclSandbox 尚未初始化：请先调用 init()')
        if 选项.带控制描述符 and 选项.控制描述符 is not None and not (选项.带标准流 and 选项.标准流=='inherit'):
            raise 访问控制错误('控制管道需要继承的 stdio')
        参数=选项.参数
        if 选项.带工作目录 and 选项.工作目录 is not None and 选项.工作目录!='':
            工作目录=选项.工作目录
        else:
            工作目录=os.getcwd()#缺省或空串则用进程 cwd，对齐 ||
        启动=进程启动(选项.命令,参数,工作目录)
        if 选项.带标准流 and 选项.标准流=='inherit':
            #控制描述符只参与上面的拒绝，spawn 不读它
            原生=隔离继承生成(接口,令牌,启动)
            退出码=None
            def 等待()->子进程结果:
                nonlocal 退出码
                if 退出码 is None:#第一次等待才读退出码
                    退出码=等待退出(接口,原生.进程)
                if 接口.closeHandle(原生.作业)==0:
                    抛上次错误(接口,'CloseHandle','关闭即终止的作业')
                return 子进程结果(b'',b'',退出码)#继承时两路标准流是空的
            return 已生成进程(原生.进程号,等待)
        #管道模式先排空两路，退出码仍等第一次等待
        原生=隔离生成(接口,令牌,启动)
        标准出=排空管道(接口,原生.标准输出读)
        标准误=排空管道(接口,原生.标准错误读)
        退出码=None
        def 等待()->子进程结果:
            nonlocal 退出码
            if 退出码 is None:
                退出码=等待退出(接口,原生.进程)
            return 子进程结果(标准出,标准误,退出码)
        return 已生成进程(原生.进程号,等待)

    def 拆除(自身):
        '撤销可撤销（临时）授权，释放 SID，关闭令牌；常驻工作区 ACE 留下'
        接口=自身._api
        if 接口 is None:
            return
        #先撤临时 ACE、关令牌、释放 SID，再一次性报告清理失败
        失败列表=[]
        if 自身._manageDacls:
            for 路径,sid指针 in 自身._grantedPaths:
                try:
                    撤销写入(接口,路径,sid指针)
                except BaseException as 错误:
                    失败列表.append(错误)
        for 标签,sid指针 in (('工作区写入 SID',自身._writeSidPtr),('临时写入 SID',自身._tempWriteSidPtr)):
            尽力释放SID(接口,sid指针,标签,失败列表)
        令牌=自身._token
        if 令牌 is not None:
            try:
                if 接口.closeHandle(令牌)==0:
                    抛上次错误(接口,'CloseHandle','受限令牌')
            except BaseException as 错误:
                失败列表.append(错误)
        for sid指针 in 自身._sidAllocations[:]:
            自身._sidAllocations.remove(sid指针)
            尽力释放SID(接口,sid指针,'初始化时的 SID 分配',失败列表)
        自身._api=None
        自身._token=None
        自身._writeSidPtr=None
        自身._tempWriteSidPtr=None
        自身._grantedPaths=[]
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'AclSandbox 拆除完成，另有 '+str(len(失败列表))+' 项清理失败')

__all__=[
    'ACL沙箱','ACL写入授权','聚合错误','临时写入SID','工作区写入SID',
    '断言临时根在工作区外','断言私有临时不相交',
]
