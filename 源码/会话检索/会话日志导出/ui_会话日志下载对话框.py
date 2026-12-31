'页眉下载项和 /export 共用的状态对话框'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ...客户端.ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式
lazy from ...客户端.ui_基础界面组件 import 模态
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .控制器 import 下载状态变了,准备中条目,已开始条目,失败条目

__all__=['会话日志下载对话框']


class 会话日志下载对话框(组件):
    '按这一会话显示准备中、已开始或失败'
    __样式表__=按钮样式
    必需份额=('sessionId','下载','dismiss')
    __监听事件__=(下载状态变了,)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额，节点全部由描述生成'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.标题=''
        自身.说明=''

    def 计算文案(自身):
        '按当前条目算这一轮的标题、说明与开关'
        条目=自身.取条目()
        自身.打开=条目 is not None and 条目.打开 is True
        自身.标题,自身.说明=自身.取文案(条目)

    def 子组件(自身)->tuple:
        '对话框开着时由模态画出'
        自身.计算文案()#子组件先于渲染跑，这一轮的开关在这里算出来
        if 自身.打开 is not True:
            return ()
        return (('模态',模态,{
            'open':True,
            'title':自身.标题,
            'description':自身.说明,
            'closeLabel':'关闭',
            'footer':按钮('关闭',变体='primary',按下=自身.点击_关闭按钮),
            'onClose':自身.点击_关闭按钮,
        }),)

    def 渲染(自身)->object:
        '外壳不占布局。模态根由子组件安放，关着时只留一个空壳'
        坑=自身.取坑('模态')
        if 坑 is None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},坑)

    def 点击_关闭按钮(自身,事件:object=None):
        '关掉对话框，不取消在途下载'
        自身.属性['dismiss'](自身.属性['sessionId'])

    def 取条目(自身)->object:
        '这一会话的下载条目，没有就是 None'
        return 自身.属性['下载'].读快照().读条目(自身.属性['sessionId'])

    def 取文案(自身,条目:object)->tuple:
        '按条目阶段取标题和说明'
        if isinstance(条目,准备中条目):
            return '正在导出 Session','正在准备包含当前 Session、子 Session 和附件的 ZIP 文件。'
        if isinstance(条目,已开始条目):
            return 'Session 导出已开始下载','浏览器正在下载 Session ZIP 文件。'
        if isinstance(条目,失败条目):
            return 'Session 导出失败',条目.取说明()
        if 条目 is None:
            return '',''
        raise RuntimeError('会话日志导出：未知的下载条目 '+type(条目).__name__)
