'windows-acl 隔离运行器：沙箱 seam 用来代替调用方命令生成的 argv 前缀包装'
from __future__ import annotations
lazy import os,sys,tempfile,shutil
lazy from dataclasses import dataclass as 数据类

lazy from .ffi import Win32指针工具
lazy from . import (
    ACL沙箱,
    路径边界工具,
    访问控制选项,
    生成规格,
)
lazy from .工作区sid import 写入SID工具
lazy from .异常 import 运行器失败

@数据类(frozen=True)
class 运行参数:
    '一次运行器 argv 里扫出来的工作区、临时目录、模式、SID 和命令'
    工作区:str
    临时:str
    模式:str
    写入SID:object
    临时写入SID:object
    命令:str
    参数:list

运行器签名='windows-acl-run'
运行器失败退出=127

class 运行器工具:
    '运行器失败签名与目录检查'

    @staticmethod
    def 失败(细节:str):
        '打印运行器失败签名行并展开'
        sys.stderr.write(运行器签名+': '+细节+'\n')
        raise 运行器失败(细节)#签名已经打过，外层不再重复

    @staticmethod
    def 要求目录(标签:str,路径:str):
        '要求路径是已存在目录'
        if not os.path.exists(路径) or not os.path.isdir(路径):
            运行器工具.失败(标签+' 不是已存在的目录')

if __name__=='__main__':
    退出码=运行器失败退出
    try:
        原始=sys.argv[1:]
        工作区=None
        临时=None
        模式=None
        写入SID=None
        解析临时写入SID=None
        下标=0
        #扫到 -- 为止，每个旗标吃掉紧跟着的那一项
        while 下标<len(原始):
            标记=原始[下标]
            if 标记=='--':
                下标+=1
                break
            下标+=1
            if 下标>=len(原始):
                运行器工具.失败(标记+' 后面缺少值')
            选项值=原始[下标]
            if 标记=='--workspace':
                工作区=选项值
            elif 标记=='--temp':
                临时=选项值
            elif 标记=='--mode':
                模式=选项值
            elif 标记=='--write-sid':
                写入SID=选项值
            elif 标记=='--temp-write-sid':
                解析临时写入SID=选项值
            else:
                运行器工具.失败('未知参数：'+标记)
            下标+=1
        #工作区、临时目录和 -- 后面的命令都必须有
        if 工作区 is None:
            运行器工具.失败('缺少 --workspace')
        if 临时 is None:
            运行器工具.失败('缺少 --temp')
        if 模式!='read-only' and 模式!='workspace-write':
            运行器工具.失败('未知模式：'+str(模式))
        参数表=原始[下标:]
        if len(参数表)==0:
            运行器工具.失败('在 -- 之后缺少命令')
        解析=运行参数(工作区,临时,模式,写入SID,解析临时写入SID,参数表[0],参数表[1:])
        运行器工具.要求目录('--workspace',解析.工作区)
        运行器工具.要求目录('--temp',解析.临时)
        seam管理=解析.写入SID is not None or 解析.临时写入SID is not None
        if 解析.模式=='read-only' and seam管理:
            运行器工具.失败('read-only 不接受 --write-sid 或 --temp-write-sid')
        if 解析.模式=='workspace-write' and (解析.写入SID is None)!=(解析.临时写入SID is None):#两个 SID 必须成对
            运行器工具.失败('workspace-write 需要 --write-sid 与 --temp-write-sid 成对出现')
        if 解析.模式=='workspace-write':
            路径边界工具.断言临时根在工作区外(解析.工作区,解析.临时)
        接口=Win32指针工具.解析绑定()
        if 接口.setConsoleCtrlHandler(None,1)==0:#忽略控制台 CTRL，避免把子进程一起打断
            运行器工具.失败('SetConsoleCtrlHandler 失败（Win32 '+str(接口.getLastError())+'）')
        自有临时目录=None
        沙箱=None
        已初始化=False
        try:
            #workspace-write 才推导 SID；seam 已物化就核对，否则自建私有临时目录
            私有临时目录=None
            写入SID=None
            私有临时SID=None
            if 解析.模式=='workspace-write':
                写入SID=写入SID工具.工作区写入SID(解析.工作区)
                if seam管理:
                    if 解析.写入SID!=写入SID:
                        运行器工具.失败('--write-sid 与 --workspace 不匹配')
                    私有临时目录=解析.临时
                    私有临时SID=写入SID工具.临时写入SID(私有临时目录)
                    if 解析.临时写入SID!=私有临时SID:
                        运行器工具.失败('--temp-write-sid 与 --temp 不匹配')
                else:
                    自有临时目录=tempfile.mkdtemp(prefix='dsh-',dir=解析.临时)
                    私有临时目录=自有临时目录
                    私有临时SID=写入SID工具.临时写入SID(私有临时目录)
            if 解析.模式=='workspace-write':
                可写目录=[解析.工作区]
            else:
                可写目录=[]
            选项=访问控制选项(解析.模式,可写目录,True,私有临时目录,not seam管理,写入SID,私有临时SID)
            沙箱=ACL沙箱(选项)
            沙箱.初始化()
            已初始化=True#此后拆除必须跑
            if 私有临时目录 is not None:
                if 接口.setEnvironmentVariableW('TMP',私有临时目录)==0:
                    运行器工具.失败('SetEnvironmentVariableW TMP 失败（Win32 '+str(接口.getLastError())+'）')
                if 接口.setEnvironmentVariableW('TEMP',私有临时目录)==0:
                    运行器工具.失败('SetEnvironmentVariableW TEMP 失败（Win32 '+str(接口.getLastError())+'）')
            子进程=沙箱.生成(生成规格(解析.命令,解析.参数,'inherit',True))
            结果=子进程.等待()
            退出码=结果.退出码
        finally:
            #无论成败都拆除沙箱，并删掉本运行器自己建的临时目录
            if 已初始化:
                try:
                    if 沙箱 is not None:
                        沙箱.拆除()
                except BaseException as 错误:
                    sys.stderr.write(运行器签名+': 清理：'+str(错误)+'\n')
            if 自有临时目录 is not None:
                try:
                    shutil.rmtree(自有临时目录,ignore_errors=False)
                except BaseException as 错误:
                    sys.stderr.write(运行器签名+': 清理：'+str(错误)+'\n')
    except 运行器失败:#签名已经打过
        退出码=运行器失败退出
    except BaseException as 错误:#还没打过签名
        sys.stderr.write(运行器签名+': '+str(错误)+'\n')
        退出码=运行器失败退出
    sys.exit(退出码)
