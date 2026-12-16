'重连安全的工作区基线与增量。replace 帧只由访问过滤发出，提要本身不产它'
import queue
from ....工作区.工作区 import 工作区记录,工作区域状态

__all__=['投影工作区','工作区提要']


def 工作区视图(标识,路径,标题,会话号列表,创建时刻,变更时刻):
    '把一份工作区摊成远程值。注册表实体与持久记录都经这里，避免两处各拼一份同形字典'
    return {
        'workspaceId':标识,
        'path':路径,
        'title':标题,
        'sessionIds':list(会话号列表),
        'createdAt':创建时刻,
        'updatedAt':变更时刻,
    }


def 投影工作区(工作区):
    '把注册表实体投影成远程值。工作区是注册表实体'
    return 工作区视图(
        工作区.id,工作区.路径,工作区.标题,
        工作区.会话标识列,工作区.创建时刻,工作区.最近变更,
    )


class 工作区关注者:
    '一代 follow 的帧队列。读者阻塞在取帧上，关闭时放一个哨兵唤醒它'

    def __init__(自身):
        '建立空队列'
        自身.帧=queue.Queue()#发布方写入，follow 读取

    def 推入(自身,帧):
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

    def __init__(自身,上下文):
        '从注册表当前基线开始听 domain/changed'
        自身.ctx=上下文
        基线=上下文.workspaceRegistry.列出()
        自身.见过的标识=set(str(工作区.id) for 工作区 in 基线)
        自身.顺序=[str(工作区.id) for 工作区 in 基线]#显示顺序
        自身.归档=[str(标识) for 标识 in 上下文.workspaceRegistry.归档会话标识列]
        自身.钉住=[str(标识) for 标识 in 上下文.workspaceRegistry.钉住会话标识列]
        自身.关注者集合=set()#打开的代

        def 域变更(变更):
            '把域变更译成 follow 增量'
            自身.变更(变更)

        上下文.监听('domain/changed',域变更)

        def 登记拆除():
            '卸载时关闭全部代'

            def 清理():
                '关闭并清空'
                for 关注者 in list(自身.关注者集合):
                    关注者.关闭()
                自身.关注者集合.clear()

            return 清理#拆除器

        上下文.副作用(登记拆除,'workspace-controller.feed')

    def 读取基线(自身):
        '同步读完整投影：工作区、归档会话、钉住会话'
        return {
            'items':[投影工作区(工作区) for 工作区 in 自身.ctx.workspaceRegistry.列出()],
            'archivedSessionIds':list(自身.ctx.workspaceRegistry.归档会话标识列),
            'pinnedSessionIds':list(自身.ctx.workspaceRegistry.钉住会话标识列),
        }

    def follow(自身,信号=None):
        '先产出一份完整基线，再产出有序增量'
        关注者=工作区关注者()
        自身.关注者集合.add(关注者)
        try:
            yield {'type':'baseline','value':自身.读取基线()}
            yield from 关注者.读取()
        finally:#读完或失败都摘掉
            自身.关注者集合.discard(关注者)
            关注者.关闭()

    def 发布(自身,帧):
        '把一帧增量交给当前每一代'
        for 关注者 in list(自身.关注者集合):#快照
            关注者.推入(帧)

    def 变更(自身,变更):
        '把一条 domain/changed 译成增量。变更是域事件 dict'
        #不是 workspace 域就忽略。空表名是全局状态
        if 变更['domain']!='workspace':
            return
        if 变更['table']=='':
            if 变更['operation']!='put':
                return
            自身._变更全局(工作区域状态(变更['value']))
            return
        #删除只作用于已经交付过的键
        if 变更['table']!='workspaces':
            return
        if 变更['operation']=='deleted':
            记录键=str(变更['key'])
            if 记录键 not in 自身.见过的标识:
                return
            自身.见过的标识.remove(记录键)
            自身.发布({'type':'remove','workspaceId':变更['key']})
            return
        #尚未进入顺序的记录不发 upsert
        if str(变更['key']) not in 自身.见过的标识:
            return
        记录=工作区记录(变更['value'])
        自身.发布({
            'type':'upsert',
            'workspace':工作区视图(
                变更['key'],记录['path'],记录['title'],
                记录['sessionIds'],记录['createdAt'],记录['updatedAt'],
            ),
        })

    def _变更全局(自身,状态):
        '把一份通过校验的全局状态译成顺序、归档、钉住三类增量'
        下一顺序=[str(标识) for 标识 in 状态['workspaceIds']]
        #顺序里新出现的标识补 upsert
        for 标识 in 状态['workspaceIds']:
            if str(标识) in 自身.见过的标识:
                continue
            工作区=自身.ctx.workspaceRegistry.获取(标识)
            if 工作区 is None:#顺序指向缺失记录
                raise RuntimeError('已提交的工作区注册表引用了缺失的工作区 "'+str(标识)+'"')
            自身.见过的标识.add(str(标识))
            自身.发布({'type':'upsert','workspace':投影工作区(工作区)})
        #顺序、归档、钉住变了才发对应帧
        if 自身.顺序!=下一顺序:
            自身.顺序=下一顺序
            自身.发布({'type':'order','workspaceIds':list(状态['workspaceIds'])})
        下一归档=[str(标识) for 标识 in 状态['archivedSessionIds']]
        if 自身.归档!=下一归档:
            自身.归档=下一归档
            自身.发布({'type':'archived','archivedSessionIds':list(状态['archivedSessionIds'])})
        下一钉住=[str(标识) for 标识 in 状态['pinnedSessionIds']]
        if 自身.钉住!=下一钉住:
            自身.钉住=下一钉住
            自身.发布({'type':'pinned','pinnedSessionIds':list(状态['pinnedSessionIds'])})
