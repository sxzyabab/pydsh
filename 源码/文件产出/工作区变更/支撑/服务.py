'工作区变更的插件装配：限额校验、服务挂载与事件接线'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import os,sys,tempfile
from ....依赖.schemastery import 数字字段
from ..记录.记录器 import 轮次记录器,记录环境
from ..比对.版本库 import 版本库运行器,版本库限额
from ..异常 import 工作区变更错误
from .类型 import 工作区变更配置
from ....子进程.子进程 import 启动规格,三路输入输出,收集模式
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话,会话事件
    from ....内核.工具 import 工具执行
    from ....文件系统.文件系统 import 文件系统目标
    from .类型 import 工作区变更摘要,文本差异,拒绝差异

__all__=[
    '工作区变更插件','配置','工作区变更服务',
]

配置={
    'timeoutMs':数字字段(默认值=3000),
    'outputMaxBytes':数字字段(默认值=8*1024*1024),
    'maxFiles':数字字段(默认值=500),
    'maxFileBytes':数字字段(默认值=2*1024*1024),
    'diffTimeoutMs':数字字段(默认值=100),
}

def 可记录(会话:会话)->str|None:
    '子代理或委托会话不记录。顶层会话返回工作目录，没有则为空'
    会话头=会话.header
    来源=会话头['origin'] if 'origin' in 会话头 else None
    委托=会话头['delegationDepth'] if 'delegationDepth' in 会话头 else 0
    if 委托 is None:
        委托=0
    if 来源=='subagent' or 委托>0:
        return None
    return 会话头['cwd'] if 'cwd' in 会话头 else None

def 解析git(上下文:上下文)->str|None:
    '解析 git。macOS 上未选定开发者工具时，/usr/bin/git 只是桩，视为不可用'
    try:
        可执行=上下文.subprocess.解析可执行文件('git',None)
    except Exception:
        return None
    if sys.platform!='darwin' or 可执行!='/usr/bin/git':
        return 可执行
    句柄=上下文.subprocess.启动(启动规格(
        ('/usr/bin/xcode-select','-p'),
        os.path.expanduser('~'),
        三路输入输出('ignore',收集模式(4096),收集模式(4096)),
        1000,
    ))
    try:
        句柄.完成.wait()
        结局=句柄.退出事实[0]
    except Exception:
        return None
    return 可执行 if 结局.退出码==0 else None

class 工作区变更插件:
    '校验限额，挂上服务，并把会话与文件事件交给它'
    依赖=['subprocess','fs']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        for 字段,值 in (
                ('timeoutMs',配置值['timeoutMs']),
                ('outputMaxBytes',配置值['outputMaxBytes']),
                ('maxFiles',配置值['maxFiles']),
                ('maxFileBytes',配置值['maxFileBytes']),
                ('diffTimeoutMs',配置值['diffTimeoutMs']),
            ):
            if isinstance(值,bool) or not isinstance(值,int) or 值<1:
                raise 工作区变更错误(f'工作区变更要求 {字段} 是正整数')
        服务=工作区变更服务(上下文,工作区变更配置(
            配置值['timeoutMs'],配置值['outputMaxBytes'],配置值['maxFiles'],
            配置值['maxFileBytes'],配置值['diffTimeoutMs']))
        def 登记拆除()->可调用:
            return 服务.拆除
        上下文.副作用(登记拆除,'workspace-changes')
        上下文.提供服务('workspaceChanges',服务)
        上下文.监听('session/event',服务.会话事件)
        def 接到拆除(派发对象:object,会话:会话):
            '载体在第一参，遗忘用载荷里的会话'
            服务.遗忘(会话)
        上下文.监听('session/disposed',接到拆除)
        上下文.监听('agent/turn-stopping',服务.轮次将停)
        上下文.监听('fs/write-intent',服务.写意图,{'前置':True})
        上下文.监听('fs/edit-intent',服务.编辑意图,{'前置':True})
        上下文.监听('fs/delete-intent',服务.删除意图,{'前置':True})
        上下文.监听('tools/pre-execute',服务.工具前执行)

default=工作区变更插件


