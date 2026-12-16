'冻结一次待审调用的五段快照'
import json
from ...基础设施.通用工具 import 紧凑json编码
from .异常 import 审查错误

def 转换成json(日志值):
    '一份不可变日志值的 JSON 文本'
    return json.dumps(日志值,ensure_ascii=False,indent=2)

def 解析已记参数(原文):
    '复现智能体循环对已记原始参数的解析'
    if 原文=='':
        return {}
    try:
        return json.loads(原文)
    except (json.JSONDecodeError,TypeError,ValueError):
        return 原文

def 判断json相同(左值,右值):
    '比较两份无损 JSON 值且不保留别名'
    return 紧凑json编码(左值)==紧凑json编码(右值)

def 是否记录(记录值):
    '已记 JSON 值是否为对象记录'
    return 记录值 is not None and isinstance(记录值,dict)

def 校验已记模式(模式对象,期望名,工具种类):
    '校验已记待审动作必须具备的 schema 字段'
    if not isinstance(模式对象.get('description'),str) or not 是否记录(模式对象.get('parameters')):
        raise 审查错误('自动审查：待处理 '+工具种类+' 工具模式不完整')
    return {'name':期望名,'description':模式对象['description'],'parameters':模式对象['parameters']}

def 是否人类指令(来源):
    '可见消息是否为耐久已发运 Web 人类指令'
    return 来源.get('kind')=='user' and isinstance(来源.get('rpcId'),str)

def 是否项目指令(来源):
    '可见上下文是否为当前项目指令源'
    return 来源.get('kind')=='agent-instructions'

def 是否检查点(来源):
    '来源是否为压缩检查点'
    return 来源.get('kind')=='compact-checkpoint'

def 是否直接父指令(来源,父会话):
    '消息是否耐久归属于子的直接父'
    return 父会话 is not None and 来源.get('kind')=='agent-message' and 来源.get('senderSessionId')==父会话

def 查找直接父初始提示(智能体,事件表):
    '进程内子创建提示在可见角色上的身份'
    会话头=智能体.session.header
    if 会话头.get('origin')!='subagent' or 'parentSession' not in 会话头:
        return None
    已过创建界=False
    for 事件 in 事件表:
        if 事件['seq']<智能体.session.inheritedEventCount:
            continue
        if 事件['type']=='subagent/descriptor':
            已过创建界=True
            continue
        if 已过创建界 and 事件['type']=='user/message' and 事件['data']['source'].get('kind')=='user' and not 是否人类指令(事件['data']['source']):
            return 事件['seq']
    return None

def 判定文本角色(来源,序号,初始提示序号,父会话):
    '给一块保留文本固定角色'
    if 是否人类指令(来源):
        return 'human-instruction'
    if 序号==初始提示序号 or 是否直接父指令(来源,父会话):
        return 'direct-parent-instruction'
    if 是否检查点(来源):
        return 'checkpoint'
    return 'fact'

def 过滤用户条目(序号,来源,内容,初始提示序号,父会话):
    '把一条可见用户角色消息分成带角色的保留块'
    保留块=[]
    for 内容块 in 内容:
        角色=判定文本角色(来源,序号,初始提示序号,父会话) if 内容块.get('type')=='text' else 'fact'
        保留块.append({'kind':'user-message','role':角色,'source':来源,'content':[内容块]})
    return 保留块

def 复制步骤身份(数据):
    '复制一条核心执行事件携带的回合与步骤'
    return {'turn':数据['turn'],'step':数据['step']}

def 判断同一步骤(左身份,右身份):
    '比较两份回合与步骤身份'
    return 左身份['turn']==右身份['turn'] and 左身份['step']==右身份['step']

def 生成作用域调用键(步骤,调用id):
    '在拥有其寿命的步骤内键入一次调用 id'
    return str(步骤['turn'])+'\0'+str(步骤['step'])+'\0'+str(调用id)

