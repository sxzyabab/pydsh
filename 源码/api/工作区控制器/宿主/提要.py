'重连安全的工作区基线与增量。replace 帧只由访问过滤发出，提要本身不产它'
from __future__ import annotations
lazy import queue
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工作区.工作区 import 工作区记录,工作区域状态
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '工作区视图','工作区基线','工作区投影工具',
    '基线帧','更新帧','移除帧','顺序帧','归档帧','钉住帧','替换帧',
    '工作区提要',
]


@数据类(frozen=True)
class 工作区视图:
    '一份工作区的进程内投影。线协议键只出现在从原始与转字典'
    工作区号:str
    路径:str
    标题:str
    会话号:tuple
    创建时刻:object
    变更时刻:object

    @classmethod
    def 从原始(类,数据:object)->工作区视图:
        '从线协议字典读出一行工作区'
        return 类(
            数据['workspaceId'],数据['path'],数据['title'],
            tuple(数据['sessionIds']),数据['createdAt'],数据['updatedAt'],
        )

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {
            'workspaceId':自身.工作区号,
            'path':自身.路径,
            'title':自身.标题,
            'sessionIds':list(自身.会话号),
            'createdAt':自身.创建时刻,
            'updatedAt':自身.变更时刻,
        }

    def 换会话(自身,会话号:tuple)->工作区视图:
        '留下可见会话后的同一行'
        return 工作区视图(
            自身.工作区号,自身.路径,自身.标题,
            tuple(会话号),自身.创建时刻,自身.变更时刻,
        )


@数据类(frozen=True)
class 工作区基线:
    '一份完整投影。工作区、归档会话、钉住会话'
    工作区行:tuple
    归档会话号:tuple
    钉住会话号:tuple

    @classmethod
    def 从原始(类,数据:object)->工作区基线:
        '从线协议字典读出基线'
        行=[]
        for 一项 in 数据['items']:
            行.append(工作区视图.从原始(一项))
        return 类(tuple(行),tuple(数据['archivedSessionIds']),tuple(数据['pinnedSessionIds']))

    def 转字典(自身)->dict:
        '写成线协议字典'
        行=[]
        for 一项 in 自身.工作区行:
            行.append(一项.转字典())
        return {
            'items':行,
            'archivedSessionIds':list(自身.归档会话号),
            'pinnedSessionIds':list(自身.钉住会话号),
        }


@数据类(frozen=True)
class 基线帧:
    '跟随开始时的完整基线'
    基线:工作区基线

    @classmethod
    def 从原始(类,数据:object)->基线帧:
        '从线协议字典读出基线帧'
        return 类(工作区基线.从原始(数据['value']))

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'type':'baseline','value':自身.基线.转字典()}


@数据类(frozen=True)
class 更新帧:
    '一行工作区被写入或改过'
    工作区:工作区视图

    @classmethod
    def 从原始(类,数据:object)->更新帧:
        '从线协议字典读出更新帧'
        return 类(工作区视图.从原始(数据['workspace']))

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'type':'upsert','workspace':自身.工作区.转字典()}


@数据类(frozen=True)
class 移除帧:
    '一行工作区从登记里去掉'
    工作区号:str

    @classmethod
    def 从原始(类,数据:object)->移除帧:
        '从线协议字典读出移除帧'
        return 类(数据['workspaceId'])

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'type':'remove','workspaceId':自身.工作区号}


@数据类(frozen=True)
class 顺序帧:
    '工作区显示顺序'
    工作区号:tuple

    @classmethod
    def 从原始(类,数据:object)->顺序帧:
        '从线协议字典读出顺序帧'
        return 类(tuple(数据['workspaceIds']))

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'type':'order','workspaceIds':list(自身.工作区号)}


@数据类(frozen=True)
class 归档帧:
    '全局归档会话'
    归档会话号:tuple

    @classmethod
    def 从原始(类,数据:object)->归档帧:
        '从线协议字典读出归档帧'
        return 类(tuple(数据['archivedSessionIds']))

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'type':'archived','archivedSessionIds':list(自身.归档会话号)}


@数据类(frozen=True)
class 钉住帧:
    '全局钉住会话'
    钉住会话号:tuple

    @classmethod
    def 从原始(类,数据:object)->钉住帧:
        '从线协议字典读出钉住帧'
        return 类(tuple(数据['pinnedSessionIds']))

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'type':'pinned','pinnedSessionIds':list(自身.钉住会话号)}


@数据类(frozen=True)
class 替换帧:
    '可见性变了，用整份基线替换这一代已经交付的投影'
    基线:工作区基线

    @classmethod
    def 从原始(类,数据:object)->替换帧:
        '从线协议字典读出替换帧'
        return 类(工作区基线.从原始(数据['value']))

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'type':'replace','value':自身.基线.转字典()}


class 工作区投影工具:
    '把注册表实体投影成进程内视图'
    @staticmethod
    def 投影工作区(工作区:object)->工作区视图:
        '把注册表实体投影成进程内视图。工作区是注册表实体'
        return 工作区视图(
            工作区.标识,工作区.路径,工作区.标题,
            tuple(工作区.会话标识列),工作区.创建时刻,工作区.最近变更,
        )


