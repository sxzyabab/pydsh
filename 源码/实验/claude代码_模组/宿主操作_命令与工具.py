'$.command.* 与 $.tool.*：把模组登记的短名接进宿主注册表'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re,uuid
lazy from ...类型化远程调用.协议 import 线模式校验
lazy from ...模型后端.llm import 标识构造工具
lazy from ...交互.命令 import 命令名形态,命令成功结果,命令输入
lazy from .值 import 值工具
lazy from .宿主值 import 宿主值工具
if 仅类型检查:
    from .宿主环境 import 宿主操作环境
    from ...交互.命令 import 命令调用

__all__=['创建命令与工具操作']

登记名规则=re.compile(r'^[A-Za-z0-9_-]{1,64}$')#工具和命令的短名

def 创建命令与工具操作(环境:宿主操作环境)->dict:
    '命令与工具登记、调用、列举。环境是宿主操作环境'
    别名=环境.别名

    def 登记命令(输入:object,操作上下文:dict):
        '$.command.register'
        规格=值工具.记录(输入)
        名字=值工具.要求字符串(规格.get('name'),'$.command.register name')
        if 登记名规则.fullmatch(名字) is None:#Claude 的规则
            raise RuntimeError('"/'+名字+'" 被拒绝：命令名是字母、数字、_ 和 -，最多 64 个字符')
        描述=值工具.要求字符串(规格.get('description'),'$.command.register description')
        if len(描述.strip())==0:#宿主不收空白描述
            raise TypeError('$.command.register 的 description 不能是空白')
        小写=名字.lower()#宿主命令名是小写
        if 命令名形态.fullmatch(小写) is None:#宿主更严：必须小写字母开头
            raise RuntimeError('"/'+名字+'" 被拒绝：本机命令注册表要求小写字母开头，随后只能是小写字母、数字、_ 或 -')
        智能体=操作上下文['binding'].get('agent')
        注册表=环境.从智能体获取(智能体,'commands')
        if 注册表 is None:
            raise RuntimeError('$.command.register 需要命令注册表，这次部署没有装上')
        引擎=操作上下文['engine']
        模组=操作上下文['mod']
        提示=None
        if isinstance(规格.get('argumentHint'),str):
            提示=规格['argumentHint']
            if len(提示.strip())==0:
                raise TypeError('$.command.register 的 argumentHint 不能是空白')

        def 处理(调用:命令调用)->命令成功结果:
            '人敲了这条命令。同步跑 command.run'
            原始=调用.原文 if isinstance(调用.原文,str) else ''
            def 没人答(事件:object)->dict:
                '没有钩子回答时的默认文本'
                return {'text':模组['name']+' 登记了 /'+小写+'，但没有 command.run 钩子回答它；请加 on(\'command.run\', { command: \''+小写+'\' }, hook)'}
            跑出=引擎.发起('command.run',{
                'command':小写,
                'args':原始.strip(),
                'origin':{'kind':'composer'},
            },没人答,{'binding':{'agent':调用.智能体}})
            if isinstance(跑出,dict) and isinstance(跑出.get('text'),str):
                return 命令成功结果(模组['name']+': '+跑出['text'])
            return 命令成功结果()
        拆除=注册表.登记(
            名称=小写,
            说明=描述,
            处理=处理,
            输入=None if 提示 is None else 命令输入(提示),
        )
        环境.选项['modCommands'].add(小写)#列表里标成插件
        环境.跟踪(拆除,智能体)

    def 运行命令(输入:object,操作上下文:dict)->dict:
        '$.command.run'
        智能体=环境.要求智能体(操作上下文,'command.run')
        注册表=环境.获取服务('commands')
        if 注册表 is None:
            raise RuntimeError('$.command.run 需要命令注册表，这次部署没有装上')
        字段=值工具.记录(输入)
        名字=值工具.要求字符串(字段.get('command'),'$.command.run command')
        参数=字段.get('args')
        命令行文本='/'+名字+(' '+参数 if isinstance(参数,str) and len(参数)>0 else '')
        执行结果=注册表.执行(智能体,命令行文本,[],None)
        if 执行结果 is None:
            raise RuntimeError('/'+名字+' 不是命令')
        结果=执行结果.结果
        if 结果.种类=='error':
            raise RuntimeError(结果.文本 if isinstance(结果.文本,str) else '命令失败')
        if isinstance(结果.文本,str):
            return {'text':结果.文本}
        return {}

    def 列出命令(输入:object,操作上下文:dict)->list:
        '$.command.list'
        智能体=环境.要求智能体(操作上下文,'command.list')
        注册表=环境.获取服务('commands')
        if 注册表 is None:
            return []
        命令信息列表=[]
        for 描述项 in 注册表.列出(智能体):
            命令信息列表.append({
                'name':描述项.名称,
                'description':描述项.说明,
                'source':'plugin' if 描述项.名称 in 环境.选项['modCommands'] else 'builtin',
            })
        return 命令信息列表

    def 登记工具(输入:object,操作上下文:dict):
        '$.tool.register'
        规格=值工具.记录(输入)
        名字=值工具.要求字符串(规格.get('name'),'$.tool.register name')
        if 登记名规则.fullmatch(名字) is None:
            raise RuntimeError('工具 "'+名字+'" 被拒绝：工具名是字母、数字、_ 和 -，最多 64 个字符')
        描述=值工具.要求字符串(规格.get('description'),'$.tool.register description')
        模式={'type':'object','properties':{}} if 'inputSchema' not in 规格 or 规格.get('inputSchema') is None else 值工具.记录(规格.get('inputSchema'))#默认空对象
        线模式校验.断言受支持(模式)#不支持的关键字在这里失败
        if 模式.get('type')!='object':
            raise RuntimeError('$.tool.register inputSchema.type 必须是 "object"')
        智能体=操作上下文['binding'].get('agent')
        注册表=环境.从智能体获取(智能体,'tools')
        if 注册表 is None:
            raise RuntimeError('$.tool.register 需要工具注册表，这次部署没有装上')
        全名=宿主值工具.模组工具名(操作上下文['mod']['name'],名字)
        模组名=操作上下文['mod']['name']
        def 执行体(参数:object,执行上下文:object):
            '没有 tool.call 钩子回答时失败'
            raise RuntimeError(模组名+' 登记了 '+全名+'，但没有 tool.call 钩子回答它；请加 on(\'tool.call\', { tool: \''+全名+'\' }, hook)')
        def 呈现(参数:object,结果文本:object)->list:
            '回答文本'
            return [{'type':'text','text':结果文本 if isinstance(结果文本,str) else str(结果文本)}]
        定义={
            'name':全名,
            'description':描述,
            'parameters':模式,
            'output':{'schema':{'type':'string'},'render':呈现},
            'execute':执行体,
        }
        环境.跟踪(注册表.登记(定义),智能体)
        环境.选项['modTools'].add(全名)#钩子可以成功回答它

    def 调用工具(输入:object,操作上下文:dict)->dict:
        '$.tool.call。管道会再引发 tool.call，这里不再选钩子'
        智能体=操作上下文['binding'].get('agent')
        注册表=环境.获取服务('tools')
        if 注册表 is None:
            raise RuntimeError('$.tool.call 需要工具注册表，这次部署没有装上')
        字段=值工具.记录(输入)
        参数={}
        for 字段名,字段值 in 字段.items():
            if 字段名 not in ('tool','tool_use_id','agentId'):
                参数[字段名]=字段值
        调用号=标识构造工具.调用标识('mod-'+str(uuid.uuid4()))
        环境.选项['callOrigins'][调用号]=操作上下文['mod']#管道用它选定更早的模组
        try:#用完就删
            执行输入={
                'callId':调用号,
                'name':别名.转到宿主名(值工具.要求字符串(字段.get('tool'),'$.tool.call tool')),
                'arguments':参数,
            }
            if 智能体 is not None:
                执行输入['agent']=智能体
            结果=注册表.执行(执行输入)
            if 智能体 is not None and isinstance(结果,dict):#推迟的上下文仍要进模型
                附加=结果.get('additionalContexts')
                if isinstance(附加,(list,tuple)):
                    for 一段 in 附加:
                        智能体.注入(一段)
            return 宿主值工具.工具调用结果来自(结果)
        finally:
            if 调用号 in 环境.选项['callOrigins']:
                del 环境.选项['callOrigins'][调用号]

    def 列出工具(输入:object,操作上下文:dict)->list:
        '$.tool.list'
        注册表=环境.获取服务('tools')
        if 注册表 is None:
            return []
        智能体=操作上下文['binding'].get('agent')
        模式们=注册表.诸模式(智能体)
        return [{'name':别名.转到模组名(模式['name']),'description':模式['description']} for 模式 in 模式们]

    return {
        'command.register':登记命令,
        'command.run':运行命令,
        'command.list':列出命令,
        'tool.register':登记工具,
        'tool.call':调用工具,
        'tool.list':列出工具,
    }