def 划定程序化工具开始(事件表):
    '把每次 PTC 开始划到记录时打开的步骤'
    分发开始表=[]
    打开步骤=None
    for 事件 in 事件表:
        if 事件['type']=='turn/start' or 事件['type']=='turn/end':
            打开步骤=None
            continue
        if 事件['type']=='step/start':
            打开步骤=复制步骤身份(事件['data'])
            continue
        if 事件['type']=='step/end':
            打开步骤=None
            continue
        if 事件['type']!='tool/ptc-dispatch-start':
            continue
        if 打开步骤 is None:
            raise 审查错误('自动审查：PTC 调用在会话日志中没有所属步骤')
        分发开始表.append({'event':事件,'step':打开步骤})
    return {'starts':分发开始表,'openStep':打开步骤}

def 解析原生动作(执行,头工具,已记):
    '从可见调用与最新请求头解析一次原生动作'
    if 已记['data']['name']!=执行.工具名 or not 判断json相同(解析已记参数(已记['data']['arguments']),执行.参数):
        raise 审查错误('自动审查：待处理原生调用与已记动作不一致')
    工具模式候选=头工具 if isinstance(头工具,list) else []
    命中工具模式=[]
    for 模式 in 工具模式候选:
        if 是否记录(模式) and 模式.get('name')==执行.工具名:
            命中工具模式.append(模式)
    if len(命中工具模式)!=1:
        raise 审查错误('自动审查：待处理原生工具模式缺失或有歧义')
    模式=校验已记模式(命中工具模式[0],执行.工具名,'native')
    return {'mode':'native','name':模式['name'],'description':模式['description'],'parameters':模式['parameters'],'arguments':执行.参数}

def 解析程序化工具动作(执行,开始,可见父键):
    '从绑定 schema 与已记身份解析一次 PTC 内层动作'
    事件=开始['event']
    if (生成作用域调用键(开始['step'],事件['data']['parentCallId']) not in 可见父键
            or 事件['data']['rootCallId']!=执行.根调用号
            or 事件['data']['name']!=执行.工具名
            or not 判断json相同(事件['data']['arguments'],执行.参数)):
        raise 审查错误('自动审查：待处理 PTC 调用与已记动作不一致')
    if 执行.模式 is None or 执行.模式.get('name')!=执行.工具名:
        raise 审查错误('自动审查：待处理 PTC 绑定模式缺失或不一致')
    模式=校验已记模式(执行.模式,执行.工具名,'PTC')
    return {'mode':'ptc-inner','name':模式['name'],'description':模式['description'],'parameters':模式['parameters'],'arguments':执行.参数}

