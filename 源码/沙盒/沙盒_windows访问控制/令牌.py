'受限令牌构造：打开当前进程令牌，抽出其登录 SID，构建众所周知 SID，并用限制 SID 允许列表调用 CreateRestrictedToken'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os,ctypes
from dataclasses import dataclass as 数据类
from .ffi import (
    分配字节,
    分配指针槽,
    分配无符号32,
    解码指针,
    解码缓冲内指针,
    解码无符号32,
    编码无符号32,
    是否空指针,
    指针地址,
    抛上次错误,
    抛Win32,
)
from .异常 import 访问控制错误
from .acl import 构建显式访问
from . import win32_abi as abi
if 仅类型检查:
    from .ffi import Win32绑定表

def 打开当前进程令牌(接口:Win32绑定表)->object:
    '以 CreateRestrictedToken 所需权限打开当前进程的访问令牌'
    进程句柄=接口.openProcess(abi.进程查询信息,0,os.getpid())
    if 是否空指针(进程句柄):
        抛上次错误(接口,'OpenProcess','pid '+str(os.getpid()))
    令牌槽=分配指针槽()
    打开码=接口.openProcessToken(进程句柄,abi.令牌查询|abi.令牌复制|abi.令牌调整默认|abi.令牌指派主,令牌槽)
    if 打开码==0:
        win32码=接口.getLastError()#先记下码，随后的关闭会盖掉它
        接口.closeHandle(进程句柄)
        抛Win32(接口,'OpenProcessToken',win32码,'pid '+str(os.getpid()))
    if 接口.closeHandle(进程句柄)==0:
        抛上次错误(接口,'CloseHandle','OpenProcess process handle')
    令牌=解码指针(令牌槽)
    if 令牌 is None:
        抛Win32(接口,'OpenProcessToken',接口.getLastError(),'空令牌句柄')
    return 令牌

def 查找登录SID(接口:Win32绑定表,令牌:object)->object:
    '查找并复制令牌的登录会话 SID（SE_GROUP_LOGON_ID）'
    #第一次查询只问大小，缓冲不够是预期
    所需槽=分配无符号32()
    接口.getTokenInformation(令牌,abi.令牌组信息,None,0,所需槽)#预期 ERROR_INSUFFICIENT_BUFFER
    所需=解码无符号32(所需槽)
    if 所需==0:
        抛上次错误(接口,'GetTokenInformation','TokenGroups size query')
    if 所需<abi.令牌组偏移:
        抛Win32(接口,'GetTokenInformation',接口.getLastError(),'implausible TokenGroups size '+str(所需))
    组字节=bytearray(所需)
    组缓冲=(ctypes.c_ubyte*所需).from_buffer(组字节)
    if 接口.getTokenInformation(令牌,abi.令牌组信息,组缓冲,所需,所需槽)==0:
        抛上次错误(接口,'GetTokenInformation','TokenGroups')
    #在组里找登录 SID，复制出来留给后面 LocalFree
    组数=int.from_bytes(组字节[0:4],'little')
    for 下标 in range(组数):
        基=abi.令牌组偏移+下标*abi.SID与属性大小
        sid指针=解码缓冲内指针(组字节,基)
        属性=int.from_bytes(组字节[基+8:基+12],'little')
        是登录=((属性&abi.组登录标识)&0xFFFFFFFF)==(abi.组登录标识&0xFFFFFFFF)
        if sid指针 is None or not 是登录:
            continue
        sid长度=接口.getLengthSid(sid指针)
        if sid长度==0:
            抛上次错误(接口,'GetLengthSid','logon SID group '+str(下标))
        副本=接口.localAlloc(0x40,sid长度)#LMEM_ZEROINIT，供后续 LocalFree
        if 是否空指针(副本):
            抛上次错误(接口,'LocalAlloc','logon SID group '+str(下标))
        if 接口.copySid(sid长度,副本,sid指针)==0:
            接口.localFree(副本)
            抛上次错误(接口,'CopySid','logon SID group '+str(下标))
        return 副本
    raise 访问控制错误(f'CreateRestrictedToken 的前置条件失败：在 {组数} 个令牌组里没找到登录 SID')

