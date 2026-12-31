from __future__ import annotations
lazy import json
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...启动.app启动 import 创建配置投影器,装载器表达式模式
lazy from ...启动.app启动 import 是否pydantic模式
lazy from ..cordis服务端 import 宿主巡检提供方登记
lazy from .名录 import 名录查询工具,服务目录,标识形态
lazy from .提供方 import (
    巡检输入工具,
    巡检登记工具,
    空输入,
    任意输出,
    服务输入,
    事件输入,
    服务输出,
    事件输出,
    配置输入,
    配置输出,
    宿主事件,
)
lazy from .配置 import 现场行,配置查询,现场配置工具,默认页大小,最大页大小,_未写
lazy from .异常 import 巡检错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['cordis工具宿主插件']

class cordis工具宿主插件:
    """按进程登记第一方宿主巡检提供方。
    注册表按 id 去重，本行挂在宿主组合里
    """
    依赖=['cordisInspect','tools']
    可选依赖=['pluginPackages']#包目录查得到就带上，查不到只回目录行

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 宿主巡检提供方(上下文:上下文)->list:
            '基于生成目录、现场 Config 与按智能体可见的工具构造宿主提供方'
            def 查服务(输入:object)->dict:
                '按精确键查询服务目录'
                键=巡检输入工具.读精确(输入,'service')
                服务表=服务目录
                #没点名时只回键、摘要和签名
                if 键 is None:
                    return {
                        'mode':'catalog',
                        'services':[{
                            'key':服务['key'],
                            'description':服务['summary'],
                            'methods':[{'signature':方法项['signature']} for 方法项 in 服务['methods']],
                        } for 服务 in 服务表],
                    }
                #点了名就回完整契约，并带上签名引用的类型
                服务=None
                for 候选 in 服务表:
                    if 候选['key']==键:
                        服务=候选
                        break
                if 服务 is None:
                    raise 巡检错误('没有名为 "'+键+'" 的已编目服务')
                if 标识形态.search(服务['key']) is not None:
                    硬依赖表达式='上下文.'+服务['key']
                else:
                    硬依赖表达式='上下文['+紧凑json编码(服务['key'])+']'
                return {
                    'mode':'service',
                    'service':{
                        'key':服务['key'],
                        'description':服务['description'],
                        'access':{
                            'optional':{
                                'expression':'上下文.获取服务('+紧凑json编码(服务['key'])+')',
                                'requiresUndefinedCheck':True,
                            },
                            'hardDependency':{'inject':[服务['key']],'expression':硬依赖表达式},
                        },
                        'methods':服务['methods'],
                    },
                    'referencedTypes':名录查询工具.引用类型闭包([方法项['signature'] for 方法项 in 服务['methods']]),
                }
            def 查事件(输入:object)->dict:
                '按精确名查询宿主事件目录'
                名=巡检输入工具.读精确(输入,'event')
                事件表=宿主事件
                #没点名时只回名字、摘要、模式和签名
                if 名 is None:
                    return {
                        'mode':'catalog',
                        'events':[{
                            'name':事件项['name'],
                            'description':事件项['summary'],
                            'mode':事件项['mode'],
                            'signature':事件项['signature'],
                        } for 事件项 in 事件表],
                    }
                #点了名就回监听契约，并带上签名引用的类型
                事件项=None
                for 候选 in 事件表:
                    if 候选['name']==名:
                        事件项=候选
                        break
                if 事件项 is None:
                    raise 巡检错误('没有名为 "'+名+'" 的已编目事件')
                return {
                    'mode':'event',
                    'event':{
                        'name':事件项['name'],
                        'description':事件项['description'],
                        'mode':事件项['mode'],
                        'signature':事件项['signature'],
                        'parameters':事件项['parameters'],
                    },
                    'referencedTypes':名录查询工具.引用类型闭包([事件项['signature']]),
                }
            def 查配置(输入:object)->dict:
                '查询现场插件 Config'
                加载器=上下文.获取服务('加载器',False)
                if 加载器 is None:
                    raise 巡检错误('Config 巡检需要挂载本配置档的加载器；本宿主组合没有加载器')
                字段=输入 if isinstance(输入,dict) else {}
                def 文本(键:str)->str|None:
                    '非空字符串或省略'
                    if 键 not in 字段:
                        return None
                    值=字段[键]
                    if not isinstance(值,str) or 值=='':
                        raise 巡检错误(键+' 必须是非空字符串')
                    return 值
                偏移=字段['offset'] if 'offset' in 字段 else 0
                限额=字段['limit'] if 'limit' in 字段 else 默认页大小
                if not 现场配置工具.是否整数(偏移) or 偏移<0:
                    raise 巡检错误('offset 必须是非负整数')
                偏移=int(偏移)
                if not 现场配置工具.是否整数(限额) or 限额<1 or 限额>最大页大小:
                    raise 巡检错误('limit 必须是 1 到 '+str(最大页大小)+' 的整数')
                限额=int(限额)
                查询=配置查询(文本('entry'),文本('name'),偏移,限额)
                条目表=[]
                for 插件配置 in 加载器.列出插件配置():
                    编号=插件配置.编号
                    补丁编号=插件配置.选项['id']
                    名称=插件配置.选项['name']
                    #带子组或子树时只标 tree
                    if 插件配置.子组 is not None or 插件配置.子树 is not None:
                        条目表.append(现场行(编号,补丁编号,名称,'tree'))
                        continue
                    #没有可运行的纤程，或条目已禁用，标 inactive
                    纤程=插件配置.纤程
                    if 纤程 is None or 纤程.编号 is None or 插件配置.已禁用:
                        条目表.append(现场行(编号,补丁编号,名称,'inactive'))
                        continue
                    #没有配置模式标 absent，非 pydantic 模式标 unsupported
                    运行时=纤程.运行时
                    配置模式值=None if 运行时 is None else 运行时.配置模式
                    if 配置模式值 is None:
                        条目表.append(现场行(编号,补丁编号,名称,'absent'))
                        continue
                    if not 是否pydantic模式(配置模式值):
                        条目表.append(现场行(编号,补丁编号,名称,'unsupported'))
                        continue
                    #Config 附上 schema 状态与模型类
                    条目表.append(现场行(编号,补丁编号,名称,'schema',配置模式值))
                #没点名条目时按名字筛一页目录
                if 查询.条目 is None:
                    匹配=条目表 if 查询.名称 is None else [候选 for 候选 in 条目表 if 候选.名称==查询.名称]
                    页=[现场配置工具.目录行(目录项) for 目录项 in 匹配[查询.偏移:查询.偏移+查询.限额]]
                    结束=查询.偏移+len(页)
                    return {'entries':页,'total':len(匹配),'nextOffset':结束 if 结束<len(匹配) else None}
                #点了名就找那一条，并带上包目录
                条目=None
                for 候选 in 条目表:
                    if 候选.编号==查询.条目:
                        条目=候选
                        break
                if 条目 is None:
                    raise 巡检错误('未知条目 id '+紧凑json编码(查询.条目))
                列出行=dict(现场配置工具.目录行(条目))
                解析条目=加载器.解析(查询.条目)
                基准网址=解析条目.父组.所属树.所属上下文.基准网址
                目录=None
                if 基准网址 is not None:
                    插件包=上下文.获取服务('pluginPackages',False)
                    if 插件包 is not None:
                        包=插件包.包属于(解析条目.选项['name'],基准网址)
                        if 包 is not None:
                            目录=包['dir']
                if 目录 is not None:
                    列出行.update({'packageDir':目录})
                if 条目.配置模式 is _未写:
                    return 列出行
                #有 Config 时再投影成 JSON Schema
                投影=创建配置投影器()
                结果=投影(条目.配置模式)
                模式=结果['schema']
                定义=dict(结果['definitions'])
                定义['loaderExpression']=装载器表达式模式
                文档={'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':定义}
                文档.update(模式)
                列出行['acceptsMissing']=结果['acceptsMissing']
                列出行['schema']=文档
                return json.loads(紧凑json编码(列出行))
            def 查工具(方法:str,_输入:object=None,查询上下文:object=None)->dict:
                '返回该智能体当前可调用的工具模式'
                if 方法!='listTools':
                    raise 巡检错误('未知 Tool 巡检方法 "'+方法+'"')
                智能体=None if 查询上下文 is None else 查询上下文.智能体
                return {'tools':上下文.tools.诸模式(智能体)}
            #Tool 按调用时的智能体现查，不走静态目录
            工具登记=宿主巡检提供方登记({
                'id':'Tool',
                'description':'请求智能体可见的工具，含作用域与动态登记。',
                'methods':[{
                    'name':'listTools',
                    'description':'返回该智能体当前可调用的全部工具模式。',
                    'inputSchema':空输入,
                    'outputSchema':任意输出,
                }],
            },查工具)
            #Service、Event、Config 各一条查询方法，Tool 用上面的登记
            return [
                巡检登记工具.组装登记(
                    'Service',
                    '渐进宿主服务发现：先压缩能力/签名目录，再查一份精确编码契约。',
                    'listService',
                    查服务,
                    服务输入,
                    服务输出,
                ),
                巡检登记工具.组装登记(
                    'Event',
                    '渐进宿主事件发现：先压缩监听目录，再查一份精确事件契约。',
                    'listEvents',
                    查事件,
                    事件输入,
                    事件输出,
                ),
                巡检登记工具.组装登记(
                    'Config',
                    '渐进现场插件 Config 发现：先分页目录（含模式状态），再查一条目的精确 JSON Schema。',
                    'listConfigs',
                    查配置,
                    配置输入,
                    配置输出,
                ),
                工具登记,
            ]
        for 提供方 in 宿主巡检提供方(上下文):
            def 登记效果(当前:object=提供方)->object:
                '把该提供方挂进巡检注册表'
                return 上下文.cordisInspect.登记(当前)
            上下文.副作用(登记效果,'cordis-inspect-providers: '+提供方.清单['id'])

default=cordis工具宿主插件