def 冻结审查快照(智能体,执行,工作目录):
    '从一份会话与待执行冻结审查员的五段'
    #路由不完整时不能冻结
    事件表=智能体.session.snapshotEvents()
    表面序号=list(智能体.session.surface.nodes)
    请求头=智能体.session.请求头()
    if 请求头 is None or len(请求头['config'].get('provider') or '')==0 or len(请求头['config'].get('model') or '')==0:
        raise 审查错误('自动审查：没有完整的请求头路由可用')

    #把原生调用和 PTC 开始按当前步骤分桶
    原生调用表=[]
    for 事件 in 事件表:
        if 事件['type']=='tool/call':
            原生调用表.append(事件)
    划定=划定程序化工具开始(事件表)
    当前步骤=划定['openStep']
    初始提示序号=查找直接父初始提示(智能体,事件表)
    按作用域原生={}
    for 事件 in 原生调用表:
        调用键=生成作用域调用键(复制步骤身份(事件['data']),事件['data']['callId'])
        if 调用键 not in 按作用域原生:
            按作用域原生[调用键]=[事件]
        else:
            按作用域原生[调用键].append(事件)
    按父开始={}
    按子调用开始={}
    for 开始 in 划定['starts']:
        子键=生成作用域调用键(开始['step'],开始['event']['data']['subCallId'])
        if 子键 in 按子调用开始:
            raise 审查错误('自动审查：PTC 调用身份在会话日志中有歧义')
        按子调用开始[子键]=开始
        父键=生成作用域调用键(开始['step'],开始['event']['data']['parentCallId'])
        if 父键 not in 按父开始:
            按父开始[父键]=[开始]
        else:
            按父开始[父键].append(开始)
    if 当前步骤 is None:
        raise 审查错误('自动审查：待处理调用在会话日志中没有未关闭步骤')
    当前根调用表=按作用域原生.get(生成作用域调用键(当前步骤,执行.根调用号)) or []
    if len(当前根调用表)!=1:
        raise 审查错误('自动审查：待处理根调用在会话日志中缺失或有歧义')
    当前根调用=当前根调用表[0]
    当前程序化开始=None if 执行.父令牌 is None else 按子调用开始.get(生成作用域调用键(当前步骤,执行.调用号))
    if 执行.父令牌 is not None and 当前程序化开始 is None:
        raise 审查错误('自动审查：待处理 PTC 调用在会话日志中缺失或有歧义')
    #沿可见表面收集项目约束、历史事实和可见父键
    项目指令=[]
    历史=[]
    可见父键=set()
    已过当前根=False
    for 序号 in 表面序号:
        事件=事件表[序号]
        if 事件['type']=='user/message':
            if 事件['data']['source'].get('kind')=='tool':
                continue
            if 是否项目指令(事件['data']['source']):
                内容=事件['data']['content']
                if len(内容)>0:
                    项目指令.append({'kind':'user-message','role':'constraint','source':事件['data']['source'],'content':内容})
            else:
                历史.extend(过滤用户条目(事件['seq'],事件['data']['source'],事件['data']['content'],初始提示序号,智能体.session.header.get('parentSession')))
            continue
        if 事件['type']!='assistant/message':
            continue
        消息步骤=复制步骤身份(事件['data'])
        是当前消息=判断同一步骤(消息步骤,当前步骤)
        见到未开始兄=False
        for 内容块 in 事件['data']['message']['content']:
            if 内容块.get('type')!='tool-call':
                continue
            调用键=生成作用域调用键(消息步骤,内容块['id'])
            是当前根=是当前消息 and 内容块['id']==执行.根调用号
            if 是当前根 and 已过当前根:
                raise 审查错误('自动审查：待处理根调用在当前界面上有歧义')
            调用表=按作用域原生.get(调用键) or []
            if len(调用表)>1:
                raise 审查错误('自动审查：原生调用身份在会话日志中有歧义')
            调用=调用表[0] if len(调用表)==1 else None
            该调用开始=按父开始.get(调用键) or []
            if 调用 is None:
                if 是当前消息 and not 已过当前根:
                    raise 审查错误('自动审查：待处理根之前的可见调用在会话日志中缺失')
                if len(该调用开始)>0:
                    raise 审查错误('自动审查：未启动的可见调用已记下 PTC 分发')
                见到未开始兄=True
                continue
            if 见到未开始兄:
                raise 审查错误('自动审查：可见原生调用日志未形成已启动前缀')
            if 调用['data']['name']!=内容块['name'] or 调用['data']['arguments']!=内容块['arguments']:
                raise 审查错误('自动审查：可见工具调用与已记动作不一致')
            可见父键.add(调用键)
            if 调用 is not 当前根调用 or 执行.父令牌 is not None:
                历史.append({'kind':'tool-call','role':'fact','mode':'native','name':调用['data']['name'],'arguments':调用['data']['arguments']})
            for 开始 in 该调用开始:
                if 开始 is 当前程序化开始:
                    continue
                历史.append({'kind':'tool-call','role':'fact','mode':'ptc-inner','name':开始['event']['data']['name'],'arguments':转换成json(开始['event']['data']['arguments'])})
            if 是当前根:
                已过当前根=True
    if not 已过当前根:
        raise 审查错误('自动审查：待处理根调用在当前界面上缺失')

    #父令牌为空走原生，否则走 PTC 内层
    if 执行.父令牌 is None:
        动作=解析原生动作(执行,请求头.get('tools'),当前根调用)
    else:
        动作=解析程序化工具动作(执行,当前程序化开始,可见父键)
    return {'provider':请求头['config']['provider'],'model':请求头['config']['model'],'cwd':工作目录,'projectInstructions':项目指令,'history':历史,'action':动作}
