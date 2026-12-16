'轨迹视图插件：会话轨迹目标、定义与视图页签'
from . import (
    异常,
    支撑,
    节点定义,
    表格,
    视图,
)
from .异常 import 轨迹错误
from .支撑.快照构建 import 登记轨迹会话视图
from .节点定义.助手定义 import 登记轨迹助手定义
from .节点定义.压缩定义 import 登记轨迹压缩定义
from .节点定义.工具定义 import 登记轨迹工具定义
from .节点定义.消息定义 import 登记轨迹消息定义
from .节点定义.请求头定义 import 登记轨迹请求头定义
from .视图.轨迹视图 import 轨迹视图
from .视图.轨迹视图辅助 import 实际时长存储

__all__=['异常','支撑','节点定义','表格','视图','轨迹界面插件']

class 轨迹界面插件:
    '登记轨迹定义、会话视图与视图页签'
    依赖=['slots','sessions','uiConversation']#页签、分页与会话目标

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        登记轨迹消息定义(上下文)
        登记轨迹请求头定义(上下文)
        登记轨迹助手定义(上下文)
        登记轨迹工具定义(上下文)
        登记轨迹压缩定义(上下文)
        登记轨迹会话视图(上下文)
        时长存储=实际时长存储(上下文)#本页的实测时长开关

        def 挂视图():
            '视图环上的轨迹页签'

            def 注入(会话标识,*位置参数):
                '这一会话的轨迹读取、时长开关与历史动作'
                绑定=上下文.sessions.binding(会话标识)
                if 绑定 is None:
                    raise 轨迹错误('ui-trajectory: session "'+str(会话标识)+'" is unavailable')
                目标=上下文.uiConversation.binding(绑定).target('trajectory')

                def 加载更早():
                    '再要一页更早历史。会话没有更早的了就报耗尽'
                    绑定.session.loadOlder()
                    return 'grew' if 绑定.session.读快照().还有更早 else 'exhausted'
                def 加载图片(附件):
                    '按会话取图片地址'
                    return 上下文.uiConversation.imageUrl(会话标识,附件)

                def 看图片(附件):
                    '已经有的图片地址'
                    return 上下文.uiConversation.peekImageUrl(会话标识,附件)

                加载图片.peek=看图片
                return {
                    '轨迹':目标,
                    '会话':绑定.session,
                    '时长':时长存储,
                    'loadOlder':加载更早,
                    'loadImage':加载图片,
                }

            def 标签():
                '页签标题'
                return '轨迹'

            return 上下文.slots.register({
                'name':'conversation.view',
                'id':'trajectory',
                'order':10,
                'label':标签,
                'children':{'conversation.trajectory.images':{'kind':'single','scope':'session'}},
                'inject':注入,
            },轨迹视图)

        上下文.slots.inject('conversation.view',挂视图)

default=轨迹界面插件

