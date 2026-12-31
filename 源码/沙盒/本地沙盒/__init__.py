'本地沙箱后端'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy import re
lazy import shutil
lazy import subprocess
lazy import sys
lazy import tempfile
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator

lazy from . import 异常,配置,landlock入口
lazy from ..沙盒 import 沙箱提供方,沙盒根工具,隔离结果,运行器失败规则
lazy from ..沙盒策略 import 沙箱政策
lazy from ..沙盒 import 沙箱不可用错误,沙箱不支持政策错误
lazy from .配置 import 本地沙盒配置工具
lazy from .landlock入口 import (
    启动器二进制名,
    启动器失败退出,
    Landlock入口工具,
    文件系统授权 as landlock文件系统授权,
    部分强制报告,
)
lazy from .异常 import 本地沙箱错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

class 本地沙箱配置(BaseModel):
    '本地沙箱的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    运行器命令:tuple[str,...]=Field((),alias='runnerCommand',description='覆盖运行器的命令行')
    运行器失败签名:tuple[str,...]=Field((),alias='runnerFailureSignatures',description='判运行器失败的输出签名')
    探测超时毫秒:int=Field(5000,alias='probeTimeoutMs',gt=0,description='探测运行器可用的超时')

    @model_validator(mode='after')
    def 核对运行器(自身)->本地沙箱配置:
        '运行器与失败签名必须成对给出，签名只能是单行'
        if len(自身.运行器命令)==0 and len(自身.运行器失败签名)>0:
            raise ValueError('runnerFailureSignatures 需要 runnerCommand')
        if len(自身.运行器命令)>0 and len(自身.运行器失败签名)==0:
            raise ValueError('runnerCommand 需要至少一条 runnerFailureSignatures')
        for 签名 in 自身.运行器失败签名:
            if len(签名.strip())==0 or re.search(r'[\r\n]',签名) is not None:
                raise ValueError('runnerFailureSignatures 的每一项都必须是非空的单行字符串')
        return 自身
平台链={
    'linux':('bwrap','landlock'),
    'darwin':('seatbelt',),
    'win32':('windows-acl',),
}
静态强制={
    'bwrap':'full',
    'landlock':'full',
    'seatbelt':'full',
    'windows-acl':'partial',
}
拒绝签名={
    'bwrap':('read-only file system',),
    'landlock':('permission denied',),
    'seatbelt':('operation not permitted',),
    'windows-acl':('access is denied','access to the path','permission denied','operation not permitted'),
    'runnerCommand':('read-only file system','permission denied'),
}
windowsAcl运行器失败退出=127
运行器失败规则表={
    'bwrap':({'fatalSignatures':('bwrap: ',)},),
    'landlock':({
        'allowedExitCodes':(启动器失败退出,),
        'fatalSignatures':(启动器二进制名+': ',),
        'informationalLines':(启动器二进制名+': partial enforcement (older Landlock ABI)',),
    },),
    'seatbelt':({'fatalSignatures':('sandbox-exec: ',)},),
    'windows-acl':({'allowedExitCodes':(windowsAcl运行器失败退出,),'fatalSignatures':('windows-acl-run: ',)},),
}

@dataclass(frozen=True)
class 运行器选择:
    '平台链选出的一档'
    运行器:str
    强制:str

@dataclass(frozen=True)
class 临时能力:
    '一个会话在某工作区上的私有临时目录，以及可撤销的写入授权'
    目录:str
    写入身份:str
    授权:object

