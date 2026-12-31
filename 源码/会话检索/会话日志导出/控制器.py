'会话页眉按钮和 /export 共用的下载状态。日志在这一棵服务端树上读，浏览器只负责收下 ZIP'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import urllib.parse
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from .归档 import 导出依赖,会话日志文本工具,会话日志归档工具
lazy from .路由列表 import 会话日志导出路由
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['下载状态','会话日志下载控制器','下载状态变了']
下载状态变了='session-log-download/changed'#控制器一次写入广播一次


@数据类(frozen=True)
class 准备中条目:
    '这一会话的导出正在服务端准备'
    打开:bool=True

    def 收起(自身)->准备中条目:
        '只把打开位翻成关'
        return 准备中条目(False)


@数据类(frozen=True)
class 已开始条目:
    'ZIP 已经交给浏览器，等它自己下完'
    打开:bool=True

    def 收起(自身)->已开始条目:
        '只把打开位翻成关'
        return 已开始条目(False)


@数据类(frozen=True)
class 失败条目:
    '准备阶段失败，说明交给对话框显示'
    打开:bool=True
    说明:str=''

    def 收起(自身)->失败条目:
        '只把打开位翻成关，失败说明留着'
        return 失败条目(False,自身.说明)

    def 取说明(自身)->str:
        '对话框里的说明。宿主没给具体原因时用固定句'
        return 自身.说明 if len(自身.说明)>0 else '无法启动 Session 导出。'


@数据类
class 下载状态:
    '每个会话一条下载对话框状态，另记反馈插件是否在场。写入换新字典，读方不必防串改'
    按会话:dict=字段(default_factory=dict)
    反馈可用:bool=False

    def 记下条目(自身,会话标识:object,条目:object):
        '换掉这一会话的条目'
        按会话=dict(自身.按会话)
        按会话[str(会话标识)]=条目
        自身.按会话=按会话

    def 读条目(自身,会话标识:object)->object:
        '这一会话的条目，没有就是 None'
        键=str(会话标识)
        if 键 not in 自身.按会话:
            return None
        return 自身.按会话[键]

    def 记下反馈可用(自身,可用:object):
        '反馈插件到达或离开'
        自身.反馈可用=可用 is True


class 会话日志下载控制器:
    '每个会话至多一个在途准备。准备在服务端完成，成功后才让浏览器去拉 ZIP'
    def __init__(自身,上下文:上下文,保存:可调用|None=None):
        '保存 是界面半边后交来的动作，服务端线程不自己做浏览器下载'
        自身.状态=下载状态()
        自身._上下文=上下文
        自身._活跃={}
        自身._已拆除=False
        自身._保存=保存

    def 读快照(自身)->下载状态:
        '当前下载状态。两次变化之间是同一个对象'
        return 自身.状态

    def 读反馈可用(自身)->bool:
        '反馈插件是否还在这一页上'
        return 自身.状态.反馈可用

    def 变了(自身):
        '一次写入广播一次'
        自身._上下文.广播(下载状态变了)

    def 设反馈可用(自身,可用:object):
        '反馈插件到达或离开时改这一项'
        自身.状态.记下反馈可用(可用)
        自身.变了()

    def 设定保存(自身,保存:可调用):
        '界面半边落地时把浏览器下载动作交来'
        自身._保存=保存

    def 准备下载(自身,会话标识:object,页面:object):
        '准备这一会话的日志。同一会话的并发手势共享这一次，拆掉之后的请求忽略'
        if 会话标识 in 自身._活跃 or 自身._已拆除:
            return
        自身._活跃[会话标识]=True
        try:
            自身._准备(会话标识,页面)
        finally:
            自身._活跃.pop(会话标识,None)

    def 关闭对话框(自身,会话标识:object):
        '关掉这一会话的对话框，不取消已经交给浏览器的下载'
        当前=自身.状态.读条目(会话标识)
        if 当前 is None or 当前.打开 is not True:
            return
        自身._发布(会话标识,当前.收起())

    def 拆除(自身):
        '拆插件时让还在准备的读取看到取消'
        自身._已拆除=True

    def _准备(自身,会话标识:object,页面:object):
        '在服务端确认日志能读出来，再把同一地址交给浏览器'
        自身._发布(会话标识,准备中条目())
        try:
            依赖=导出依赖.从上下文(自身._上下文)
            if not 依赖.可用():
                raise RuntimeError('会话日志导出不可用：缺少 session-query、session-persistence 或 attachments 服务')
            导出依赖.冲刷活会话日志(依赖,会话标识)
            根内容=会话日志文本工具.读取(依赖.会话持久化,会话标识)
            if 根内容 is None:
                raise RuntimeError('未找到会话')
            if 页面 is None:#服务端线程没有页面，只把日志准备到可读
                自身._发布(会话标识,已开始条目(自身._仍开着(会话标识)))
                return
            if 自身._保存 is None:#界面半边还没落地
                raise RuntimeError('会话日志导出：界面半边尚未交来浏览器下载动作')
            查询=urllib.parse.urlencode([('sessionId',str(会话标识)),('includeDescendants','true')])
            自身._保存(页面,会话日志导出路由+'?'+查询,会话日志归档工具.归档文件名(会话标识))
            自身._发布(会话标识,已开始条目(自身._仍开着(会话标识)))
        except Exception as 错误:
            自身._发布(会话标识,失败条目(自身._仍开着(会话标识),str(错误)))

    def _仍开着(自身,会话标识:object)->bool:
        '对话框如果已经被关掉，成功或失败都不要再把它打开'
        当前=自身.状态.读条目(会话标识)
        if 当前 is None:
            return True
        return 当前.打开

    def _发布(自身,会话标识:object,条目:object):
        '写入这一会话的对话框状态'
        自身.状态.记下条目(会话标识,条目)
        自身.变了()
