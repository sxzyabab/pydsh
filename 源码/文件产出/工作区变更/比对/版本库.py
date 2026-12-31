'经子进程能力做 git 工作树快照、树差异与忽略检查'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,shutil,tempfile
lazy from dataclasses import dataclass
lazy from ..异常 import 版本库错误
lazy from ....子进程.子进程 import 启动规格,三路输入输出,收集模式,标准输入批,进程环境
if 仅类型检查:
    from ....子进程.子进程 import 子进程运行时
__all__=[
    '版本库运行器','版本库限额','版本库工具','版本库运行选项','树团块信息',
]

终止宽限毫秒=2000
标准误尾字节=16*1024#诊断用stderr尾

@dataclass(frozen=True)
class 版本库限额:
    '每条 git 命令的墙钟与标准输出上限'
    超时毫秒:int
    输出最大字节:int

@dataclass(frozen=True)
class 版本库运行选项:
    '一次 git 调用的工作目录；环境、标准输入、输出上限可缺'
    工作目录:str
    环境:dict=None
    标准输入:str=None
    最大字节:int=None

@dataclass(frozen=True)
class 版本库运行结果:
    '一条 git 命令结束后的退出码与有界输出'
    退出码:object
    标准输出:str
    标准错误:str
    已截断:bool

@dataclass(frozen=True)
class 版本库工作区:
    '包围工作目录的仓库，以及只给快照写对象的私有目录'
    仓库根:str
    git目录:str
    草稿:str
    环境:dict
    排除表:list

@dataclass(frozen=True)
class 树团块信息:
    '快照树在某路径上的 blob'
    对象号:str
    大小:int

class 版本库工具:
    'git 命令结果校验与工作树快照'

    @staticmethod
    def 须成功(结果:版本库运行结果,说明:str)->版本库运行结果:
        '非零退出则带 stderr 抛错；否则原样返回'
        if 结果.退出码!=0:
            raise 版本库错误(f'{说明}失败：{结果.标准错误.strip()}')
        return 结果

    @staticmethod
    def 快照树(git:版本库运行器,工作区:版本库工作区)->str:
        '经私有 index 把工作树（含未跟踪、不含忽略）写成 tree；仓库自身不变'
        草稿=tempfile.mkdtemp(prefix='index-',dir=工作区.草稿)
        try:
            索引=os.path.join(草稿,'index')
            try:
                shutil.copyfile(os.path.join(工作区.git目录,'index'),索引)
            except OSError as 错误:#可能尚无index
                if not (isinstance(错误,FileNotFoundError) or (isinstance(错误,OSError) and 错误.errno==2)):
                    raise 错误
            环境=dict(工作区.环境)
            环境['GIT_INDEX_FILE']=索引
            路径规格=[] if len(工作区.排除表)==0 else ['--','.']+[(':(exclude)'+路径) for 路径 in 工作区.排除表]
            加入结果=git.运行(['add','--all','--ignore-errors']+路径规格,版本库运行选项(工作区.仓库根,环境))
            if 加入结果.退出码!=1:#非跳过不可读
                版本库工具.须成功(加入结果,'git add')
            return 版本库工具.须成功(git.运行(['write-tree'],版本库运行选项(工作区.仓库根,环境)),'git write-tree').标准输出.strip()
        finally:
            shutil.rmtree(草稿,ignore_errors=True)

class 版本库运行器:
    '对已解析 git 可执行文件跑命令：净化环境、超时、有界输出'
    def __init__(自身,子进程:子进程运行时,可执行:str,限额:版本库限额):
        自身.子进程=子进程
        自身.可执行=可执行
        自身.限额=限额

    def 运行(自身,参数表:list,选项:版本库运行选项)->版本库运行结果:
        '同步跑 `git <参数表>` 至结束；超时或无法派生时抛错'
        #先叠净化环境，再按这次调用封住输出
        环境={'GIT_CONFIG_COUNT':'0','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0'}#净化基，不靠英文诊断
        if 选项.环境 is not None:
            环境.update(选项.环境)
        标准入='ignore'
        if 选项.标准输入 is not None:
            标准入=标准输入批(选项.标准输入)
        最大字节=自身.限额.输出最大字节 if 选项.最大字节 is None else 选项.最大字节

        #在限额墙钟内等进程结束，派生失败原样抛出
        句柄=自身.子进程.启动(启动规格(
            tuple([自身.可执行]+list(参数表)),
            选项.工作目录,
            三路输入输出(标准入,收集模式(最大字节),收集模式(标准误尾字节)),
            终止宽限毫秒,
            进程环境.从原始(环境),
        ))
        if not 句柄.完成.wait(自身.限额.超时毫秒/1000.0):
            raise 版本库错误(f'git {" ".join(参数表)} 超过 {自身.限额.超时毫秒} 毫秒')
        结局=句柄.退出事实[0]
        收集=句柄.收集
        if 收集 is not None and 收集.标准输出 is not None:
            读出=收集.标准输出.自偏移读取(0)
            标准出文本=读出.文本
            截断=读出.有损
        else:
            标准出文本=''
            截断=False
        if 收集 is not None and 收集.标准错误 is not None:
            标准误文本=收集.标准错误.自偏移读取(0).文本
        else:
            标准误文本=''
        return 版本库运行结果(结局.退出码,标准出文本,标准误文本,截断)
