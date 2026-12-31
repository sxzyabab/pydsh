'面向模型的 job_output、job_list、job_kill 工具，架在 jobs 服务上'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,Literal
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...基础设施.通用工具 import utf8字节数
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...内核.工具 import 工具参数错误,线上键
lazy from ...模型后端.llm import 消息工具
lazy from ...工具.输出保留 import 文本保留器
lazy from .渲染 import 任务渲染工具
lazy from .异常 import 工具任务错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ..后台任务 import 任务投影,任务读取结果,任务事件

__all__=[
    '公开任务模式','配置','完成投递','工具任务错误','工具_任务插件',
]

公开任务模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'kind':{'type':'string','required':True},
        'label':{'type':'string','required':True},
        'status':{
            'type':'string',
            'required':True,
            'enum':['running','stopping','completed','killed','failed'],
        },
        'detail':{'type':'string'},
        'startedAt':{'type':'integer','required':True},
        'finishedAt':{'type':'integer'},
    },
}
class 任务工具配置(BaseModel):
    '任务工具的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    等待缺省毫秒:int=Field(30000,alias='waitTimeoutMs',ge=1,description='job_output 默认等多久')
    等待上限毫秒:int=Field(600000,alias='maxWaitTimeoutMs',ge=1,description='job_output 最多等多久')
    完成投递:Literal['quiet','wakeup']=Field('wakeup',alias='completionDelivery',description='任务结束时是否唤醒智能体')
    连续唤醒上限:int|None=Field(None,alias='maxConsecutiveWakes',ge=1,description='连续唤醒最多几个回合')

    @field_validator('连续唤醒上限')
    @classmethod
    def 核对唤醒上限(类,待验:object)->object:
        '整数值的浮点也收，布尔与小数拒绝'
        if 待验 is None or isinstance(待验,int):
            return 待验
        if isinstance(待验,float) and 待验.is_integer():
            return int(待验)
        raise ValueError('maxConsecutiveWakes 必须是整数个回合')

完成投递=('quiet','wakeup')

class 任务文本工具:
    '把任务输出文本压进字节上限，并抽出单文本块'

    @staticmethod
    def 保留尾部(文本:str,最大字节:int)->str:
        '按尾部策略压进字节上限'
        保留器=文本保留器(后缀字节=最大字节)
        保留器 << 文本
        return 保留器.收尾().文本

    @staticmethod
    def 保留头部(文本:str,最大字节:int)->str:
        '按头部策略压进字节上限'
        保留器=文本保留器(前缀字节=最大字节)
        保留器 << 文本
        return 保留器.收尾().文本

    @staticmethod
    def 后缀适配(正文:str,后缀:str,最大字节:int|None,省略标记:str)->str:
        '在上限内拼接内容与后缀'
        全文=正文+后缀
        if 最大字节 is None or utf8字节数(全文)<=最大字节:
            return 全文
        固定=('' if 正文.endswith(省略标记.lstrip()) else 省略标记)+后缀
        固定字节=utf8字节数(固定)
        if 固定字节>=最大字节:
            return 任务文本工具.保留尾部(固定,最大字节)
        return 任务文本工具.保留尾部(正文,最大字节-固定字节)+固定

    @staticmethod
    def 单文本原文(内容:object)->str|None:
        '恰好一块文本时抽出原文，否则为 None'
        if 内容 is None or len(内容)!=1:
            return None
        块=内容[0]
        if 块['type']!='text':
            return None
        return 块['text']


class 任务调用工具:
    '任务工具调用时取会话标识、输出上限、任务号和待决卡片'

    @staticmethod
    def 调用方标识(执行:工具执行)->object:
        '工具执行所属智能体的会话标识'
        智能体=执行.智能体
        if 智能体 is None:
            return None
        return 智能体.id

    @staticmethod
    def 可见输出上限(上下文:上下文,执行:工具执行)->int|None:
        'job_output 与 job_kill 所点名任务的生产者上限'
        工具名=执行.工具名
        if 工具名!='job_output' and 工具名!='job_kill':
            return None
        参数=执行.参数
        任务号=参数['job_id'] if 参数 is not None and 'job_id' in 参数 else None
        if (not isinstance(任务号,str)) or len(任务号)==0:
            return None
        for 快照 in 上下文.jobs.列出(任务调用工具.调用方标识(执行)):
            if 快照.标识==任务号:
                return 快照.输出上限字节
        return None

    @staticmethod
    def 校验任务号(任务号:str)->str:
        '校验 ParameterSchemaSpec 表达不了的非空约束'
        if len(任务号)==0:
            raise 工具参数错误(['非法的 job_id：需要非空字符串，实际得到 '+紧凑json编码(任务号)])
        return 任务号

    @staticmethod
    def 呈现任务调用(标题:str,种类:str,原始输入:object=None)->dict:
        '三个通用任务控制共用的待决呈现'
        视图={'card':'generic','title':标题,'kind':种类}
        if 原始输入 is not None:
            视图['rawInput']=原始输入
        return 视图


