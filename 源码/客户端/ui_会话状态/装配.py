'会话状态的界面入口。同进程里先确保宿主服务在，再装状态表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from threading import Thread as 线程
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_渲染器 import 挂载工具
lazy from ...工具.线程调度 import 线程调度器
lazy from .服务 import 会话状态服务
lazy from . import 模型,确认,状态,阅读
lazy from .状态 import 界面会话状态
lazy from .确认 import 确认工具,帧等待毫秒
lazy from .异常 import 会话状态不可用错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=['模型','确认','状态','阅读','会话状态入口插件']

class 会话状态入口插件:
    '启动阅读记录服务，再装界面状态表'
    依赖=['sessions','sessionPersistence','slots','uiSession']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        上下文.启动插件(会话状态服务)
        宿主阅读=上下文.get('sessionStatus')#同插件刚启动的子纤程提供，只能按名找
        if 宿主阅读 is None:
            raise 会话状态不可用错误(
                '会话状态服务没有起来：界面状态表要读宿主的阅读记录才能工作',
                {},RuntimeError('sessionStatus 未提供'))
        表=界面会话状态(上下文,上下文.sessions,上下文.uiSession.读全部待处理,宿主阅读)
        阅读模型=表.阅读

        def 页面到了(页面:页面):
            '这一页上的焦点和可见性'
            会话面=上下文.sessions
            窗口=页面.窗口
            文档=窗口.document
            选定={'标识':None}
            绑定盒={'当前':None}
            def 空退订():
                '还没有会话订阅'
                return None
            退绑定={'函数':空退订}
            进入={'标识':None}
            尝试回合={'值':None}
            帧盒={'值':None}
            活跃={'值':True}
            进行中={'值':False}
            def 可见()->bool:
                '页面可见并且窗口有焦点'
                return 文档.visibilityState=='visible' and 文档.hasFocus()
            def 确认():
                '基线就绪、会话打开、正文里已经有这个回合，才向宿主确认'
                快照=阅读模型.读快照()
                标识=选定['标识']
                记录=None if 标识 is None else 快照.记录.get(标识)
                绑定=绑定盒['当前']
                if 可见() is not True or 快照.就绪 is not True or 绑定 is None:
                    return
                if 确认工具.打开状态(绑定.session)!='open':
                    return
                if 记录 is None or 进行中['值'] or 尝试回合['值']==记录['completedTurn']:
                    return
                要清=进入['标识']==记录['sessionId']
                if 要清 is not True and 记录['completedTurn']<=记录['readTurn']:
                    return
                回合=记录['completedTurn']
                if 回合==0:
                    已到=True
                else:
                    已到=False
                    for 事件 in 绑定.session.loadThrough(float('inf')):
                        数据=事件.get('data') if isinstance(事件,dict) else None
                        if not isinstance(数据,dict) or 'turn' not in 数据:
                            continue
                        if 事件['type']=='turn/end' and 数据['turn']>=回合:
                            已到=True
                            break
                        if 事件['type']=='turn/start' and 数据['turn']>回合:
                            已到=True
                            break
                if 已到 is not True:
                    return
                尝试回合['值']=记录['completedTurn']
                进入['标识']=None
                进行中['值']=True
                try:
                    阅读模型.确认(记录['sessionId'],记录['completedTurn'],要清)
                except Exception as 错误:
                    上下文.日志.警告('ui-session-status: 阅读确认没能写上，重新打开会话可刷新状态',错误)
                finally:
                    进行中['值']=False
                排程()
            def 排程():
                '可见时等一拍再确认。已经排过就不重复排'
                if 活跃['值'] is not True or 帧盒['值'] is not None or 可见() is not True:
                    return
                def 帧到():
                    '这一拍之后再确认'
                    帧盒['值']=None
                    确认()
                帧盒['值']=线程调度器.排期(帧等待毫秒,帧到)
            def 落定进入():
                '基线里这会话已经没有手动未读，就不必再清'
                快照=阅读模型.读快照()
                标识=进入['标识']
                if 快照.就绪 is not True or 标识 is None:
                    return
                记录=快照.记录.get(标识)
                if not isinstance(记录,dict) or 记录.get('manualUnread') is not True:
                    进入['标识']=None
            def 更新():
                '主视图换会话时记下进入，并重新订阅这一份绑定'
                列表=会话面.list.取快照()
                标识=None
                for 行 in 列表['byId'].values():
                    保留=行.get('retainedBy') if isinstance(行.get('retainedBy'),dict) else {}
                    主=保留.get('mainView')
                    if 主 is None:
                        主=0
                    if 主>0:
                        标识=行.get('id')
                        break
                下一=None if 标识 is None else 会话面.binding(标识)
                if 标识!=选定['标识'] or 下一 is not 绑定盒['当前']:
                    退绑定['函数']()
                    if 标识!=选定['标识']:
                        进入['标识']=标识
                        落定进入()
                    选定['标识']=标识
                    绑定盒['当前']=下一
                    尝试回合['值']=None
                    订会话=getattr(下一.session,'订',None) if 下一 is not None else None
                    if 订会话 is None:
                        退绑定['函数']=空退订
                    else:
                        退绑定['函数']=订会话(排程)
                排程()
            def 聚焦(_事件:object|None=None):
                '重新得到焦点后允许再确认当前回合。可见性、聚焦与失焦都走这里'
                尝试回合['值']=None
                排程()
            def 寿命()->可调用:
                '卸下列表、阅读和页面监听'
                退列表=会话面.list.订(更新)
                退阅读=上下文.监听('session-status/reading-changed',落定并排程)
                文档.addEventListener('visibilitychange',聚焦)
                窗口.addEventListener('focus',聚焦)
                窗口.addEventListener('blur',聚焦)
                更新()
                def 拆():
                    '停止确认并卸下监听'
                    活跃['值']=False
                    退列表()
                    退阅读()
                    退绑定['函数']()
                    文档.removeEventListener('visibilitychange',聚焦)
                    窗口.removeEventListener('focus',聚焦)
                    窗口.removeEventListener('blur',聚焦)
                    if 帧盒['值'] is not None:
                        帧盒['值']()
                        帧盒['值']=None
                return 拆
            def 落定并排程(*_忽略:object):
                '阅读记录变了就重看进入标记，并再排一次确认'
                落定进入()
                排程()
            上下文.副作用(寿命,'session-status: visible reading acknowledgement')

        挂载工具.挂接上页面(上下文,页面到了,'ui-session-status: 确认钩子')
        def 消费():
            '基线替换整份，变更只收一条。失败则停止写入并等下一代表'
            try:
                for 帧 in 宿主阅读.follow():
                    if 帧['type']=='baseline':
                        阅读模型.替换(帧['items'])
                    elif 帧['type']=='changed':
                        阅读模型.接受(帧['state'])
            except Exception as 错误:
                阅读模型.断开()
                上下文.日志.警告('ui-session-status: 提醒没能同步，重新加载页面后再连接',错误)
        线=线程(target=消费,daemon=True)#跟随读取堵在条件变量上，进程退出不等它
        线.start()
        def 拆流()->可调用:
            '叫醒阅读线程并禁止再写'
            def 拆():
                '结束跟随。已经在队列里的帧被丢掉'
                宿主阅读.停止跟随()
                阅读模型.断开()
            return 拆
        上下文.副作用(拆流,'session-status: reading follow')

default=会话状态入口插件
