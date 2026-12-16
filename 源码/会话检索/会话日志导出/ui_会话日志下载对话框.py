'页眉下载项和 /export 共用的状态对话框'
from pywebbridge.元素 import div
from ...客户端.ui_基础界面组件 import 按钮,所有样式 as 按钮样式
from ...客户端.ui_基础界面组件 import 模态
from ...客户端.ui_基础界面组件 import 组件
from .控制器 import 下载状态变了

__all__=['会话日志下载对话框']


class 会话日志下载对话框(组件):
    '按这一会话显示准备中、已开始或失败'
    __样式表__=按钮样式
    根标签=div
    必需份额=('sessionId','下载','dismiss')
    订阅事实=(下载状态变了,)

    def __init__(自身,属性=None,**关键字参数):
        '只记份额，节点全部由描述生成'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False

    def 选根属性(自身):
        '外壳不占布局，对话框自己挂到页面上'
        return {'style':'display:contents'}

    def 变化时(自身):
        '按当前条目算标题、说明与开关'
        会话标识=自身.属性['sessionId']
        条目=自身.属性['下载'].读快照().按会话.get(str(会话标识))
        状态=None if 条目 is None else 条目.状态
        自身.打开=条目 is not None and 条目.打开 is True
        错误=None
        if 状态=='error':
            原文=None if 条目 is None else 条目.错误
            if 原文:
                错误=原文
            else:
                错误='无法启动 Session 导出。'
        自身.标题,自身.说明=自身.取文案(状态,错误)

    def 子组件(自身):
        '对话框开着时由模态画出'
        自身.变化时()#子组件在提交之前取份额，先把这一轮的开关算出来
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

    def 生成界面描述(自身):
        '模态根。关着就什么都不留'
        if 自身.打开 is not True:
            return None
        根=自身.取子根('模态')
        if 根 is None:
            return None
        return [根]

    def 点击_关闭按钮(自身,事件=None):
        '关掉对话框，不取消在途下载'
        自身.属性['dismiss'](自身.属性['sessionId'])

    def 取文案(自身,状态,错误):
        '按阶段取标题和说明'
        if 状态=='downloading':
            return '正在导出 Session','正在准备包含当前 Session、子 Session 和附件的 ZIP 文件。'
        if 状态=='success':
            return 'Session 导出已开始下载','浏览器正在下载 Session ZIP 文件。'
        说明=错误 if 错误 is not None else '无法启动 Session 导出。'
        return 'Session 导出失败',说明
