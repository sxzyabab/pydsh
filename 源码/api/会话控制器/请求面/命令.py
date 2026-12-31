'会话命令：各 Remote 方法上的显式激活策略'
from __future__ import annotations
lazy import base64
lazy import uuid
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.时间 import 时区工具
lazy from ....模型后端.llm import 消息工具
lazy from ....附件.附件 import 附件错误
lazy from ....会话检索.会话查询 import 会话不存在
lazy from ..异常 import 会话控制器错误,错误文案工具,远程错误,会话未找到
lazy from ..智能体与模型.智能体 import 会话智能体控制器
lazy from ..智能体与模型.模型选择投影 import 模型选择
lazy from ....内核.智能体_默认模型 import 模型选择记录
lazy from .图像引用 import 图像引用工具
lazy from .提示准入 import 提示准入工具
lazy from .远程错误与并发 import 远程错误工具
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['队列文本块','编辑队列动作','移除队列动作','转向队列动作','队列动作工具','会话命令控制器']

@数据类(frozen=True)
class 队列文本块:
    '队列编辑内容里的一段用户文本'
    文本:str

    @classmethod
    def 从原始(类,原始:object)->队列文本块:
        '从线协议文本块校验构造一次'
        if not isinstance(原始,dict) or 'type' not in 原始 or 原始['type']!='text':
            raise 远程错误('session/attachment-invalid','队列编辑只接受文本内容',{'reason':'QUEUE_EDIT_NON_TEXT'})
        if 'text' not in 原始 or not isinstance(原始['text'],str):
            raise 远程错误('gateway/bad-request','队列编辑内容必须包含非空白文本',{})
        return 类(原始['text'])

    def 组字典(自身)->dict:
        '按线协议内容块键组回文本块'
        return {'type':'text','text':自身.文本}

@数据类(frozen=True)
class 编辑队列动作:
    '队列编辑动作，内容是待替换的文本块元组'
    内容:tuple

    def 转消息内容(自身)->list:
        '把文本块元组组回消息内容列表'
        return [块.组字典() for 块 in 自身.内容]

@数据类(frozen=True)
class 移除队列动作:
    '队列移除动作'

@数据类(frozen=True)
class 转向队列动作:
    '队列转向动作'

class 队列动作工具:
    '把线协议队列动作字典校验成冻结动作对象'

    @staticmethod
    def 解析(原始:object)->编辑队列动作|移除队列动作|转向队列动作:
        '解析编辑、移除或转向动作；未知动作直接抛网关错误'
        if not isinstance(原始,dict):
            raise 远程错误('gateway/bad-request','未知的队列动作',{'kind':None})
        种类=原始['kind'] if 'kind' in 原始 else None
        if 种类=='edit':
            内容=原始['content'] if 'content' in 原始 else None
            if not isinstance(内容,list):
                raise 远程错误('gateway/bad-request','队列编辑内容必须包含非空白文本',{})
            块列表=[]
            for 内容块 in 内容:
                块列表.append(队列文本块.从原始(内容块))
            if not 提示准入工具.有提示内容([块.组字典() for 块 in 块列表]):
                raise 远程错误('gateway/bad-request','队列编辑内容必须包含非空白文本',{})
            return 编辑队列动作(tuple(块列表))
        if 种类=='remove':
            return 移除队列动作()
        if 种类=='steer':
            return 转向队列动作()
        raise 远程错误('gateway/bad-request','未知的队列动作',{'kind':种类})

