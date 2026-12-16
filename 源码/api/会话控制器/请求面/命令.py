'会话命令：各 Remote 方法上的显式激活策略'
import base64
import uuid
from ....工具.时间 import 规范化客户端时区
from ....模型后端.llm import 创建用户消息,冻结消息
from ....附件.附件 import 附件错误
from ....会话检索.会话查询 import 会话不存在
from ..异常 import 远程错误,会话未找到,子智能体会话所有权,当前工作目录冲突,预设冲突
from .远程错误与并发 import 远程错误消息
from .提示准入 import _活智能体,_有提示内容,_提供方已服务,_解析提示文件回执,_准入提示内容,_有同请求提示,_自有序号
from .图像引用 import _引用图像
from ..智能体与模型.智能体 import 子智能体所有权错误,有子智能体所有者,检视会话

__all__=['会话命令控制器']

class 会话命令控制器:
    '实现会话控制器委托的业务命令'

    def __init__(自身,上下文,智能体控制器,默认cwd):
        '保存依赖'
        自身._上下文=上下文#Cordis
        自身._智能体控制器=智能体控制器
        自身._默认cwd=默认cwd

    def create(自身,请求):
        '创建或幂等采用普通会话。请求为 dict'
        #workspaceId 与 cwd 不能同时给
        if ('workspaceId' in 请求 and 请求['workspaceId'] is not None) and ('cwd' in 请求 and 请求['cwd'] is not None):
            raise 远程错误('gateway/bad-request','session.create 接受 workspaceId 或 cwd，不能同时给',{})
        会话标识=请求['sessionId'] if 'sessionId' in 请求 and 请求['sessionId'] is not None else ('session-'+str(uuid.uuid4()))
        工作区=None
        #有工作区用其路径，否则用请求 cwd 或默认目录
        if 'workspaceId' in 请求 and 请求['workspaceId'] is not None:
            工作区=自身._上下文.workspaceRegistry.获取(请求['workspaceId'])
            if 工作区 is None:
                raise 远程错误('workspace/not-found','工作区“'+str(请求['workspaceId'])+'”不存在',{'workspaceId':请求['workspaceId']})
        if 工作区 is not None:
            工作目录=工作区.路径
        else:
            工作目录=请求['cwd'] if 'cwd' in 请求 and 请求['cwd'] is not None else 自身._默认cwd
        try:
            采用=自身._智能体控制器.确保会话(会话标识,工作目录,'sessionId' in 请求 and 请求['sessionId'] is not None,请求['agentPreset'] if 'agentPreset' in 请求 else None)
        except BaseException as 错误:
            自身._拒绝创建(会话标识,错误)
        #会话已在后才挂接。失败仍留下已创建的会话
        if 工作区 is not None:
            try:
                工作区.挂接会话(会话标识)
            except (OSError,ValueError,TypeError) as 错误:
                raise 远程错误('session/workspace-attach-failed','会话“'+str(会话标识)+'”已创建，但无法挂接到工作区“'+str(工作区.id)+'”：'+远程错误消息(错误),{'sessionId':会话标识,'workspaceId':工作区.id},原因=错误)
        预设=自身._智能体控制器.会话预设(采用.session)
        结果={'sessionId':会话标识}
        if 预设 is not None:
            结果['agentPreset']=预设
        return 结果

    def selectModel(自身,请求):
        '校验并安装会话本地模型选择。请求为 dict'
        智能体=自身._解析智能体(请求['sessionId'])
        def 准入():
            '串行区内安装选择'
            try:
                调用={'provider':请求['provider'],'model':请求['model']}
                if 'reasoningEffort' in 请求 and 请求['reasoningEffort'] is not None:
                    调用['reasoningEffort']=请求['reasoningEffort']
                解析=自身._上下文.llm.resolveCallConfig(调用)
                选中的模型={'provider':解析['provider'],'model':解析['model']}
                if 'reasoningEffort' in 解析 and 解析['reasoningEffort'] is not None:
                    选中的模型['reasoningEffort']=解析['reasoningEffort']
                自身._智能体控制器.选择下次请求(智能体,选中的模型)
                try:
                    自身._上下文.agentDefaultModel.saveSelection(选中的模型)
                except (OSError,ValueError,TypeError) as 警告:
                    自身._上下文.日志.警告('session-controller: 会话的模型选择已改变，但默认值没有保存：'+str(警告))
                return {'selected':dict(选中的模型)}
            except 远程错误:
                raise#原样
            except (OSError,ValueError,TypeError,KeyError,AttributeError) as 错误:
                raise 远程错误('session/model-unavailable',远程错误消息(错误),{'provider':请求['provider'],'model':请求['model']},原因=错误)
        return 自身._智能体控制器.串行图像准入(智能体,准入)

    def rename(自身,请求):
        '追加用户拥有的会话标题。请求为 dict'
        智能体=自身._解析智能体(请求['sessionId'])
        标题服务=自身._上下文.获取服务('sessionTitle')
        if 标题服务 is None:
            raise 远程错误('gateway/internal','无法改名：此部署没有挂载会话标题服务',{})
        try:
            接受=标题服务.rename(智能体.session,请求['title'])
            return {'title':接受['title'],'seq':接受['eventSeq']}
        except 远程错误:
            raise#原样
        except BaseException as 错误:
            if getattr(错误,'name',None)=='SessionTitleInvalidError':#按name识别，不是类型
                raise 远程错误('session/title-invalid',str(错误),{'sessionId':请求['sessionId']})
            raise 远程错误('gateway/internal','重命名会话 "'+str(请求['sessionId'])+'" 失败：'+远程错误消息(错误),{})

    def fork(自身,请求):
        '从已完成回合前缀分叉新会话。请求为 dict'
        锚点=请求['atSeq'] if 'atSeq' in 请求 else None
        #atSeq 若给出，必须是非负整数
        if 锚点 is not None:
            if isinstance(锚点,bool) or (not isinstance(锚点,int)) or 锚点<0:
                raise 远程错误('gateway/bad-request','atSeq 必须是非负安全整数',{})
        try:
            观测=自身._上下文.sessionQuery.observeSession(请求['sessionId'])
        except 会话不存在:
            raise 远程错误('session/not-found','找不到会话 "'+str(请求['sessionId'])+'"',{'sessionId':请求['sessionId']})
        except BaseException as 错误:
            raise 远程错误('gateway/internal','会话 "'+str(请求['sessionId'])+'" 的分叉来源不可用：'+远程错误消息(错误),{})
        try:
            事件列表=list(观测.events if 观测.events is not None else [])
            头=观测.header
            末序号=事件列表[-1]['seq'] if len(事件列表)>0 else -1
            边界=None
            #锚点及之后的第一个 turn/end，否则最近一次完成回合
            if 锚点 is not None:
                for 事件 in 事件列表:
                    if 事件['type']=='turn/end' and 事件['seq']>=锚点:
                        边界=事件
                        break
            if 边界 is None and (锚点 is None or 锚点>末序号):
                for 事件 in reversed(事件列表):
                    if 事件['type']=='turn/end':
                        边界=事件
                        break
            if 边界 is None:
                if 锚点 is not None and 锚点<=末序号:#锚在未完成回合内
                    文案='会话 "'+str(请求['sessionId'])+'" 尚未完成包含事件 '+str(锚点)+' 的回合'
                else:
                    文案='会话 "'+str(请求['sessionId'])+'" 没有已完成的回合可供分叉'
                raise 远程错误('session/fork-unavailable',文案,{'sessionId':请求['sessionId']})
            切开=边界['seq']+1
            #切开前缀创建子会话，再挂到同一工作区
            try:
                工作区=自身._分叉工作区(头)
            except BaseException as 错误:
                raise 远程错误('gateway/internal','解析会话 "'+str(请求['sessionId'])+'" 的分叉工作区失败：'+远程错误消息(错误),{})
            子标识='session-'+str(uuid.uuid4())
            组合=自身._智能体控制器.组合智能体(自身._智能体控制器._观测预设(观测))
            try:
                默认=自身._上下文.agentDefaultModel.当前选择()
                元={}
                if 'cwd' in 头 and 头['cwd'] is not None:
                    元['cwd']=头['cwd']
                元['parentSession']=头['id']
                元['isSeeded']=True
                if 'agentPreset' in 组合 and 组合['agentPreset'] is not None:
                    元['agentPreset']=组合['agentPreset']
                创建=getattr(自身._上下文.agents,'create',None) or 自身._上下文.agents.创建#create或创建
                创建({
                    'sessionId':子标识,
                    'seed':事件列表[:切开],
                    'inheritedEventCount':切开,
                    'meta':元,
                    'agentOptions':{'provider':默认['provider'],'model':默认['model']},
                    'setup':组合['setup'],
                })
            except BaseException as 错误:
                raise 远程错误('gateway/internal','分叉会话“'+str(请求['sessionId'])+'”失败：'+远程错误消息(错误),{})
            if 工作区 is not None:
                try:
                    工作区.挂接会话(子标识)
                except (OSError,ValueError,TypeError) as 错误:
                    raise 远程错误(
                        'session/workspace-attach-failed',
                        '会话“'+str(子标识)+'”已分叉，但无法挂接到工作区“'+str(工作区.id)+'”：'+远程错误消息(错误),
                        {'sessionId':子标识,'workspaceId':工作区.id},
                        原因=错误,
                    )
            return {'sessionId':子标识}
        finally:
            if hasattr(观测,'close'):
                观测.close()

    def prompt(自身,请求):
        '显式恢复后投入提示。请求为 dict'
        内容=请求['content'] if 'content' in 请求 else None
        #空提示或非法 clientTimeZone 直接拒绝
        if not _有提示内容(内容):
            raise 远程错误(
                'gateway/bad-request',
                '提示内容必须包含非空白文本或一个附件',
                {},
            )
        客户端时区=None
        if 'clientTimeZone' in 请求 and 请求['clientTimeZone'] is not None:
            客户端时区=规范化客户端时区(请求['clientTimeZone'])
            if 客户端时区 is None:
                raise 远程错误(
                    'session/invalid-time-zone',
                    'clientTimeZone 必须是 UTC 或合法的 IANA 区域/地点名',
                    {'value':请求['clientTimeZone']},
                )
        智能体=自身._解析智能体(请求['sessionId'])
        #同一 requestId 已接受则返回。提供方没有适配器则拒绝
        if _有同请求提示(智能体,请求['requestId']):
            return {'accepted':True}
        选择=自身._智能体控制器.选择用于(智能体).current
        if not _提供方已服务(自身._上下文,选择['provider']):
            raise 远程错误(
                'session/model-unavailable',
                '没有适配器服务提供方 "'+str(选择['provider'])+'"；请为这个会话选择模型',
                {'provider':选择['provider'],'model':选择['model']},
            )
        来源={'kind':'user','rpcId':请求['requestId']}
        if 客户端时区 is not None:
            来源['clientTimeZone']=客户端时区
        有图=any(isinstance(内容块,dict) and 内容块.get('type')=='image' for 内容块 in 内容)
        def 准入():
            '执行准入'
            try:
                #有图时，模型模态不含 image 则拒绝
                if 有图:
                    当前=自身._智能体控制器.选择用于(智能体).current
                    模型=自身._上下文.llm.解析模型信息(当前['provider'],当前['model'])
                    模态=模型.输入模态
                    if 模态 is not None and 'image' not in 模态:
                        raise 远程错误(
                            'session/attachment-invalid',
                            '当前模型 "'+str(当前['model'])+'" 不支持图片输入，请切换支持图片的模型',
                            {},
                        )
                #解析回执并准入。期间智能体被拆则 session/not-found
                上传=自身._上下文.fileUploads
                解析=_解析提示文件回执(内容,lambda 回执:上传.解析(智能体,回执))
                准入后的内容=_准入提示内容(自身._上下文.attachments,解析['content'])
                消息=创建用户消息({'content':准入后的内容,'source':来源})
                现=_活智能体(自身._上下文,智能体.id)
                if 现 is not 智能体:
                    raise 远程错误(
                        'session/not-found',
                        '会话 "'+str(智能体.id)+'" 在提示准入期间被释放',
                        {'sessionId':智能体.id},
                    )
                绑定=上传.绑定提示(智能体,解析['receiptIds'],请求['requestId'])
                try:
                    #steer 走转向，否则排到后续
                    if 请求.get('mode')=='steer':
                        智能体.转向(消息)
                    else:
                        智能体.后续(消息)
                    绑定.提交()
                finally:#未提交则回滚
                    绑定.拆除()
            except 远程错误:
                raise#原样
            except 附件错误 as 错误:
                raise 远程错误('session/attachment-invalid',str(错误),{})
            except BaseException as 错误:
                raise 远程错误('session/agent-busy','提示被拒绝',{'reason':str(错误)})
            return {'accepted':True}
        #含图走串行图像准入
        if 有图:
            return 自身._智能体控制器.串行图像准入(智能体,准入)
        return 准入()

    def attachment(自身,请求):
        '读取会话日志引用的图像。请求为 dict'
        #未找到映射 session/not-found
        try:
            源=自身._读取会话状态(请求['sessionId'])
        except 会话未找到 as 错误:
            raise 远程错误('session/not-found',str(错误),{'sessionId':请求['sessionId']})
        except BaseException as 错误:
            raise 远程错误(
                'gateway/internal',
                '会话 "'+str(请求['sessionId'])+'" 的附件授权不可用：'+远程错误消息(错误),
                {},
            )
        #日志未引用这张图则拒绝
        引用=_引用图像(源['events'],str(请求['attachmentId']))
        if 引用 is None:
            raise 远程错误(
                'session/attachment-invalid',
                '此会话没有引用这张图片。',
                {},
            )
        try:
            #字符串原样返回，字节做 base64。dict 与对象两种读出都认
            读出的图像=自身._上下文.attachments.读取图像(引用)
            数据=读出的图像['data'] if isinstance(读出的图像,dict) and 'data' in 读出的图像 else getattr(读出的图像,'data',None)
            引用出=读出的图像['ref'] if isinstance(读出的图像,dict) and 'ref' in 读出的图像 else (读出的图像['attachment'] if isinstance(读出的图像,dict) and 'attachment' in 读出的图像 else 引用)
            if isinstance(数据,str):
                编码=数据
            else:
                编码=base64.b64encode(bytes(数据)).decode('ascii')
            return {'attachment':引用出,'data':编码}
        except 附件错误 as 错误:
            raise 远程错误('session/attachment-invalid',str(错误),{})
        except BaseException:
            raise 远程错误('gateway/internal','无法读取图片附件。',{})

    def updateQueue(自身,请求):
        '变更仍待处理的收件箱出现，必要时恢复冷 Agent。请求为 dict'
        动作=请求['action'] if 'action' in 请求 else None
        #编辑只接受非空文本
        if isinstance(动作,dict) and 动作.get('kind')=='edit':
            内容=动作['content'] if 'content' in 动作 else None
            if isinstance(内容,list) and any(isinstance(内容块,dict) and 内容块.get('type')!='text' for 内容块 in 内容):
                raise 远程错误(
                    'session/attachment-invalid',
                    '队列编辑只接受文本内容',
                    {'reason':'QUEUE_EDIT_NON_TEXT'},
                )
            if not _有提示内容(内容):
                raise 远程错误(
                    'gateway/bad-request',
                    '队列编辑内容必须包含非空白文本',
                    {},
                )
        #冷会话先恢复。找不到会话时当成排队项已不在
        智能体=_活智能体(自身._上下文,请求['sessionId'])
        if 智能体 is None:
            结果=自身._智能体控制器.解析智能体(请求['sessionId'])
            if isinstance(结果,dict) and 'error' in 结果:
                错误=结果['error']
                if getattr(错误,'code',None)!='session/not-found':
                    raise 错误
                raise 远程错误('session/queue-item-not-found','排队项已不再处于待处理',{'itemId':请求['itemId'] if 'itemId' in 请求 else None})
            智能体=结果['agent']
        #子智能体须为可继续的自有序号
        if 有子智能体所有者(自身._上下文,智能体.session.header,智能体):
            快照=自身._上下文.sessionProjections.快照(智能体.session,['subagent'])
            身份=快照['values']['subagent'] if isinstance(快照,dict) and 'values' in 快照 and 'subagent' in 快照['values'] else None
            if not isinstance(身份,dict) or 身份.get('mode')!='continuable' or not _自有序号(智能体.session,身份['seq']):
                raise 子智能体所有权错误(请求['sessionId'])
        #先查下一轮队列，再查下一步
        定位=None
        for 消息 in 智能体.inbox.下一轮队列:
            if 消息['id']==请求['itemId']:
                定位={'target':'next-turn','message':消息}
                break
        if 定位 is None:
            for 消息 in 智能体.inbox.下一步队列:
                if 消息['id']==请求['itemId']:
                    定位={'target':'next-step','message':消息}
                    break
        if 定位 is None:
            raise 远程错误('session/queue-item-not-found','排队项已不再处于待处理',{'itemId':请求['itemId']})
        目标=定位['target']
        消息=定位['message']
        种类=动作['kind'] if isinstance(动作,dict) else None
        #steer 仅运行中的下一轮。edit 替换，remove 并退役上传
        if 种类=='steer' and (目标!='next-turn' or 智能体.状态!='running'):
            raise 远程错误('session/steer-unavailable','当前回合不再接受引导',{'itemId':请求['itemId']})
        if 种类=='edit':
            新消息=冻结消息({**消息,'content':list(动作['content'])})
            智能体.inbox.替换(请求['itemId'],新消息)
        elif 种类=='remove':
            智能体.inbox.移除(请求['itemId'])
            源=消息['source'] if isinstance(消息,dict) and 'source' in 消息 else None
            if isinstance(源,dict) and 源.get('kind')=='user' and 'rpcId' in 源:
                自身._上下文.fileUploads.退休提示(智能体,源['rpcId'])
        elif 种类=='steer':
            智能体.inbox.移除(请求['itemId'])
            智能体.转向(消息)
        else:
            raise 远程错误('gateway/bad-request','未知的队列动作',{'kind':种类})
        return {'accepted':True}

    def _解析智能体(自身,会话标识):
        '把解析结果收成活智能体'
        结果=自身._智能体控制器.解析智能体(会话标识)
        if isinstance(结果,dict) and 'error' in 结果:
            raise 结果['error']
        return 结果['agent']

    def _读取会话状态(自身,会话标识):
        '读附着或冷检视状态'
        附着=自身._上下文.sessions.get(会话标识)
        if 附着 is not None:
            return {'id':附着.id,'header':附着.header,'events':list(附着.snapshotEvents())}
        检视=检视会话(自身._上下文,会话标识)
        return {'id':检视['meta']['id'],'header':检视['meta'],'events':list(检视['events'])}

    def _分叉工作区(自身,源头):
        '解析 fork 工作区：直接附着或子智能体祖先'
        工作区列表=自身._上下文.workspaceRegistry.列出()
        直接=None
        for 工作区 in 工作区列表:
            标识列表=工作区.会话标识列 if hasattr(工作区,'会话标识列') else []
            if 源头['id'] in 标识列表:
                直接=工作区
                break
        if 直接 is not None or 源头.get('origin')!='subagent':#普通或已找到
            return 直接
        谱系=自身._上下文.sessionQuery.追踪会话谱系(源头['id'])
        for 祖先 in 谱系['ancestors']:
            祖头=祖先['header'] if isinstance(祖先,dict) and 'header' in 祖先 else 祖先
            for 工作区 in 工作区列表:
                标识列表=工作区.会话标识列 if hasattr(工作区,'会话标识列') else []
                if 祖头['id'] in 标识列表:
                    return 工作区
        return None

    def _拒绝创建(自身,会话标识,错误):
        '把创建错误映射为 Remote 失败'
        if isinstance(错误,远程错误):
            raise 错误#原样
        if isinstance(错误,预设冲突):
            详情={'sessionId':错误.sessionId,'requestedPreset':错误.requestedPreset}
            if 错误.existingPreset is not None:
                详情['existingPreset']=错误.existingPreset
            raise 远程错误('agent-preset/conflict',str(错误),详情)
        if isinstance(错误,当前工作目录冲突):
            详情={'sessionId':错误.sessionId,'requestedCwd':错误.requestedCwd}
            if 错误.existingCwd is not None:
                详情['existingCwd']=错误.existingCwd
            raise 远程错误('session/conflict',str(错误),详情)
        if isinstance(错误,子智能体会话所有权):
            raise 子智能体所有权错误(错误.sessionId)
        raise 远程错误('gateway/internal','创建会话 "'+str(会话标识)+'" 失败：'+远程错误消息(错误),{})
