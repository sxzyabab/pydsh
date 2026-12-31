'''一场会话的消息反馈。
写入带着上次看到的版本，冲突用回复里的权威项对齐。
视图与条目都是不可变数据，渲染侧只读字段。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '描述失败','消息反馈控制器','成功结果','已拆除结果',
    '动作结果','反馈条目','反馈视图','读反馈条目','反馈变了',
]

反馈变了='ui-message-feedback/changed'#反馈视图换了，消息反馈控制器广播


@数据类(frozen=True)
class 动作结果:
    '一次反馈动作的结果。失败码为空表示成功，码只给开发看'
    成功:bool
    失败码:str|None=None


@数据类(frozen=True)
class 反馈条目:
    '一条已存反馈。说明、分类与版本缺席时都是 None'
    消息标识:str
    评价:str
    版本:str|None
    说明:str|None
    分类:str|None


@数据类(frozen=True)
class 反馈视图:
    '消息反馈的整份视图。状态取 cold、loading、ready、error 之一'
    状态:str
    条目表:dict
    错误:str|None


成功结果=动作结果(成功=True)
已拆除结果=动作结果(成功=False,失败码='disposed')


def 读反馈条目(项:object)->反馈条目:
    '''读线上的一条反馈，只读一次。
    项不是 dict 时抛 TypeError。
    messageId、rating、version 直接取，缺席按 KeyError 上抛。
    note 与 category 缺席或为 None 时记 None。
    其余键忽略。
    '''
    if type(项) is not dict:
        raise TypeError('反馈条目必须是 dict')
    说明=项.get('note')
    分类=项.get('category')
    return 反馈条目(项['messageId'],项['rating'],项['version'],说明,分类)


def 描述失败(码:object)->object:
    '一条业务失败码的开发说明。界面不显示这句'
    if 码=='session-not-found':
        return 'this session is no longer persisted'
    if 码=='target-not-found':
        return 'this message is not a persisted assistant message'
    if 码=='version-conflict':
        return 'feedback changed elsewhere'
    if 码=='note-blank':
        return 'a note must contain a non-whitespace character'
    if 码=='note-too-large':
        return 'the note is too long'
    return 码


def 失败(码:object)->动作结果:
    '按业务失败码造拒绝结果'
    return 动作结果(成功=False,失败码=码)


################################ 控制器 ################################

class 消息反馈控制器:
    '一场会话的消息反馈。一次列表读数供这一场里每条消息用'
    def __init__(自身,远程:object,会话标识:object,上下文:上下文):
        '冷启动。还没有人来读之前保持 cold'
        自身.远程=远程
        自身.会话标识=会话标识
        自身.上下文=上下文
        自身.视图=反馈视图('cold',{},None)
        自身.已拆除=False

    def 读快照(自身)->反馈视图:
        '当前视图。两次变化之间是同一个对象'
        return 自身.视图

    def 订(自身,监听:可调用)->可调用:
        '这一场会话的反馈变了就通知。广播不带载荷，这里折成无参回调'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听(反馈变了,变化)

    def 确保(自身)->动作结果:
        '已经就绪就直接成功。上次失败了还可以再读'
        if 自身.视图.状态=='ready':
            return 成功结果
        return 自身.刷新()

    def 刷新(自身)->动作结果:
        '重读整份列表并发布。同步调用当场返回结果'
        自身.发布(反馈视图('loading',自身.视图.条目表,None))
        业务=自身.远程.list({'sessionId':自身.会话标识})
        if 自身.已拆除:
            return 成功结果
        if not 业务['ok']:
            自身.发布(反馈视图(
                'error',
                自身.视图.条目表,
                描述失败(业务['error']['code']),
            ))
            return 失败(业务['error']['code'])
        条目={}
        for 项 in 业务['value']['items']:
            解析=读反馈条目(项)
            条目[解析.消息标识]=解析
        自身.发布(反馈视图('ready',条目,None))
        return 成功结果

    def 重同步(自身)->动作结果:
        '重连后的读取走变更队列的同一条路，避免盖掉刚写上的版本'
        def 再读()->动作结果:
            '这次操作本身就是读取，不再预播种'
            return 自身.刷新()
        return 自身.变更(再读,False)

    def 评分(自身,消息标识:object,评价:object,条目:dict|None=None)->动作结果:
        '''按上次看到的版本写入。条目里没有的说明和分类不会留在存储里。
        条目只认 text 与 category 两个键，其余键忽略。
        '''
        if 条目 is None:
            条目={}
        def 操作()->动作结果:
            '对着当前条目提交写入，冲突则改用回复里的权威项'
            表=自身.视图.条目表
            观察=表.get(消息标识)
            版本=None if 观察 is None else 观察.版本
            请求={
                'sessionId':自身.会话标识,
                'messageId':消息标识,
                'rating':评价,
                'ifVersion':版本,
            }
            if 'text' in 条目:
                请求['note']=条目['text']
            if 'category' in 条目:
                请求['category']=条目['category']
            业务=自身.远程.put(请求)
            if 业务['ok']:
                自身.提交(消息标识,读反馈条目(业务['value']))
                return 成功结果
            if 业务['error']['code']=='version-conflict':
                当前=业务['error']['current']
                自身.提交(消息标识,None if 当前 is None else 读反馈条目(当前))
            return 失败(业务['error']['code'])
        return 自身.变更(操作,True)

    def 撤回(自身,消息标识:object,评价:object)->动作结果:
        '当前评分仍是这一档才删除。中途被别人改过就什么也不写'
        def 操作()->动作结果:
            '排队之后再核对，避免把过期撤回写成一条空评分'
            表=自身.视图.条目表
            观察=表.get(消息标识)
            if 观察 is None or 观察.评价!=评价:
                return 成功结果
            业务=自身.远程.delete({
                'sessionId':自身.会话标识,
                'messageId':消息标识,
                'ifVersion':观察.版本,
            })
            if 业务['ok']:
                自身.提交(消息标识,None)
                return 成功结果
            if 业务['error']['code']=='version-conflict':
                当前=业务['error']['current']
                自身.提交(消息标识,None if 当前 is None else 读反馈条目(当前))
            return 失败(业务['error']['code'])
        return 自身.变更(操作,True)

    def 拆除(自身):
        '所属纤程卸下后不再通知，也不再接受变更'
        自身.已拆除=True

    def 变更(自身,操作:可调用,播种:bool)->动作结果:
        '先保证列表已读，再跑这一次变更。同步返回结果'
        if 自身.已拆除:
            return 已拆除结果
        if 播种:
            已加载=自身.确保()
            if 已加载.成功 is not True:
                return 已加载
            if 自身.已拆除:
                return 已拆除结果
        return 操作()

    def 提交(自身,消息标识:object,项:反馈条目|None):
        '换掉这一条。其余条目仍是原来的对象'
        条目=dict(自身.视图.条目表)
        if 项 is None:
            if 消息标识 in 条目:
                del 条目[消息标识]
        else:
            条目[消息标识]=项
        自身.发布(反馈视图('ready',条目,None))

    def 发布(自身,视图:反馈视图):
        '换上新视图并广播。拆除后不再通知'
        自身.视图=视图
        if 自身.已拆除:
            return
        自身.上下文.广播(反馈变了)
