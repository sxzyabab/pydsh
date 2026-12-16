'一张签在布局之外还带着导航和自己能做的动作'
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from uuid import uuid4 as 随机标识
from ...ui_停靠套件 import 查找标签窗格
from ..异常 import 右侧侧栏错误

__all__=['标签域','取消信号','页签动作','导航值']


class 导航值:
    '一张签当前指向的地址。读方按需再读'
    def __init__(自身,初值):
        '初值就是这一轮导航'
        自身.状态=初值

    def 读快照(自身):
        '当前导航'
        return 自身.状态

    def 设(自身,下一):
        '换一份导航'
        自身.状态=下一


@数据类(frozen=True)
class 页签动作:
    '一张签能做的事。回调都绑在这张签所在的会话上'
    绑定命令:可调用
    打开资源:可调用
    打开标签:可调用
    关闭标签:可调用


class 取消信号:
    '一张签的寿命。关掉或撤销会取消，取消后订阅方立即收到 abort'
    def __init__(自身):
        '起初未取消'
        自身.aborted=False
        自身.reason=None
        自身._监听=[]

    def addEventListener(自身,类型,回调,选项=None):
        '只支持 abort。已取消时按注册即触发交付一次'
        if 类型!='abort':
            return
        只一次=isinstance(选项,dict) and 选项.get('once')
        if 自身.aborted:
            回调()
            return
        自身._监听.append((回调,只一次))

    def removeEventListener(自身,类型,回调,选项=None):
        '摘掉这次登记'
        if 类型!='abort':
            return
        自身._监听=[项 for 项 in 自身._监听 if 项[0] is not 回调]

    def 取消(自身,原因=None):
        '置位并交付一次。重复调用不再交付'
        if 自身.aborted:
            return
        自身.aborted=True
        自身.reason=原因
        待交付=list(自身._监听)
        自身._监听=[]
        for 回调,只一次 in 待交付:
            回调()


class 标签域:
    '按会话和签标识持有出现次'

    def __init__(自身,导航器,钉住):
        '导航器负责再打开和关闭。钉住在第一次同步时叫一次'
        自身.导航器=导航器
        自身.钉住=钉住
        自身.按会话={}

    def 同步(自身,会话标识,布局):
        '对照这份已提交布局：消失的跑回调，新的钉住'
        持有=自身._会话(会话标识)
        for 标签标识,出现 in list(持有.items()):
            if 标签标识 in 布局['tabs']:
                continue
            del 持有[标签标识]
            出现['signal'].取消()#签没了，正文和保留结束
            for 回调 in list(出现.get('回调',())):
                回调()
        for 签 in 布局['tabs'].values():
            出现=持有.get(签['id'])
            if 出现 is None:
                出现=自身._持有(会话标识,签['id'],{'address':签['contentId'],'params':None,'revision':0})
            窗=查找标签窗格(布局,签['id'])
            出现['paneId']=窗['id'] if 窗['host']=='dock' else None
            if 出现['pinned']:
                continue
            出现['pinned']=True
            自身.钉住(出现['navigation'].读快照()['address'],出现['signal'])

    def 出现(自身,会话标识,标签):
        '读已经调和过的出现次'
        表=自身.按会话.get(会话标识)
        出现=None if 表 is None else 表.get(标签['id'])
        if 出现 is None:
            raise 右侧侧栏错误('右侧侧栏：会话 "'+str(会话标识)+'" 里标签 "'+str(标签['id'])+'" 没有已提交的出现')
        return 出现

    def 导航(自身,会话标识,标签标识,目标):
        '记下这次打开落在哪张签上'
        已有=自身._会话(会话标识).get(标签标识)
        if 已有 is None:
            自身._持有(会话标识,标签标识,{'address':目标['address'],'params':目标.get('params'),'revision':1})
            return
        修订=已有['navigation'].读快照()['revision']+1
        已有['navigation'].设({'address':目标['address'],'params':目标.get('params'),'revision':修订})

    def 拆除(自身):
        '卸载时取消全部出现次，再跑它们的回调'
        for 持有 in 自身.按会话.values():
            for 出现 in 持有.values():
                出现['signal'].取消()
                for 回调 in list(出现.get('回调',())):
                    回调()
        自身.按会话.clear()

    def _会话(自身,会话标识):
        '取或建这个会话的桶'
        持有=自身.按会话.get(会话标识)
        if 持有 is None:
            持有={}
            自身.按会话[会话标识]=持有
        return 持有

    def _持有(自身,会话标识,标签标识,导航):
        '建一次出现'
        回调表=[]
        导航器=自身.导航器
        出现盒={}

        def 放置(选项):
            '没点名的窗用这张签现在所在的停靠窗'
            结果={}
            if 选项.get('replaceTab'):
                结果['replaceTab']=标签标识
            elif 出现盒.get('paneId') is not None:
                结果['paneId']=出现盒['paneId']
            if 选项.get('paneId') is not None:
                结果['paneId']=选项['paneId']
            if 'preferNewPane' in 选项:
                结果['preferNewPane']=选项['preferNewPane']
            if 'revealIfOpened' in 选项:
                结果['revealIfOpened']=选项['revealIfOpened']
            return 结果

        def 绑定命令(命令):
            '后来的正文不会被先来的拆除摘掉'
            出现盒['commands']=命令

            def 释放():
                '只摘自己这份命令'
                if 出现盒.get('commands') is 命令:
                    出现盒['commands']={}
                if 释放 in 回调表:
                    回调表.remove(释放)

            回调表.append(释放)
            return 释放

        def 打开资源(地址,选项=None):
            '从这张签再开一个资源'
            用=选项 if 选项 is not None else {}
            放置结果=放置(用)
            if 'params' in 用:
                放置结果['params']=用['params']
            导航器.在会话打开资源(会话标识,地址,放置结果)

        def 打开标签(种类,选项=None):
            '从这张签再开一个页面种类'
            用=选项 if 选项 is not None else {}
            放置结果=放置(用)
            if 'params' in 用:
                放置结果['params']=用['params']
            导航器.在会话打开标签(会话标识,种类,放置结果)

        def 关闭():
            导航器.在会话关闭(会话标识,标签标识)

        出现={
            'id':str(随机标识()),
            'sessionId':会话标识,
            'tabId':标签标识,
            'commands':{},
            '回调':回调表,
            'navigation':导航值(导航),
            'signal':取消信号(),#正文保留和资源钉住听它
            'paneId':None,
            'pinned':False,
            'tabActions':页签动作(
                绑定命令=绑定命令,
                打开资源=打开资源,
                打开标签=打开标签,
                关闭标签=关闭,
            ),
        }
        出现盒.update(出现)
        自身._会话(会话标识)[标签标识]=出现盒
        return 出现盒
