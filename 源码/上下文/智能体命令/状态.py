'会话里模型看得见的工作区指令状态，以及把它跟磁盘上的文件对齐。基线组装、收件箱同步与步骤触及暂存也在这里'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import math,weakref
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...模型后端.llm import 消息工具
lazy from .摘要 import 指令摘要工具
lazy from .异常 import 智能体命令错误
lazy from .文件 import 指令发现工具,文件探测工具,位置存在,位置确认没有,位置暂时读不到,指令读取工具
lazy from .渲染 import (
    指令位置工具,
    变更记录,
    变更包裹,
    变更渲染,
    指令文件,
    用户全局目录列表,
    用户全局文件,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话
    from ...内核.工具 import 工具执行
    from .配置 import 运行时配置记录

指令来源='agent-instructions'#来源记录与加载器诊断共用的 kind
文件触及工具名=('read','write','edit')


@数据类(frozen=True)
class 基线准备记录:
    '上一轮基线的身份和预算排除掉的位置'
    身份:str
    排除作用域:frozenset

    @classmethod
    def 构造(类,身份:str,排除集:object)->基线准备记录:
        '排除集在记录里定型成不可变集合'
        return 类(身份,frozenset(排除集))


@数据类(frozen=True)
class 文件触及:
    '一次工具成功后要投影的路径。智能体只留弱引用，避免经会话内部数据把会话钉住'
    智能体引用:object
    路径:str

    @staticmethod
    def 从执行(执行:工具执行)->文件触及|None:
        '不是读写改或参数非法则为空'
        if 执行.工具名 not in 文件触及工具名:
            return None
        参数=执行.参数
        if not isinstance(参数,dict):
            return None
        if 'file_path' not in 参数:
            return None
        路径=参数['file_path']
        if not isinstance(路径,str):
            return None
        路径=路径.strip()
        if len(路径)==0:
            return None
        return 文件触及(weakref.ref(执行.智能体),路径)


@数据类(frozen=True)
class 版本快照:
    '一个位置记下的路径、版本号和两份指纹'
    位置:str
    路径:str
    版本:object
    摘要:str
    去空白摘要:str


@数据类(frozen=True)
class 变更与版本:
    '启动那批文件的变更与版本。两者用同一位置键对齐'
    变更:tuple
    版本:tuple

    @classmethod
    def 生成(类,文件列表:tuple)->变更与版本:
        '变更给模型看，版本给下次比对用'
        变更列表=[]
        版本列表=[]
        for 文件 in 文件列表:
            内容指纹=指令摘要工具.精确(文件.内容)
            这一条变更=变更记录('set',指令位置工具.从展示路径取键(文件.展示路径),文件.展示路径,内容指纹)
            变更列表.append(这一条变更)
            if 文件.版本 is not None:
                版本列表.append(版本快照(
                    这一条变更.位置,
                    文件.展示路径,
                    文件.版本,
                    内容指纹,
                    指令摘要工具.去空白(文件.内容),
                ))
        return 类(tuple(变更列表),tuple(版本列表))

    def 位置列表(自身)->tuple:
        '这批变更覆盖的位置键'
        return tuple(条目.位置 for 条目 in 自身.变更)


class 会话版本缓存:
    '每个会话一张指令版本表，键是位置键。表本身挂在会话内部数据上，空了就清掉'
    存储键='智能体命令.指令版本'

    def __init__(自身,会话:会话):
        '绑定一个会话，表按需建在会话内部数据上'
        自身.会话=会话

    def 取(自身,位置:str)->版本快照|None:
        '没有表或没有这个位置时为空'
        表=获取内部数据(自身.会话,自身.存储键,None)
        if 表 is None:
            return None
        return 表.get(位置)

    def 存(自身,位置:str,快照:版本快照):
        '写入一个位置；表不存在时新建'
        表=获取内部数据(自身.会话,自身.存储键,None)
        if 表 is None:
            表={}
            设置内部数据(自身.会话,自身.存储键,表)
        表[位置]=快照

    def 删(自身,位置:str):
        '去掉一个位置；表空了就连表一起清掉'
        表=获取内部数据(自身.会话,自身.存储键,None)
        if 表 is None:
            return
        表.pop(位置,None)
        if len(表)==0:
            设置内部数据(自身.会话,自身.存储键,None)

    def 记下(自身,位置列表:list)->tuple:
        '记下这些位置当前的快照，供整组失败时回退'
        return tuple((位置,自身.取(位置)) for 位置 in 位置列表)

    def 还原(自身,快照:tuple):
        '按记下的快照逐个恢复'
        for 位置,旧快照 in 快照:
            if 旧快照 is None:
                自身.删(位置)
            else:
                自身.存(位置,旧快照)


class 步骤触及暂存:
    '打开步骤里暂存的文件触及，step/end 时一次性放出去'
    存储键='智能体命令.步骤触及'

    def __init__(自身,会话:会话):
        '绑定一个会话，暂存表按需建在会话内部数据上'
        自身.会话=会话

    def 存入(自身,触及:文件触及):
        '记下一个触及'
        待存=获取内部数据(自身.会话,自身.存储键,None)
        if 待存 is None:
            待存=[]
            设置内部数据(自身.会话,自身.存储键,待存)
        待存.append(触及)

    def 取出全部(自身)->tuple:
        '交出全部暂存并清空'
        待存=获取内部数据(自身.会话,自身.存储键,None)
        if 待存 is None:
            return ()
        设置内部数据(自身.会话,自身.存储键,None)
        return tuple(待存)

    def 清空(自身):
        '会话拆除时丢掉暂存'
        设置内部数据(自身.会话,自身.存储键,None)


@数据类(frozen=True)
class 版本更新:
    '一条准备写回缓存的变更。状态为空表示删掉这个位置'
    变更:变更记录
    状态:object=None


@数据类(frozen=True)
class 磁盘对齐:
    '要进入上下文的用户消息，以及应当写回的版本'
    上下文消息:dict
    待写版本:tuple

    def 写回(自身,会话:会话):
        '只写元数据，不保留指令正文'
        版本缓存=会话版本缓存(会话)
        for 版本条目 in 自身.待写版本:
            if 版本条目.状态 is None:
                版本缓存.删(版本条目.变更.位置)
            else:
                版本缓存.存(版本条目.变更.位置,版本条目.状态)


@数据类(frozen=True)
class 调和选项:
    '一轮磁盘对齐要看的目录、消息和排除集'
    工作目录:str
    权威消息:tuple
    范围消息:tuple
    纳入基线作用域:bool
    触及路径:tuple
    项目根:object
    排除基线作用域:object=None


class 指令消息工具:
    '工作区指令那条用户消息：构造来源记录，以及从来源记录读回变更'
    @staticmethod
    def 构造变更(指令文本:str,变更清单:tuple)->dict:
        '模型看到这条消息，就知道哪些指令文件变了'
        return 消息工具.创建用户消息({
            'content':[{'type':'text','text':指令文本}],
            'source':{'kind':指令来源,'form':'instructions','changes':[项.转字典() for 项 in 变更清单]},
        })

    @staticmethod
    def 构造基线(指令文本:str)->dict:
        '基线不带变更清单，只是告诉模型现在有哪些指令'
        return 消息工具.创建用户消息({
            'content':[{'type':'text','text':指令文本}],
            'source':{'kind':指令来源,'form':'instructions','changes':[]},
        })

    @staticmethod
    def 是工作区指令(来源:object)->bool:
        '来源带 kind 与 changes 数组才算'
        if 来源 is None:
            return False
        return 来源['kind']==指令来源 and 'changes' in 来源 and isinstance(来源['changes'],list)

    @staticmethod
    def 是工作区上下文(消息:dict)->bool:
        '来源判别标签'
        return 指令消息工具.是工作区指令(消息['source'] if 'source' in 消息 else None)

    @staticmethod
    def 同上下文载荷(第一条载荷:dict,第二条载荷:dict)->bool:
        '内容与来源深相等'
        第一条内容=第一条载荷['content'] if 'content' in 第一条载荷 else None
        第二条内容=第二条载荷['content'] if 'content' in 第二条载荷 else None
        第一条来源=第一条载荷['source'] if 'source' in 第一条载荷 else None
        第二条来源=第二条载荷['source'] if 'source' in 第二条载荷 else None
        return 第一条内容==第二条内容 and 第一条来源==第二条来源

    @staticmethod
    def 可见基线来源(智能体:object,权威消息列表:object)->dict|None:
        '最新可见基线，没有则为 None'
        for 消息 in reversed(list(权威消息列表)):
            来源=消息['source'] if 'source' in 消息 else None
            if isinstance(来源,dict) and 来源['kind']==指令来源 and 'baseline' in 来源 and 来源['baseline'] is True:
                return 来源
        for 序号 in reversed(list(智能体.session.surface.nodes)):
            事件=智能体.session.events[序号]
            数据=事件.数据
            来源=数据['source'] if 'source' in 数据 else None
            if 事件.类型=='user/message' and isinstance(来源,dict) and 来源['kind']==指令来源 and 'baseline' in 来源 and 来源['baseline'] is True:
                return 来源
        return None

    @staticmethod
    def 取出变更清单(来源:dict)->tuple:
        '逐项校验，不合法的直接丢掉'
        变更清单=[]
        for 候选 in (来源['changes'] if 'changes' in 来源 else []):
            if not isinstance(候选,dict):
                continue
            if 'action' not in 候选:
                continue
            动作=候选['action']
            if 动作 not in ('set','replace','remove'):
                continue
            if 'scope' not in 候选 or 'path' not in 候选:
                continue
            if not isinstance(候选['scope'],str) or not isinstance(候选['path'],str):
                continue
            内容指纹=候选['digest'] if 'digest' in 候选 else None
            if 内容指纹 is not None and not isinstance(内容指纹,str):
                continue
            变更清单.append(变更记录(动作,候选['scope'],候选['path'],内容指纹))
        return tuple(变更清单)

    @staticmethod
    def 收集模型看见的变更(智能体:object,权威消息列表:object)->dict:
        '返回 位置 到 那条变更。表面在前，权威消息在后，同一位置以后来的为准'
        看见的={}
        for 序号 in 智能体.session.surface.nodes:
            事件=智能体.session.events[序号]
            if 事件.类型!='user/message' or not 指令消息工具.是工作区指令(事件.数据['source'] if 'source' in 事件.数据 else None):
                continue
            for 变更 in 指令消息工具.取出变更清单(事件.数据['source']):
                看见的[变更.位置]=变更
        for 消息 in 权威消息列表:
            if not 指令消息工具.是工作区指令(消息['source'] if 'source' in 消息 else None):
                continue
            for 变更 in 指令消息工具.取出变更清单(消息['source']):
                看见的[变更.位置]=变更
        return 看见的


class 收件箱同步工具:
    '把期望的工作区上下文消息放进智能体收件箱，或按它清掉旧的待处理消息'
    @staticmethod
    def 待处理列表(智能体:object)->list:
        '收件箱下一步队列里的工作区上下文消息'
        return [消息 for 消息 in 智能体.inbox.下一步队列 if 指令消息工具.是工作区上下文(消息)]

    @classmethod
    def 同步(类,智能体:object,已声明:object,期望:dict|None):
        '写入或清理下一步工作区上下文'
        待处理=类.待处理列表(智能体)
        已供给=False
        if 期望 is not None:
            已供给=any(指令消息工具.同上下文载荷(消息,期望) for 消息 in 已声明)
            if not 已供给:
                for 序号 in 智能体.session.surface.nodes:
                    事件=智能体.session.events[序号]
                    if 事件.类型=='user/message' and 指令消息工具.同上下文载荷(事件.数据,期望):
                        已供给=True
                        break
        #期望已在权威或表面上就清掉待处理，否则复用或换掉
        if 期望 is None or 已供给:
            for 消息 in 待处理:
                智能体.inbox.移除(消息['id'])
            return
        可复用=None
        for 消息 in 待处理:
            if 指令消息工具.同上下文载荷(消息,期望):
                可复用=消息
                break
        if 可复用 is not None:
            for 消息 in 待处理:
                if 消息 is not 可复用:
                    智能体.inbox.移除(消息['id'])
            return
        被替=待处理[0] if len(待处理)>0 else None
        if 被替 is None:
            智能体.inbox.前置('next-step',期望)
        else:
            智能体.inbox.替换(被替['id'],期望)
        for 消息 in 待处理[1:]:
            智能体.inbox.移除(消息['id'])


class 磁盘对齐工具:
    '把磁盘上的指令文件与模型当前看见的版本对齐，得出要发的消息与要写回的版本'
    @staticmethod
    def 目录写法(项目根:str,绝对目录:str)->str:
        '项目根本身写成 .'
        相对写法=指令发现工具.计算相对展示路径(项目根,绝对目录)
        return '.' if len(相对写法)==0 or 相对写法=='.' else 相对写法

    @staticmethod
    def 保留已渲染(待写入的版本:tuple,实际渲染出来的变更:tuple)->tuple:
        '渲染器可能因为字节预算丢掉一部分，丢掉的不能写回缓存'
        return tuple(
            版本条目 for 版本条目 in 待写入的版本
            if any(版本条目.变更==变更 for 变更 in 实际渲染出来的变更)
        )

    @classmethod
    def 对比(类,智能体:object,运行时配置:运行时配置记录,文件系统:object,选项:调和选项)->磁盘对齐|None:
        '有变化就返回要发给模型的消息与要写回的版本。没变化或探测失败时返回 None'
        会话=智能体.session
        模型当前看见的变更=指令消息工具.收集模型看见的变更(智能体,选项.权威消息)
        工作目录=选项.工作目录
        项目根=选项.项目根
        if 项目根 is None:
            项目根=指令发现工具.寻找项目根(工作目录,运行时配置.项目根标记,文件系统)
        #要查的位置有三个来源：启动时读过的那批、待处理提示里提到的、工具刚动过的
        启动时读过的位置=set()
        本轮要查的全部位置=set()

        def 加候选位置(位置集合:set,目录:str):
            '基线候选与本地覆盖候选都算'
            for 候选文件名 in 运行时配置.指令文件候选:
                位置集合.add(指令位置工具.组成键(目录,候选文件名))
            for 候选文件名 in 运行时配置.本地指令文件候选:
                位置集合.add(指令位置工具.组成键(目录,候选文件名))

        def 加目录的位置(位置集合:set,绝对目录:str):
            '转完再按候选展开'
            加候选位置(位置集合,类.目录写法(项目根,绝对目录))

        for 目录 in 用户全局目录列表:
            启动时读过的位置.add(指令位置工具.组成键(目录,用户全局文件))
        for 目录 in 指令发现工具.列出从外层走到内层(项目根,工作目录):
            加目录的位置(启动时读过的位置,目录)
        if 选项.纳入基线作用域:
            for 位置 in 启动时读过的位置:
                本轮要查的全部位置.add(位置)
        for 消息 in 选项.范围消息:
            if not 指令消息工具.是工作区指令(消息['source'] if 'source' in 消息 else None):
                continue
            for 变更 in 指令消息工具.取出变更清单(消息['source']):
                if (not 选项.纳入基线作用域) and 变更.位置 in 启动时读过的位置:
                    continue
                本轮要查的全部位置.add(变更.位置)
        for 位置 in 模型当前看见的变更.keys():
            if (not 选项.纳入基线作用域) and 位置 in 启动时读过的位置:
                continue
            位置里的目录=指令位置工具.拆开键(位置).目录
            if 指令位置工具.是否用户全局(位置里的目录):
                本轮要查的全部位置.add(指令位置工具.组成键(位置里的目录,用户全局文件))
            else:
                加候选位置(本轮要查的全部位置,位置里的目录)
        for 触及路径 in 选项.触及路径:
            for 目录 in 指令发现工具.列出触及路径的目录(工作目录,触及路径):
                加目录的位置(本轮要查的全部位置,目录)
        版本缓存=会话版本缓存(会话)
        渲染过的绝对路径=set()
        每个目录已收下的内容={}

        def 这个目录已有(目录:str,内容指纹:str)->bool:
            '同一目录里已经有这份内容'
            这个目录的指纹=每个目录已收下的内容.get(目录)
            return 这个目录的指纹 is not None and 内容指纹 in 这个目录的指纹

        def 记下这个目录(目录:str,内容指纹:str)->bool:
            '同一目录里内容重复返回 True'
            这个目录的指纹=每个目录已收下的内容.get(目录)
            if 这个目录的指纹 is None:
                这个目录的指纹=set()
                每个目录已收下的内容[目录]=这个目录的指纹
            if 内容指纹 in 这个目录的指纹:
                return True
            这个目录的指纹.add(内容指纹)
            return False

        要发给模型的变更=[]
        要写回缓存的版本=[]

        def 排一条移除(位置:str,展示路径:str,要保留的版本:版本快照|None=None):
            '要保留的版本为空表示连缓存一起删'
            移除=变更记录('remove',位置,展示路径)
            #占位路径给渲染器当索引，正文是空的
            要发给模型的变更.append(变更包裹(移除,指令文件('removed:'+位置,展示路径,'')))
            要写回缓存的版本.append(版本更新(移除,要保留的版本))

        按目录分好组的待查位置={}
        for 位置 in 本轮要查的全部位置:
            所属目录=指令位置工具.候选组(指令位置工具.拆开键(位置).目录)
            这个目录的待查列表=按目录分好组的待查位置.get(所属目录)
            if 这个目录的待查列表 is None:
                按目录分好组的待查位置[所属目录]=[位置]
            else:
                这个目录的待查列表.append(位置)
        #一个目录整组查；某一处读不到就把这一组已经排上的变更退回
        for 目录,这个目录的全部位置 in 按目录分好组的待查位置.items():
            这个目录里要查的位置=[]
            被字节预算排除的位置=选项.排除基线作用域
            for 位置 in 这个目录的全部位置:
                if 被字节预算排除的位置 is not None and 位置 in 启动时读过的位置 and 位置 in 被字节预算排除的位置:
                    模型之前看见的=模型当前看见的变更.get(位置)
                    if 模型之前看见的 is None or 模型之前看见的.动作=='remove':
                        版本缓存.删(位置)
                    else:
                        排一条移除(位置,模型之前看见的.路径)
                else:
                    这个目录里要查的位置.append(位置)
            本组之前已有的变更数=len(要发给模型的变更)
            本组之前已有的版本数=len(要写回缓存的版本)
            本组开始前的缓存快照=版本缓存.记下(这个目录里要查的位置)

            def 撤销整个目录组():
                '失败的一组一个位置都不发表'
                del 要发给模型的变更[本组之前已有的变更数:]
                del 要写回缓存的版本[本组之前已有的版本数:]
                版本缓存.还原(本组开始前的缓存快照)
                for 位置 in 这个目录里要查的位置:
                    渲染过的绝对路径.add(指令发现工具.算出位置路径(位置,项目根,运行时配置).绝对路径)
                每个目录已收下的内容.pop(目录,None)

            for 位置 in 这个目录里要查的位置:
                模型之前看见的=模型当前看见的变更.get(位置)
                探测结果=文件探测工具.查看位置(位置,项目根,运行时配置,文件系统)
                if isinstance(探测结果,位置暂时读不到):
                    撤销整个目录组()
                    break
                if isinstance(探测结果,位置确认没有):
                    if 模型之前看见的 is None or 模型之前看见的.动作=='remove':
                        版本缓存.删(位置)
                    else:
                        排一条移除(位置,模型之前看见的.路径)
                    continue
                if not isinstance(探测结果,位置存在):
                    raise 智能体命令错误('指令位置探测走到了不该到的分支')
                探测到的文件=探测结果.文件
                if 探测到的文件.绝对路径 in 渲染过的绝对路径:
                    continue
                渲染过的绝对路径.add(探测到的文件.绝对路径)
                上次记下的版本=版本缓存.取(位置)
                路径和版本号都没变=(上次记下的版本 is not None and 上次记下的版本.路径==探测到的文件.展示路径 and 上次记下的版本.版本==探测到的文件.版本)
                if 路径和版本号都没变:#路径和版本号都没变就可以不读正文
                    模型看见的仍是这份=(模型之前看见的 is not None and 模型之前看见的.动作!='remove' and 模型之前看见的.路径==上次记下的版本.路径 and 模型之前看见的.摘要==上次记下的版本.摘要)
                    if 模型看见的仍是这份:
                        if 记下这个目录(目录,上次记下的版本.去空白摘要):
                            排一条移除(位置,模型之前看见的.路径,上次记下的版本)
                        continue
                    if (模型之前看见的 is None or 模型之前看见的.动作=='remove') and 这个目录已有(目录,上次记下的版本.去空白摘要):
                        continue
                文件=指令读取工具.按上限读取位置(探测到的文件,运行时配置.最大源字节,文件系统)
                if 文件 is None:
                    撤销整个目录组()
                    break
                精确指纹=指令摘要工具.精确(文件.内容)
                去空白指纹=指令摘要工具.去空白(文件.内容)
                这次的版本=版本快照(位置,文件.展示路径,探测到的文件.版本,精确指纹,去空白指纹)
                if 记下这个目录(目录,去空白指纹):
                    if 模型之前看见的 is not None and 模型之前看见的.动作!='remove':
                        排一条移除(位置,模型之前看见的.路径,这次的版本)
                    else:
                        版本缓存.存(位置,这次的版本)
                    continue
                if 模型之前看见的 is not None and 模型之前看见的.动作!='remove' and 模型之前看见的.路径==文件.展示路径 and 模型之前看见的.摘要==精确指纹:
                    版本缓存.存(位置,这次的版本)
                    continue
                动作='set' if 模型之前看见的 is None or 模型之前看见的.动作=='remove' else 'replace'
                这一条变更=变更记录(动作,位置,文件.展示路径,精确指纹)
                要发给模型的变更.append(变更包裹(这一条变更,文件))
                要写回缓存的版本.append(版本更新(这一条变更,这次的版本))
        if len(要发给模型的变更)==0:
            return None
        渲染结果=变更渲染.生成(要发给模型的变更,运行时配置.最大字节)
        if len(渲染结果.文本)==0 or len(渲染结果.变更)==0:
            return None
        return 磁盘对齐(
            指令消息工具.构造变更(渲染结果.文本,渲染结果.变更),
            类.保留已渲染(要写回缓存的版本,渲染结果.变更),
        )


class 基线组装器:
    '一轮基线组装：加载基线、跟磁盘上的增量对齐，交出期望的工作区上下文消息'
    准备记录键='智能体命令.基线准备'

    def __init__(自身,上下文:上下文,运行时配置:运行时配置记录):
        '记下上下文与已解析配置'
        自身.上下文=上下文
        自身.运行时配置=运行时配置

    def 组装(自身,智能体:object,信号:object,已声明:object,待处理:list,触及路径列表:tuple=())->dict|None:
        '有期望上下文则返回，否则 None'
        运行时配置=自身.运行时配置
        if 运行时配置.最大字节<=0 or not math.isfinite(运行时配置.最大字节):
            return None
        文件系统=自身.上下文.获取服务('fs')
        if 文件系统 is None:
            return None
        内容=[]
        变更列表=[]
        期望基线=False
        权威消息=list(已声明)
        工作目录=自身.上下文.workingDirectory.确保目录(智能体)
        项目根=指令发现工具.寻找项目根(工作目录,运行时配置.项目根标记,文件系统)
        身份=运行时配置.基线身份(工作目录,项目根)
        上次准备记录=获取内部数据(智能体.session,自身.准备记录键,None)
        if len(触及路径列表)==0 and len(待处理)>0 and 上次准备记录 is not None and 上次准备记录.身份==身份:
            return 待处理[0]
        可见基线=指令消息工具.可见基线来源(智能体,权威消息)
        基线已在=可见基线 is not None
        保留可见基线=(可见基线['baselineIdentity']==身份) if 可见基线 is not None and 'baselineIdentity' in 可见基线 else False
        排除基线作用域=None
        if 保留可见基线 and 上次准备记录 is not None and 上次准备记录.身份==身份:
            排除基线作用域=上次准备记录.排除作用域
        下一准备=None
        #还没有基线，或身份对不上，才重新加载
        if (not 基线已在) or (not 保留可见基线) or 排除基线作用域 is None:
            替换先前基线=基线已在 and (not 保留可见基线)
            指令集=指令发现工具.加载基线(运行时配置,工作目录,项目根,替换先前基线,文件系统)
            纳入=指令集.纳入 if 指令集 is not None else ()
            观察=指令集.观察 if 指令集 is not None else ()
            基线=变更与版本.生成(纳入)
            观察基线=变更与版本.生成(观察)
            纳入摘要={}
            for 文件 in 纳入:
                候选组=指令位置工具.候选组(指令位置工具.所在目录(文件.展示路径))
                摘要集=纳入摘要.get(候选组)
                if 摘要集 is None:
                    摘要集=set()
                    纳入摘要[候选组]=摘要集
                摘要集.add(指令摘要工具.去空白(文件.内容))
            排除集=set(观察基线.位置列表())
            for 位置 in 基线.位置列表():
                排除集.discard(位置)
            去重文件=指令集.去重 if 指令集 is not None else ()
            #重复内容的胜出者已纳入时，不把这份排除掉，好让它在胜出者消失后晋升
            for 文件 in 去重文件:
                候选组=指令位置工具.候选组(指令位置工具.所在目录(文件.展示路径))
                摘要集=纳入摘要.get(候选组)
                if 摘要集 is not None and 指令摘要工具.去空白(文件.内容) in 摘要集:
                    排除集.discard(指令位置工具.从展示路径取键(文件.展示路径))
            排除基线作用域=frozenset(排除集)
            下一准备=基线准备记录.构造(身份,排除集)
            版本缓存=会话版本缓存(智能体.session)
            for 快照 in 基线.版本:
                版本缓存.存(快照.位置,快照)
            渲染文本=指令集.渲染文本 if 指令集 is not None else ''
            if (not 保留可见基线) and 指令集 is not None and len(渲染文本)>0:
                基线内容=指令消息工具.构造基线(渲染文本)['content']
                内容.extend(基线内容)
                替换作用域=set(基线.位置列表())
                替换移除=[]
                if 替换先前基线:
                    for 变更 in (可见基线['changes'] if 'changes' in 可见基线 else []):
                        if 变更['action']=='remove' or 变更['scope'] in 替换作用域:
                            continue
                        替换移除.append(变更记录('remove',变更['scope'],变更['path']).转字典())
                基线变更=替换移除+[项.转字典() for 项 in 基线.变更]
                变更列表.extend(基线变更)
                权威消息.append(消息工具.创建用户消息({
                    'content':基线内容,
                    'source':{
                        'kind':'agent-instructions',
                        'form':'instructions',
                        'baseline':True,
                        'baselineIdentity':身份,
                        'changes':基线变更,
                    },
                }))
                期望基线=True
        #基线放进权威消息之后，再跟磁盘上的增量对齐
        本轮调和=调和选项(
            工作目录,
            tuple(权威消息),
            tuple(待处理),
            保留可见基线,
            tuple(触及路径列表),
            项目根,
            排除基线作用域 if 保留可见基线 else None,
        )
        更新=磁盘对齐工具.对比(智能体,运行时配置,文件系统,本轮调和)
        if 更新 is not None:
            上下文消息=更新.上下文消息
            内容.extend(上下文消息['content'] if 'content' in 上下文消息 and 上下文消息['content'] is not None else [])
            来源=上下文消息['source'] if 'source' in 上下文消息 else None
            if isinstance(来源,dict) and 来源['kind']==指令来源:
                变更列表.extend(来源['changes'] if 'changes' in 来源 and 来源['changes'] is not None else [])
            更新.写回(智能体.session)
        if 下一准备 is not None:
            设置内部数据(智能体.session,自身.准备记录键,下一准备)
        if len(内容)==0:
            return None
        来源={
            'kind':指令来源,
            'form':'instructions',
            'changes':变更列表,
        }
        if 期望基线:
            来源['baseline']=True
            来源['baselineIdentity']=身份
        return 消息工具.创建用户消息({'content':内容,'source':来源})