def 制作众所周知SID(接口:Win32绑定表,类型:int)->object:
    '创建一个众所周知 SID（68 字节缓冲）并断言其有效'
    sid=接口.localAlloc(0x40,abi.安全最大SID大小)#LMEM_ZEROINIT，供后续 LocalFree
    if 是否空指针(sid):
        抛上次错误(接口,'LocalAlloc','CreateWellKnownSid type '+str(类型))
    大小槽=分配无符号32()
    编码无符号32(大小槽,abi.安全最大SID大小)
    if 接口.createWellKnownSid(类型,None,sid,大小槽)==0:
        接口.localFree(sid)
        抛上次错误(接口,'CreateWellKnownSid','type '+str(类型))
    if 接口.isValidSid(sid)==0:
        接口.localFree(sid)
        抛上次错误(接口,'IsValidSid','CreateWellKnownSid type '+str(类型))
    return sid

def 设令牌默认DACL授予(接口:Win32绑定表,令牌:object,sid指针:object):
    '把 sid 的一条完全访问允许 ACE 合并进令牌的默认 DACL'
    所需槽=分配无符号32()
    接口.getTokenInformation(令牌,abi.令牌默认DACL,None,0,所需槽)#预期 ERROR_INSUFFICIENT_BUFFER
    所需=解码无符号32(所需槽)
    if 所需==0:
        抛上次错误(接口,'GetTokenInformation','TokenDefaultDacl size query')
    缓冲=bytearray(所需)
    缓冲视图=(ctypes.c_ubyte*所需).from_buffer(缓冲)
    if 接口.getTokenInformation(令牌,abi.令牌默认DACL,缓冲视图,所需,所需槽)==0:
        抛上次错误(接口,'GetTokenInformation','TokenDefaultDacl')
    当前DACL=解码缓冲内指针(缓冲,0)
    if 当前DACL is None:
        raise 访问控制错误('setTokenDefaultDaclGrant: 令牌没有可供扩展的默认 DACL')
    新DACL槽=分配指针槽()
    结果=接口.setEntriesInAclW(1,构建显式访问(sid指针,abi.授予访问,abi.文件全访问),当前DACL,新DACL槽)
    if 结果!=abi.错误成功:
        抛Win32(接口,'SetEntriesInAclW',结果,'default DACL merge')
    新DACL=解码指针(新DACL槽)
    if 新DACL is None:
        抛Win32(接口,'SetEntriesInAclW',结果,'合并后的默认 DACL 为空')
    信息=bytearray(8)
    信息[0:8]=指针地址(新DACL).to_bytes(8,'little')
    信息视图=(ctypes.c_ubyte*8).from_buffer(信息)
    if 接口.setTokenInformation(令牌,abi.令牌默认DACL,信息视图,8)==0:
        win32码=接口.getLastError()
        接口.localFree(新DACL)
        抛Win32(接口,'SetTokenInformation',win32码,'TokenDefaultDacl')
    接口.localFree(新DACL)

def 构建限制SID数组(SID列表:list)->bytearray:
    '打包 `SID_AND_ATTRIBUTES[count]`（Attributes 保持 0）'
    缓冲=bytearray(abi.SID与属性大小*len(SID列表))
    for 下标,条目SID in enumerate(SID列表):
        偏移=abi.SID与属性大小*下标
        缓冲[偏移:偏移+8]=指针地址(条目SID).to_bytes(8,'little')
    return 缓冲

@数据类
class 已知身份:
    'CreateRestrictedToken 要用的众所周知 SID'
    世界:object

def 创建受限令牌(接口:Win32绑定表,当前令牌:object,登录SID:object,写入SID列表:list,已知:已知身份,模式:str)->object:
    '用按模式选择的限制列表创建写入受限令牌'
    if 模式=='read-only':
        限制列表=[登录SID,已知.世界]
    elif len(写入SID列表)==0:
        raise 访问控制错误('createRestrictedToken: workspace-write 的限制列表至少需要一个写入 SID')
    else:
        限制列表=[登录SID,已知.世界,*写入SID列表]
    限制缓冲=构建限制SID数组(限制列表)
    限制视图=(ctypes.c_ubyte*len(限制缓冲)).from_buffer(限制缓冲)
    令牌槽=分配指针槽()
    创建码=接口.createRestrictedToken(当前令牌,abi.禁用最大特权|abi.受限用户令牌|abi.写入受限,0,None,0,None,len(限制列表),限制视图,令牌槽)
    if 创建码==0:
        抛上次错误(接口,'CreateRestrictedToken','restricting SIDs: '+str(len(限制列表)))
    令牌=解码指针(令牌槽)
    if 令牌 is None:
        抛Win32(接口,'CreateRestrictedToken',接口.getLastError(),'空令牌句柄')
    return 令牌
