'待办历史的登记。写入索引与调用前驱目标都装在这里'
from ..异常 import 工具界面错误
from ..模型.待办差异 import 待办工具名

__all__=['待办写入定义','待办调用定义','待办历史视图','登记待办历史']

写入事件='todo/write'
调用事件='tool/call'
派发事件='tool/ptc-dispatch-start'
待办历史目标='tool-todo-history'
写入种类='tool-todo-write'
调用种类='tool-todo-call'
无发布标记='none'


def 匹配待办写入(事件):
    'todo/write 起步'
    if 事件.get('type')==写入事件:
        return {'id':str(事件['seq']),'role':'start'}
    return None


def 起步待办写入(_上下文,匹配):
    '取出写入列表'
    if 匹配['event']['type']!=写入事件:
        raise 工具界面错误('待办写入索引只收 '+写入事件)
    return 匹配['event']['data']['todos']


def 保持状态(上下文):
    '状态不变'
    return 上下文['state']


def 无发布(_上下文):
    '不发布视图节点'
    return 无发布标记


def 匹配待办调用(事件):
    '根或嵌套 todo_write 起步'
    if 事件.get('type')==调用事件:
        数据=事件.get('data')
        if type(数据) is dict and 数据.get('name')==待办工具名:
            return {'id':str(数据['callId']),'role':'start'}
    if 事件.get('type')==派发事件:
        数据=事件.get('data')
        if type(数据) is dict and 数据.get('name')==待办工具名:
            return {'id':str(数据['subCallId']),'role':'start'}
    return None


def 起步待办调用(_上下文,_匹配,读取):
    '前一次写入留下的清单。视图节点是记录，直接读它的 state'
    先前=读取.previous(写入种类)
    if 先前 is None:
        return {'todos':None}
    return {'todos':先前['state']}


def 构建待办调用节点(上下文):
    '状态缺席则不建节点'
    if 上下文.get('state') is None:
        return None
    return {
        'key':上下文['key'],
        'kind':上下文['kind'],
        'id':上下文['id'],
        'target':待办历史目标,
        'data':上下文['state'],
    }


待办写入定义={
    'kind':写入种类,
    'match':匹配待办写入,
    'start':起步待办写入,
    'update':保持状态,
    'publication':无发布,
}

待办调用定义={
    'kind':调用种类,
    'target':待办历史目标,
    'match':匹配待办调用,
    'start':起步待办调用,
    'update':保持状态,
    'buildViewNode':构建待办调用节点,
}


def 创建待办历史():
    '增量查找快照。后续写入保留更早基线'
    调用表={}

    def 整表替换(载荷):
        '整表换掉'
        nonlocal 调用表
        调用表={}
        for 节点 in 载荷['nodes']:
            调用表[节点['id']]=节点['data']
        return 调用表

    def 应用更新(载荷):
        '有更新才复制一份再改'
        nonlocal 调用表
        更新=载荷['upserts']
        if len(更新)>0:
            调用表=dict(调用表)
            for 节点 in 更新:
                调用表[节点['id']]=节点['data']
        return 调用表
    return {'empty':调用表,'replace':整表替换,'apply':应用更新}


待办历史视图={
    'target':待办历史目标,
    'create':创建待办历史,
}


def 登记待办历史(上下文):
    '安装已记录写入索引与调用前驱目标'
    上下文.uiConversation.events.register(待办写入定义)
    上下文.uiConversation.events.register(待办调用定义)
    上下文.uiConversation.views.register(待办历史视图)