class 工具_任务插件:
    '挂接控制器、完成投递、系统提示，并登记三个面向模型的任务工具'
    依赖=['tools','jobs','systemPrompt']
    可选依赖=['agents']#完成通知要投给在线智能体；缺了只记警告
    Config=任务工具配置

    def __init__(自身,上下文:上下文,配置值:任务工具配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #等待与唤醒上限在模式里已校验过
        上下文=自身.上下文
        配置值=自身.配置值
        等待缺省=配置值.等待缺省毫秒
        等待上限=配置值.等待上限毫秒
        投递=配置值.完成投递
        唤醒预算=配置值.连续唤醒上限
        if 等待缺省>等待上限:
            raise 工具任务错误('tool-jobs：waitTimeoutMs（'+str(等待缺省)+'）超过 maxWaitTimeoutMs（'+str(等待上限)+'）')
        #用户发言时清掉连续唤醒计数
        if 投递=='wakeup' and 唤醒预算 is not None:
            def 认领收件箱(派发对象:object,载荷:dict):
                '用户输入重置连续唤醒预算'
                智能体=载荷['agent']
                消息=载荷['message']
                来源=消息['source'] if 消息 is not None and 'source' in 消息 else None
                if 来源 is not None and 来源['kind']=='user':
                    设置内部数据(智能体,'工具_任务.花掉的唤醒',0)
            上下文.监听('agent/inbox/claimed',认领收件箱)
        #执行前记下这次能看见的输出上限，收口时再按它截断
        def 预执行(派发对象:object,执行:工具执行,下一步:可调用)->object:
            '插到 tools/pre-execute 链前，记下本次可见上限'
            最大字节=任务调用工具.可见输出上限(上下文,执行)
            if 最大字节 is not None:
                设置内部数据(执行,'工具_任务.输出上限',最大字节)
            return 下一步()
        上下文.监听('tools/pre-execute',预执行,{'前置':True})
        def 收口任务内容(执行:工具执行,结果:object)->list|None:
            '按记下的或现查的上限收口工具可见内容'
            最大字节=获取内部数据(执行,'工具_任务.输出上限',None)
            if 最大字节 is None:
                最大字节=任务调用工具.可见输出上限(上下文,执行)
            设置内部数据(执行,'工具_任务.输出上限',None)
            if 最大字节 is None:
                return None
            名=执行.工具名
            是否错误=结果['isError'] if isinstance(结果,dict) else 结果.isError
            if 名=='job_output' and (not 是否错误):
                值=结果['value']
                文本=值['text']
                正文=文本 if len(文本)>0 else '（没有新输出）'
                if 正文.endswith('\n'):
                    内容=正文[0:-1]
                else:
                    内容=正文
                后缀='\n'+任务渲染工具.状态行(值['job'])
                内容块=结果['content'] if 'content' in 结果 else None
                if 任务文本工具.单文本原文(内容块)==(内容+后缀):
                    return [{'type':'text','text':任务文本工具.后缀适配(内容,后缀,最大字节,'\n[output truncated]')}]
            内容=结果['content'] if 'content' in 结果 else None
            文本=任务文本工具.单文本原文(内容)
            if 文本 is None:
                return None
            return [{'type':'text','text':任务文本工具.后缀适配(文本,'',最大字节,'\n[结果已截断]')}]
        #挂上控制器，并写入后台任务的系统提示
        上下文.jobs.挂接控制器('tool-jobs')
        段顺序=上下文.systemPrompt.获取段落顺序('TOOL_JOBS')
        上下文.systemPrompt.段落(
            'tool:jobs',
            段顺序,
            '跟踪你启动的每一个后台任务 id。任务结束时你会在会话内收到通知——不要忙等或对某一个任务睡眠；继续做相互独立的步骤，不要重复正在运行的任务的工作。给出最终回答之前，用 job_output 收集每一个仍然相关的任务（只有当你确实被它挡住时才把 wait 设为 true），并用 job_kill 停掉已经不再重要的任务。',
        )
        #未收集的完成按投递方式送给所属智能体
        模型已杀=set()
        def 收结算(事件:任务事件):
            '把未收集的完成投递给所属智能体'
            #removed 只清记账；其余非 settled 直接忽略
            if 事件.种类=='removed':
                模型已杀.discard(事件.任务.标识)
                return
            if 事件.种类!='settled':
                return
            #已送达、拆除中或没有所有者就不再投
            已送达=(事件.任务.标识 in 模型已杀) or 事件.已等待
            模型已杀.discard(事件.任务.标识)
            if 已送达 or 事件.起因=='teardown' or 事件.任务.所有者 is None:
                return
            智能体表=上下文.获取服务('agents',False)
            if 智能体表 is None:
                上下文.日志.警告('缺 agents，任务完成通知未注册')
                return
            所有者=智能体表.获取(事件.任务.所有者)
            if 所有者 is None:
                return
            任务=事件.任务
            前缀='后台任务 '+str(任务.标识)
            细节='（'+str(任务.种类)+'：'+str(任务.标签)+'）已结束 '+任务渲染工具.状态行(任务渲染工具.公开任务(任务))
            动作='\n已完成；请用 job_output。'
            全文=前缀+细节+'。用 job_output 读取它的输出。'
            最大字节=任务.输出上限字节
            if 最大字节 is None or utf8字节数(全文)<=最大字节:
                通知文本=全文
            else:
                省略='\n[通知已截断]'
                固定=前缀+省略+动作
                固定字节=utf8字节数(固定)
                if 固定字节<=最大字节:
                    if 固定字节==最大字节:
                        通知文本=固定
                    else:
                        通知文本=前缀+任务文本工具.保留头部(细节,最大字节-固定字节)+省略+动作
                else:
                    紧凑=前缀+动作
                    紧凑字节=utf8字节数(紧凑)
                    if 紧凑字节<=最大字节:
                        通知文本=紧凑
                    else:
                        动作字节=utf8字节数(动作)
                        if 动作字节>=最大字节:
                            通知文本=任务文本工具.保留尾部(动作,最大字节)
                        else:
                            通知文本=任务文本工具.保留头部(前缀,最大字节-动作字节)+动作
            消息=消息工具.创建用户消息({
                'content':[{'type':'text','text':通知文本}],
                'source':{'kind':'tool-jobs','form':'notice','summary':消息工具.截上下文摘要(任务.种类+' '+任务.标签+' '+任务渲染工具.状态行(任务渲染工具.公开任务(任务)))},
            })
            #空闲且还有连续唤醒预算才后续，否则只注入
            if 投递=='wakeup' and 所有者.状态=='idle':
                if 唤醒预算 is None:
                    所有者.后续(消息)
                    return
                花掉的次数=获取内部数据(所有者,'工具_任务.花掉的唤醒',0)
                if 花掉的次数<唤醒预算:
                    设置内部数据(所有者,'工具_任务.花掉的唤醒',花掉的次数+1)
                    所有者.后续(消息)
                    return
            所有者.注入(消息)
        上下文.jobs.事件.订阅({'owners':'scope'},收结算)
        #登记 job_output：可选等待后再读增量
        def 渲染输出(_参数:object,结果值:dict)->list:
            '正文加状态行'
            文本=结果值['text']
            正文=文本 if len(文本)>0 else '（没有新输出）'
            分隔='' if 正文.endswith('\n') else '\n'
            return [{'type':'text','text':正文+分隔+任务渲染工具.状态行(结果值['job'])}]

        def 呈现输出(任务号:str,等待:bool|None,超时毫秒:float|None)->dict:
            'job_output 待决卡片'
            return 任务调用工具.呈现任务调用('读取后台任务 '+str(任务号)+' 的输出','read',任务号)

        @上下文.tools.登记(
            名称='job_output',
            描述=('读取一个后台任务。流式任务只返回上次读取之后的输出；'
                +'最终输出任务在结算后返回结果。每次响应都以 '
                +'`[status: ...]` 结尾。读取默认不阻塞，除非 `wait: true`，那时最多等到配置的上限。'),
            渲染=渲染输出,
            呈现调用=呈现输出,
            最终化内容=收口任务内容,
        )
        def 读输出(
            任务号:Annotated[str,线上键('job_id'),'启动此后台工作的工具所返回的任务 id。'],
            等待:Annotated[bool|None,线上键('wait'),'阻塞到任务进入终态或超时。超时的等待返回 [status: running]，任务仍然存活。']=None,
            超时毫秒:Annotated[float|None,线上键('timeout_ms'),'最长等待毫秒数（只在 wait: true 时有意义）。默认是配置的等待超时，并受配置的最大值限制。']=None,
            *,
            执行,
        )->dict:
            '校验后可选等待，再读输出'
            标识=任务调用工具.校验任务号(任务号)
            会话=任务调用工具.调用方标识(执行)
            if 等待 is True:
                收超时=等待缺省 if 超时毫秒 is None else 超时毫秒
                上下文.jobs.等待(标识,min(收超时,等待上限),会话)
            读取=上下文.jobs.读取(标识,会话)
            溢出=读取.任务.输出.溢出路径
            可见=[]
            for 分块 in 读取.分块:
                if 分块.通道!='log':
                    可见.append(分块)
            标准输出=''.join(分块.文本 for 分块 in 可见 if 分块.通道!='stderr')
            标准错误=''.join(分块.文本 for 分块 in 可见 if 分块.通道=='stderr')
            分隔='\n' if len(标准输出)>0 and (not 标准输出.endswith('\n')) else ''
            正文=标准输出+(分隔+'[stderr]\n'+标准错误 if len(标准错误)>0 else '')
            有缺口=读取.有损
            if 有缺口 is not True:
                for 分块 in 可见:
                    if 分块.缺口在前 is True:
                        有缺口=True
                        break
            if not 有缺口:
                增量=正文
            else:
                路径文=', '.join(溢出) if len(溢出)>0 else '（不可用）'
                通知='[部分输出已从内存丢弃；完整输出：'+路径文+']'
                连接='\n' if len(正文)>0 and (not 正文.endswith('\n')) else ''
                增量=正文+连接+通知
            结果=读取.结果
            if 结果 is None:
                文本=增量
            else:
                连接='\n' if len(增量)>0 and (not 增量.endswith('\n')) else ''
                文本=增量+连接+结果
            return {'text':文本,'job':任务渲染工具.公开任务(读取.任务)}

        #登记 job_list
        def 渲染列表(_参数:object,任务列表:tuple)->list:
            '空列表占位或一行一条'
            if len(任务列表)==0:
                文本='(no background jobs)'
            else:
                行列表=[]
                for 条 in 任务列表:
                    行列表.append(str(条['id'])+' ['+str(条['kind'])+'] '+str(条['status'])+' — '+str(条['label']))
                文本='\n'.join(行列表)
            return [{'type':'text','text':文本}]

        def 呈现列表()->dict:
            'job_list 待决卡片'
            return 任务调用工具.呈现任务调用('列出后台任务','read')

        @上下文.tools.登记(
            名称='job_list',
            描述='列出你的后台任务（运行中和已结束），包括它们的 id、种类和状态。',
            渲染=渲染列表,
            呈现调用=呈现列表,
        )
        def 列任务(*,执行)->tuple:
            '列出可见任务并投影公开快照'
            任务列表=上下文.jobs.列出(任务调用工具.调用方标识(执行))
            return tuple(任务渲染工具.公开任务(条) for 条 in 任务列表)

        #登记 job_kill：只请求取消，不等工作停下
        def 渲染终止(_参数:object,结果值:dict)->list:
            '已结束或已请求取消文案'
            if 结果值['outcome']=='already-finished':
                文本='job '+str(结果值['job']['id'])+' had already finished '+任务渲染工具.状态行(结果值['job'])
            else:
                文本='requested cancellation of job '+str(结果值['job']['id'])
            return [{'type':'text','text':文本}]

        def 呈现终止(任务号:str,原因:str|None)->dict:
            'job_kill 待决卡片'
            return 任务调用工具.呈现任务调用('终止后台任务 '+str(任务号),'execute',任务号)

        @上下文.tools.登记(
            名称='job_kill',
            描述='按任务 id 请求取消一个正在运行的后台任务。立即返回；工作真正停下后，任务会以 killed 结算。',
            渲染=渲染终止,
            呈现调用=呈现终止,
            最终化内容=收口任务内容,
        )
        def 终止任务(
            任务号:Annotated[str,线上键('job_id'),'启动此后台工作的工具所返回的任务 id。'],
            原因:Annotated[str|None,线上键('reason'),'可选的简短原因，记入日志并转给该任务。']=None,
            *,
            执行,
        )->dict:
            '请求取消并返回非消费公开快照'
            标识=任务调用工具.校验任务号(任务号)
            会话=任务调用工具.调用方标识(执行)
            结果=上下文.jobs.终止(标识,会话,原因)
            if 结果=='requested':
                模型已杀.add(标识)
            快照=任务渲染工具.公开任务(上下文.jobs.获取(标识,会话))
            结局='already-finished' if 结果=='already-finished' else 'cancellation-requested'
            return {'outcome':结局,'job':快照}

        return 读输出,列任务,终止任务

default=工具_任务插件
