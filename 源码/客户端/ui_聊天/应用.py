from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...客户端.ui_入口 import 发起页
lazy from ..ui_渲染器 import 挂载工具
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from .聊天设置 import (
    聊天设置命名空间,
    聊天设置配置,
    默认链接打开,
    默认转录视图模式,
)
lazy from .异常 import 聊天错误
lazy from .转录视图 import 转录视图策略
lazy from .呈现策略 import 呈现策略源
lazy from .性能用量 import 性能用量策略
lazy from .会话节点 import 会话节点登记
lazy from .聊天.视图与流程.登记节点渲染器 import 节点渲染器登记
lazy from .聊天.视图与流程.聊天视图组件 import 聊天视图
lazy from .聊天.视图与流程.聊天流程 import 聊天流程
lazy from .聊天.行与项.用户内容 import 用户内容
lazy from .聊天.行与项.统计行 import 活动胶囊,用量胶囊
lazy from .聊天.视图与流程.配额须知宿主 import 配额须知宿主
lazy from .聊天.卡片.审批命令 import 审批命令
lazy from .设置.转录视图行 import 转录视图行
lazy from .设置.链接打开行 import 链接打开行
lazy from .设置.性能用量行 import 性能用量行
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=['聊天界面插件']


@数据类
class 回合过程记录:
    '一份手动展开记录'
    回合:object
    回答步:int
    收起:bool=False


@数据类
class 聊天状态:
    '每份渲染中的会话一份手动展开记录'
    展开记录:list[回合过程记录]=字段(default_factory=list)


class 聊天存储:
    '回合过程的手动展开记录的来源。变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '还没有手动展开记录'
        自身.上下文=上下文
        自身.状态=聊天状态()

    def 读快照(自身)->聊天状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播('chat/changed')

    def 设置回合过程打开(自身,回合:object,回答步:int,打开:bool):
        '记下这一代回答是展开还是收起'
        记录=自身.状态.展开记录
        下标=-1
        序号=0
        for 条目 in 记录:
            if 条目.回合==回合:
                下标=序号
                break
            序号+=1
        下一条=回合过程记录(回合=回合,回答步=回答步,收起=not 打开)
        if 下标<0:
            记录.append(下一条)
        else:
            记录[下标]=下一条
        自身.变了()


class 聊天存储工厂:
    '每份渲染中的会话一份手动展开记录'
    @staticmethod
    def 创建(上下文:上下文)->聊天存储:
        '每份渲染中的会话一份手动展开记录'
        return 聊天存储(上下文)

@数据类
class 额度须知状态:
    '全窗口只有一条额度须知'
    须知:dict|None=None


class 额度须知存储:
    '额度须知的写入与通知'
    def __init__(自身,上下文:上下文):
        '没有须知'
        自身.上下文=上下文
        自身.状态=额度须知状态()

    def 读快照(自身)->dict|None:
        '当前须知。没有就是 None'
        return 自身.状态.须知

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播('chat/quota')

    def 换(自身,须知:dict):
        '换一条须知'
        自身.状态.须知=须知
        自身.变了()

    def 清(自身):
        '收起须知'
        自身.状态.须知=None
        自身.变了()


class 链接打开存储:
    '外链打开方式。变化用 context 广播'
    def __init__(自身,上下文:上下文,初始:str):
        '用宿主已接受的方式开始'
        自身.上下文=上下文
        自身.状态=初始

    def 读快照(自身)->str:
        '当前打开方式'
        return 自身.状态

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播('chat/link-opening')

    def 设(自身,目的地:str):
        '写入打开方式'
        自身.状态=目的地
        自身.变了()


