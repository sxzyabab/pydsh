'cordis 面板的槽位登记与清单读取'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    ui_动作行,
    ui_定义行,
    ui_面板,
    槽位,
    ui_运行行,
)
lazy from ..cordis服务端 import 插件未在运行
lazy from .状态 import 清单变了,运行卡变了,清单快照,运行卡指针
if 仅类型检查:
    from ...依赖.cordis import 上下文


class 静态表源:
    '本页没有对应服务时的空表。永远是同一份'
    def __init__(自身,值:object):
        '记下这一份常量'
        自身.值=值

    def 读快照(自身)->object:
        '两次读之间是同一个对象'
        return 自身.值


class 清单源:
    '面板与工具行共用的清单快照。发布时广播'
    def __init__(自身,上下文:上下文):
        '状态长在字段上，事件名固定'
        自身.上下文=上下文
        自身.快照=清单快照((),(),False)

    def 读快照(自身)->清单快照:
        '当前清单'
        return 自身.快照

    def 发布(自身,下一:清单快照):
        '换上新快照并广播'
        自身.快照=下一
        自身.上下文.广播(清单变了)


class 运行卡仓:
    '这一会话的运行卡指针。观察时换快照并广播'
    def __init__(自身,上下文:上下文):
        '键到最新指针'
        自身.上下文=上下文
        自身.指针表={}
        自身.缓存=None

    def 读快照(自身)->dict:
        '两次变更之间是同一份表'
        if 自身.缓存 is None:
            自身.缓存=dict(自身.指针表)
        return 自身.缓存

    def 观察(自身,指针:运行卡指针):
        '只有更大的日志序号能替换'
        当前=自身.指针表[指针.键] if 指针.键 in 自身.指针表 else None
        if 当前 is not None and 当前.序号>=指针.序号:
            return
        自身.指针表[指针.键]=指针
        自身.缓存=None
        自身.上下文.广播(运行卡变了)


