"""一行可组装的人设，给单个智能体自己的系统提示词人设。
只在作用域里成立，用来遮蔽部署人设，否则预设换不掉身份。
"""
from ...依赖.schemastery import 字符串字段,布尔字段
from ...内核.系统提示词 import 人设前缀段落名,人设后缀段落名

__all__=['人格插件','人设前缀段落名','人设后缀段落名']

配置={
    'prefix':字符串字段(可空=False),#人设正文，必填
    'suffix':字符串字段(默认值=''),#后缀正文。省略即空，不继承部署后缀
    'complete':布尔字段(默认值=False),#让前缀独占整份系统提示词
    'includeRuntimeContext':布尔字段(默认值=True),
}

class 人格插件:
    '为作用域登记人设。无作用域撞部署人设是刻意的。'
    依赖=['systemPrompt']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        后缀=配置值['suffix'] if 'suffix' in 配置值 else ''
        前缀段落={
            'name':人设前缀段落名,
            'order':上下文.systemPrompt.获取段落顺序('DEPLOYMENT_PERSONA_PREFIX'),
            'text':配置值['prefix'],
        }
        if 配置值['complete'] is True:
            前缀段落['complete']=True

        def 挂前缀():
            '登记人设前缀，拆除时撤回'
            return 上下文.systemPrompt.段落(前缀段落)

        def 挂后缀():
            '登记人设后缀，拆除时撤回。空文本也遮蔽部署后缀，所以总是登记'
            return 上下文.systemPrompt.段落({
                'name':人设后缀段落名,
                'order':上下文.systemPrompt.获取段落顺序('DEPLOYMENT_PERSONA_SUFFIX'),
                'text':后缀,
            })

        上下文.副作用(挂前缀,'persona.section()')
        上下文.副作用(挂后缀,'persona.suffix()')
        if 配置值['includeRuntimeContext'] is False:
            上下文.systemPrompt.抑制运行时上下文()

default=人格插件