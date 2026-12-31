'''冻结一次待审调用的五段快照'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from dataclasses import dataclass as 数据类#冻结值对象
lazy from ...基础设施.通用工具 import 紧凑json编码#协议值比较与边界文本
lazy from ...工具.值 import 解析数据类,字段
lazy from .异常 import 审查错误#快照协议错误
if 仅类型检查:
    from ...内核.会话 import 会话事件
    from ...内核.工具 import 工具执行

class 审查快照工具:
    '会话日志与待审调用冻结时的协议值处理'
    @staticmethod
    def 转换成json(日志值:object)->str:
        '一份不可变日志值的 JSON 文本'
        return json.dumps(日志值,ensure_ascii=False,indent=2)

    @staticmethod
    def 解析已记参数(原文:str)->object:
        '复现智能体循环对已记原始参数的解析'
        if 原文=='':
            return {}
        try:
            return json.loads(原文)
        except (json.JSONDecodeError,TypeError,ValueError):
            return 原文

    @staticmethod
    def 判断json相同(左值:object,右值:object)->bool:
        '比较两份无损 JSON 值且不保留别名'
        return 紧凑json编码(左值)==紧凑json编码(右值)

    @staticmethod
    def 是否记录(记录值:object)->bool:
        '已记 JSON 值是否为对象记录'
        return 记录值 is not None and isinstance(记录值,dict)

@解析数据类(错误=审查错误)
class 步骤身份:
    '一次执行事件携带的回合与步骤身份'
    回合:int=字段(键名='turn')
    步骤:int=字段(键名='step')

    @classmethod
    def 从事件数据(类,数据:dict)->步骤身份:
        '复制一条核心执行事件携带的回合与步骤'
        return 类.解析({'turn':数据['turn'],'step':数据['step']})

    def 作用域调用键(自身,调用标识:str)->str:
        '在拥有其寿命的步骤内键入一次调用 id'
        return str(自身.回合)+'\0'+str(自身.步骤)+'\0'+str(调用标识)

@数据类(frozen=True)
class 用户消息历史:
    '保留在审查历史里的一条用户消息，来源与内容按协议 JSON 文本固定'
    角色:str
    来源文本:str
    内容文本:str
    种类='user-message'

    @classmethod
    def 从原始(类,角色:str,来源:dict,内容:list)->用户消息历史:
        '从会话消息的来源记录与内容块数组造一条保留历史'
        #来源与内容属于会话日志和模型协议白名单，存成紧凑 JSON 文本才能保持冻结且无共享引用
        if not isinstance(来源,dict):
            raise 审查错误('自动审查：保留消息来源必须是对象')
        if not isinstance(内容,list):
            raise 审查错误('自动审查：保留消息内容必须是数组')
        return 类(角色,紧凑json编码(来源),紧凑json编码(内容))

    @staticmethod
    def 是否人类指令(来源:dict)->bool:
        '可见消息是否为耐久已发运 Web 人类指令'
        return 'kind' in 来源 and 来源['kind']=='user' and 'rpcId' in 来源 and isinstance(来源['rpcId'],str)

    @staticmethod
    def 是否项目指令(来源:dict)->bool:
        '可见上下文是否为当前项目指令源'
        return 'kind' in 来源 and 来源['kind']=='agent-instructions'

    @staticmethod
    def 是否检查点(来源:dict)->bool:
        '来源是否为压缩检查点'
        return 'kind' in 来源 and 来源['kind']=='compact-checkpoint'

    @staticmethod
    def 是否直接父指令(来源:dict,父会话:str|None)->bool:
        '消息是否耐久归属于子的直接父'
        if 父会话 is None or 'kind' not in 来源 or 来源['kind']!='agent-message':
            return False
        return 'senderSessionId' in 来源 and 来源['senderSessionId']==父会话

    @staticmethod
    def 判定文本角色(来源:dict,序号:int,初始提示序号:int|None,父会话:str|None)->str:
        '给一块保留文本固定角色'
        if 用户消息历史.是否人类指令(来源):
            return 'human-instruction'
        if 序号==初始提示序号 or 用户消息历史.是否直接父指令(来源,父会话):
            return 'direct-parent-instruction'
        if 用户消息历史.是否检查点(来源):
            return 'checkpoint'
        return 'fact'

    @classmethod
    def 拆分用户消息(类,序号:int,来源:dict,内容:list,初始提示序号:int|None,父会话:str|None)->tuple:
        '把一条可见用户角色消息分成带角色的保留块'
        保留块=[]
        for 内容块 in 内容:
            if 'type' in 内容块 and 内容块['type']=='text':
                角色=类.判定文本角色(来源,序号,初始提示序号,父会话)
            else:
                角色='fact'
            保留块.append(类.从原始(角色,来源,[内容块]))
        return tuple(保留块)

    def 转字典(自身)->dict:
        '还原成发给审查模型的驼峰条目'
        return {'kind':自身.种类,'role':自身.角色,
            'source':json.loads(自身.来源文本),'content':json.loads(自身.内容文本),}

@解析数据类(错误=审查错误)
class 工具调用历史:
    '保留在审查历史里的一条历史工具调用'
    模式:str=字段(键名='mode')
    名称:str=字段(键名='name')
    参数文本:str=字段(键名='arguments')
    种类:str=字段(键名='kind',固定为='tool-call')
    角色:str=字段(键名='role',固定为='fact')

@数据类(frozen=True)
class 已记工具模式:
    '已校验的待审工具名称、说明与参数 JSON Schema'
    名称:str
    描述:str
    参数模式文本:str

    @classmethod
    def 从已记模式(类,模式对象:dict,期望名:str,工具种类:str)->已记工具模式:
        '校验已记待审动作必须具备的 schema 字段'
        if ('description' not in 模式对象 or not isinstance(模式对象['description'],str)
                or 'parameters' not in 模式对象
                or not 审查快照工具.是否记录(模式对象['parameters'])):
            raise 审查错误(f'自动审查：待处理 {工具种类} 工具模式不完整')
        return 类(期望名,模式对象['description'],紧凑json编码(模式对象['parameters']))

    def 转字典(自身)->dict:
        '还原成发给审查模型的工具模式字典'
        return {'name':自身.名称,'description':自身.描述,
            'parameters':json.loads(自身.参数模式文本),}

@数据类(frozen=True)
class 原生动作:
    '一次待审的原生工具调用动作'
    工具模式:已记工具模式
    参数文本:str
    模式='native'

    @classmethod
    def 从原始(类,执行:工具执行,头工具:list|None,已记:会话事件)->原生动作:
        '从可见调用与最新请求头解析一次原生动作'
        if (已记.数据['name']!=执行.工具名
                or not 审查快照工具.判断json相同(
                    审查快照工具.解析已记参数(已记.数据['arguments']),执行.参数)):
            raise 审查错误('自动审查：待处理原生调用与已记动作不一致')
        工具模式候选=头工具 if isinstance(头工具,list) else []
        命中工具模式=[]
        for 模式 in 工具模式候选:
            if 审查快照工具.是否记录(模式) and 'name' in 模式 and 模式['name']==执行.工具名:
                命中工具模式.append(模式)
        if len(命中工具模式)!=1:
            raise 审查错误('自动审查：待处理原生工具模式缺失或有歧义')
        工具模式=已记工具模式.从已记模式(命中工具模式[0],执行.工具名,'native')
        return 类(工具模式,紧凑json编码(执行.参数))

    def 转字典(自身)->dict:
        '还原成发给审查模型的待审动作字典'
        工具模式字典=自身.工具模式.转字典()
        return {'mode':自身.模式,'name':工具模式字典['name'],
            'description':工具模式字典['description'],
            'parameters':工具模式字典['parameters'],
            'arguments':json.loads(自身.参数文本),}

@数据类(frozen=True)
class 程序化工具动作:
    '一次待审的 PTC 内层工具调用动作'
    工具模式:已记工具模式
    参数文本:str
    模式='ptc-inner'

    @classmethod
    def 从原始(类,执行:工具执行,开始:程序化分发开始,可见父键:set)->程序化工具动作:
        '从绑定 schema 与已记身份解析一次 PTC 内层动作'
        参数文本=紧凑json编码(执行.参数)
        if (开始.步骤.作用域调用键(开始.父调用标识) not in 可见父键
                or 开始.根调用标识!=执行.根调用号
                or 开始.名称!=执行.工具名
                or 开始.参数文本!=参数文本):
            raise 审查错误('自动审查：待处理 PTC 调用与已记动作不一致')
        if 执行.定义 is None:
            raise 审查错误('自动审查：待处理 PTC 调用没有可用的工具定义')
        模式对象={
            'name':执行.定义.名称,
            'description':执行.定义.描述,
            'parameters':执行.定义.参数模式,
        }
        工具模式=已记工具模式.从已记模式(模式对象,执行.工具名,'PTC')
        return 类(工具模式,参数文本)

    def 转字典(自身)->dict:
        '还原成发给审查模型的待审动作字典'
        工具模式字典=自身.工具模式.转字典()
        return {'mode':自身.模式,'name':工具模式字典['name'],
            'description':工具模式字典['description'],
            'parameters':工具模式字典['parameters'],
            'arguments':json.loads(自身.参数文本),}

@数据类(frozen=True)
class 程序化分发开始:
    '一条已记 PTC 分发开始及其所属步骤'
    事件序号:int
    步骤:步骤身份
    父调用标识:str
    子调用标识:str
    根调用标识:str
    名称:str
    参数文本:str

    @classmethod
    def 从事件(类,事件:会话事件,步骤:步骤身份)->程序化分发开始:
        '从一条 PTC 分发开始事件提取步骤与调用身份'
        数据=事件.数据
        return 类(事件.序号,步骤,数据['parentCallId'],数据['subCallId'],
            数据['rootCallId'],数据['name'],紧凑json编码(数据['arguments']))

    def 转历史条目(自身)->工具调用历史:
        '把一次 PTC 分发开始还原成历史工具调用条目'
        return 工具调用历史('ptc-inner',自身.名称,
            审查快照工具.转换成json(json.loads(自身.参数文本)))

@数据类(frozen=True)
class 程序化工具划定:
    '一次会话日志里 PTC 分发开始与扫描结束时仍打开的步骤'
    开始列表:tuple
    开放步骤:object

    @classmethod
    def 从事件表(类,事件表:tuple)->程序化工具划定:
        '把每次 PTC 开始划到记录时打开的步骤'
        分发开始表=[]
        打开步骤:步骤身份|None=None
        for 事件 in 事件表:
            if 事件.类型=='turn/start' or 事件.类型=='turn/end':
                打开步骤=None
                continue
            if 事件.类型=='step/start':
                打开步骤=步骤身份.从事件数据(事件.数据)
                continue
            if 事件.类型=='step/end':
                打开步骤=None
                continue
            if 事件.类型!='tool/ptc-dispatch-start':
                continue
            if 打开步骤 is None:
                raise 审查错误('自动审查：PTC 调用在会话日志中没有所属步骤')
            分发开始表.append(程序化分发开始.从事件(事件,打开步骤))
        return 类(tuple(分发开始表),打开步骤)

@数据类(frozen=True)
class 审查快照:
    '一次待审调用的路由、工作目录、四段展示数据与待审动作'
    提供方:str
    模型:str
    工作目录:str
    项目指令:tuple
    历史:tuple
    动作:object

    @staticmethod
    def 查找直接父初始提示(智能体:object,事件表:tuple)->int|None:
        '进程内子创建提示在可见角色上的身份'
        会话头=智能体.session.header
        if 'origin' not in 会话头 or 会话头['origin']!='subagent' or 'parentSession' not in 会话头:
            return None
        已过创建界=False
        for 事件 in 事件表:
            if 事件.序号<智能体.session.inheritedEventCount:
                continue
            if 事件.类型=='subagent/descriptor':
                已过创建界=True
                continue
            if (已过创建界 and 事件.类型=='user/message'
                    and 'kind' in 事件.数据['source'] and 事件.数据['source']['kind']=='user'
                    and not 用户消息历史.是否人类指令(事件.数据['source'])):
                return 事件.序号
        return None

    @classmethod
    def 从会话(类,智能体:object,执行:工具执行,工作目录:str)->审查快照:
        '从一份会话与待执行冻结审查员的五段'
        #路由不完整时不能冻结
        事件表=智能体.session.snapshotEvents()
        表面序号=list(智能体.session.surface.nodes)
        请求头=智能体.session.请求头()
        if (请求头 is None
                or 'provider' not in 请求头['config']
                or len(请求头['config']['provider'] or '')==0
                or 'model' not in 请求头['config']
                or len(请求头['config']['model'] or '')==0):
            raise 审查错误('自动审查：没有完整的请求头路由可用')

        #把原生调用和 PTC 开始按当前步骤分桶
        原生调用表=[]
        for 事件 in 事件表:
            if 事件.类型=='tool/call':
                原生调用表.append(事件)
        划定=程序化工具划定.从事件表(事件表)
        当前步骤=划定.开放步骤
        初始提示序号=类.查找直接父初始提示(智能体,事件表)
        按作用域原生={}
        for 事件 in 原生调用表:
            调用键=步骤身份.从事件数据(事件.数据).作用域调用键(事件.数据['callId'])
            if 调用键 not in 按作用域原生:
                按作用域原生[调用键]=[事件]
            else:
                按作用域原生[调用键].append(事件)
        按父开始={}
        按子调用开始={}
        for 开始 in 划定.开始列表:
            子键=开始.步骤.作用域调用键(开始.子调用标识)
            if 子键 in 按子调用开始:
                raise 审查错误('自动审查：PTC 调用身份在会话日志中有歧义')
            按子调用开始[子键]=开始
            父键=开始.步骤.作用域调用键(开始.父调用标识)
            if 父键 not in 按父开始:
                按父开始[父键]=[开始]
            else:
                按父开始[父键].append(开始)
        if 当前步骤 is None:
            raise 审查错误('自动审查：待处理调用在会话日志中没有未关闭步骤')
        当前根键=当前步骤.作用域调用键(执行.根调用号)
        当前根调用表=按作用域原生[当前根键] if 当前根键 in 按作用域原生 else []
        if len(当前根调用表)!=1:
            raise 审查错误('自动审查：待处理根调用在会话日志中缺失或有歧义')
        当前根调用=当前根调用表[0]
        if 执行.父令牌 is None:
            当前程序化开始:程序化分发开始|None=None
        else:
            当前子键=当前步骤.作用域调用键(执行.调用号)
            当前程序化开始=按子调用开始[当前子键] if 当前子键 in 按子调用开始 else None
        if 执行.父令牌 is not None and 当前程序化开始 is None:
            raise 审查错误('自动审查：待处理 PTC 调用在会话日志中缺失或有歧义')
        #沿可见表面收集项目约束、历史事实和可见父键
        项目指令=[]
        历史=[]
        可见父键=set()
        已过当前根=False
        for 序号 in 表面序号:
            事件=事件表[序号]
            if 事件.类型=='user/message':
                if 'kind' in 事件.数据['source'] and 事件.数据['source']['kind']=='tool':
                    continue
                if 用户消息历史.是否项目指令(事件.数据['source']):
                    内容=事件.数据['content']
                    if len(内容)>0:
                        项目指令.append(用户消息历史.从原始('constraint',事件.数据['source'],内容))
                else:
                    历史.extend(用户消息历史.拆分用户消息(事件.序号,事件.数据['source'],
                        事件.数据['content'],初始提示序号,
                        智能体.session.header['parentSession'] if 'parentSession' in 智能体.session.header else None))
                continue
            if 事件.类型!='assistant/message':
                continue
            消息步骤=步骤身份.从事件数据(事件.数据)
            是当前消息=消息步骤==当前步骤
            见到未开始兄=False
            for 内容块 in 事件.数据['message']['content']:
                if 'type' not in 内容块 or 内容块['type']!='tool-call':
                    continue
                调用键=消息步骤.作用域调用键(内容块['id'])
                是当前根=是当前消息 and 内容块['id']==执行.根调用号
                if 是当前根 and 已过当前根:
                    raise 审查错误('自动审查：待处理根调用在当前界面上有歧义')
                调用表=按作用域原生[调用键] if 调用键 in 按作用域原生 else []
                if len(调用表)>1:
                    raise 审查错误('自动审查：原生调用身份在会话日志中有歧义')
                调用=调用表[0] if len(调用表)==1 else None
                该调用开始=按父开始[调用键] if 调用键 in 按父开始 else []
                if 调用 is None:
                    if 是当前消息 and not 已过当前根:
                        raise 审查错误('自动审查：待处理根之前的可见调用在会话日志中缺失')
                    if len(该调用开始)>0:
                        raise 审查错误('自动审查：未启动的可见调用已记下 PTC 分发')
                    见到未开始兄=True
                    continue
                if 见到未开始兄:
                    raise 审查错误('自动审查：可见原生调用日志未形成已启动前缀')
                if (调用.数据['name']!=内容块['name']
                        or 调用.数据['arguments']!=内容块['arguments']):
                    raise 审查错误('自动审查：可见工具调用与已记动作不一致')
                可见父键.add(调用键)
                if 调用 is not 当前根调用 or 执行.父令牌 is not None:
                    历史.append(工具调用历史('native',调用.数据['name'],
                        调用.数据['arguments']))
                for 开始 in 该调用开始:
                    if 开始 is 当前程序化开始:
                        continue
                    历史.append(开始.转历史条目())
                if 是当前根:
                    已过当前根=True
        if not 已过当前根:
            raise 审查错误('自动审查：待处理根调用在当前界面上缺失')

        #父令牌为空走原生，否则走 PTC 内层
        if 执行.父令牌 is None:
            动作=原生动作.从原始(执行,请求头['tools'] if 'tools' in 请求头 else None,当前根调用)
        else:
            动作=程序化工具动作.从原始(执行,当前程序化开始,可见父键)
        return 类(请求头['config']['provider'],请求头['config']['model'],工作目录,
            tuple(项目指令),tuple(历史),动作)

    def 转项目指令字典(自身)->list:
        '把项目指令条目还原成模型可见的驼峰条目'
        条目表=[]
        for 条目 in 自身.项目指令:
            if isinstance(条目,用户消息历史):
                条目表.append(条目.转字典())
            else:
                raise 审查错误('自动审查：项目指令条目类型无法识别')
        return 条目表

    def 转历史字典(自身)->list:
        '把历史条目还原成模型可见的驼峰条目'
        条目表=[]
        for 条目 in 自身.历史:
            if isinstance(条目,用户消息历史):
                条目表.append(条目.转字典())
            elif isinstance(条目,工具调用历史):
                条目表.append(条目.转字典())
            else:
                raise 审查错误('自动审查：历史条目类型无法识别')
        return 条目表

    def 转动作字典(自身)->dict:
        '把待审动作还原成模型可见的驼峰字典'
        if isinstance(自身.动作,原生动作):
            return 自身.动作.转字典()
        if isinstance(自身.动作,程序化工具动作):
            return 自身.动作.转字典()
        raise 审查错误('自动审查：待审动作类型无法识别')

    def 生成用户文本(自身)->str:
        '渲染与固定策略段配对的四段数据'
        return '\n\n'.join([
            'ENVIRONMENT',
            审查快照工具.转换成json({'cwd':自身.工作目录}),
            'PROJECT_INSTRUCTIONS',
            审查快照工具.转换成json(自身.转项目指令字典()),
            'FILTERED_HISTORY',
            审查快照工具.转换成json(自身.转历史字典()),
            'PENDING_ACTION',
            审查快照工具.转换成json(自身.转动作字典()),
        ])
