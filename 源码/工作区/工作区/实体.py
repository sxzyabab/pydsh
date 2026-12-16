'包私有工作区实体，以及界面读工作区列表要的投影与事实名'
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from .路径 import 规范化真实路径
from .异常 import 工作区错误,工作区移动无效错误
__all__=['工作区实体','投影工作区','投影工作区列表','工作区列表变了']

工作区列表变了='workspaces/changed'#注册表变了就广播，界面按事实名订阅后重读

class 工作区实体:
    '一份工作区。只由注册表构造，写操作回到注册表'
    def __init__(自身,注册表,标识,记录):
        '记下注册表、稳定 id 和当前存储记录'
        自身.注册表=注册表
        自身.id=标识
        自身.记录=记录

    @property
    def 路径(自身):
        '规范路径'
        return 自身.记录['path']

    @property
    def 标题(自身):
        '展示标题'
        return 自身.记录['title']

    @property
    def 创建时刻(自身):
        return 自身.记录['createdAt']

    @property
    def 最近变更(自身):
        return 自身.记录['updatedAt']

    @property
    def 会话标识列(自身):
        '目录仍是本工作区的会话'
        return [会话 for 会话 in 自身.记录['sessionIds'] if 自身.注册表.会话路径(会话)==自身.记录['path']]

    def 设标题(自身,标题):
        def 换标题(记录):
            return {**记录,'title':标题}
        return 自身.变更(换标题)

    def 挂接会话(自身,会话号):
        '挂接会话。还没入账时，用会话头里的目录核对'
        if 会话号 not in 自身.记录['sessionIds']:
            会话头=自身.注册表.读取会话头(会话号)
            if 'cwd' not in 会话头 or 会话头['cwd'] is None:
                raise 工作区错误('无法挂接会话：会话头里没有可核对的 cwd') from None
            try:
                规范工作目录=规范化真实路径(会话头['cwd'])
            except OSError as 错误:
                raise 工作区错误('无法挂接会话：会话头的 cwd 无法解析') from 错误
            if not os.path.isdir(规范工作目录):
                raise 工作区错误('无法挂接会话：会话头的 cwd 不是目录')
            if 规范工作目录!=自身.记录['path']:
                raise 工作区错误('无法挂接会话：会话头的 cwd 与本工作区不符')
            自身.注册表.记住会话路径(会话号,规范工作目录)
        def 前置入账(记录):
            if 会话号 in 记录['sessionIds']:
                return 记录
            return {**记录,'sessionIds':[会话号,*记录['sessionIds']]}
        return 自身.变更(前置入账)

    def 按锚重排会话(自身,会话号,锚会话号=None):
        '按锚重排会话账本'
        def 重排(记录):
            if 会话号 not in 记录['sessionIds']:
                raise 工作区移动无效错误('会话未入账，无法移动')
            if 锚会话号 is not None and 锚会话号 not in 记录['sessionIds']:
                raise 工作区移动无效错误('锚会话未入账，无法移动')
            if 锚会话号==会话号:
                return 记录
            去掉=[会话项 for 会话项 in 记录['sessionIds'] if 会话项!=会话号]
            位置=len(去掉) if 锚会话号 is None else 去掉.index(锚会话号)
            新顺序=去掉[:位置]+[会话号]+去掉[位置:]
            if 新顺序==记录['sessionIds']:
                return 记录
            return {**记录,'sessionIds':新顺序}
        return 自身.变更(重排)

    def 卸下会话(自身,会话号):
        '卸下会话。本来就不在账上则不动'
        def 卸下(记录):
            if 会话号 not in 记录['sessionIds']:
                return 记录
            return {**记录,'sessionIds':[会话项 for 会话项 in 记录['sessionIds'] if 会话项!=会话号]}
        return 自身.变更(卸下)

    def 变更(自身,函数):
        '唯一写路径。没有变化时交回同一份记录，表据此不写盘'
        def 更新(当前):
            改后记录=函数(当前)
            修剪=[会话 for 会话 in 改后记录['sessionIds'] if 自身.注册表.会话路径(会话)==改后记录['path']]
            if 改后记录 is 当前 and len(修剪)==len(当前['sessionIds']):
                return 当前
            return {**改后记录,'sessionIds':修剪,'updatedAt':datetime.now(ZoneInfo('UTC')).isoformat()}
        下一=自身.注册表.工作区表().更新(自身.id,更新)
        自身.记录=下一
        自身.注册表.通知列表()


def 投影工作区(实体):
    '把注册表实体投影成界面读的行。界面按字段名取值，不再经过另一进程'
    return {
        'workspaceId':实体.id,
        'path':实体.路径,
        'title':实体.标题,
        'sessionIds':list(实体.会话标识列),
        'createdAt':实体.创建时刻,
        'updatedAt':实体.最近变更,
    }


def 投影工作区列表(注册表):
    '界面的工作区列表视图。读发生在渲染提交时，注册表自己就是权威'
    return {
        'items':[投影工作区(实体) for 实体 in 注册表.列出()],
        'archivedSessionIds':list(注册表.归档会话标识列),
        'pinnedSessionIds':list(注册表.钉住会话标识列),
        'phase':'ready',
    }
