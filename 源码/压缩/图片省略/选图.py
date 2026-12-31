'上下文溢出时省略最旧图片，释放请求预算'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import 图片卸载必需码,需要卸载图片,错误结束,中止结束
lazy from .图片省略 import 选图工具
lazy from .投影 import 图片省略投影
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.作用域 import 作用域载体

__all__=['图片省略插件']


class 图片省略插件:
    '无配置挂载智能体与摘要恢复监听'
    依赖=['agents','sessions']#智能体与会话

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):#挂恢复监听
        上下文=自身.上下文
        上下文.sessions.登记消息投影(图片省略投影)
        上下文.监听('agent/request-finish',自身._请求结束)
        上下文.监听('compaction/summary-error',自身._摘要错误)

    def _请求结束(自身,派发对象:作用域载体,载荷:dict,下一步:可调用)->dict|None:
        '耐久表面修复，不花提供方重试预算'
        结束=载荷['reason']
        if not (isinstance(结束,错误结束) or isinstance(结束,中止结束)):
            return 下一步()
        失败=结束.转字典()
        if 失败['code']!=图片卸载必需码 or 'offloadImages' not in 失败:
            return 下一步()
        智能体=载荷['agent']
        if not 选图工具.省略最旧图片(智能体.session,智能体.session.surface.nodes,失败['offloadImages']):
            return 下一步()
        return {'kind':'retry'}

    def _摘要错误(自身,派发对象:object,载荷:dict,下一步:可调用)->bool:
        '只在传入摘要选区内选图'
        会话=载荷['session']
        源序号=载荷['sourceEventSeqs']
        错误=载荷['error']
        if not isinstance(错误,需要卸载图片):
            return 下一步()
        失败=错误.failure
        if 'offloadImages' not in 失败:
            return 下一步()
        if not 选图工具.省略最旧图片(会话,源序号,失败['offloadImages']):
            return 下一步()
        return True


default=图片省略插件
