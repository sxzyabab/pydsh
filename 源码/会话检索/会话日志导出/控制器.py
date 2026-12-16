'会话页眉按钮和 /export 共用的下载状态。日志在这一棵服务端树上读，浏览器只负责收下 ZIP'
import urllib.parse
from dataclasses import dataclass as 数据类,field as 字段,replace
from .归档 import 会话日志导出依赖,冲刷活会话日志,读会话日志文本,会话日志zip文件名
from .路由列表 import 会话日志导出路由

__all__=['下载状态','会话日志下载控制器','下载状态变了']
下载状态变了='session-log-download/changed'#控制器一次写入广播一次


@数据类(frozen=True)
class 下载条目:
    '一个会话的对话框：是否开着、阶段、失败说明'
    打开:bool
    状态:str
    错误:object=None

@数据类
class 下载状态:
    '每个会话一条下载对话框状态，另记反馈插件是否在场'
    按会话:dict=字段(default_factory=dict)
    反馈可用:bool=False


class 会话日志下载控制器:
    '每个会话至多一个在途准备。准备在服务端完成，成功后才让浏览器去拉 ZIP'
    def __init__(自身,上下文,保存=None):
        '保存 是界面半边后交来的动作，服务端线程不自己做浏览器下载'
        自身.状态=下载状态()
        自身._上下文=上下文
        自身._活跃={}
        自身._已拆除=False
        自身._保存=保存

    def 读快照(自身):
        '当前下载状态。两次变化之间是同一个对象'
        return 自身.状态

    def 读反馈可用(自身):
        '反馈插件是否还在这一页上'
        return 自身.状态.反馈可用

    def 变了(自身):
        '一次写入广播一次'
        自身._上下文.广播(下载状态变了)

    def 设反馈可用(自身,可用):
        '反馈插件到达或离开时改这一项'
        自身.状态.反馈可用=可用 is True
        自身.变了()

    def 设定保存(自身,保存):
        '界面半边落地时把浏览器下载动作交来'
        自身._保存=保存

    def download(自身,会话标识,页面):
        '准备这一会话的日志。同一会话的并发手势共享这一次，拆掉之后的请求忽略'
        if 会话标识 in 自身._活跃 or 自身._已拆除:
            return
        自身._活跃[会话标识]=True
        try:
            自身._准备(会话标识,页面)
        finally:
            自身._活跃.pop(会话标识,None)

    def dismiss(自身,会话标识):
        '关掉这一会话的对话框，不取消已经交给浏览器的下载'
        当前=自身.状态.按会话.get(str(会话标识))
        if 当前 is None or 当前.打开 is not True:
            return
        自身._发布(会话标识,replace(当前,打开=False))

    def dispose(自身):
        '拆插件时让还在准备的读取看到取消'
        自身._已拆除=True

    def _准备(自身,会话标识,页面):
        '在服务端确认日志能读出来，再把同一地址交给浏览器'
        自身._发布(会话标识,下载条目(True,'downloading',None))
        try:
            依赖=会话日志导出依赖(自身._上下文)
            if not 依赖.可用():
                raise RuntimeError('会话日志导出不可用：缺少 session-query、session-persistence 或 attachments 服务')
            冲刷活会话日志(依赖,会话标识)
            根内容=读会话日志文本(依赖.会话持久化,会话标识)
            if 根内容 is None:
                raise RuntimeError('未找到会话')
            if 页面 is None:#服务端线程没有页面，只把日志准备到可读
                自身._发布(会话标识,下载条目(自身._仍开着(会话标识),'success',None))
                return
            if 自身._保存 is None:#界面半边还没落地
                raise RuntimeError('会话日志导出：界面半边尚未交来浏览器下载动作')
            查询=urllib.parse.urlencode([('sessionId',str(会话标识)),('includeDescendants','true')])
            自身._保存(页面,会话日志导出路由+'?'+查询,会话日志zip文件名(会话标识))
            自身._发布(会话标识,下载条目(自身._仍开着(会话标识),'success',None))
        except Exception as 错误:
            自身._发布(会话标识,下载条目(自身._仍开着(会话标识),'error',str(错误)))

    def _仍开着(自身,会话标识):
        '对话框如果已经被关掉，成功或失败都不要再把它打开'
        当前=自身.状态.按会话.get(str(会话标识))
        if 当前 is None:
            return True
        return 当前.打开

    def _发布(自身,会话标识,条目):
        '写入这一会话的对话框状态'
        按会话=dict(自身.状态.按会话)
        按会话[str(会话标识)]=条目
        自身.状态.按会话=按会话
        自身.变了()