class 本地沙盒探测工具:
    '本地沙箱后端的探测、平台归一与访问控制装载'

    @staticmethod
    def 探测进程(参数表:list,超时毫秒:int)->bool:
        '在超时内跑一条探测命令。缺失、超时或非零退出都是这档不可用'
        try:
            探测=subprocess.run(
                参数表,
                timeout=(超时毫秒/1000.0),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except (FileNotFoundError,PermissionError,subprocess.TimeoutExpired,OSError):
            return False
        return 探测.returncode==0

    @staticmethod
    def 规范平台(平台:str)->str:
        '把宿主平台名收到平台链的键。linux 族收成 linux，其余原样'
        if 平台.startswith('linux'):
            return 'linux'
        return 平台

    @staticmethod
    def 载入访问控制()->tuple:
        '只有 windows-acl 档才装载访问控制。其它平台的隔离不碰 Win32'
        from ..沙盒_windows访问控制 import (
            ACL写入授权,
            路径边界工具,
            写入SID工具,
            聚合错误,
        )
        return ACL写入授权,路径边界工具,写入SID工具,聚合错误

class 本地沙箱提供方(沙箱提供方):
    '链裁决与 windows-acl 授权在生命周期内各算一次'
    Config=本地沙箱配置
    def __init__(自身,上下文:上下文,配置:本地沙箱配置):
        '记下覆盖运行器与探测超时，并在拆除时撤销临时 ACL 授权'
        super().__init__(上下文)
        自身.运行器命令=配置.运行器命令 if len(配置.运行器命令)>0 else None
        自身.运行器失败签名=配置.运行器失败签名
        自身.探测超时毫秒=配置.探测超时毫秒
        自身.已裁决=False
        自身.运行器选择=None
        自身.工作区授权表={}
        自身.临时能力表={}
        自身.内部钩子={}
        def 挂拆()->可调用:
            '返回撤销 ACL 授权的拆除器'
            def 拆除():
                '提供方拆除时撤销临时 ACE'
                自身.撤销ACL授权()
            return 拆除
        上下文.副作用(挂拆,'sandbox-local acl grant cleanup')

    def 隔离(自身,参数表:list,政策:沙箱政策,信号:object=None)->隔离结果:
        '按政策把 argv 包进所选运行器。已配置 runnerCommand 时用它，不再探测'
        政策=沙箱政策(政策.模式,沙盒根工具.规范路径(政策.工作区根),政策.附加可写根,政策.会话号)
        if 自身.运行器命令 is not None:
            return 隔离结果(
                tuple([*自身.运行器命令,*本地沙盒配置工具.bwrap配置参数(政策),'--',*参数表]),
                'full',
                tuple(拒绝签名['runnerCommand']),
                (运行器失败规则(自身.运行器失败签名),),
            )
        选定=自身.选择运行器(政策.模式)
        运行器参数表=自身.运行器参数表(选定.运行器,政策)
        规则列表=[]
        for 规则 in 运行器失败规则表[选定.运行器]:
            允许=tuple(规则['allowedExitCodes']) if 'allowedExitCodes' in 规则 else None
            说明=tuple(规则['informationalLines']) if 'informationalLines' in 规则 else None
            规则列表.append(运行器失败规则(tuple(规则['fatalSignatures']),允许,说明))
        return 隔离结果(
            tuple([*运行器参数表,'--',*参数表]),
            选定.强制,
            tuple(拒绝签名[选定.运行器]),
            tuple(规则列表),
        )

    def 运行器参数表(自身,运行器:str,政策:沙箱政策)->list:
        '所选档的运行器调用，对应一份政策'
        if 运行器=='bwrap':
            return ['bwrap',*本地沙盒配置工具.bwrap配置参数(政策)]
        if 运行器=='landlock':
            读写=['/dev/null']
            if 政策.模式=='workspace-write':
                读写.extend(['/tmp',*沙盒根工具.工作区可写根(政策)])
            授权=landlock文件系统授权(['/'],读写)
            参数=[]
            只读路径列表=[] if 授权.只读 is None else 授权.只读
            读写路径列表=[] if 授权.读写 is None else 授权.读写
            for 根 in 只读路径列表:
                参数.extend(['--ro',根])
            for 根 in 读写路径列表:
                参数.extend(['--rw',根])
            return [自身.landlock启动器(),*参数]
        if 运行器=='seatbelt':
            return [自身.seatbelt可执行(),*本地沙盒配置工具.seatbelt配置参数(政策)]
        if 运行器=='windows-acl':
            return 自身.访问控制运行器参数表(政策)
        raise ValueError('未知的运行器：'+repr(运行器))

    def 访问控制运行器参数表(自身,政策:沙箱政策)->list:
        'workspace-write 不接受显式附加目录。有会话时授权在生命周期内物化一次'
        附加=政策.附加可写根
        if 政策.模式=='workspace-write' and 附加 is not None and len(附加)>0:
            raise 沙箱不支持政策错误('Windows ACL 限制不支持额外的可写目录；请去掉这些授权或换一个受支持的宿主')
        会话号=政策.会话号
        if 会话号 is None or 政策.模式=='read-only':
            return [
                *自身.访问控制运行器调用(),
                '--workspace',政策.工作区根,
                '--temp',tempfile.gettempdir(),
                '--mode',政策.模式,
            ]
        _,_,写入SID工具,_=本地沙盒探测工具.载入访问控制()
        临时=自身.物化ACL授权(会话号,政策.工作区根)
        return [
            *自身.访问控制运行器调用(),
            '--workspace',政策.工作区根,
            '--temp',临时.目录,
            '--mode',政策.模式,
            '--write-sid',写入SID工具.工作区写入SID(政策.工作区根),
            '--temp-write-sid',临时.写入身份,
        ]

    def 物化ACL授权(自身,会话号:object,工作区根:str)->临时能力:
        """在提供方生命周期内物化一份 workspace-write 政策的 ACE 一次。
        半物化的临时授权在错误传播之前撤销
        """
        #工作区 ACE 还没有就创建，半成品失败先拆掉
        ACL写入授权,路径边界工具,写入SID工具,聚合错误=本地沙盒探测工具.载入访问控制()
        路径边界工具.断言临时根在工作区外(工作区根,tempfile.gettempdir())
        写入SID=写入SID工具.工作区写入SID(工作区根)
        if 工作区根 not in 自身.工作区授权表:
            授权=ACL写入授权.创建(写入SID)
            try:
                授权.添加(工作区根,True)
            except BaseException as 错误:
                try:
                    授权.拆除()
                except BaseException as 清理错误:
                    raise 聚合错误([错误,清理错误],'sandbox-local：windows-acl 工作区授权失败，且其清理也失败')
                raise 错误
            自身.工作区授权表[工作区根]=授权
        #同一会话和工作区已有临时能力则直接复用
        能力键=紧凑json编码([str(会话号),工作区根])
        现有能力=自身.临时能力表.get(能力键)
        if 现有能力 is not None:
            return 现有能力
        #建私有临时目录并授权，失败则撤掉半成品
        临时目录=tempfile.mkdtemp(prefix='dsh-',dir=tempfile.gettempdir())
        临时SID=写入SID工具.临时写入SID(临时目录)
        授权=None
        try:
            授权=ACL写入授权.创建(临时SID)
            授权.添加(临时目录)
        except BaseException as 错误:
            清理失败=[]
            if 授权 is not None:
                try:
                    授权.拆除()
                except BaseException as 清理错误:
                    清理失败.append(清理错误)
            try:
                自身.删除临时目录(临时目录)
            except BaseException as 清理错误:
                清理失败.append(清理错误)
            if len(清理失败)>0:
                raise 聚合错误([错误,*清理失败],'sandbox-local：windows-acl 临时授权物化失败，且其清理也失败')
            raise 错误
        能力=临时能力(临时目录,临时SID,授权)
        自身.临时能力表[能力键]=能力
        return 能力

    def 撤销ACL授权(自身):
        '拆除可撤销授权并删除私有临时目录。清理失败只记日志，常驻工作区 ACE 留下'
        if len(自身.工作区授权表)==0 and len(自身.临时能力表)==0:
            return
        失败列表=[]
        授权列表=[*自身.工作区授权表.values(),*[能力.授权 for 能力 in 自身.临时能力表.values()]]
        for 授权 in 授权列表:
            try:
                授权.拆除()
            except BaseException as 错误:
                失败列表.append(错误)
        for 能力 in 自身.临时能力表.values():
            try:
                自身.删除临时目录(能力.目录)
            except BaseException as 错误:
                失败列表.append(错误)
        自身.工作区授权表.clear()
        自身.临时能力表.clear()
        if len(失败列表)>0:
            自身.ctx.日志.警告(f'sandbox-local：windows-acl 授权清理完成，另有 {len(失败列表)} 次失败')
            for 错误 in 失败列表:
                自身.ctx.日志.警告(错误)

    def 删除临时目录(自身,目录:str):
        '删除一个提供方拥有的私有临时目录。测试可经内部钩子替换'
        钩子删除=自身.内部钩子['rmTempDir'] if 'rmTempDir' in 自身.内部钩子 else None
        if 钩子删除 is not None:
            钩子删除(目录)
            return
        shutil.rmtree(目录,ignore_errors=False)

    def 选择运行器(自身,模式:str)->运行器选择:
        '为提供方生命周期解析一次哪个运行器隔离命令。没有可用档则失败即关闭'
        if not 自身.已裁决:
            自身.运行器选择=自身.链裁决()
            自身.已裁决=True
        if 自身.运行器选择 is None:
            raise 沙箱不可用错误(模式)
        return 自身.运行器选择

    def 链裁决(自身)->运行器选择|None:
        '走本平台的链。唯一候选不探测，多个按顺序探测，没有则空'
        钩子链=自身.内部钩子['chain'] if 'chain' in 自身.内部钩子 else None
        if 钩子链 is not None:
            链=list(钩子链)
        else:
            平台=自身.内部钩子['platform'] if 'platform' in 自身.内部钩子 else None
            if 平台 is None:
                平台=本地沙盒探测工具.规范平台(sys.platform)
            else:
                平台=本地沙盒探测工具.规范平台(平台)
            链=list(平台链[平台] if 平台 in 平台链 else ())
        if len(链)==0:
            return None
        if len(链)==1:
            第一=链[0]
            return 运行器选择(第一,静态强制[第一])
        for 运行器 in 链:
            强制=自身.探测运行器(运行器)
            if 强制!='unusable':
                return 运行器选择(运行器,强制)
        return None

    def 探测运行器(自身,运行器:str)->str:
        '一档的功能探测。链上每个候选至多走一次'
        if 运行器=='bwrap':
            if 'probeBwrap' in 自身.内部钩子:
                return 'full' if 自身.内部钩子['probeBwrap']() else 'unusable'
            参数表=['bwrap',*本地沙盒配置工具.bwrap配置参数(沙箱政策('read-only','/')),'--','true']
            return 'full' if 本地沙盒探测工具.探测进程(参数表,自身.探测超时毫秒) else 'unusable'
        if 运行器=='landlock':
            if 'probeLandlock' in 自身.内部钩子:
                return 自身.内部钩子['probeLandlock'](自身.landlock启动器())
            启动器=自身.landlock启动器()
            超时毫秒=自身.探测超时毫秒
            try:
                结果=subprocess.run(
                    [启动器,'--probe'],
                    timeout=(超时毫秒/1000.0) if 超时毫秒 else None,
                    capture_output=True,
                    text=True,
                    stdin=subprocess.DEVNULL,
                )
            except (FileNotFoundError,PermissionError,subprocess.TimeoutExpired,OSError):
                return 'unusable'
            if 结果.returncode!=0:
                return 'unusable'
            输出=结果.stdout if 结果.stdout is not None else ''
            if 部分强制报告.search(输出):
                return 'partial'
            return 'full'
        if 运行器=='seatbelt':
            if 'probeSeatbelt' in 自身.内部钩子:
                return 'full' if 自身.内部钩子['probeSeatbelt'](自身.seatbelt可执行()) else 'unusable'
            参数表=[自身.seatbelt可执行(),*本地沙盒配置工具.seatbelt配置参数(沙箱政策('read-only','/')),'--','true']
            return 'full' if 本地沙盒探测工具.探测进程(参数表,自身.探测超时毫秒) else 'unusable'
        if 运行器=='windows-acl':
            if 'probeWindowsAcl' in 自身.内部钩子:
                return 'partial' if 自身.内部钩子['probeWindowsAcl']() else 'unusable'
            运行器调用=自身.访问控制运行器调用()
            if len(运行器调用)==0:
                return 'unusable'
            参数表=[*运行器调用,'--workspace',tempfile.gettempdir(),'--temp',tempfile.gettempdir(),'--mode','read-only','--','cmd','/c','exit','0']
            return 'partial' if 本地沙盒探测工具.探测进程(参数表,自身.探测超时毫秒) else 'unusable'
        raise ValueError('未知的运行器：'+repr(运行器))

    def landlock启动器(自身)->str:
        '要探测并 exec 的 Landlock 启动器。测试钩子盖过已解析的路径'
        if 'landlockLauncher' in 自身.内部钩子:
            return 自身.内部钩子['landlockLauncher']
        return Landlock入口工具.启动器路径()

    def seatbelt可执行(自身)->str:
        '要探测并 exec 的 sandbox-exec。测试钩子盖过系统名'
        if 'seatbeltExec' in 自身.内部钩子:
            return 自身.内部钩子['seatbeltExec']
        return 'sandbox-exec'

    def 访问控制运行器调用(自身)->list:
        'windows-acl 运行器 argv 前缀。以模块方式启动，运行器的包内相对导入才能成立'
        if 'windowsAclRunnerArgs' in 自身.内部钩子:
            return list(自身.内部钩子['windowsAclRunnerArgs'])
        if 'windowsAclRunnerEntry' in 自身.内部钩子:
            return [sys.executable,自身.内部钩子['windowsAclRunnerEntry']]
        #运行器是包内模块，按脚本路径执行时 __package__ 为空，相对导入会直接失败
        运行器模块=__package__.rsplit('.',1)[0]+'.沙盒_windows访问控制.运行器'
        return [sys.executable,'-m',运行器模块]

__all__=['本地沙箱配置','本地沙箱提供方','本地沙箱错误']
default=本地沙箱提供方
