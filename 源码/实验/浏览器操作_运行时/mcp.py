from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from functools import partial as 偏函数
lazy from urllib.parse import urlparse
lazy import re,threading
lazy from pydantic import BaseModel,ConfigDict,Field,TypeAdapter,ValidationError,field_validator
lazy from ...mcp import mcp客户端
lazy from ...内核.作用域 import 作用域
lazy from .异常 import 浏览器操作运行时错误
lazy from .浏览器操作_运行时 import 会话资源,会话资源选项
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['浏览器mcp配置','校验浏览器mcp配置','挂会话mcp']

class 启动模式配置(BaseModel):
    '拉起一个浏览器并连上去'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    模式:Literal['launch']=Field('launch',alias='mode',description='连接方式')
    无头:bool=Field(True,alias='headless',description='是否无头运行')
    可执行路径:str|None=Field(None,alias='executablePath',description='浏览器可执行文件')
    工具调用超时毫秒:float=Field(60000,alias='toolCallTimeoutMs',gt=0,description='一次工具调用的时限')


class 附着模式配置(BaseModel):
    '连到一个已经在跑的浏览器'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    模式:Literal['attach']=Field('attach',alias='mode',description='连接方式')
    端点:str=Field(alias='endpoint',min_length=1,description='调试端点地址')
    工具调用超时毫秒:float=Field(60000,alias='toolCallTimeoutMs',gt=0,description='一次工具调用的时限')

    @field_validator('端点')
    @classmethod
    def 核对端点(类,待验:str)->str:
        '必须是合法的 HTTP(S) 或 WS(S) 网址，且不含空白'
        try:
            解析=urlparse(待验)
        except ValueError as 错误:
            raise ValueError('浏览器端点必须是合法的 HTTP(S) 或 WS(S) 网址') from 错误
        if 解析.scheme not in ('http','https','ws','wss') or re.search(r'\s',待验) is not None or 解析.netloc=='':
            raise ValueError('浏览器端点必须是不含空白的合法 HTTP(S) 或 WS(S) 网址')
        return 待验


浏览器mcp配置=Annotated[启动模式配置|附着模式配置,Field(discriminator='模式')]


def 校验浏览器mcp配置(配置:object)->启动模式配置|附着模式配置:
    '收成已校验的配置。端点约束在 附着模式配置 上'
    try:
        return TypeAdapter(浏览器mcp配置).validate_python(配置)
    except ValidationError as 错误:
        raise 浏览器操作运行时错误(f'浏览器 MCP 配置不合法：{错误}') from None

