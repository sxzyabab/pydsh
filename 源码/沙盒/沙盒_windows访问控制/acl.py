'ACL 编辑辅助：经 SetEntriesInAclW + SetNamedSecurityInfoW 在目录上授予/撤销能力 SID（POC 用的同一组调用，外加 POC 缺少的失败处理）'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import os
from ...基础设施.通用工具 import 摘要十六进制
from .ffi import (
    分配重叠结构,
    分配指针槽,
    解码指针,
    解码偏移无符号8,
    解码偏移无符号16,
    解码偏移无符号32,
    获取临时路径,
    是否无效句柄,
    是否空指针,
    指针地址,
    同SID于,
    抛上次错误,
    抛Win32,
)
from . import win32_abi as abi
if 仅类型检查:
    from .ffi import Win32绑定表

def 构建显式访问(sid指针:object,模式:int,权限:int)->bytearray:
    '打包一条 EXPLICIT_ACCESS_W（48 字节）'
    条目=bytearray(abi.显式访问W大小)
    条目[0:4]=权限.to_bytes(4,'little')#grfAccessPermissions
    条目[4:8]=模式.to_bytes(4,'little')#grfAccessMode
    条目[8:12]=abi.子容器与对象继承.to_bytes(4,'little')#grfInheritance，OI|CI
    条目[24:28]=abi.无多重受托人.to_bytes(4,'little')#Trustee.MultipleTrusteeOperation
    条目[28:32]=abi.受托人是SID.to_bytes(4,'little')#Trustee.TrusteeForm
    条目[32:36]=abi.受托人未知.to_bytes(4,'little')#Trustee.TrusteeType
    条目[40:48]=指针地址(sid指针).to_bytes(8,'little')#Trustee.ptstrName 放能力 SID
    return 条目

def 锁文件路径(接口:Win32绑定表,路径:str)->str:
    '每个受保护路径一个锁文件：`<GetTempPathW()>\\dsh-acl-locks\\<sha256前16位>.lock`'
    摘要=摘要十六进制(路径.lower())[:16]
    return os.path.join(获取临时路径(接口),'dsh-acl-locks',摘要+'.lock')

def 持路径锁(接口:Win32绑定表,路径:str,动作:可调用)->object:
    '持有按路径独占锁时跑 `动作`'
    锁路径=锁文件路径(接口,路径)
    os.makedirs(os.path.dirname(锁路径),exist_ok=True)
    句柄=接口.createFileW(锁路径,abi.通用读|abi.通用写,abi.共享读|abi.共享写,None,abi.始终打开,0,None)
    if 是否无效句柄(句柄):
        抛上次错误(接口,'CreateFileW',锁路径)
    重叠=分配重叠结构()#保持清零：偏移 0，hEvent 为 NULL
    if 接口.lockFileEx(句柄,abi.独占锁,0,1,0,重叠)==0:
        win32码=接口.getLastError()#先记下码，随后的关闭会盖掉它
        接口.closeHandle(句柄)
        抛Win32(接口,'LockFileEx',win32码,锁路径)
    try:
        结果=动作()
    except BaseException as 错误:
        接口.unlockFileEx(句柄,0,1,0,重叠)
        接口.closeHandle(句柄)
        raise 错误
    if 接口.unlockFileEx(句柄,0,1,0,重叠)==0:
        win32码=接口.getLastError()
        接口.closeHandle(句柄)
        抛Win32(接口,'UnlockFileEx',win32码,锁路径)
    if 接口.closeHandle(句柄)==0:
        抛上次错误(接口,'CloseHandle','lock file '+锁路径)
    return 结果

def 读取当前DACL(接口:Win32绑定表,路径:str)->tuple:
    '经 GetNamedSecurityInfoW 读目录当前显式 DACL'
    所有者槽=分配指针槽()
    组槽=分配指针槽()
    dacl槽=分配指针槽()
    sacl槽=分配指针槽()
    描述符槽=分配指针槽()
    读结果=接口.getNamedSecurityInfoW(路径,abi.文件对象类型,abi.DACL安全信息,所有者槽,组槽,dacl槽,sacl槽,描述符槽)
    if 读结果!=abi.错误成功:
        抛Win32(接口,'GetNamedSecurityInfoW',读结果,路径)
    return 解码指针(dacl槽),解码指针(描述符槽)

