'上下文溢出时省略最旧图片，释放请求预算'
from ...模型后端.llm import 图片卸载必需码,需要卸载图片
from .图片省略 import 省略最旧图片
from .异常 import 图片省略错误
from .投影 import 图片省略投影
from .投影消息 import 省略消息图片

__all__=['图片省略插件','图片省略错误','省略最旧图片','省略消息图片','图片省略投影']

class 图片省略插件:
    '无配置挂载智能体与摘要恢复监听'
    依赖=['agents','sessions']#智能体与会话

    def __init__(自身,上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):#挂恢复监听
        上下文=自身.上下文
        上下文.sessions.登记消息投影(图片省略投影)
        def 请求错误(派发对象,载荷,下一步):
            '耐久表面修复，不花提供方重试预算'
            智能体=载荷['agent']
            失败=载荷['failure']
            if 失败['code']!=图片卸载必需码 or 'offloadImages' not in 失败:
                return 下一步()
            if not 省略最旧图片(智能体.session,智能体.session.surface.nodes,失败['offloadImages']):
                return 下一步()
            return {'kind':'retry'}
        上下文.监听('agent/request-error',请求错误)
        def 摘要错误(派发对象,载荷,下一步):
            '只在传入摘要选区内选图'
            会话=载荷['session']
            源序号=载荷['sourceEventSeqs']
            错误=载荷['error']
            if not isinstance(错误,需要卸载图片):
                return 下一步()
            失败=错误.failure
            if 'offloadImages' not in 失败:
                return 下一步()
            if not 省略最旧图片(会话,源序号,失败['offloadImages']):
                return 下一步()
            return True

        上下文.监听('compaction/summary-error',摘要错误)

default=图片省略插件