def 挂会话mcp(上下文:上下文,选项:dict):
    '等未来智能体创建时接入一台 MCP 客户端。选项是 dict'
    if 'workingDirectory' not in 上下文:
        raise 浏览器操作运行时错误(选项['name']+': browser MCP requires a working-directory provider')
    工作目录=上下文.workingDirectory
    箱={'资源':None}
    客户={}
    工具前缀='mcp__'+选项['name']+'__'
    资源工具={'list_mcp_resources','list_mcp_resource_templates','read_mcp_resource'}
    停止与刷新标志={'停止中':False,'刷新中':False}

    def 刷新阻塞掩码():
        '忙附着时去掉本提供方工具'
        if 停止与刷新标志['停止中'] or 停止与刷新标志['刷新中']:
            return
        停止与刷新标志['刷新中']=True
        try:
            for 智能体,状态 in list(客户.items()):
                if 状态['status']!='blocked':
                    continue
                继承=[工具 for 工具 in 上下文.tools.schemas(智能体) if 工具['name'].startswith(工具前缀)]#与上游那一行过滤相同
                if len(继承)==0:
                    continue
                if 'mask' not in 状态:
                    状态['mask']=作用域.创建(上下文,智能体)
                状态['mask'].上下文.tools.restrict({'deny':[工具['name'] for 工具 in 继承]})
        finally:
            停止与刷新标志['刷新中']=False

    def 抛出原错误(错误:object,已拆除值:object=None):
        '作用域拆除完成后抛出原错误'
        raise 错误
    def 回滚失败(状态:dict,错误:object):
        '拆除作用域后抛出原错误'
        状态['已铸'].原始拆除()
        raise 错误
    def 执行守卫(智能体:object,执行:object,下一:可调用)->object:
        '工具必须属于本 Session'
        if not 执行.工具名.startswith(工具前缀):
            return 下一()
        if 执行.智能体 is not 智能体:
            if 上下文.tools.get(执行.工具名,执行.智能体) is not 上下文.tools.get(执行.工具名,智能体):
                return 下一()
            raise 浏览器操作运行时错误(选项['name']+': browser tool belongs to another Session')
        return 下一()
    def 关作用域(智能体:object,铸成作用域:object)->object:
        '摘客户表并拆除作用域'
        if 智能体 in 客户:
            del 客户[智能体]
        return 铸成作用域.原始拆除()
    def 交出资源(状态:dict,信号:object,插件值:object)->dict:
        '交出已经挂上的客户端'
        return {'value':状态['已铸'],'close':偏函数(关作用域,状态['智能体'],状态['已铸'])}
    def 打开(智能体:object,信号:object)->dict:
        '在智能体作用域挂 MCP 客户端。返回含 value 与 close 的资源 dict；失败时已回滚'
        铸成作用域=作用域.创建(上下文,智能体)
        状态={'已铸':铸成作用域,'智能体':智能体}
        try:
            铸成作用域.上下文.on('tools/execute',偏函数(执行守卫,智能体))
            连接={
                'transport':'stdio',
                'serverName':选项['name'],
                'command':选项['command'],
                'args':选项['args'],
                'failOnStartupError':True,
                'reconnect':{'enabled':False},
            }
            if 选项.get('env') is not None:
                连接['env']=选项['env']
            连接['cwd']=工作目录.确保目录(智能体)
            if 选项.get('toolCallTimeoutMs') is not None:
                连接['toolCallTimeoutMs']=选项['toolCallTimeoutMs']
            客户插件=铸成作用域.上下文.启动插件(mcp客户端,连接)
        except Exception as 错误:
            回滚失败(状态,错误)
        try:
            插件值=客户插件.等待()
        except Exception as 错误:
            回滚失败(状态,错误)
        return 交出资源(状态,信号,插件值)

    def 拆除后清理(撤销:可调用,已拆除值:object=None):
        '全部服务器关闭后清客户表并放回登记'
        客户.clear()
        撤销()
    def 卸会话(撤销:可调用):
        '先关服务器，再清客户表并放回登记'
        停止与刷新标志['停止中']=True
        箱['资源'].拆除()
        拆除后清理(撤销)
    def 会话寿命()->可调用:
        '卸载先关服务器再放登记'
        撤销=上下文.browserUse.登记(选项['name'])
        箱['资源']=会话资源(上下文,会话资源选项(选项['name'],选项['exclusive'],打开))
        return 偏函数(卸会话,撤销)
    上下文.副作用(会话寿命,选项['name']+'.sessions')

    def 卸激活(智能体:object,状态:dict)->object:
        '摘客户并拆掩码'
        if 智能体 in 客户:
            del 客户[智能体]
        掩码=状态.get('mask')
        if 掩码 is not None:
            return 掩码.拆除()
    def 激活拆除(智能体:object,状态:dict)->可调用:
        '返回激活期拆除器'
        return 偏函数(卸激活,智能体,状态)
    def 登记客户(智能体:object,状态:dict,句柄:object):
        '资源就绪后记下本智能体的客户状态'
        客户[智能体]=状态
    def 智能体已创建(载荷:dict):
        'prepend：忙则挡，否则获取'
        智能体=载荷['agent']
        信号=载荷['signal'] if 'signal' in 载荷 else None
        状态={'status':'ready' if 箱['资源'].可用(智能体) else 'blocked'}
        智能体.ctx.副作用(偏函数(激活拆除,智能体,状态),选项['name']+'.activation')
        if 状态['status']=='blocked':
            客户[智能体]=状态
            刷新阻塞掩码()
            return
        句柄=箱['资源'].获取句柄(智能体,信号)
        登记客户(智能体,状态,句柄)
    上下文.on('agent/created',智能体已创建,{'prepend':True})
    上下文.on('tools/change',刷新阻塞掩码)

    def 队列内执行(执行:object,下一:可调用,_作用域:object)->object:
        '轮到这条资源队列时直接调用下一环'
        return 下一()
    def 执行包装(执行:object,下一:可调用)->object:
        '本前缀或本服务器资源工具走资源队列'
        参数=执行.参数
        本资源=执行.工具名 in 资源工具 and isinstance(参数,dict) and 参数.get('server')==选项['name']
        if not 执行.工具名.startswith(工具前缀) and not 本资源:
            return 下一()
        if 执行.智能体 is None or 执行.智能体 not in 客户 or 客户[执行.智能体]['status']!='ready':
            raise 浏览器操作运行时错误(选项['name']+': browser tool belongs to another Session')
        智能体=执行.智能体
        return 箱['资源'].运行(智能体,偏函数(队列内执行,执行,下一))
    上下文.on('tools/execute',执行包装)

    def 过滤段(智能体:object,结果:dict)->dict:
        '下游组装完成后，按本 Session 可见性过滤本提供方的段'
        if 智能体 is None or (智能体 in 客户 and 客户[智能体]['status']=='ready'):
            return 结果
        提示段列表=[提示段 for 提示段 in 结果['sections'] if 提示段['name']!='mcp:'+选项['name']]#上游 filter 一行
        结果拷贝=dict(结果)
        结果拷贝['sections']=提示段列表
        return 结果拷贝
    def 组装提示(_组装:object,选项包:object,下一:可调用)->dict:
        '非 ready 去掉 mcp: 段'
        智能体=选项包.get('agent') if isinstance(选项包,dict) else None
        结果=下一()
        return 过滤段(智能体,结果)
    上下文.on('system-prompt/assemble',组装提示)
