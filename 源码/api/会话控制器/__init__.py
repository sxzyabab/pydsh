'会话远程宿主拥有者入口'
import os
import socket
import threading
from ...依赖.schemastery import 数字字段,布尔字段
from ...依赖.cordis import 服务
from ...模型后端.llm import 错误链
from ...会话检索.会话查询 import 会话不存在
from .异常 import 远程错误,失败说明
from .请求面 import 命令,控制
from .请求面.文件引用 import 会话文件引用
from .请求面.媒体引用 import 会话媒体引用插件
from .智能体与模型.模型名录 import 构建模型名录
from .智能体与模型.模型选择投影 import 安装模型选择投影
from .智能体与模型.技能名录 import 会话技能名录
from .智能体与模型 import 智能体
from .会话读取 import 已归档会话闸门,历史,助手流,列表

__all__=['包名','配置','会话控制器','会话控制器入口插件','构建模型名录','会话文件引用','会话媒体引用插件','会话技能名录']

包名='@deepseek-ai/dsh-api-session-controller'

配置={
    'listWorkSliceMs':数字字段(默认值=16),
    'nativeOpen':布尔字段(),
}

class 会话控制器入口插件:
    '挂载会话拥有者'
    依赖=[
        'agentDefaultModel','agents','attachments','fileUploads','fs','llm','sessions',
        'sessionProjections','sessionQuery','workspaceRegistry',
    ]
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '构造会话控制器，构造时即登记'
        上下文=自身.上下文
        配置值=自身.配置值
        会话控制器(上下文,配置值)