class 面板插件:
    '登记清单、工具行和侧栏面板'
    依赖=['slots','dynamicCordisRunner','sessionController','uiSession']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记清单源、工具行与侧栏面板三类槽位；清单只在本页缓存，权威在宿主'
        上下文=自身.上下文
        宿主=上下文.dynamicCordisRunner#宿主运行器

        def 查找会话智能体(会话标识:object)->object:
            '把会话标识解析成这一棵树上的智能体'
            结果=上下文.sessionController.解析智能体(会话标识)#解析
            if isinstance(结果,dict) and 'agent' in 结果:#有智能体
                return 结果['agent']#智能体
            if isinstance(结果,dict) and 'error' in 结果:#拒绝
                raise 结果['error']#原错误
            raise RuntimeError('cordis: session '+str(会话标识)+' has no agent')#没有

        def 说明错误(错误:object)->str:
            '异常收成面板上的一句'
            return str(getattr(错误,'code',''))+': '+str(getattr(错误,'message',错误))#码和消息

        def 停止(会话标识:object,插件标识:object)->dict:
            '经宿主停止。没在跑也算成功'
            try:#方法失败收成消息
                值=宿主.从面板停止(查找会话智能体(会话标识),插件标识)#业务结果
            except Exception as 错误:#调用失败
                return {'ok':False,'message':说明错误(错误)}#失败
            if 值['ok'] or ('reason' in 值 and 值['reason']=='not-running'):#成功或本来没跑
                return {'ok':True}#成功
            return {'ok':False,'message':值['message']}#失败消息

        def 移除(会话标识:object,插件标识:object)->dict:
            '经宿主移除插件和全部包'
            try:#方法失败收成消息
                值=宿主.从面板取消定义(查找会话智能体(会话标识),插件标识)#业务结果
            except Exception as 错误:#调用失败
                return {'ok':False,'message':说明错误(错误)}#失败
            if 值['ok']:#成功
                return {'ok':True}#成功
            return {'ok':False,'message':值['message']}#失败消息

        def 拉清单()->object:
            '读取整帧插件清单'
            return 宿主.盘点()#行

        def 清单读失败(错误:object):
            '把读取失败记到日志'
            上下文.日志.警告('ui-cordis: 读取 Cordis 插件清单失败',错误)

        清单=清单源(上下文)#面板与工具行共用的清单
        飞行中=False#正在读时不再另起一次
        世代号=0#本页代一直是 0

        def 刷新():
            '没有在读才再读。重置过的那一次不发布'
            nonlocal 飞行中
            #已经在读就不再起一次
            if 飞行中:
                return
            发出=世代号
            飞行中=True
            try:
                try:
                    行=拉清单()
                except Exception as 错误:
                    #代对不上说明重置过，这次结果丢掉
                    if 发出!=世代号:
                        return
                    清单读失败(错误)
                    #空消息用上游那句；失败时原来的行还留着
                    消息=str(错误) if str(错误)!='' else '读取 cordis 清单失败'
                    当前=清单.读快照()
                    清单.发布(清单快照(当前.行列表,当前.已移除,当前.已读,消息))
                    return
                if 发出!=世代号:
                    return
                #上一份里消失的插件记成已移除
                当前=清单.读快照()
                已移除=list(当前.已移除)
                活着=set()
                for 行项 in 行:
                    活着.add(行项.插件标识)
                for 先前 in 当前.行列表:
                    if 先前.插件标识 not in 活着:
                        已移除.append(先前.插件标识)
                清单.发布(清单快照(tuple(行),tuple(已移除),True))
            finally:
                #这一代还有效才放开，重置过的那次不能清掉新的飞行标记
                if 发出==世代号:
                    飞行中=False

        def 退役(插件标识:object):
            '页面上移除成功后先从行里拿掉，并记入已移除'
            当前=清单.读快照()
            已移除=list(当前.已移除)
            if 插件标识 not in 已移除:
                已移除.append(插件标识)
            留下=[]
            for 行项 in 当前.行列表:
                if 行项.插件标识!=插件标识:
                    留下.append(行项)
            清单.发布(清单快照(tuple(留下),tuple(已移除),当前.已读,当前.错误))

        已加载=静态表源(())#本页已加载没有对应服务
        空表=静态表源(())#活动、错误、渲染失败同样没有

        def 包上线(_包:object):
            '有包公告就重读'
            刷新()#重读

        def 包撤回(_撤回:object):
            '有撤回就重读'
            刷新()#重读

        def 新运行请求(请求:dict):
            '清单里还没有这个插件才重读'
            插件=请求['pluginId']#插件
            已有=False#是否已有行
            for 行项 in 清单.读快照().行列表:
                if 行项.插件标识==插件:
                    已有=True#不用读
                    break#停
            if not 已有:#缺行
                刷新()#重读

        def 请求已落定(_已决议:object):
            '审批落定就重读'
            刷新()#重读

        上下文.监听('cordis/dynamic-package',包上线)#包公告
        上下文.监听('cordis/dynamic-retract',包撤回)#撤回
        上下文.监听('cordis/request-run',新运行请求)#新的运行请求
        上下文.监听('cordis/request-run-resolved',请求已落定)#请求落定
        会话仓={}#每个会话一份运行卡索引

        def 运行卡面(会话标识:object,*位置参数:object)->dict:
            '这个会话的运行卡共用一份索引'
            仓=会话仓.get(会话标识)#已有
            if 仓 is None:#第一次
                仓=运行卡仓(上下文)
                会话仓[会话标识]=仓#留下
            def 交给索引(指针:运行卡指针):
                '把这张成功的运行卡交给索引'
                仓.观察(指针)
            return {
                '清单':清单,
                '已加载':已加载,
                '运行卡':仓,
                '活动运行':空表,
                'onObserveRunCard':交给索引,
            }#运行卡面

        def 面板停止(会话标识:object,插件标识:object)->dict:
            '停止后重读清单'
            结果=停止(会话标识,插件标识)#停止
            刷新()#重读
            return 结果#交给面板

        def 面板移除(会话标识:object,插件标识:object)->dict:
            '移除成功就先从清单拿掉，然后再重读'
            结果=移除(会话标识,插件标识)#移除
            if 结果['ok']:#成功
                退役(插件标识)#先拿掉
            刷新()#重读
            return 结果#交给面板

        def 面板批准(请求号:object,批后续:object)->object:
            '本页审批面没有对应服务'
            return None#不造空服务

        def 面板拒绝(请求号:object)->object:
            '本页审批面没有对应服务'
            return None#不造空服务

        def 面板运行(请求:dict)->dict:
            '按清单上的会话运行宿主半'
            return 宿主.运行(查找会话智能体(请求['agentId']),请求['pluginId'],请求['packageId'],请求['mode'])#运行

        def 面板刷新():
            '重读清单'
            刷新()#重读

        def 面板注入(*位置参数:object)->dict:
            '面板要的服务对象与动作'
            return {
                '清单':清单,
                '活动运行':空表,
                '运行错误':空表,
                '已加载':已加载,
                '渲染失败':空表,
                'uiSession':上下文.uiSession,
                'onApprove':面板批准,
                'onDecline':面板拒绝,
                'onRun':面板运行,
                'onStop':面板停止,
                'onRemove':面板移除,
                'onRefresh':面板刷新,
            }#面

        def 登记面板()->object:
            '登记到侧栏底部'
            return 上下文.slots.register({
                'name':'sidebar.footer.action',
                'id':'cordis-panel',
                'inject':面板注入,
            },ui_面板.面板)#面板

        上下文.slots.inject('sidebar.footer.action',登记面板)#等槽声明

        def 定义卡面(*位置参数:object)->dict:
            '定义卡只看清单和已加载'
            return {
                '清单':清单,
                '已加载':已加载,
            }#面

        def 登记定义行()->object:
            '登记定义工具行'
            return 上下文.slots.register({
                'name':'tool.call.toolview',
                'key':'cordis_define',
                'inject':定义卡面,
            },ui_定义行.定义行)#定义行

        上下文.slots.inject('tool.call.toolview',登记定义行)#等槽声明

        def 登记运行行()->object:
            '登记运行工具行，并声明包的业务视图槽'
            return 上下文.slots.register({
                'name':'tool.call.toolview',
                'key':'cordis_run',
                'children':{槽位.业务视图槽:{'kind':'keyed','scope':'session'}},
                'inject':运行卡面,
            },ui_运行行.运行行)#运行行

        上下文.slots.inject('tool.call.toolview',登记运行行)#等槽声明

        def 登记动作行():
            '停止和移除共用一行，卸下时按相反顺序拆'
            yield 上下文.slots.register({
                'name':'tool.call.toolview',
                'key':'cordis_stop',
            },ui_动作行.动作行)#停止
            yield 上下文.slots.register({
                'name':'tool.call.toolview',
                'key':'cordis_undefine',
            },ui_动作行.动作行)#移除

        上下文.slots.inject('tool.call.toolview',登记动作行)#等槽声明

default=面板插件