class 会话命令控制器:
    '实现会话控制器委托的业务命令'

    def __init__(自身,上下文:上下文,智能体控制器:会话智能体控制器,默认cwd:str):
        '保存依赖'
        自身._上下文=上下文#Cordis
        自身._智能体控制器=智能体控制器
        自身._默认cwd=默认cwd

    def 创建会话(自身,请求:dict)->dict:
        '创建或幂等采用普通会话。请求为 dict'
        #workspaceId 与 cwd 不能同时给
        if ('workspaceId' in 请求 and 请求['workspaceId'] is not None) and ('cwd' in 请求 and 请求['cwd'] is not None):
            raise 远程错误('gateway/bad-request','session.create 接受 workspaceId 或 cwd，不能同时给',{})
        会话标识=请求['sessionId'] if 'sessionId' in 请求 and 请求['sessionId'] is not None else f'session-{uuid.uuid4()}'
        工作区=None
        #有工作区用其路径，否则用请求 cwd 或默认目录
        if 'workspaceId' in 请求 and 请求['workspaceId'] is not None:
            工作区=自身._上下文.workspaceRegistry[请求['workspaceId']]
            if 工作区 is None:
                raise 远程错误('workspace/not-found',f'工作区“{请求["workspaceId"]}”不存在',{'workspaceId':请求['workspaceId']})
        if 工作区 is not None:
            工作目录=工作区.路径
        else:
            工作目录=请求['cwd'] if 'cwd' in 请求 and 请求['cwd'] is not None else 自身._默认cwd
        try:
            采用=自身._智能体控制器.确保会话(会话标识,工作目录,'sessionId' in 请求 and 请求['sessionId'] is not None,请求['agentPreset'] if 'agentPreset' in 请求 else None)
        except Exception as 错误:
            远程错误工具.拒绝创建(会话标识,错误)
        #会话已在后才挂接。失败仍留下已创建的会话
        if 工作区 is not None:
            try:
                工作区.挂接会话(会话标识)
            except (OSError,ValueError,TypeError) as 错误:
                raise 远程错误('session/workspace-attach-failed',f'会话“{会话标识}”已创建，但无法挂接到工作区“{工作区.标识}”：{错误文案工具.失败说明(错误)}',{'sessionId':会话标识,'workspaceId':工作区.标识},原因=错误)
        预设=自身._智能体控制器.会话预设(采用.session)
        结果={'sessionId':会话标识}
        if 预设 is not None:
            结果['agentPreset']=预设
        return 结果

    def 选择模型(自身,请求:dict)->dict:
        '校验并安装会话本地模型选择。请求为 dict'
        智能体=自身._解析智能体(请求['sessionId'])
        def 准入()->dict:
            '串行区内安装选择'
            try:
                请求选择=模型选择.解析({键:请求[键] for 键 in ('provider','model','reasoningEffort') if 键 in 请求})
                解析=自身._上下文.llm.解析调用配置(请求选择.转字典())
                选中=模型选择.解析({键:解析[键] for 键 in ('provider','model','reasoningEffort') if 键 in 解析})
                自身._智能体控制器.选择下次请求(智能体,选中)
                try:
                    自身._上下文.agentDefaultModel.保存选择(
                        模型选择记录(选中.提供方,选中.模型,选中.推理力度),
                    )
                except (OSError,ValueError,TypeError) as 警告:
                    自身._上下文.日志.警告(f'session-controller: 会话的模型选择已改变，但默认值没有保存：{警告}')
                return {'selected':选中.转字典()}
            except 远程错误:
                raise#原样
            except (会话控制器错误,OSError,ValueError,TypeError,KeyError,AttributeError) as 错误:
                提供方=请求['provider'] if 'provider' in 请求 else None
                模型=请求['model'] if 'model' in 请求 else None
                raise 远程错误('session/model-unavailable',错误文案工具.失败说明(错误),{'provider':提供方,'model':模型},原因=错误)
        return 自身._智能体控制器.串行图像准入(智能体,准入)

    def 重命名会话(自身,请求:dict)->dict:
        '追加用户拥有的会话标题。请求为 dict'
        智能体=自身._解析智能体(请求['sessionId'])
        标题服务=自身._上下文.获取服务('sessionTitle')
        if 标题服务 is None:
            raise 远程错误('gateway/internal','无法改名：此部署没有挂载会话标题服务',{})
        try:
            接受=标题服务.重命名(智能体.session,请求['title'])
            return {'title':接受['title'],'seq':接受['eventSeq']}
        except 远程错误:
            raise#原样
        except Exception as 错误:
            if getattr(错误,'name',None)=='SessionTitleInvalidError':#按name识别，不是类型
                raise 远程错误('session/title-invalid',str(错误),{'sessionId':请求['sessionId']})
            raise 远程错误('gateway/internal',f'重命名会话 "{请求["sessionId"]}" 失败：{错误文案工具.失败说明(错误)}',{})

    def 分叉会话(自身,请求:dict)->dict:
        '从已完成回合前缀分叉新会话。请求为 dict'
        锚点=请求['atSeq'] if 'atSeq' in 请求 else None
        #atSeq 若给出，必须是非负整数
        if 锚点 is not None:
            if isinstance(锚点,bool) or (not isinstance(锚点,int)) or 锚点<0:
                raise 远程错误('gateway/bad-request','atSeq 必须是非负整数',{})
        try:
            观测=自身._上下文.sessionQuery.observeSession(请求['sessionId'])
        except 会话不存在:
            raise 远程错误('session/not-found',f'找不到会话 "{请求["sessionId"]}"',{'sessionId':请求['sessionId']})
        except Exception as 错误:
            raise 远程错误('gateway/internal',f'会话 "{请求["sessionId"]}" 的分叉来源不可用：{错误文案工具.失败说明(错误)}',{})
        try:
            事件列表=list(观测.事件 if 观测.事件 is not None else [])
            头=观测.会话头
            末序号=事件列表[-1].序号 if len(事件列表)>0 else -1
            边界=None
            #锚点及之后的第一个 turn/end，否则最近一次完成回合
            if 锚点 is not None:
                for 事件 in 事件列表:
                    if 事件.类型=='turn/end' and 事件.序号>=锚点:
                        边界=事件
                        break
            if 边界 is None and (锚点 is None or 锚点>末序号):
                for 事件 in reversed(事件列表):
                    if 事件.类型=='turn/end':
                        边界=事件
                        break
            if 边界 is None:
                if 锚点 is not None and 锚点<=末序号:#锚在未完成回合内
                    文案=f'会话 "{请求["sessionId"]}" 尚未完成包含事件 {锚点} 的回合'
                else:
                    文案=f'会话 "{请求["sessionId"]}" 没有已完成的回合可供分叉'
                raise 远程错误('session/fork-unavailable',文案,{'sessionId':请求['sessionId']})
            切开=边界.序号+1
            #切开前缀创建子会话，再挂到同一工作区
            try:
                工作区=自身._分叉工作区(头)
            except Exception as 错误:
                raise 远程错误('gateway/internal',f'解析会话 "{请求["sessionId"]}" 的分叉工作区失败：{错误文案工具.失败说明(错误)}',{})
            子标识=f'session-{uuid.uuid4()}'
            组合=自身._智能体控制器.组合智能体(自身._智能体控制器._观测预设(观测))
            try:
                默认记录=自身._上下文.agentDefaultModel.当前选择()
                默认=模型选择(默认记录.提供方,默认记录.模型,默认记录.推理力度)
                元={}
                if 'cwd' in 头 and 头['cwd'] is not None:
                    元['cwd']=头['cwd']
                元['parentSession']=头['id']
                元['isSeeded']=True
                if 'agentPreset' in 组合 and 组合['agentPreset'] is not None:
                    元['agentPreset']=组合['agentPreset']
                自身._上下文.agents.创建({
                    'sessionId':子标识,
                    'seed':事件列表[:切开],
                    'inheritedEventCount':切开,
                    'meta':元,
                    'agentOptions':{'provider':默认.提供方,'model':默认.模型},
                    'setup':组合['setup'],
                })
            except Exception as 错误:
                raise 远程错误('gateway/internal',f'分叉会话“{请求["sessionId"]}”失败：{错误文案工具.失败说明(错误)}',{})
            if 工作区 is not None:
                try:
                    工作区.挂接会话(子标识)
                except (OSError,ValueError,TypeError) as 错误:
                    raise 远程错误(
                        'session/workspace-attach-failed',
                        f'会话“{子标识}”已分叉，但无法挂接到工作区“{工作区.标识}”：{错误文案工具.失败说明(错误)}',
                        {'sessionId':子标识,'workspaceId':工作区.标识},
                        原因=错误,
                    )
            return {'sessionId':子标识}
        finally:
            观测.关闭()

    def 投入提示(自身,请求:dict)->dict:
        '显式恢复后投入提示。请求为 dict'
        内容=请求['content'] if 'content' in 请求 else None
        #空提示或非法 clientTimeZone 直接拒绝
        if not 提示准入工具.有提示内容(内容):
            raise 远程错误(
                'gateway/bad-request',
                '提示内容必须包含非空白文本或一个附件',
                {},
            )
        客户端时区=None
        if 'clientTimeZone' in 请求 and 请求['clientTimeZone'] is not None:
            客户端时区=时区工具.规范化客户端时区(请求['clientTimeZone'])
            if 客户端时区 is None:
                raise 远程错误(
                    'session/invalid-time-zone',
                    'clientTimeZone 必须是 UTC 或合法的 IANA 区域/地点名',
                    {'value':请求['clientTimeZone']},
                )
        智能体=自身._解析智能体(请求['sessionId'])
        #同一 requestId 已接受则返回。提供方没有适配器则拒绝
        if 提示准入工具.有同请求提示(智能体,请求['requestId']):
            return {'accepted':True}
        选择=自身._智能体控制器.选择用于(智能体).当前选择
        if not 提示准入工具.提供方已服务(自身._上下文,选择.提供方):
            raise 远程错误(
                'session/model-unavailable',
                f'没有适配器服务提供方 "{选择.提供方}"；请为这个会话选择模型',
                {'provider':选择.提供方,'model':选择.模型},
            )
        来源={'kind':'user','rpcId':请求['requestId']}
        if 客户端时区 is not None:
            来源['clientTimeZone']=客户端时区
        有图=any(isinstance(内容块,dict) and 'type' in 内容块 and 内容块['type']=='image' for 内容块 in 内容)
        def 准入()->dict:
            '执行准入'
            try:
                #有图时，模型模态不含 image 则拒绝
                if 有图:
                    当前=自身._智能体控制器.选择用于(智能体).当前选择
                    模型=自身._上下文.llm.解析模型信息(当前.提供方,当前.模型)
                    模态=模型.输入模态
                    if 模态 is not None and 'image' not in 模态:
                        raise 远程错误(
                            'session/attachment-invalid',
                            f'当前模型 "{当前.模型}" 不支持图片输入，请切换支持图片的模型',
                            {},
                        )
                #解析回执并准入。期间智能体被拆则 session/not-found
                上传=自身._上下文.fileUploads
                def 解析暂存(回执:object)->object:
                    '解析一条上传回执'
                    return 上传.解析(智能体,回执)
                解析内容,回执列表=提示准入工具.解析提示文件回执(内容,解析暂存)
                准入后的内容=提示准入工具.准入提示内容(自身._上下文.attachments,解析内容)
                消息=消息工具.创建用户消息({'content':准入后的内容,'source':来源})
                现=提示准入工具.活智能体(自身._上下文,智能体.id)
                if 现 is not 智能体:
                    raise 远程错误(
                        'session/not-found',
                        f'会话 "{智能体.id}" 在提示准入期间被释放',
                        {'sessionId':智能体.id},
                    )
                绑定=上传.绑定提示(智能体,回执列表,请求['requestId'])
                try:
                    #steer 走转向，否则排到后续
                    if 'mode' in 请求 and 请求['mode']=='steer':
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
            except Exception as 错误:
                raise 远程错误('session/agent-busy','提示被拒绝',{'reason':str(错误)})
            return {'accepted':True}
        #含图走串行图像准入
        if 有图:
            return 自身._智能体控制器.串行图像准入(智能体,准入)
        return 准入()

    def 读取附件(自身,请求:dict)->dict:
        '读取会话日志引用的图像。请求为 dict'
        #未找到映射 session/not-found
        try:
            事件列表=自身._读取会话事件(请求['sessionId'])
        except 会话未找到 as 错误:
            raise 远程错误('session/not-found',str(错误),{'sessionId':请求['sessionId']})
        except Exception as 错误:
            raise 远程错误(
                'gateway/internal',
                f'会话 "{请求["sessionId"]}" 的附件授权不可用：{错误文案工具.失败说明(错误)}',
                {},
            )
        #日志未引用这张图则拒绝
        引用=图像引用工具.引用图像(事件列表,str(请求['attachmentId']))
        if 引用 is None:
            raise 远程错误(
                'session/attachment-invalid',
                '此会话没有引用这张图片。',
                {},
            )
        try:
            #读回的图像是附件包的值对象，引用按线上字段组回
            读出的图像=自身._上下文.attachments.读取图像(引用)
            编码=base64.b64encode(读出的图像.数据).decode('ascii')
            return {'attachment':读出的图像.引用.转字典(),'data':编码}
        except 附件错误 as 错误:
            raise 远程错误('session/attachment-invalid',str(错误),{})
        except Exception as 错误:
            raise 远程错误('gateway/internal','无法读取图片附件。',{},原因=错误)

    def 更新队列(自身,请求:dict)->dict:
        '变更仍待处理的收件箱出现，必要时恢复冷 Agent。请求为 dict'
        动作=队列动作工具.解析(请求['action'] if 'action' in 请求 else None)
        #冷会话先恢复。找不到会话时当成排队项已不在
        智能体=提示准入工具.活智能体(自身._上下文,请求['sessionId'])
        if 智能体 is None:
            结果=自身._智能体控制器.解析智能体(请求['sessionId'])
            if 'error' in 结果:
                错误=结果['error']
                if 错误.code!='session/not-found':
                    raise 错误
                raise 远程错误('session/queue-item-not-found','排队项已不再处于待处理',{'itemId':请求['itemId'] if 'itemId' in 请求 else None})
            智能体=结果['agent']
        #子智能体须为可继续的自有序号
        if 会话智能体控制器.有子智能体所有者(自身._上下文,智能体.session.header,智能体):
            快照=自身._上下文.sessionProjections.快照(智能体.session,['subagent'])
            身份=快照['values']['subagent'] if 'values' in 快照 and 'subagent' in 快照['values'] else None
            if not isinstance(身份,dict) or ('mode' not in 身份 or 身份['mode']!='continuable') or not 提示准入工具.自有序号(智能体.session,身份['seq']):
                raise 远程错误工具.子智能体所有权错误(请求['sessionId'])
        #先查下一轮队列，再查下一步
        目标=None
        消息=None
        for 候选 in 智能体.inbox.下一轮队列:
            if 候选['id']==请求['itemId']:
                目标='next-turn'
                消息=候选
                break
        if 目标 is None:
            for 候选 in 智能体.inbox.下一步队列:
                if 候选['id']==请求['itemId']:
                    目标='next-step'
                    消息=候选
                    break
        if 目标 is None:
            raise 远程错误('session/queue-item-not-found','排队项已不再处于待处理',{'itemId':请求['itemId']})
        #steer 仅运行中的下一轮。edit 替换，remove 并退役上传
        if isinstance(动作,转向队列动作) and (目标!='next-turn' or 智能体.状态!='running'):
            raise 远程错误('session/steer-unavailable','当前回合不再接受引导',{'itemId':请求['itemId']})
        match 动作:
            case 编辑队列动作():
                新消息=消息工具.冻结消息({**消息,'content':动作.转消息内容()})
                智能体.inbox.替换(请求['itemId'],新消息)
            case 移除队列动作():
                智能体.inbox.移除(请求['itemId'])
                源=消息['source'] if isinstance(消息,dict) and 'source' in 消息 else None
                if isinstance(源,dict) and 'kind' in 源 and 源['kind']=='user' and 'rpcId' in 源:
                    自身._上下文.fileUploads.退休提示(智能体,源['rpcId'])
            case 转向队列动作():
                智能体.inbox.移除(请求['itemId'])
                智能体.转向(消息)
            case _:
                raise 远程错误('gateway/bad-request','未知的队列动作',{'kind':None})
        return {'accepted':True}

    def _解析智能体(自身,会话标识:str)->object:
        '把解析结果收成活智能体'
        结果=自身._智能体控制器.解析智能体(会话标识)
        if 'error' in 结果:
            raise 结果['error']
        return 结果['agent']

    def _读取会话事件(自身,会话标识:str)->list:
        '读附着或冷检视状态的事件列表'
        附着=自身._上下文.sessions.获取(会话标识)
        if 附着 is not None:
            return list(附着.snapshotEvents())
        检视=会话智能体控制器.检视会话(自身._上下文,会话标识)
        return list(检视['events'])

    def _分叉工作区(自身,源头:dict)->object:
        '解析 fork 工作区：直接附着或子智能体祖先'
        工作区列表=自身._上下文.workspaceRegistry.列出()
        for 工作区 in 工作区列表:
            if 源头['id'] in 工作区.会话标识列:
                return 工作区
        if 'origin' not in 源头 or 源头['origin']!='subagent':#普通或已找到
            return None
        谱系=自身._上下文.sessionQuery.追踪会话谱系(源头['id'])
        for 祖先 in 谱系.祖先:
            祖头=祖先.会话头
            for 工作区 in 工作区列表:
                if 祖头['id'] in 工作区.会话标识列:
                    return 工作区
        return None
