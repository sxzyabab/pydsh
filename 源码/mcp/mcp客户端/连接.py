'为一台 MCP 服务器守着连接：重连退避、工具世代同步、资源转发'
from __future__ import annotations
lazy import math,threading
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.线程调度 import 线程调度器
lazy from mcp import ClientSession
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...基础设施.通用工具 import utf8字节数
lazy from .异常 import MCP错误
lazy from .传输 import 创建传输
lazy from .工具桥接 import 同步工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['默认重连策略','重连配置键','默认最大指令字节','连接工具','连接句柄','就绪结果','资源通道']

世代关闭超时毫秒=5000#关闭未确认时的等待时长，避免拆除被永远卡住
默认最大指令字节=32768


@数据类(frozen=True)
class 重连策略:
    '监督器实际使用的重连参数。配置里没给的那几项由 默认重连策略 补齐'
    启用:bool=True
    初始延迟毫秒:int=500
    最大延迟毫秒:int=30000
    最大尝试次数:int=10


@数据类(frozen=True)
class 资源通道:
    '一台服务器的资源请求入口'
    请求:object

@数据类(frozen=True)
class 连接句柄:
    '一次启动交回的连接。就绪、拆除、指令和资源都是调用入口'
    就绪:object
    拆除:object
    指令:object
    资源:object

@数据类(frozen=True)
class 就绪结果:
    '第一次连接尝试的结果。成功时错误是 None'
    错误:object=None

默认重连策略=重连策略()
重连配置键=('enabled','initialDelayMs','maxDelayMs','maxAttempts')


