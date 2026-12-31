from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from urllib.parse import quote as 百分编码
lazy from . import 只读撰写器
lazy from . import 报头谱系 as 子智能体报头谱系
lazy from . import 侧栏聊天
lazy from .异常 import 子智能体错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['只读撰写器','子智能体报头谱系','侧栏聊天','子智能体界面插件']

class 子智能体界面插件:
    '登记子智能体目录、侧栏聊天和只读编写器'
    依赖=['sessions','uiSession','uiConversation','resources','uiWorkspace','slots','sidebarRight']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 挂侧栏(子上下文:上下文):
            '资源和侧栏类型到齐后登记聊天'
            def 登记资源()->object:
                '打开时持留子会话'
                def 打开(资源地址:object,选项:object):
                    '持留这一子会话。坏地址直接抛出'
                    地址=侧栏聊天.侧栏聊天地址工具.解析子智能体聊天地址(资源地址)
                    if 地址 is None:
                        raise RuntimeError('ui-subagent: invalid chat resource address "'+str(资源地址)+'"')
                    引用=子上下文.sessions.retain(地址,{'source':'sidebarChat','signal':None})
                    try:
                        yield {'ok':True,'value':{'address':地址,'reference':引用}}
                    finally:
                        引用.release()
                return 子上下文.resources.登记('subagentchat',打开)
            子上下文.副作用(登记资源,'ui-subagent: Sidebar chat resources')

            def 可打开(地址:object)->bool:
                '地址能解析才打开'
                return 侧栏聊天.侧栏聊天地址工具.解析子智能体聊天地址(地址) is not None

            def 标题(地址:object)->str:
                '没有子会话时用聊天，否则用投影标签或子标识'
                解析=侧栏聊天.侧栏聊天地址工具.解析子智能体聊天地址(地址)
                if 解析 is None:
                    return '聊天'
                子=解析['childSessionId']
                行=子上下文.sessions.list.取快照()['byId']
                摘要=行[子] if isinstance(行,dict) and 子 in 行 else None
                if not isinstance(摘要,dict):
                    return 子
                投影=摘要.get('projectionValues')
                子投影=投影.get('subagent') if isinstance(投影,dict) else None
                标签=子投影.get('label') if isinstance(子投影,dict) else None
                if 标签 is None:
                    return 子
                return 标签

            def 登记类型()->object:
                '登记侧栏种'
                return 子上下文.sidebarRightTabs.register(
                    侧栏聊天.子智能体聊天标识,
                    'subagentchat',
                    标题,
                    模式表=(侧栏聊天.子智能体聊天地址前缀+'**',),
                    可打开=可打开,
                )
            子上下文.副作用(登记类型,'ui-subagent: Sidebar chat type')

            def 登记体()->object:
                '登记标签体，并交出资源服务'
                def 注入(*位置参数:object)->dict:
                    '资源按签上的内容标识读，变化由事实名通知'
                    return {'资源':上下文.resources}
                return 子上下文.slots.register({
                    'name':'sidebar.right.pane.tab',
                    'key':侧栏聊天.子智能体聊天标识,
                    'children':{'sidebar.chat.conversation':{'kind':'single','scope':'session'}},
                    'inject':注入,
                },侧栏聊天.侧栏聊天标签)
            def 等标签槽()->object:
                '等标签槽声明后再登记'
                return 子上下文.slots.inject('sidebar.right.pane.tab',登记体)
            子上下文.副作用(等标签槽,'ui-subagent: Sidebar chat body')

            def 登记对话()->object:
                '登记嵌入对话'
                def 注入(会话标识:object,*位置参数:object)->dict:
                    '子会话、对话与会话面'
                    绑定=上下文.sessions.binding(会话标识)
                    if 绑定 is None:
                        raise 子智能体错误('ui-subagent: session "'+str(会话标识)+'" is unavailable')
                    对话=上下文.uiConversation.binding(绑定)
                    return {
                        '会话':绑定.session,
                        '对话':对话,
                        '会话面':上下文.sessions,
                    }
                return 子上下文.slots.register({
                    'name':'sidebar.chat.conversation',
                    'inject':注入,
                },侧栏聊天.对话槽面板)
            def 等对话槽()->object:
                '等对话槽声明后再登记'
                return 子上下文.slots.inject('sidebar.chat.conversation',登记对话)
            子上下文.副作用(等对话槽,'ui-subagent: Sidebar Conversation')

        上下文.依赖启动(['resources','sidebarRightTabs'],挂侧栏)

        def 目录动作面(会话标识:object=None,*位置参数:object)->dict:
            '打开子项、侧栏打开、刷新投影，以及这一会话的读取'
            绑定=上下文.sessions.binding(会话标识)
            if 绑定 is None:
                raise 子智能体错误('ui-subagent: session "'+str(会话标识)+'" is unavailable')
            def 打开子(地址:object):
                '主工作区打开'
                上下文.uiWorkspace.openSession(地址)
            def 侧栏打开子(地址:dict):
                '侧栏新窗格打开'
                查询='parent='+百分编码(str(地址['parentSessionId']),safe="-_.!~*'()")+'&mode='+百分编码(str(地址['mode']),safe="-_.!~*'()")
                资源=侧栏聊天.子智能体聊天地址前缀+百分编码(str(地址['childSessionId']),safe="-_.!~*'()")+'?'+查询
                上下文.sidebarRight.openResource(资源,{
                    'kind':'subagentchat',
                    'preferNewPane':True,
                })
            def 刷新投影(父会话标识:object):
                '刷新这一会话的投影'
                上下文.sessions.refreshProjections(父会话标识)
            return {
                'openChild':打开子,
                'openChildAside':侧栏打开子,
                'refreshProjection':刷新投影,
                '会话':绑定.session,
                '会话面':上下文.sessions,
                'uiSession':上下文.uiSession,
            }

        def 登记谱系()->object:
            '标题旁谱系'
            return 上下文.slots.register({
                'name':'conversation.session.header.lineage',
                'inject':目录动作面,
            },子智能体报头谱系.子智能体报头谱系)
        上下文.slots.inject('conversation.session.header.lineage',登记谱系)

        def 登记目录()->object:
            '标题动作带里的下级数量，排在预设标签和后台任务之间'
            return 上下文.slots.register({
                'name':'conversation.session.header.actions',
                'id':'subagent-catalog',
                'order':10,
                'inject':目录动作面,
            },子智能体报头谱系.子智能体名录动作)
        上下文.slots.inject('conversation.session.header.actions',登记目录)

        def 选择只读子智能体(属主:object)->dict|None:
            '一次性历史、未知模式，或父会话离线且子会话已停时认领编写器'
            会话=属主['session'] if isinstance(属主,dict) and 'session' in 属主 else None
            if 会话 == None:
                return None
            子=会话.子智能体
            if 子 is None:
                return None
            if 子['address']['mode']=='unknown':
                return {'reason':'unknown'}
            if 子['address']['mode']=='one-shot':
                return {'reason':'one-shot'}
            if 子.get('parentAvailable') is not False:
                return None
            if 会话.正在运行 is True:
                return None
            return {'reason':'parent-unavailable'}

        def 登记只读()->object:
            '只读编写器'
            return 上下文.slots.register({
                'name':'conversation.composer',
                'priority':-10,
                'select':选择只读子智能体,
            },只读撰写器.只读撰写器)
        上下文.slots.inject('conversation.composer',登记只读)

default=子智能体界面插件