class 会话控制器(服务):
    'session 命名空间的拥有者'
    依赖=[
        'agentDefaultModel','agents','attachments','fileUploads','fs','llm','sessions',
        'sessionProjections','sessionQuery','workspaceRegistry',
    ]
    Config=配置

    def __init__(自身,上下文,配置值=None,内部=None):
        '组装智能体、命令、控制与历史子控制器。配置值与内部为 dict'
        super().__init__(上下文,'sessionController')
        #没传入时换成空 dict，后面用 in 判断才不会撞上 None
        if 配置值 is None:
            配置值={}
        if 内部 is None:
            内部={}
        安装模型选择投影(上下文)
        from .智能体与模型.智能体 import 会话智能体控制器
        from .智能体与模型.技能名录 import 会话技能名录
        from .请求面.文件引用 import 会话文件引用
        from .请求面.命令 import 会话命令控制器
        from .请求面.控制 import 会话控制控制器
        from .会话读取.历史 import 会话历史控制器
        from .会话读取.列表 import 会话列表
        自身._智能体控制器=会话智能体控制器(上下文)
        自身._命令=会话命令控制器(上下文,自身._智能体控制器,os.getcwd())
        自身._控制=会话控制控制器(上下文)
        自身._历史=会话历史控制器(上下文,自身._晋升)
        切片=配置值['listWorkSliceMs'] if 'listWorkSliceMs' in 配置值 and 配置值['listWorkSliceMs'] is not None else 16
        自身._列表=会话列表(上下文,切片)
        自身._打开路径=内部['openPath'] if 'openPath' in 内部 else None
        自身._揭示路径=内部['revealPath'] if 'revealPath' in 内部 else None
        自身._能否打开=内部['canOpenPath'] if 'canOpenPath' in 内部 else None

        #没有注入打开、揭示或能否打开时，用原生命令
        if 自身._打开路径 is None:
            from ...工具.原生命令 import 打开原生路径 as 缺省打开路径
            自身._打开路径=缺省打开路径
        if 自身._揭示路径 is None:
            from ...工具.原生命令 import 揭示原生路径 as 缺省揭示路径
            自身._揭示路径=缺省揭示路径
        if 自身._能否打开 is None:
            def 探测():
                '配置或集成或平台'
                if 'nativeOpen' in 配置值:
                    return bool(配置值['nativeOpen'])
                if 'openPath' in 内部:
                    return True
                from ...工具.原生命令 import 可打开原生路径 as 缺省能否打开
                return bool(缺省能否打开())
            自身._能否打开=探测
        自身._晋升任务集合=set()
        def 文件上传解析(会话标识):
            '给文件上传解析出会话智能体，失败直接抛'
            结果=自身._智能体控制器.解析智能体(会话标识)
            if isinstance(结果,dict) and 'error' in 结果:
                raise 结果['error']
            return 结果['agent'] if isinstance(结果,dict) and 'agent' in 结果 else 结果

        #文件上传解析、子插件和会话事件都挂在这份上下文上
        上下文.副作用(lambda:上下文.fileUploads.登记智能体解析器(文件上传解析),'session-controller: file-upload Agent resolver')
        上下文.启动插件(会话文件引用)
        上下文.启动插件(会话媒体引用插件)
        上下文.启动插件(会话技能名录)
        上下文.启动插件(已归档会话闸门)
        def 会话创建(派发对象,会话):
            '会话创建时广播摘要'
            上下文.广播('api-session/added',自身._列表.构建会话摘要(会话))
        def 会话销毁(派发对象,会话):
            '会话销毁时广播标识'
            上下文.广播('api-session/removed',会话.id)
        def 智能体状态(派发对象,载荷):
            '状态变化时广播该智能体是否在跑。第一参是作用域载体'
            上下文.广播('api-session/status',载荷['agent'].id,载荷['status']=='running')
        def 智能体错误(派发对象,载荷):
            '出错时广播该智能体的异常文本'
            上下文.广播('api-session/error',载荷['agent'].id,str(载荷['error']))
        def 会话事件(派发对象,会话,事件):
            '请求头里的模型选择交给智能体，用户消息记成活动'
            if 事件['type']=='request/header':
                智能体=上下文.agents.获取(会话.id)
                if 智能体 is not None and 智能体.session is 会话:
                    头=事件['data']['header']
                    配置块=头['config']
                    力度=配置块['reasoningEffort'] if 'reasoningEffort' in 配置块 else None
                    自身._智能体控制器.消费选择(智能体,配置块['provider'],配置块['model'],力度)
            源=None
            if 'data' in 事件 and isinstance(事件['data'],dict) and 'source' in 事件['data']:
                源=事件['data']['source']
            种类=源['kind'] if isinstance(源,dict) and 'kind' in 源 else None
            if 事件['type']=='user/message' and 种类=='user':
                上下文.广播('api-session/activity',会话.id,事件['time'])
        def 等待晋升():
            '拆除副作用：等到后台晋升结束'
            自身._等待晋升()
        上下文.监听('session/created',会话创建)
        上下文.监听('session/disposed',会话销毁)
        上下文.监听('agent/status',智能体状态)
        上下文.监听('agent/error',智能体错误)
        上下文.监听('session/event',会话事件)
        上下文.副作用(等待晋升,'session-controller.promotions')

    def _等待晋升(自身):
        '拆除时等待每一份后台晋升'
        for 任务 in list(自身._晋升任务集合):
            任务.wait()

    def _晋升(自身,观测):
        '快照交付后晋升普通会话'
        任务=threading.Event()
        def 执行晋升():
            '在工作线程解析并激活观测到的会话，失败记日志'
            try:
                结果=自身._智能体控制器.解析观测智能体(观测)
                if isinstance(结果,dict) and 'error' in 结果:
                    信封=结果['error']
                    消息=信封.message if hasattr(信封,'message') else (信封['message'] if isinstance(信封,dict) and 'message' in 信封 else str(信封))
                    自身.ctx.广播('api-session/error',观测.header['id'],消息)
            except BaseException as 错误:
                自身.ctx.日志.错误(
                    'session-controller: background activation for "'+str(观测.header['id'])+'" failed: '+失败说明(错误链(错误)),
                )#日志留原因链，路径已去掉
            finally:
                自身._晋升任务集合.discard(任务)
                任务.set()
        自身._晋升任务集合.add(任务)#先登记再开工，拆除才能等这次
        threading.Thread(target=执行晋升, daemon=True).start()

    def resolveAgent(自身,会话标识):
        '为其它域解析或恢复普通会话'
        return 自身._智能体控制器.解析智能体(会话标识)

    def inspect(自身,会话标识,信号=None):
        '不激活智能体地检视会话'
        附着=自身.ctx.sessions.get(会话标识)
        if 附着 is not None:
            return {'meta':附着.header,'inheritedEventCount':getattr(附着,'inheritedEventCount',0),'events':list(附着.events)}
        from .智能体与模型.智能体 import 检视会话
        return 检视会话(自身.ctx,会话标识,信号)

    def list(自身,_请求=None,信号=None):
        '冷安全列出可见会话'
        会话项列表=自身._列表.读取会话列表(信号)
        return {'items':[会话项 for 会话项 in 会话项列表 if 自身.ctx.remoteAccess.是否允许({'kind':'session','id':会话项['sessionId']})]}

    def search(自身,请求,信号=None):
        '搜索消息内容。请求为 dict'
        结果=自身._列表.搜索消息(请求['query'],信号)
        if isinstance(结果,dict) and 'items' in 结果:
            结果=dict(结果)
            结果['items']=[会话项 for 会话项 in 结果['items'] if 自身.ctx.remoteAccess.是否允许({'kind':'session','id':会话项['sessionId']})]
        return 结果#hasMore 仍是过滤前的上界

    def create(自身,请求):
        '创建或幂等采用会话'
        return 自身._命令.create(请求)

    def selectModel(自身,请求):
        '显式恢复后选择会话本地模型'
        return 自身._命令.selectModel(请求)

    def modelCatalog(自身):
        '描述当前可路由模型'
        return 构建模型名录(自身.ctx)

    def canOpenWorkspacePath(自身):
        '报告能否原生打开工作区路径'
        return bool(自身._能否打开())

    def workspaceDesktop(自身):
        '描述认证文件操作路由所用的服务桌面'
        from ...工具.原生命令 import 原生文件管理器
        管理器=原生文件管理器()
        return {'name':socket.gethostname(),'available':管理器 is not None and bool(自身._能否打开()),'fileManager':管理器}

    def openWorkspacePath(自身,请求,信号=None):
        '原生打开或揭示工作区路径。请求为 dict'
        try:
            路径=自身._核验桌面路径(请求.get('path') if isinstance(请求,dict) else '')
            if isinstance(请求,dict) and 请求.get('action')=='reveal':
                自身._揭示路径(路径,None)
            elif isinstance(请求,dict) and 请求.get('application') is not None:
                from ...工具.原生命令 import 打开原生文件应用程序
                打开原生文件应用程序(路径,请求['application'],None)
            else:
                自身._打开路径(路径,None)
            return {'opened':True}
        except 远程错误:
            raise#原样
        except (OSError,ValueError,TypeError) as 错误:
            raise 远程错误('gateway/internal','path open failed: '+失败说明(错误),{},原因=错误)

    def workspacePathApplications(自身,请求,信号=None):
        '查询当前桌面能打开该路径的应用程序'
        if not 自身._能否打开():
            return []
        try:
            路径=自身._核验桌面路径(请求.get('path') if isinstance(请求,dict) else '')
            from ...工具.原生命令 import 原生文件应用程序
            return 原生文件应用程序(路径,None)
        except 远程错误:
            raise#原样
        except (OSError,ValueError,TypeError) as 错误:
            raise 远程错误('gateway/internal','查询文件应用失败：'+失败说明(错误),{},原因=错误)

    def _核验桌面路径(自身,路径):
        '经文件系统确认宿主路径'
        if 路径 is None or len(路径)==0:
            raise 远程错误('gateway/bad-request','必须提供非空文件路径',{})
        宿主路径=os.path.abspath(路径)
        文件系统=自身.ctx.fs
        映射=文件系统.宿主路径转进程路径(宿主路径)
        解析后=文件系统.解析(映射) if 映射 is not None else None
        if 映射 is None or 文件系统.进程路径(解析后)!=宿主路径:
            raise 远程错误('gateway/bad-request','路径没有已核验的宿主路径',{})
        return 宿主路径

    def rename(自身,请求):
        '重命名会话'
        return 自身._命令.rename(请求)

    def fork(自身,请求):
        '分叉已完成回合前缀'
        return 自身._命令.fork(请求)

    def prompt(自身,请求,信号=None):
        '显式恢复后投入提示'
        return 自身._命令.prompt(请求)

    def attachment(自身,请求):
        '读取会话日志引用的图像'
        return 自身._命令.attachment(请求)

    def updateQueue(自身,请求):
        '变更待处理队列项'
        return 自身._命令.updateQueue(请求)

    def page(自身,请求,信号=None):
        '读冷安全历史页'
        return 自身._历史.page(请求,信号)

    def follow(自身,请求,信号=None):
        '跟随会话事件流'
        yield from 自身._历史.follow(请求,信号)

    def projections(自身,请求,信号=None):
        '读精确投影。待迁移时只返回缓存提示，缺席为 None'
        会话标识=请求.get('sessionId') if isinstance(请求,dict) else ''
        if 会话标识 is None or len(str(会话标识))==0:
            raise 远程错误('gateway/bad-request','sessionId 不得为空',{})
        try:
            #已经附着，或观察期间变成附着，都用活切面
            活=自身._活投影(会话标识)
            if 活 is not None:
                return 活
            持久=自身.ctx.获取服务('sessionPersistence')
            存储=持久.观察(会话标识) if 持久 is not None else None
            附着=自身._活投影(会话标识)
            if 附着 is not None:
                return 附着
            if 存储 is None:
                return None

            #待迁移只交缓存里的提示，其它冷读精确投影
            if isinstance(存储,dict) and 存储.get('formatStatus')=='migration-required':
                缓存=自身.ctx.获取服务('sessionProjectionCache')
                头=存储.get('header')
                缓存快照=缓存.缓存快照(头) if 缓存 is not None and isinstance(头,dict) else None
                投影值=缓存快照['values'] if isinstance(缓存快照,dict) and 'values' in 缓存快照 else {}
                return {'kind':'migration-required','values':dict(投影值)}
            观测=自身.ctx.sessionQuery.observeSession(会话标识,{})
            try:
                投影=观测.projections if hasattr(观测,'projections') else None
                if 投影 is None:
                    raise 远程错误('session/projections-unavailable','会话投影不可用',{})
                投影值=投影['values'] if isinstance(投影,dict) else 投影.values
                序号=投影['asOfSeq'] if isinstance(投影,dict) else 投影.asOfSeq
                return {'kind':'sequenced','asOfSeq':序号,'values':投影值}
            finally:
                if hasattr(观测,'close'):
                    观测.close()
        except 远程错误:
            raise#原样
        except 会话不存在:
            return 自身._活投影(会话标识)#查询说没有时，会话可能刚附着
        except Exception as 错误:
            raise 远程错误('gateway/internal','读取会话投影失败',{},原因=错误)

    def _活投影(自身,会话标识):
        '已附着会话的当前投影切面'
        会话=自身.ctx.sessions.get(会话标识)
        if 会话 is None:
            return None
        快照=自身.ctx.sessionProjections.快照(会话)
        return {'kind':'sequenced','asOfSeq':快照['asOfSeq'],'values':快照['values']}

    def control(自身,信号=None):
        '流式会话控制基线与增量。基线和投影帧都按会话准入过滤'
        for 帧 in 自身._控制.control(信号):
            if 帧['type']=='baseline':
                投影={}
                for 会话标识,投影块 in 帧['value'].get('projections',{}).items():
                    if 自身.ctx.remoteAccess.是否允许({'kind':'session','id':会话标识}):
                        投影[会话标识]=块
                值=dict(帧['value'])
                值['projections']=投影
                yield {'type':'baseline','value':值}
            elif 帧['type']=='projection':
                if 自身.ctx.remoteAccess.是否允许({'kind':'session','id':帧['sessionId']}):
                    yield 帧
            else:
                raise RuntimeError('unknown control frame')

default=会话控制器入口插件
