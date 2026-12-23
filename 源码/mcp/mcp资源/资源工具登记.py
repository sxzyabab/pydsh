from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...内核.工具 import 工具定义工具
from .渲染 import 渲染资源结果
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['登记资源工具']

列表参数={
    'server':{'type':'string','required':True,'description':'已配置的 MCP 服务器名。'},
    'cursor':{'type':'string','description':'此服务器返回的续页游标。'},
}

def 声明输出()->dict:
    '声明 json schema 并以归属文本渲染'
    def 渲染(参数:dict,结果值:object)->list:
        '把规范结果投成文本块'
        return 渲染资源结果(参数['server'],结果值)
    return {'schema':{'type':'json'},'render':渲染}

def 登记资源工具(上下文:上下文,请求:可调用)->object:
    '在消费方工具作用域登记资源操作'
    输出=声明输出()
    def 执行体():
        '登记三个工具'
        def 执行列表(参数:dict,执行:object)->object:
            '列出资源'
            请求体={'method':'resources/list'}
            if 'cursor' in 参数 and 参数['cursor'] is not None:
                请求体['cursor']=参数['cursor']
            return 请求(参数['server'],请求体,执行)
        yield 上下文.tools.登记(工具定义工具.定义工具({
            'name':'list_mcp_resources',
            'description':'列出 MCP 服务器上可用的资源。',
            'parameters':列表参数,
            'output':输出,
            'execute':执行列表,
        }))
        def 执行模板(参数:dict,执行:object)->object:
            '列出 URI 模板'
            请求体={'method':'resources/templates/list'}
            if 'cursor' in 参数 and 参数['cursor'] is not None:
                请求体['cursor']=参数['cursor']
            return 请求(参数['server'],请求体,执行)
        yield 上下文.tools.登记(工具定义工具.定义工具({
            'name':'list_mcp_resource_templates',
            'description':'列出 MCP 服务器上的参数化资源 URI 模板。',
            'parameters':列表参数,
            'output':输出,
            'execute':执行模板,
        }))
        def 执行读取(参数:dict,执行:object)->object:
            '按 URI 读取资源'
            return 请求(参数['server'],{'method':'resources/read','uri':参数['uri']},执行)
        yield 上下文.tools.登记(工具定义工具.定义工具({
            'name':'read_mcp_resource',
            'description':'按 URI 从指定服务器读取 MCP 资源。使用已列出的 URI，或展开后的资源模板。',
            'parameters':{
                'server':列表参数['server'],
                'uri':{'type':'string','required':True,'description':'要读取的资源 URI。'},
            },
            'output':输出,
            'execute':执行读取,
        }))
    return 上下文.副作用(执行体,'mcpResources.resourceTools')
