from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy import json
lazy from ...内核.工具 import 工具执行,线上键
lazy from .异常 import 巡检错误
lazy from . import (
    名录,
    宿主,
    提供方,
    配置,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','cordis工具插件','巡检错误']

包名='@deepseek-ai/dsh-tool-cordis'


class 巡检结果工具:
    '把巡检查询结果收成缩进 JSON 文本块'

    @staticmethod
    def 渲染(_参数:object,结果值:object)->list:
        '缩进 JSON'
        if hasattr(结果值,'转字典'):
            结果值=结果值.转字典()
        return [{'type':'text','text':json.dumps(结果值,ensure_ascii=False,indent=2,separators=(',',':'),allow_nan=False)}]


class cordis工具插件:
    '登记只读运行时巡检工具；Host 提供方由宿主插件按进程登记'
    依赖=['tools','cordisInspect']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文

        #登记 cordis_inspect_list
        def 呈现列表调用()->dict:
            '提供方目录巡检的可回放通用调用卡片'
            return {'card':'generic','kind':'read','title':'列出 Cordis 检视提供方'}

        @上下文.tools.登记(名称='cordis_inspect_list',渲染=巡检结果工具.渲染,呈现调用=呈现列表调用)
        def 列出提供方(*,执行:工具执行)->dict:
            '''列出宿主当前已知的全部 Cordis 巡检提供方，包括本地宿主提供方以及从客户端同步来的最新清单。

            每条含平台、用途、只读方法与输入/输出模式。编写或配置插件前先调用本工具，
            再从其结果中选出提供方与方法交给 cordis_inspect_query。不要猜测名字，
            也不要把巡检方法当成插件代码可调用的业务服务。
            '''
            return {'providers':上下文.cordisInspect.列出()}

        #登记 cordis_inspect_query
        def 呈现查询调用(参数:dict)->dict:
            '一次提供方查询的可回放通用调用卡片'
            return {'card':'generic','kind':'read','title':f'Query Cordis {参数["platform"]} {参数["provider"]}.{参数["method"]}'}

        @上下文.tools.登记(名称='cordis_inspect_query',渲染=巡检结果工具.渲染,呈现调用=呈现查询调用)
        def 查询(
            平台:Annotated[Literal['host','client'],线上键('platform'),'拥有该提供方的运行时平台。'],
            提供方:Annotated[str,线上键('provider'),'cordis_inspect_list 返回的精确提供方 ID。'],
            方法:Annotated[str,线上键('method'),'提供方清单声明的精确方法名。'],
            输入:Annotated[object|None,线上键('input'),'可选查询输入；必须满足该方法的输入模式。']=None,
            *,
            执行:工具执行,
        )->dict:
            '''运行巡检提供方声明的只读查询。

            platform、provider 与 method 必须来自 cordis_inspect_list，input 必须满足该方法的模式。
            编写插件代码前用本工具读取精确服务方法、事件模式、插件 Config 模式、工具模式、
            主题令牌或现场槽树与 props。宿主查询在本地执行。客户端查询等待第一份有效页面响应，
            直到有页面回答或工具被取消。本工具不能调用业务服务方法，也不能修改运行时。
            '''
            if 执行.智能体 is None:
                raise 巡检错误('Cordis 巡检需要由智能体支撑的会话')
            数据=上下文.cordisInspect.查询(
                平台,
                提供方,
                方法,
                输入,
                执行.智能体,
                None,
            )
            return {'platform':平台,'provider':提供方,'method':方法,'data':数据}

        return 列出提供方,查询


default=cordis工具插件
