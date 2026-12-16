'会话日志导出的浏览器半边：页眉更多菜单与状态对话框'
from . import ui_会话日志下载页眉,ui_会话日志下载对话框
from .控制器 import 下载状态变了

__all__=['会话日志导出客户端插件']

class 会话日志导出客户端插件:
    '登记页眉槽。下载状态与反馈开关由宿主放在服务上，这里只读不建'
    依赖=['slots','sessionLogDownload']
    可选依赖=['feedbackUi']#反馈界面不在时打开反馈变成空操作

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        下载=上下文.sessionLogDownload

        def 打开反馈(会话标识):
            '打开已有的会话反馈草稿'
            反馈=上下文.获取服务('feedbackUi',False)
            if 反馈 is None:
                return
            反馈.openSession(会话标识)

        def 注入页眉(*位置参数):
            '页眉槽位的注入面。下载状态与反馈开关由宿主半边的服务给出'
            下载.设定保存(ui_会话日志下载页眉.下载网址)
            return {
                '下载':下载,
                'request':下载.download,
                'dismiss':下载.dismiss,
                'openFeedback':打开反馈,
            }

        def 登记页眉():
            '等会话页眉工具槽出现再登记'
            return 上下文.slots.register({
                'name':'conversation.session.header.utilities',
                'id':'session-log-download',
                'inject':注入页眉,
            },ui_会话日志下载页眉.会话日志下载页眉动作)

        上下文.slots.inject('conversation.session.header.utilities',登记页眉)

default=会话日志导出客户端插件
