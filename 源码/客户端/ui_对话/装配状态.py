'对话界面的装配状态：会话存储、视图页签、绑定跟踪与视图恢复'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_槽位 import 登记表工具
lazy from .异常 import 对话错误
lazy from .会话.存储 import 会话存储
lazy from .骨架.视图选中项 import 轨迹视图标识,视图选中工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储 as 会话面存储
    from .会话.装配 import 界面会话
    from .输入.枢纽 import 输入枢纽
    from .输入.提交策略 import 提交策略
    from .输入.阻断 import 撰写器阻断登记表
    from .服务 import 会话控制器

__all__=['视图页签状态','视图页签存储','停止快捷键状态','停止快捷键存储','装配状态']


@数据类
class 视图页签状态:
    '已登记视图的页签列'
    页签:list=字段(default_factory=list)


class 视图页签存储:
    '已登记视图的页签列。变化用 context 广播'
    def __init__(自身,上下文:上下文,初始:list):
        '记下这一轮的页签'
        自身.上下文=上下文
        自身.状态=视图页签状态(list(初始))

    def 读快照(自身)->list:
        '当前页签列'
        return 自身.状态.页签

    def 设(自身,页列:list):
        '换成这一份页签'
        自身.状态.页签=页列
        自身.上下文.广播('conversation/views-changed')


@数据类
class 停止快捷键状态:
    '停止命令的显示键'
    键列:list=字段(default_factory=list)


class 停止快捷键存储:
    '停止命令的显示键。变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '还没有显示键'
        自身.上下文=上下文
        自身.状态=停止快捷键状态()

    def 读快照(自身)->list:
        '当前显示键'
        return 自身.状态.键列

    def 设(自身,键列:list):
        '换一组显示键'
        自身.状态.键列=键列
        自身.上下文.广播('conversation/stop-shortcut')


class 装配状态:
    '一次插件初始化期间共用的上下文、会话面与页签状态'

    def 初始化状态(自身,上下文:上下文,界面:界面会话,会话面:会话面存储,槽:object,工作区导航:object,枢纽:输入枢纽,阻断表:撰写器阻断登记表,提交:提交策略):
        '记下装配期的共享引用'
        自身.上下文=上下文
        自身.界面=界面
        自身.会话面=会话面
        自身.槽=槽
        自身.工作区导航=工作区导航
        自身.枢纽=枢纽
        自身.阻断表=阻断表
        自身.提交=提交
        自身.会话存储表={}#会话标识到会话存储
        自身.视图存储=视图页签存储(上下文,自身.视图页签())
        自身.视图偏好={}#会话标识到会话存储实例；视图选择的唯一权威
        自身.绑定集=set()
        自身.已跟踪=set()
        自身.停止快捷存储=停止快捷键存储(上下文)

    def 取会话存储(自身,会话标识:str)->会话存储:
        '按会话取存储。没有就现造'
        已有=自身.会话存储表.get(会话标识)
        if 已有 is not None:
            return 已有
        实例=会话存储(自身.上下文)
        自身.会话存储表[会话标识]=实例
        return 实例

    def 忘会话存储(自身,会话标识:str):
        '会话作用域结束时丢掉这一份'
        自身.会话存储表.pop(会话标识,None)

    def 视图页签(自身)->list:
        '已登记视图。开发者工具关掉时不列出轨迹'
        页=[]
        开发=自身.上下文.configForms.developerTools.已启用()
        for 条目 in 自身.槽.entries('conversation.view'):
            选项=条目['options'] if 'options' in 条目 else 条目
            if 选项.get('id') is None:
                continue
            if (not 开发) and 选项['id']==轨迹视图标识:
                continue
            标签=登记表工具.解析槽标签(选项.get('label'))
            页.append({'id':选项['id'],'label':选项['id'] if 标签 is None else 标签})
        return 页

    def 激活视图(自身,会话标识:str,偏好:object):
        '把解析出的视图交给这份绑定'
        活动=视图选中工具.解析活动视图(自身.视图页签(),偏好)
        if 活动 is not None:
            自身.界面.binding(会话标识).activate(活动['id'])

    def 恢复视图(自身,会话标识:str):
        '按这一会话存储里的视图选择恢复'
        实例=自身.视图偏好.get(会话标识)
        if 实例 is None:
            return
        偏好=实例.读快照().视图
        自身.激活视图(会话标识,偏好)

    def 跟踪绑定(自身,绑定:object):
        '每份绑定只记一次，作用域结束时摘掉'
        标识=id(绑定)
        if 标识 in 自身.已跟踪:
            return
        自身.已跟踪.add(标识)
        自身.绑定集.add(绑定)
        def 拆绑():
            '作用域结束时从活动集合与视图偏好里拿掉'
            def 摘():
                '摘掉这份绑定'
                自身.绑定集.discard(绑定)
                自身.视图偏好.pop(绑定.sessionId,None)
                自身.忘会话存储(绑定.sessionId)
                自身.已跟踪.discard(标识)
            return 摘
        绑定.ctx.effect(拆绑,'ui-conversation: active Provider binding')

    def 刷新视图(自身):
        '页签变了就发布，并给每份绑定恢复视图'
        当前=自身.视图存储.读快照()
        下一=自身.视图页签()
        未变=len(当前)==len(下一)
        if 未变:
            下标=0
            while 下标<len(当前):
                候选=下一[下标]
                页=当前[下标]
                if 候选['id']!=页['id'] or 候选['label']!=页['label']:
                    未变=False
                    break
                下标+=1
        if not 未变:
            自身.视图存储.设(下一)
        for 绑定 in list(自身.绑定集):
            自身.恢复视图(绑定.sessionId)

    def 订视图(自身)->可调用:
        '视图登记和开关翻转时刷新'
        拆视图=自身.槽.subscribe('conversation.view',自身.刷新视图)
        拆开发=自身.上下文.configForms.订变化(自身.刷新视图)
        def 拆():
            '逆序拆掉这两份订阅'
            拆开发()
            拆视图()
        return 拆

    def 停止(自身,会话标识:str):
        '停止快捷键不再取消回合'
        return

    def 要求绑定(自身,会话标识:str|None)->object:
        '这一会话的绑定。没有会话或已不在线都响亮失败'
        if 会话标识 is None:
            raise 对话错误('ui-conversation: session is required for this read')
        绑定=自身.会话面.binding(会话标识)
        if 绑定 is None:
            raise 对话错误('ui-conversation: session "'+str(会话标识)+'" resolved no binding')
        return 绑定

    def 计算会话面(自身,会话标识:str|None)->dict:
        '''一格的会话服务对象。有会话就交绑定上的会话、对话绑定与投影；
        没有会话时不交这三样，会话根与栏在没有会话时也要能画。'''
        if 会话标识 is None:
            return {}
        绑定=自身.要求绑定(会话标识)
        自身.跟踪绑定(绑定)
        自身.恢复视图(会话标识)
        return {
            '会话':绑定.session,
            '对话绑定':自身.界面.binding(绑定),
            '投影':绑定.session.projections,
        }

    def 会话面共(自身,会话标识:str|None)->dict:
        '会话服务对象，再补上会话面'
        面=自身.计算会话面(会话标识)
        面['会话面']=自身.会话面
        return 面

    def 具体会话(自身)->会话控制器:
        '公开服务转成控制器'
        会话=自身.上下文.get('conversation')
        if 会话 is None:
            raise 对话错误('ui-conversation: conversation service unavailable')
        return 会话