class 连接工具:
    '重连策略解析、延迟校验、连接启动与列表游标转发'
    @staticmethod
    def 解析重连策略(配置:dict|None,路径:str)->重连策略:
        '把配置收成监督器真正使用的重连策略。没给的键用默认值'
        if 配置 is None:
            return 默认重连策略
        for 键 in 配置:
            if 键 not in 重连配置键:
                raise MCP错误(f'{路径}.{键} 不是重连选项')
        初始=配置['initialDelayMs'] if 'initialDelayMs' in 配置 else 默认重连策略.初始延迟毫秒
        上限=配置['maxDelayMs'] if 'maxDelayMs' in 配置 else 默认重连策略.最大延迟毫秒
        次数=配置['maxAttempts'] if 'maxAttempts' in 配置 else 默认重连策略.最大尝试次数
        连接工具.校验延迟(f'{路径}.initialDelayMs',初始)
        连接工具.校验延迟(f'{路径}.maxDelayMs',上限)
        if 初始>上限:
            raise MCP错误(f'{路径}.initialDelayMs 不能大于 maxDelayMs')
        if isinstance(次数,bool) or not isinstance(次数,int) or 次数<1:
            raise MCP错误(f'{路径}.maxAttempts 必须是正整数')
        启用=配置['enabled'] if 'enabled' in 配置 else 默认重连策略.启用
        return 重连策略(启用,初始,上限,次数)

    @staticmethod
    def 校验延迟(路径:str,值:object):
        '延迟必须是不超过定时器上限的正有限数'
        if isinstance(值,bool) or not isinstance(值,(int,float)) or not math.isfinite(值) or 值<=0 or 值>定时器延迟上限毫秒:
            raise MCP错误(f'{路径} 必须是不超过 {定时器延迟上限毫秒} 的正数')

    @staticmethod
    def 带游标(方法:可调用,游标:object)->object:
        'SDK 的列表方法不接受空游标，省略时不能传参'
        return 方法() if 游标 is None else 方法({'cursor':游标})

    @staticmethod
    def 启动连接(上下文:上下文,配置,策略:重连策略)->连接句柄:
        '为一台 MCP 服务器守着连接。阻塞的连接放在后台线程，工具同步用锁排成一列'
        标签='mcp-client('+配置.服务器名+')'
        拆除不完整消息=f'{标签}：拆除时没能确认传输已关闭，服务器可能没有关干净'
        最大指令字节=配置.最大指令字节
        登记选项={
            'registrationFailure':'contain',
            'serverName':配置.服务器名,
            'toolCallTimeoutMs':配置.工具调用超时毫秒,
        }
        # failOnStartupError 只改登记失败时的处置，其余与普通同步相同
        启动选项=dict(登记选项,registrationFailure='throw') if 配置.启动失败即报错 else 登记选项
        同步锁=threading.Lock()
        状态=连接状态(注销表={},落定=threading.Event())

        def 排队同步(世代对象:世代,同步选项:dict):
            '同一时间只同步一次。这一代已经换掉就跳过'
            with 同步锁:
                if not 状态.仍是当前(世代对象):
                    return
                状态.注销表=同步工具(世代对象,上下文,同步选项,状态.注销表)

        def 注销全部工具():
            '等正在进行的同步结束，再卸掉这一台服务器的工具'
            with 同步锁:
                for 注销 in 状态.注销表.values():
                    注销()
                状态.注销表={}
                状态.指令=''

        def 安排重连():
            '按退避再试一次。已经拆除就不再连'
            if 状态.已拆:
                return
            曾连通=状态.最近连通 is not None
            if not 策略.启用:
                if 曾连通:
                    消息='连接已丢失且已禁用重连——已登记的工具会失败，直到热更新重载或重启宿主'
                else:
                    消息='连接失败且已禁用重连——没有登记工具；请重载插件或重启宿主后再连接'
                上下文.日志.错误(标签+': '+消息)
                return
            # 连通得够久说明这次不是崩溃循环，下一次断线重新给一整套预算
            if 曾连通 and (当前毫秒()-状态.最近连通)>=策略.最大延迟毫秒:
                状态.失败次数=0
            状态.最近连通=None
            状态.失败次数+=1
            if 状态.失败次数>策略.最大尝试次数:
                注销全部工具()
                上下文.日志.错误(标签+': giving up after '+str(策略.最大尝试次数)+' consecutive failed reconnect attempts — tools unregistered; reload the plugin or restart the Host to reconnect')
                return
            延迟=min(策略.最大延迟毫秒,策略.初始延迟毫秒*(2**(状态.失败次数-1)))
            动作='连接已丢失；正在重连' if 曾连通 else '连接失败；正在重试'
            上下文.日志.警告(标签+': '+动作+' in '+str(延迟)+'ms (attempt '+str(状态.失败次数)+'/'+str(策略.最大尝试次数)+')')
            状态.重连序号+=1
            代号=状态.重连序号#排期返回前若被换掉，取消函数只能就地丢掉

            def 到期():
                '到点再连。这一代重连已被替换或插件已拆就停'
                if 状态.重连序号!=代号:
                    return
                状态.重连取消=None
                if 状态.已拆:
                    return
                状态.落定=连接世代(登记选项)

            取消=线程调度器.排期(延迟 if 延迟>0 else 1,到期)#排期不接受非正延迟
            if 状态.重连序号==代号:
                状态.重连取消=取消
            else:
                取消()

        def 关闭世代(世代对象:世代)->bool:
            '关掉会话和传输，返回是否确认关闭'
            try:
                if 世代对象.会话 is not None:
                    世代对象.会话.close()
                if 世代对象.上下文管理器 is not None:
                    世代对象.上下文管理器.__exit__(None,None,None)
                return True
            except BaseException:
                # 关不上时不能立刻放行：并发的下一代进程会和还没退干净的旧进程抢同一个服务器
                threading.Event().wait(世代关闭超时毫秒/1000)
                return False

        def 连接世代(同步选项:dict)->threading.Event:
            '连上一次，并做第一次工具同步。调用立刻返回一个在完成时被置位的事件'
            本次落定=threading.Event()
            世代对象=世代()

            def 关闭已落定(已确认关闭:bool):
                '关掉之后，仍是这一代才决定重连还是停'
                if not 状态.仍是当前(世代对象):
                    return
                状态.当前=None
                状态.关闭当前=None
                if not 已确认关闭:
                    上下文.日志.错误(标签+': failed generation could not confirm transport closure — reconnect stopped to avoid overlapping server processes; reload the plugin or restart the Host to retry')
                    return
                安排重连()

            def 连接失败(错误:BaseException):
                '记下第一次错误，关掉这一代，再决定要不要重连'
                if 状态.首错 is None:
                    状态.首错=错误
                if 状态.仍是当前(世代对象):
                    上下文.日志.警告(标签+': connection attempt failed: '+str(错误))
                关闭已落定(关闭世代(世代对象))

            def 连接成功():
                '第一次同步完成。还是这一代才记下指令和连通时间'
                if not 状态.仍是当前(世代对象):
                    return
                状态.指令=世代对象.指令
                状态.最近连通=当前毫秒()
                if 状态.失败次数>0:
                    上下文.日志.信息(标签+': reconnected and re-synced tools (attempt '+str(状态.失败次数)+'/'+str(策略.最大尝试次数)+')')

            def 发请求(载荷:dict)->dict:
                '把 JSON-RPC 方法名落到 SDK 调用，结果收成 dict'
                会话=世代对象.会话
                方法=载荷['method'] if 'method' in 载荷 else None
                if 方法=='tools/call':
                    return 调用工具(会话,载荷['params'])
                if 方法=='tools/list':
                    return 列出工具(会话,载荷['params'] if 'params' in 载荷 else None)
                raise MCP错误(f'{标签}：未知的请求方法 {方法}')

            世代对象.请求=发请求
            状态.当前=世代对象
            def 关闭这一代()->bool:
                '关掉当前这一代'
                return 关闭世代(世代对象)
            状态.关闭当前=关闭这一代

            def 尝试连接():
                '后台线程里连接并做第一次同步'
                try:
                    本次传输=创建传输(配置)
                    if 本次传输.种类=='stdio':
                        上下文管理器=本次传输.工厂(本次传输.参数)
                    else:
                        上下文管理器=本次传输.工厂(本次传输.网址,headers=本次传输.请求头)
                    读写=上下文管理器.__enter__()
                    会话=ClientSession(读写[0],读写[1])
                    会话.initialize()
                    世代对象.会话=会话
                    世代对象.上下文管理器=上下文管理器
                    原文=会话.get_instructions() or ''
                    原文=原文.rstrip() if isinstance(原文,str) else ''
                    世代对象.指令=('### MCP server: '+配置.服务器名+'\n\n'+原文) if 原文!='' else ''
                    if utf8字节数(世代对象.指令)>最大指令字节:
                        raise MCP错误(f'{标签}：服务器说明超过 maxInstructionBytes（{最大指令字节}）')
                    排队同步(世代对象,同步选项)
                except BaseException as 错误:
                    # 任何失败都必须置位落定，否则 就绪() 会永远等下去
                    连接失败(错误)
                    本次落定.set()
                    return
                连接成功()
                本次落定.set()

            threading.Thread(target=尝试连接,daemon=True).start()
            return 本次落定

        def 就绪()->就绪结果:
            '阻塞到第一次连接尝试结束，返回空字典表示成功'
            状态.落定.wait()
            if 状态.当前 is not None and 状态.最近连通 is not None:
                return 就绪结果()
            return 就绪结果(状态.首错 or MCP错误(f'{标签}：初次连接失败'))

        def 拆除():
            '停掉重连，关掉还活着的客户端，再卸工具'
            状态.已拆=True
            状态.指令=''
            状态.重连序号+=1#让任何挂起的到期作废
            取消=状态.重连取消
            状态.重连取消=None
            if 取消 is not None:
                取消()
            关闭当前=状态.关闭当前
            状态.当前=None
            状态.关闭当前=None
            if 关闭当前 is not None and not 关闭当前():
                上下文.日志.错误(拆除不完整消息)
            状态.落定.wait()
            注销全部工具()

        def 读指令()->str:
            '读最近一次连上时的服务器指令'
            return 状态.指令

        def 资源请求(请求:dict,执行:object)->object:
            '经当前这一代转发 MCP 资源请求。执行 由资源层原样传下来'
            世代对象=状态.当前
            if 世代对象 is None or 状态.最近连通 is None:
                raise MCP错误(f'{标签}：服务器已断开')
            方法=请求['method']
            会话=世代对象.会话
            游标=请求['cursor'] if 'cursor' in 请求 else None
            if 方法=='resources/list':
                return 连接工具.带游标(会话.list_resources,游标)
            if 方法=='resources/templates/list':
                return 连接工具.带游标(会话.list_resource_templates,游标)
            if 方法=='resources/read':
                return 会话.read_resource({'uri':请求['uri']})
            raise MCP错误(f'{标签}：未知的资源方法 {方法}')

        状态.落定=连接世代(启动选项)
        return 连接句柄(就绪,拆除,读指令,资源通道(资源请求))