class 工作区关注者:
    '一代 follow 的帧队列。读者阻塞在取帧上，关闭时放一个哨兵唤醒它'

    def __init__(自身):
        '建立空队列'
        自身.帧=queue.Queue()#发布方写入，follow 读取

    def 推入(自身,帧:object):
        '缓冲一帧。读者在等就立刻叫醒'
        自身.帧.put(帧)

    def 关闭(自身):
        '放哨兵让读者退出。还没读走的帧随本代一起丢弃'
        自身.帧.put(None)

    def 读取(自身):
        '产出缓冲帧，直到读到哨兵'
        while True:
            帧=自身.帧.get()
            if 帧 is None:#本代结束
                return
            yield 帧


class 工作区提要:
    '观察工作区域，并向全部打开的 follow 代发布增量'

    def __init__(自身,上下文:上下文):
        '从注册表当前基线开始听 domain/changed'
        自身.ctx=上下文
        基线=上下文.workspaceRegistry.列出()
        自身.见过的标识=set(str(工作区.标识) for 工作区 in 基线)
        自身.顺序=[str(工作区.标识) for 工作区 in 基线]#显示顺序
        自身.归档=[str(标识) for 标识 in 上下文.workspaceRegistry.归档会话标识列]
        自身.钉住=[str(标识) for 标识 in 上下文.workspaceRegistry.钉住会话标识列]
        自身.关注者集合=set()#打开的代

        def 域变更(变更:object):
            '把域变更译成 follow 增量'
            自身.变更(变更)

        上下文.监听('domain/changed',域变更)

        def 登记拆除()->可调用:
            '卸载时关闭全部代'

            def 清理():
                '关闭并清空'
                for 关注者 in list(自身.关注者集合):
                    关注者.关闭()
                自身.关注者集合.clear()

            return 清理#拆除器

        上下文.副作用(登记拆除,'workspace-controller.feed')

    def 读取基线(自身)->工作区基线:
        '同步读完整投影：工作区、归档会话、钉住会话'
        行=[]
        for 工作区 in 自身.ctx.workspaceRegistry.列出():
            行.append(工作区投影工具.投影工作区(工作区))
        return 工作区基线(
            tuple(行),
            tuple(自身.ctx.workspaceRegistry.归档会话标识列),
            tuple(自身.ctx.workspaceRegistry.钉住会话标识列),
        )

    def 跟随(自身,信号:object=None):
        '先产出一份完整基线，再产出有序增量'
        关注者=工作区关注者()
        自身.关注者集合.add(关注者)
        try:
            yield 基线帧(自身.读取基线())
            yield from 关注者.读取()
        finally:#读完或失败都摘掉
            自身.关注者集合.discard(关注者)
            关注者.关闭()

    def 发布(自身,帧:object):
        '把一帧增量交给当前每一代'
        for 关注者 in list(自身.关注者集合):#快照
            关注者.推入(帧)

    def 变更(自身,变更:object):
        '把一条 domain/changed 译成增量。变更是域变更对象'
        #不是 workspace 域就忽略。空表名是全局状态
        if 变更.域名!='workspace':
            return
        if 变更.表=='':
            if 变更.操作!='put':
                return
            自身._变更全局(工作区域状态.从原始(变更.值))
            return
        #删除只作用于已经交付过的键
        if 变更.表!='workspaces':
            return
        if 变更.操作=='deleted':
            记录键=str(变更.键)
            if 记录键 not in 自身.见过的标识:
                return
            自身.见过的标识.remove(记录键)
            自身.发布(移除帧(变更.键))
            return
        #尚未进入顺序的记录不发 upsert
        if str(变更.键) not in 自身.见过的标识:
            return
        记录=工作区记录.从原始(变更.值)
        自身.发布(更新帧(工作区视图(
            变更.键,自身.ctx.workspaceRegistry.环境主目录(记录.默认环境标识),记录.标题,
            tuple(记录.会话标识),记录.创建时刻,记录.最近变更,
        )))

    def _变更全局(自身,状态:工作区域状态):
        '把一份通过校验的全局状态译成顺序、归档、钉住三类增量'
        下一顺序=[str(标识) for 标识 in 状态.工作区标识]
        #顺序里新出现的标识补 upsert
        for 标识 in 状态.工作区标识:
            if str(标识) in 自身.见过的标识:
                continue
            工作区=自身.ctx.workspaceRegistry[标识]
            if 工作区 is None:#顺序指向缺失记录
                raise RuntimeError(f'已提交的工作区注册表引用了缺失的工作区 "{标识}"')
            自身.见过的标识.add(str(标识))
            自身.发布(更新帧(工作区投影工具.投影工作区(工作区)))
        #顺序、归档、钉住变了才发对应帧
        if 自身.顺序!=下一顺序:
            自身.顺序=下一顺序
            自身.发布(顺序帧(tuple(状态.工作区标识)))
        下一归档=[str(标识) for 标识 in 状态.归档会话标识]
        if 自身.归档!=下一归档:
            自身.归档=下一归档
            自身.发布(归档帧(tuple(状态.归档会话标识)))
        下一钉住=[str(标识) for 标识 in 状态.钉住会话标识]
        if 自身.钉住!=下一钉住:
            自身.钉住=下一钉住
            自身.发布(钉住帧(tuple(状态.钉住会话标识)))
