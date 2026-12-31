'ACL 编辑辅助：经 SetEntriesInAclW + SetNamedSecurityInfoW 在目录上授予/撤销能力 SID（POC 用的同一组调用，外加 POC 缺少的失败处理）'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import os,ctypes
lazy from ...基础设施.通用工具 import 摘要十六进制
lazy from .ffi import Win32指针工具
lazy from .异常 import Win32错误
lazy from . import win32_abi as abi
if 仅类型检查:
    from .ffi import Win32绑定表

class ACL工具:
    '目录 DACL 上能力 SID 的打包、加锁、读取、合并与授予撤销'

    @staticmethod
    def 构建显式访问(sid指针:object,模式:int,权限:int)->bytearray:
        '打包一条 EXPLICIT_ACCESS_W（48 字节）'
        条目=bytearray(abi.显式访问W大小)
        条目[0:4]=权限.to_bytes(4,'little')#grfAccessPermissions
        条目[4:8]=模式.to_bytes(4,'little')#grfAccessMode
        条目[8:12]=abi.子容器与对象继承.to_bytes(4,'little')#grfInheritance，OI|CI
        条目[24:28]=abi.无多重受托人.to_bytes(4,'little')#Trustee.MultipleTrusteeOperation
        条目[28:32]=abi.受托人是SID.to_bytes(4,'little')#Trustee.TrusteeForm
        条目[32:36]=abi.受托人未知.to_bytes(4,'little')#Trustee.TrusteeType
        条目[40:48]=Win32指针工具.指针地址(sid指针).to_bytes(8,'little')#Trustee.ptstrName 放能力 SID
        return 条目

    @staticmethod
    def 持路径锁(接口:Win32绑定表,路径:str,动作:可调用)->object:
        '持有按路径独占锁时跑 `动作`'
        容量=abi.最大路径+1
        缓冲=ctypes.create_unicode_buffer(容量)
        长度=接口.getTempPathW(容量,缓冲)
        if 长度==0:
            Win32指针工具.抛上次错误(接口,'GetTempPathW')
        if 长度>容量:#长度超过缓冲时缓冲里没有路径
            raise Win32错误('GetTempPathW',abi.错误缓冲不足,
                f'需要 {长度} 个字符，超过 {容量} 字符的缓冲；没有写入任何内容')
        摘要=摘要十六进制(路径.lower())[:16]
        锁路径=os.path.join(缓冲.value,'dsh-acl-locks',摘要+'.lock')
        os.makedirs(os.path.dirname(锁路径),exist_ok=True)
        句柄=接口.createFileW(锁路径,abi.通用读|abi.通用写,abi.共享读|abi.共享写,None,abi.始终打开,0,None)
        if Win32指针工具.是否无效句柄(句柄):
            Win32指针工具.抛上次错误(接口,'CreateFileW',锁路径)
        重叠=Win32指针工具.分配字节(32)#保持清零：偏移 0，hEvent 为 NULL
        if 接口.lockFileEx(句柄,abi.独占锁,0,1,0,重叠)==0:
            win32码=接口.getLastError()#先记下码，随后的关闭会盖掉它
            接口.closeHandle(句柄)
            Win32指针工具.抛Win32(接口,'LockFileEx',win32码,锁路径)
        try:
            结果=动作()
        except BaseException as 错误:
            接口.unlockFileEx(句柄,0,1,0,重叠)
            接口.closeHandle(句柄)
            raise 错误
        if 接口.unlockFileEx(句柄,0,1,0,重叠)==0:
            win32码=接口.getLastError()
            接口.closeHandle(句柄)
            Win32指针工具.抛Win32(接口,'UnlockFileEx',win32码,锁路径)
        if 接口.closeHandle(句柄)==0:
            Win32指针工具.抛上次错误(接口,'CloseHandle','lock file '+锁路径)
        return 结果

    @staticmethod
    def 读取当前DACL(接口:Win32绑定表,路径:str)->tuple:
        '经 GetNamedSecurityInfoW 读目录当前显式 DACL'
        所有者槽=Win32指针工具.分配指针槽()
        组槽=Win32指针工具.分配指针槽()
        dacl槽=Win32指针工具.分配指针槽()
        sacl槽=Win32指针工具.分配指针槽()
        描述符槽=Win32指针工具.分配指针槽()
        读结果=接口.getNamedSecurityInfoW(路径,abi.文件对象类型,abi.DACL安全信息,所有者槽,组槽,dacl槽,sacl槽,描述符槽)
        if 读结果!=abi.错误成功:
            Win32指针工具.抛Win32(接口,'GetNamedSecurityInfoW',读结果,路径)
        return Win32指针工具.解码指针(dacl槽),Win32指针工具.解码指针(描述符槽)

    @staticmethod
    def 合并并应用(接口:Win32绑定表,路径:str,条目:object,旧ACL:object,描述符:object,标签:str):
        '把条目合并进旧 ACL，应用后释放分配'
        新ACL槽=Win32指针工具.分配指针槽()
        合并结果=接口.setEntriesInAclW(1,条目,旧ACL,新ACL槽)
        if 合并结果!=abi.错误成功:
            if 描述符 is not None:
                接口.localFree(描述符)
            Win32指针工具.抛Win32(接口,'SetEntriesInAclW',合并结果,标签+'('+路径+')')
        新ACL=Win32指针工具.解码指针(新ACL槽)
        if 新ACL is None:
            if 描述符 is not None:
                接口.localFree(描述符)
            Win32指针工具.抛Win32(接口,'SetEntriesInAclW',接口.getLastError(),标签+'('+路径+')：空的新 ACL')
        释放描述符=接口.localFree(描述符) if 描述符 is not None else None
        应用结果=接口.setNamedSecurityInfoW(路径,abi.文件对象类型,abi.DACL安全信息,None,None,新ACL,None)
        释放新=接口.localFree(新ACL)
        if 应用结果!=abi.错误成功:
            Win32指针工具.抛Win32(接口,'SetNamedSecurityInfoW',应用结果,标签+'('+路径+')')
        if 释放描述符 is not None and not Win32指针工具.是否空指针(释放描述符):
            Win32指针工具.抛上次错误(接口,'LocalFree',标签+'('+路径+') descriptor')
        if not Win32指针工具.是否空指针(释放新):
            Win32指针工具.抛上次错误(接口,'LocalFree',标签+'('+路径+') new ACL')

    @staticmethod
    def 授予写入(接口:Win32绑定表,路径:str,sid指针:object):
        '在路径上把 GRANT_MASK 授给能力 SID，幂等跳过已常驻精确 ACE'
        def 动作()->object:
            旧ACL,描述符=ACL工具.读取当前DACL(接口,路径)
            已有精确授予=False
            if 旧ACL is not None:
                acl大小=Win32指针工具.解码偏移无符号16(旧ACL,2)
                ace条数=Win32指针工具.解码偏移无符号16(旧ACL,4)
                if not (acl大小<8 or acl大小>1048576):#尺寸不可信就交给合并路径
                    偏移=8#第一条 ACE 跟在 8 字节 ACL 头之后
                    for 序号 in range(ace条数):
                        ace大小=Win32指针工具.解码偏移无符号16(旧ACL,偏移+2)
                        if ace大小<8 or 偏移+ace大小>acl大小:
                            break
                        精确=(Win32指针工具.解码偏移无符号8(旧ACL,偏移)==abi.允许ACE类型#允许 ACE
                            and Win32指针工具.解码偏移无符号8(旧ACL,偏移+1)==abi.子容器与对象继承#OI|CI
                            and Win32指针工具.解码偏移无符号32(旧ACL,偏移+4)==abi.授予掩码)#精确掩码
                        if 精确 and Win32指针工具.同SID于(旧ACL,偏移+8,sid指针,0):
                            已有精确授予=True
                            break
                        偏移+=ace大小
            if 旧ACL is not None and 已有精确授予:
                if 描述符 is not None:
                    释放=接口.localFree(描述符)
                    if not Win32指针工具.是否空指针(释放):
                        Win32指针工具.抛上次错误(接口,'LocalFree','grantWrite('+路径+') descriptor')
                return
            ACL工具.合并并应用(接口,路径,ACL工具.构建显式访问(sid指针,abi.授予访问,abi.授予掩码),旧ACL,描述符,'grantWrite')
        ACL工具.持路径锁(接口,路径,动作)

    @staticmethod
    def 撤销写入(接口:Win32绑定表,路径:str,sid指针:object)->bool:
        '从目录 DACL 去掉能力 SID 的每条 ACE'
        def 动作()->bool:
            旧ACL,描述符=ACL工具.读取当前DACL(接口,路径)
            if 旧ACL is None:
                if 描述符 is not None:
                    释放=接口.localFree(描述符)
                    if not Win32指针工具.是否空指针(释放):
                        Win32指针工具.抛上次错误(接口,'LocalFree','revokeWrite('+路径+') descriptor')
                return False
            ACL工具.合并并应用(接口,路径,ACL工具.构建显式访问(sid指针,abi.撤销访问,0),旧ACL,描述符,'revokeWrite')
            return True
        return ACL工具.持路径锁(接口,路径,动作)