@数据类
class 世代:
    '一次连接尝试的全部家当。状态里只有当前这一代可以改动登记表'
    会话:object=None
    上下文管理器:object=None
    指令:str=''
    请求:object=None#把 JSON-RPC 载荷落到 SDK 调用的转发器


@数据类
class 连接状态:
    '一台服务器跨世代的记账。重连与拆除都读这里，谁也不再往字典里塞键'
    已拆:bool=False
    当前:世代=None
    关闭当前:object=None#关闭当前世代的函数，拆除时用
    注销表:dict=None
    重连序号:int=0#每安排一次重连就加一，旧代号到点后直接作废
    重连取消:object=None#挂起中那一次排期的取消函数
    失败次数:int=0
    最近连通:float=None
    首错:BaseException=None
    落定:threading.Event=None
    指令:str=''

    def 仍是当前(自身,世代对象:世代)->bool:
        '只有还没拆除、而且仍是当前这一代，才可以改状态'
        return (not 自身.已拆) and 自身.当前 is 世代对象


def 调用工具(会话:object,参数:dict)->dict:
    'tools/call 结果收成规范 dict'
    结果=会话.call_tool(参数['name'],参数['arguments'])
    规范={'content':结果.content,'isError':结果.isError}
    if 结果.structuredContent is not None:
        规范['structuredContent']=结果.structuredContent
    return 规范


def 列出工具(会话:object,参数:dict|None)->dict:
    'tools/list 结果收成规范 dict。参数缺席表示首页'
    列出=连接工具.带游标(会话.list_tools,None if 参数 is None or 'cursor' not in 参数 else 参数['cursor'])
    工具列表=[]
    for 工具 in 列出.tools:
        工具项={'name':工具.name,'inputSchema':工具.inputSchema}
        if 工具.description is not None:
            工具项['description']=工具.description
        if 工具.outputSchema is not None:
            工具项['outputSchema']=工具.outputSchema
        if 工具.execution is not None:
            工具项['execution']=工具.execution
        工具列表.append(工具项)
    页={'tools':工具列表}
    if 列出.nextCursor is not None:
        页['nextCursor']=列出.nextCursor
    return 页