class 聊天界面插件:
    '登记聊天目标、渲染器、统计和额度须知'
    依赖=[
        'slots','sessions','uiWorkspace','uiSession','uiConversation',
        'configForms','sidebarRight',
    ]
    可选依赖=['chatFileMentions']#收束回合的文件提及；缺了就不带提及

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        def 登记设置(子上下文:上下文):
            '设置服务到位后登记 ui-chat 命名空间，客户端才读得到这一份'
            子上下文.settings.登记命名空间(
                聊天设置命名空间,
                聊天设置配置,
                {'base':{'linkOpening':默认链接打开}},
            )
        上下文.依赖启动(['settings'],登记设置)

        额度须知=额度须知存储(上下文)
        额度序号=0
        额度持有=set()
        聊天读表={}
        额度订阅=set()

        def 拆额度():
            '拆掉还活着的额度订阅'
            for 拆 in list(额度订阅):
                拆()

        上下文.副作用(拆额度,'ui-chat: live quota notices')

        def 取聊天读(绑定:object)->object:
            '一份会话绑定一份聊天读订。额度失败只在新追加时公布'
            标识=id(绑定)
            已有=聊天读表.get(标识)
            if 已有 is not None:
                return 已有
            def 听追加():
                '只把新追加的额度错误收成一条全窗口须知'
                nonlocal 额度序号
                快照=绑定.eventSource.读快照()
                变化=快照.get('change') if isinstance(快照,dict) else None
                if not isinstance(变化,dict) or 变化.get('kind')!='append':
                    return
                for 项 in 变化.get('entries') or []:
                    事件=项.get('event') if isinstance(项,dict) else None
                    if not isinstance(事件,dict) or 事件.get('type')!='turn/end':
                        continue
                    数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
                    原因=数据.get('reason') if isinstance(数据.get('reason'),dict) else {}
                    if 原因.get('kind')!='error':
                        continue
                    错误=原因.get('error') if isinstance(原因.get('error'),dict) else {}
                    码=错误.get('code')
                    #turn/end 落盘的 error.code。额度类才发须知，码原样带上
                    if len(额度持有)>0 or 码 not in ('QUOTA','ACCOUNT_QUOTA'):
                        continue
                    额度序号+=1
                    额度须知.换({'code':码,'seq':额度序号})

            def 挂额度()->可调用:
                '绑定还在就听事件源'
                停止=绑定.eventSource.订(听追加)

                def 拆():
                    '停止监听并忘掉这份源'
                    停止()
                    if 标识 in 聊天读表:
                        del 聊天读表[标识]
                    额度订阅.discard(拆)

                return 拆

            拆=绑定.ctx.副作用(挂额度,'ui-chat: Provider binding quota notices')
            额度订阅.add(拆)
            目标=上下文.uiConversation.binding(绑定).target('chat')
            聊天读表[标识]=目标
            return 目标

        def 会话读订(绑定:object)->dict:
            '一份会话的服务对象。聊天另有来源，不在这里凑'
            对话=上下文.uiConversation.binding(绑定)
            return {
                '会话':绑定.session,
                '对话绑定':对话,
                '投影':绑定.session.projections,
            }

        def 会话源(会话标识:str)->dict:
            '一份会话在槽注入面上的全部读法。未知会话直接失败'
            绑定=上下文.sessions.binding(会话标识)
            if 绑定 is None:
                聊天错误.抛未知会话(会话标识)
            源=会话读订(绑定)
            源['聊天目标']=取聊天读(绑定)
            源['会话面']=上下文.sessions
            return 源

        会话节点登记.登记会话节点(上下文)

        聊天存储=聊天存储工厂.创建(上下文)
        聊天设置=上下文.configForms.get(聊天设置命名空间)
        初始打开=聊天设置.读描述()
        初始值=初始打开.get('value') if isinstance(初始打开,dict) else None
        打开=初始值.get('linkOpening') if isinstance(初始值,dict) and 初始值.get('linkOpening') is not None else 默认链接打开
        链接打开=链接打开存储(上下文,打开)

        def 同步打开():
            '宿主接受的打开方式写回本地'
            快照=聊天设置.读描述()
            值=快照.get('value') if isinstance(快照,dict) else None
            已接受=值.get('linkOpening') if isinstance(值,dict) else None
            if 已接受 is not None:
                链接打开.设(已接受)

        def 订打开()->可调用:
            '宿主打开方式变化时写回本地'
            return 上下文.configForms.订变化(同步打开)

        上下文.副作用(订打开,'ui-chat: link opening')

        def 等浏览器页签(范围:上下文)->object:
            '有右侧浏览器页签时才登记链接打开方式'
            页签=范围.sidebarRightTabs

            def 设打开(目的地:str):
                '先改本地，再写宿主。写失败也留着这次选择'
                链接打开.设(目的地)
                try:
                    聊天设置.set('linkOpening',目的地)
                except Exception:
                    return

            def 注入(*位置参数:object)->dict:
                '链接打开行要的服务对象与写入'
                return {
                    '链接打开':链接打开,
                    '页签':页签,
                    'setLinkOpening':设打开,
                }

            def 登记()->object:
                '通用设置里的链接打开行'
                return 范围.slots.register({
                    'name':'settings.general.item',
                    'id':'link-opening',
                    'order':17,
                    'inject':注入,
                },链接打开行)

            return 范围.slots.inject('settings.general.item',登记)

        上下文.依赖启动(['sidebarRightTabs'],等浏览器页签)
        #上游一个浏览器页跑一份 apply；这棵插件树却服务很多页，槽登记是进程级的，只能在这里做一次。
        #把登记搬进页面到达钩子会让第二页撞上 "already has a definition"
        转录=转录视图策略(上下文,聊天设置,默认转录视图模式)
        呈现=呈现策略源.导出(上下文,转录)
        性能=性能用量策略(上下文,聊天设置)

        def 拆策略():
            '拆掉两份已接受值订阅'
            转录.dispose()
            性能.dispose()

        上下文.副作用(拆策略,'ui-chat: chat strategies')
        节点渲染器登记.登记聊天节点渲染器(上下文,性能,呈现)
        上下文.slots.registerFactory({
            'name':'conversation.chat.user.content',
            'scope':'session',
            'children':{'conversation.chat.user.images':{'kind':'single','scope':'session'}},
        },用户内容)

        def 认桌面壳(页面:页面|None):
            '桌面壳用标准转录档。桌面归属是部署常量，第一页定性就够'
            if 页面 is None:
                raise 聊天错误('调用方没有传入页面')
            if getattr(页面.窗口,'dshDesktop',None) == None:
                return
            转录.默认模式='standard'
            转录.采纳()

        挂载工具.挂接上页面(上下文,认桌面壳,'ui-chat: 桌面转录档')

        def 设性能(模式:str):
            '改性能与用量档'
            性能.setMode(模式)

        def 性能注入(*位置参数:object)->dict:
            '性能行要的服务对象与写入'
            return {
                '性能用量':性能,
                'setPerformanceUsage':设性能,
            }

        def 挂性能()->object:
            '通用设置里的性能行'
            return 上下文.slots.register({
                'name':'settings.general.item',
                'id':'performance-usage',
                'order':30,
                'inject':性能注入,
            },性能用量行)

        上下文.slots.inject('settings.general.item',挂性能)

        def 设转录(模式:str):
            '改工作步骤展示'
            转录.setMode(模式)

        def 设收起(时机:str):
            '改收起时机'
            转录.setCollapseTiming(时机)

        def 转录注入(*位置参数:object)->dict:
            '转录行要的服务对象与写入'
            return {
                '转录':转录,
                'setTranscriptView':设转录,
                'setCollapseTiming':设收起,
            }

        def 挂转录()->object:
            '通用设置里的工作步骤行'
            return 上下文.slots.register({
                'name':'settings.general.item',
                'id':'transcript-view',
                'order':12,
                'inject':转录注入,
            },转录视图行)

        上下文.slots.inject('settings.general.item',挂转录)

        def 聊天流注入(会话标识:str,*位置参数:object)->dict:
            '聊天流这一格的读法。节点与分组从整份快照读'
            源=会话源(会话标识)
            源['呈现']=呈现
            return 源

        def 挂流()->object:
            '聊天流。未知会话直接失败'
            return 上下文.slots.register({
                'name':'conversation.chat.flow',
                '存储':聊天存储,
                'children':{
                    'conversation.chat.node':{'kind':'keyed','scope':'session'},
                },
                'inject':聊天流注入,
            },聊天流程)

        上下文.slots.inject('conversation.chat.flow',挂流)

        def 挂视图()->object:
            '对话视图里的聊天'

            def 视图标签()->str:
                '页签标题'
                return '对话'

            def 注入(会话标识:str,*位置参数:object)->dict:
                '打开文件、外链、历史和分支都从这里出去'
                绑定=上下文.sessions.binding(会话标识)
                if 绑定 is None:
                    聊天错误.抛未知会话(会话标识)
                会话=绑定.session
                源=会话源(会话标识)
                源['呈现']=呈现

                def 文件提及(业主:object)->object:
                    '收束回合的文件提及'
                    服务=上下文.获取服务('chatFileMentions',False)
                    if 服务 is None:
                        return None
                    return 服务.forClosing(业主,会话标识)

                def 打开文件(路径:str,选项:dict|None=None):
                    '文件进右侧栏。行号是导航参数'
                    列表=上下文.sessions.list.取快照()
                    按标识=列表.get('byId') if isinstance(列表,dict) else {}
                    记录=按标识.get(会话标识) if isinstance(按标识,dict) else None
                    工作目录=记录.get('cwd') if isinstance(记录,dict) else None
                    地址=工作区路径工具.文件地址为(会话标识,工作目录,路径)
                    if not isinstance(选项,dict) or 选项.get('line') is None:
                        上下文.sidebarRight.openResource(地址)
                    else:
                        上下文.sidebarRight.openResource(地址,{'params':{'line':选项['line']}})

                def 打开外链(网址:str):
                    '侧栏浏览器在，并且偏好是侧栏，就在侧栏打开'
                    页签=上下文.获取服务('sidebarRightTabs',False)
                    有浏览器=页签 is not None and 页签.get('browser') is not None
                    if 链接打开.读快照()=='sidebar' and 有浏览器:
                        上下文.sidebarRight.打开标签('browser',{'params':{'url':网址}})
                        return
                    页=发起页()
                    if 页 is None:
                        raise 聊天错误('打开外链的调用没有发起的页面')
                    页.窗口.open(网址,'_blank','noopener,noreferrer')

                def 加载更早():
                    '再取一页更早的历史'
                    会话.loadOlder()

                def 加载直到(序号:object)->object:
                    '加载到这一条'
                    return 会话.loadThrough(序号)

                def 加载图片(附件:object)->object:
                    '按会话取图片地址'
                    return 上下文.uiConversation.imageUrl(会话标识,附件)

                def 看图片(附件:object)->object:
                    '已经有的图片地址'
                    return 上下文.uiConversation.peekImageUrl(会话标识,附件)

                加载图片.peek=看图片

                def 在此分支(序号:object):
                    '从已完成回合分出新会话。失败就留在原视图'
                    try:
                        子标识=上下文.sessions.fork({
                            'sessionId':会话标识,
                            'atSeq':序号,
                            'increaseTitle':True,
                        })
                        上下文.uiWorkspace.openSession(子标识)
                    except Exception:
                        return

                源['fileMentions']=文件提及
                源['openFile']=打开文件
                源['openExternalLink']=打开外链
                源['loadOlder']=加载更早
                源['loadThrough']=加载直到
                源['loadImage']=加载图片
                源['forkAt']=在此分支
                return 源

            return 上下文.slots.register({
                'name':'conversation.view',
                'id':'chat',
                'order':0,
                'label':视图标签,
                'children':{
                    'conversation.chat.flow':{'kind':'single','scope':'session'},
                },
                '存储':聊天存储,
                'inject':注入,
            },聊天视图)

        上下文.slots.inject('conversation.view',挂视图)

        def 挂须知()->object:
            '额度须知挂在全窗口遮罩上'

            def 关掉():
                '清掉持有并收起须知'
                额度持有.clear()
                额度须知.清()

            def 保持打开()->可调用:
                '没有活须知就不再持有。有的话返回释放这一次持有的函数'
                if 额度须知.读快照() is None:
                    def 空释放():
                        '没有须知可留'
                        return
                    return 空释放
                令牌=object()
                额度持有.add(令牌)

                def 释放():
                    '只释放这一次持有'
                    额度持有.discard(令牌)

                return 释放

            def 注入(*位置参数:object)->dict:
                '须知宿主要的服务对象与动作'
                return {
                    '须知':额度须知,
                    'dismissNotice':关掉,
                    'keepNoticeOpen':保持打开,
                }

            return 上下文.slots.register({
                'name':'shell.overlay',
                'id':'chat.quota-notice',
                'children':{'shell.quota-notice':{'kind':'chain','scope':'root'}},
                'inject':注入,
            },配额须知宿主)

        上下文.slots.inject('shell.overlay',挂须知)

        def 统计注入(会话标识:str,*位置参数:object)->dict:
            '两颗胶囊共用用量档、整份聊天和投影'
            源=会话源(会话标识)
            return {
                '性能用量':性能,
                '聊天目标':源['聊天目标'],
                '投影':源['投影'],
            }

        def 挂坞():
            '活动胶囊和用量胶囊各占一个坞位'
            yield 上下文.slots.register({
                'name':'conversation.composer.dock',
                'id':'activity',
                'order':0,
                'inject':统计注入,
            },活动胶囊)
            yield 上下文.slots.register({
                'name':'conversation.composer.dock',
                'id':'usage',
                'order':1,
                'inject':统计注入,
            },用量胶囊)

        上下文.slots.inject('conversation.composer.dock',挂坞)

        def 挂审批()->object:
            '审批详情用命令卡'
            def 注入(会话标识:str,*位置参数:object)->dict:
                '审批详情要的聊天快照'
                源=会话源(会话标识)
                return {'聊天目标':源['聊天目标']}

            def 登记()->object:
                '登记审批详情'
                return 上下文.slots.register({
                    'name':'conversation.approval.detail',
                    'inject':注入,
                },审批命令)
            return 上下文.slots.inject('conversation.approval.detail',登记)

        上下文.副作用(挂审批,'ui-chat: approval detail')

default=聊天界面插件