def 合并并应用(接口:Win32绑定表,路径:str,条目:object,旧ACL:object,描述符:object,标签:str):
    '把条目合并进旧 ACL，应用后释放分配'
    新ACL槽=分配指针槽()
    合并结果=接口.setEntriesInAclW(1,条目,旧ACL,新ACL槽)
    if 合并结果!=abi.错误成功:
        if 描述符 is not None:
            接口.localFree(描述符)
        抛Win32(接口,'SetEntriesInAclW',合并结果,标签+'('+路径+')')
    新ACL=解码指针(新ACL槽)
    if 新ACL is None:
        if 描述符 is not None:
            接口.localFree(描述符)
        抛Win32(接口,'SetEntriesInAclW',接口.getLastError(),标签+'('+路径+')：空的新 ACL')
    释放描述符=接口.localFree(描述符) if 描述符 is not None else None
    应用结果=接口.setNamedSecurityInfoW(路径,abi.文件对象类型,abi.DACL安全信息,None,None,新ACL,None)
    释放新=接口.localFree(新ACL)
    if 应用结果!=abi.错误成功:
        抛Win32(接口,'SetNamedSecurityInfoW',应用结果,标签+'('+路径+')')
    if 释放描述符 is not None and not 是否空指针(释放描述符):
        抛上次错误(接口,'LocalFree',标签+'('+路径+') descriptor')
    if not 是否空指针(释放新):
        抛上次错误(接口,'LocalFree',标签+'('+路径+') new ACL')

def 有精确授予(旧ACL:object,sid指针:object)->bool:
    '显式 DACL 是否已经携带本模块会加上的那条精确写入授权'
    acl大小=解码偏移无符号16(旧ACL,2)
    ace条数=解码偏移无符号16(旧ACL,4)
    if acl大小<8 or acl大小>1048576:#尺寸不可信就交给合并路径
        return False
    偏移=8#第一条 ACE 跟在 8 字节 ACL 头之后
    for _ in range(ace条数):
        ace大小=解码偏移无符号16(旧ACL,偏移+2)
        if ace大小<8 or 偏移+ace大小>acl大小:
            return False
        精确=(解码偏移无符号8(旧ACL,偏移)==abi.允许ACE类型#允许 ACE
            and 解码偏移无符号8(旧ACL,偏移+1)==abi.子容器与对象继承#OI|CI
            and 解码偏移无符号32(旧ACL,偏移+4)==abi.授予掩码)#精确掩码
        if 精确 and 同SID于(旧ACL,偏移+8,sid指针,0):
            return True
        偏移+=ace大小
    return False

def 授予写入(接口:Win32绑定表,路径:str,sid指针:object):
    '在路径上把 GRANT_MASK 授给能力 SID，幂等跳过已常驻精确 ACE'
    def 动作()->object:
        旧ACL,描述符=读取当前DACL(接口,路径)
        if 旧ACL is not None and 有精确授予(旧ACL,sid指针):
            if 描述符 is not None:
                释放=接口.localFree(描述符)
                if not 是否空指针(释放):
                    抛上次错误(接口,'LocalFree','grantWrite('+路径+') descriptor')
            return
        合并并应用(接口,路径,构建显式访问(sid指针,abi.授予访问,abi.授予掩码),旧ACL,描述符,'grantWrite')
    持路径锁(接口,路径,动作)

def 撤销写入(接口:Win32绑定表,路径:str,sid指针:object)->bool:
    '从目录 DACL 去掉能力 SID 的每条 ACE'
    def 动作()->bool:
        旧ACL,描述符=读取当前DACL(接口,路径)
        if 旧ACL is None:
            if 描述符 is not None:
                释放=接口.localFree(描述符)
                if not 是否空指针(释放):
                    抛上次错误(接口,'LocalFree','revokeWrite('+路径+') descriptor')
            return False
        合并并应用(接口,路径,构建显式访问(sid指针,abi.撤销访问,0),旧ACL,描述符,'revokeWrite')
        return True
    return 持路径锁(接口,路径,动作)