class 工作区变更服务:
    '持有每会话记录器，并回答摘要与对比。监听只把事件交到这里'
    def __init__(自身,上下文:上下文,配置值:工作区变更配置):
        自身.上下文=上下文
        自身.配置值=配置值
        自身.记录器表={}
        自身.按号表={}
        自身.运行器=None
        自身.已解析=False
        自身.变更表={}

    def 摘要(自身,会话号:str,序号:int)->工作区变更摘要|None:
        '按会话号与事件序号取已宣告的摘要'
        记录器=自身.按号表[会话号] if 会话号 in 自身.按号表 else None
        return None if 记录器 is None else 记录器.摘要(序号)

    def 差异(自身,会话号:str,序号:int,下标:int)->文本差异|拒绝差异|None:
        '按需对比摘要里列出的文件'
        记录器=自身.按号表[会话号] if 会话号 in 自身.按号表 else None
        return None if 记录器 is None else 记录器.差异(序号,下标)

    def 拆除(自身):
        '释放全部记录器。正在写的记录做完再删临时目录'
        for 会话 in list(自身.记录器表):
            自身.遗忘(会话)

    def 遗忘(自身,会话:会话):
        '摘掉一个会话的记录器'
        记录器=自身.记录器表.pop(会话,None)
        if 会话.id in 自身.按号表:
            del 自身.按号表[会话.id]
        if 记录器 is not None:
            记录器.释放()

    def 获取版本库运行器(自身)->版本库运行器|None:
        '第一次需要时解析 git。解析失败后不再重试'
        if not 自身.已解析:
            自身.已解析=True
            可执行=解析git(自身.上下文)
            if 可执行 is None:
                自身.上下文.日志.信息('工作区变更：git 不可用，只汇总文件工具编辑')
                自身.运行器=None
            else:
                自身.运行器=版本库运行器(自身.上下文.subprocess,可执行,版本库限额(
                    自身.配置值.超时毫秒,自身.配置值.输出最大字节))
        return 自身.运行器

    def 记录器自(自身,会话:会话,工作目录:str)->轮次记录器:
        '取得该会话的记录器，没有则创建'
        if 会话 in 自身.记录器表:
            return 自身.记录器表[会话]
        目录服务=自身.上下文.获取服务('workingDirectory',False)
        if 目录服务 is not None:
            工作目录=目录服务.取当前目录(会话)
        记录器=轮次记录器(会话,工作目录,记录环境(
            自身.获取版本库运行器(),tempfile.gettempdir(),自身.配置值.最大文件数,
            自身.配置值.最大文件字节,自身.配置值.差异超时毫秒,自身.上下文.日志.警告))
        自身.记录器表[会话]=记录器
        自身.按号表[会话.id]=记录器
        return 记录器

    def 会话事件(自身,派发对象:object,会话:会话,事件:会话事件):
        '开轮拍基线，工具结果记序号，关轮收口'
        if 事件.类型=='turn/start':
            工作目录=可记录(会话)
            if 工作目录 is not None:
                自身.记录器自(会话,工作目录).开始(事件.数据['turn'])
            return
        if 会话 not in 自身.记录器表:
            return
        if 事件.类型=='working-directory/change':
            自身.记录器表[会话].移到(事件.数据['cwd'])
        elif 事件.类型=='tool/result':
            自身.记录器表[会话].观察(事件)
        elif 事件.类型=='turn/end':
            自身.记录器表[会话].结束(事件.数据['turn'])

    def 轮次将停(自身,派发对象:object,载荷:dict):
        '轮次提交前把本轮记录写完'
        会话=载荷['agent'].session
        if 会话 in 自身.记录器表:
            自身.记录器表[会话].停止中(载荷['turn'])

    def 捕获目标(自身,目标:文件系统目标,执行者:工具执行|None):
        '写入前按本次执行找到记录器，抓住当时的文件内容'
        if 执行者 is None:
            return
        if id(执行者) not in 自身.变更表:
            return
        记录器=自身.变更表[id(执行者)]
        记录器.捕获(自身.上下文.fs.进程路径(目标))
        记录器.已结算()

    def 写意图(自身,目标:文件系统目标,执行者:工具执行|None,下一步:可调用)->object:
        '先让后面的监听决定意图，再捕获'
        意图=下一步()
        自身.捕获目标(目标,执行者)
        return 意图

    def 编辑意图(自身,目标:文件系统目标,执行者:工具执行|None,下一步:可调用)->object:
        '先让后面的监听决定意图，再捕获'
        意图=下一步()
        自身.捕获目标(目标,执行者)
        return 意图

    def 删除意图(自身,目标:文件系统目标,执行者:工具执行|None,下一步:可调用)->object:
        '先让后面的监听决定意图，再捕获'
        意图=下一步()
        自身.捕获目标(目标,执行者)
        return 意图

    def 工具前执行(自身,派发对象:object,执行:工具执行,下一步:可调用)->object:
        '工具执行期间，把这次执行和该会话的记录器对上'
        智能体=执行.智能体
        会话=智能体.session if 智能体 is not None else None
        记录器=自身.记录器表[会话] if 会话 is not None and 会话 in 自身.记录器表 else None
        if 记录器 is not None:
            自身.变更表[id(执行)]=记录器
            记录器.已结算()
        try:
            return 下一步()
        finally:
            自身.变更表.pop(id(执行),None)
