from __future__ import annotations
lazy import hashlib,json,os,shutil,tempfile,time,threading
lazy from collections.abc import Callable as 可调用
lazy from .启动器 import 启动ACP测试智能体
lazy from .工作区 import 捕获工作区快照
lazy from .会话文件 import 最新持久会话路径,断言持久会话版本
lazy from .异常 import 会话快照错误

__all__=['快照溢出根','运行场景']

默认等待超时毫秒=10_000
轮询间隔毫秒=10

def 等待直到(谓词:可调用,超时毫秒:int=默认等待超时毫秒,间隔毫秒:int=轮询间隔毫秒):
    '超时前反复调用谓词直至不抛'
    截止=time.monotonic()+超时毫秒/1000
    末次=None
    while time.monotonic()<截止:
        try:
            谓词()
            return
        except Exception as 错误:
            末次=错误
            time.sleep(间隔毫秒/1000)
    raise 末次 or TimeoutError('等待超时')

def 快照溢出根(夹具文件:str,平台:str|None=None)->str:
    '推导稳定定长逻辑溢出前缀；绝不在此分配文件'
    if 平台 is None:
        平台=os.name
    场景=os.path.basename(os.path.dirname(夹具文件))
    键=hashlib.sha256(场景.encode('utf-8')).hexdigest()[:9]
    根='/t' if 平台=='nt' else '/tmp'
    return f'{根}/dsh-acp-snap-{键}'

def 收获会话日志(根:str)->list:
    '收获会话根下每个最高世代持久化日志，主优先'
    日志列表=[]
    if not os.path.isdir(根):
        return 日志列表
    文件列表=[]
    for 目录,_,名称列表 in os.walk(根):
        for 名称 in 名称列表:
            文件列表.append(os.path.relpath(os.path.join(目录,名称),根))
    for 相对 in 最新持久会话路径(文件列表):
        路径=os.path.join(根,相对)
        with open(路径,'r',encoding='utf-8') as 句柄:
            内容=句柄.read()
        断言持久会话版本(os.path.basename(路径),内容)
        首行=next((行 for 行 in 内容.split('\n') if 行.strip()!=''),'{}')
        头=json.loads(首行)
        项={'id':头['id'] if isinstance(头.get('id'),str) else '','createdAt':头['createdAt'] if isinstance(头.get('createdAt'),(int,float)) else 0,'content':内容}
        if isinstance(头.get('parentSession'),str):
            项['parentSession']=头['parentSession']
        日志列表.append(项)
    日志列表.sort(key=lambda 项:(0 if 'parentSession' not in 项 else 1,项['createdAt'],项['id']))
    return 日志列表

def 最新回合已关闭(内容:str)->bool:
    '最新完整原始 JSONL 回合边界是否关闭'
    完整=内容[:内容.rfind('\n')+1] if '\n' in 内容 else 内容
    return 完整.rfind('\n{"type":"turn/end",')>完整.rfind('\n{"type":"turn/start",')

def 最新标题跟在回合结束后(内容:str)->bool:
    '最新完整标题是否出现在最新完整回合结束之后'
    完整=内容[:内容.rfind('\n')+1] if '\n' in 内容 else 内容
    回合结束=完整.rfind('\n{"type":"turn/end",')
    return 回合结束>=0 and 完整.rfind('\n{"type":"session/title",')>回合结束

def 最新事件跟在回合结束后(内容:str,类型:str)->bool:
    'type 的完整记录是否出现在最新完整回合结束之后'
    完整=内容[:内容.rfind('\n')+1] if '\n' in 内容 else 内容
    回合结束=完整.rfind('\n{"type":"turn/end",')
    return 回合结束>=0 and 完整.rfind(f'\n{{"type":"{类型}",')>回合结束

def 最新打开回合(内容:str)->int|None:
    '返回最新打开回合号'
    完整=内容[:内容.rfind('\n')+1] if '\n' in 内容 else 内容
    开始=完整.rfind('\n{"type":"turn/start",')
    if 开始<=完整.rfind('\n{"type":"turn/end",'):
        return None
    结束=完整.find('\n',开始+1)
    记录=json.loads(完整[开始+1:结束 if 结束>=0 else None])
    回合=(记录.get('data') or {}).get('turn')
    if not isinstance(回合,int) or isinstance(回合,bool) or 回合<1:
        raise 会话快照错误('snapshot-harness: 非法的已持久化 turn/start 记录')
    return 回合

def 有关闭回合(内容:str,回合:int)->bool:
    '原始会话日志是否含请求的关闭回合'
    for 行 in 内容.split('\n'):
        if not 行:
            continue
        事件=json.loads(行)
        if 事件.get('type')=='turn/end' and (事件.get('data') or {}).get('turn')==回合:
            return True
    return False

def 描述符后有请求头(内容:str)->bool:
    '子日志是否在自有描述符事件后含模型工作'
    行列表=[行 for 行 in 内容.split('\n') if 行]
    事件列表=[json.loads(行) for 行 in 行列表]
    描述符=-1
    for 索引,事件 in enumerate(事件列表):
        if 事件.get('type')=='subagent/descriptor':
            描述符=索引
    return 描述符>=0 and any(事件.get('type')=='request/header' for 事件 in 事件列表[描述符+1:])

def 运行步骤(客户端:dict,步骤:dict,工作目录:str,等更新:可调用,取会话标识:可调用,设会话标识:可调用,等回合开始:可调用,等回合结束:可调用,等子回合结束:可调用,等目标阶段:可调用,等收件箱:可调用,等标题:可调用,等事件后:可调用):
    '经客户端连接驱动一步输入'
    # 会话还没建起来时，只做初始化和新建
    操作=步骤.get('op')
    if 操作=='initialize':
        客户端['initialize']({'protocolVersion':1,'clientCapabilities':{}})
        return
    if 操作=='newSession':
        结果=客户端['newSession']({'cwd':工作目录,'mcpServers':[]})
        设会话标识(结果['sessionId'])
        return
    if 操作=='newSessionExpectError':
        try:
            参数={'cwd':工作目录,'mcpServers':[]}
            if 'additionalDirectories' in 步骤:
                参数['additionalDirectories']=步骤['additionalDirectories']
            客户端['newSession'](参数)
            raise 会话快照错误('snapshot-harness: 期望 session/new 被拒绝，但它成功了')
        except Exception:
            if 'expected session/new' in str(sys_exc()):
                raise
            return

    # 提示发出后，有的要等助手文本，有的要等它失败，有的马上取消
    if 操作=='prompt':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 prompt')
        客户端['prompt']({'sessionId':标识,'prompt':[{'type':'text','text':步骤['text']}]})
        return
    if 操作=='promptContent':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 promptContent')
        客户端['prompt']({'sessionId':标识,'prompt':步骤['content']})
        return
    if 操作=='promptAndWaitForAgentMessage':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 promptAndWaitForAgentMessage')
        等待文本=步骤['waitForText']
        def 匹配(更新:dict)->bool:
            '精确文本块'
            return 更新.get('sessionUpdate')=='agent_message_chunk' and 更新.get('content',{}).get('type')=='text' and 更新.get('content',{}).get('text')==等待文本
        完成=threading.Thread(target=lambda:等更新(匹配),daemon=True)
        完成.start()
        客户端['prompt']({'sessionId':标识,'prompt':[{'type':'text','text':步骤['text']}]})
        完成.join()
        return
    if 操作=='promptExpectError':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 promptExpectError')
        try:
            客户端['prompt']({'sessionId':标识,'prompt':[{'type':'text','text':步骤['text']}]})
            raise 会话快照错误('snapshot-harness: 期望提示失败，但它成功了')
        except Exception:
            if 'expected the prompt' in str(sys_exc()):
                raise
            return
    if 操作=='promptAndCancel':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 promptAndCancel')
        结果盒={}
        def 派发():
            '不阻塞取消路径'
            try:
                结果盒['ok']=客户端['prompt']({'sessionId':标识,'prompt':[{'type':'text','text':步骤['text']}]})
            except Exception as 错误:
                结果盒['error']=错误
        线程=threading.Thread(target=派发,daemon=True)
        线程.start()
        if 步骤.get('waitForFile') is not None:
            等待工作区文件(工作目录,步骤['waitForFile']['path'],步骤['waitForFile'].get('timeoutMs'))
        else:
            等回合开始(标识)
        客户端['cancel']({'sessionId':标识})
        线程.join()
        return

    # 文件、回合、子回合、目标、收件箱、标题和回合后事件都在这里等
    if 操作=='waitForFile':
        等待工作区文件(工作目录,步骤['path'],步骤.get('timeoutMs'))
        return
    if 操作=='waitForTurnEnd':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 waitForTurnEnd')
        等回合结束(标识,步骤.get('timeoutMs'))
        return
    if 操作=='waitForSubagentTurnEnd':
        等子回合结束(步骤.get('child') or 1,步骤.get('timeoutMs'),步骤.get('minimumTurn'))
        return
    if 操作=='waitForGoalPhase':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 waitForGoalPhase')
        等目标阶段(标识,步骤['phase'],步骤.get('timeoutMs'))
        return
    if 操作=='waitForInboxMessage':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 waitForInboxMessage')
        等收件箱(标识,步骤['text'],步骤.get('timeoutMs'))
        return
    if 操作=='waitForTitleAfterTurnEnd':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 waitForTitleAfterTurnEnd')
        等标题(标识,步骤.get('timeoutMs'))
        return
    if 操作=='waitForEventAfterTurnEnd':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 waitForEventAfterTurnEnd')
        等事件后(标识,步骤['type'],步骤.get('timeoutMs'))
        return
    if 操作=='waitForTurnStart':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 waitForTurnStart')
        等回合开始(标识,步骤.get('timeoutMs'),步骤.get('minimumTurn'))
        return

    # 取消可以先等一个文件。其余操作直接拒绝
    if 操作=='cancel':
        标识=取会话标识()
        if 标识 is None:
            raise 会话快照错误('snapshot-harness: 在 newSession 之前调用 cancel')
        if 步骤.get('waitForFile') is not None:
            等待工作区文件(工作目录,步骤['waitForFile']['path'],步骤['waitForFile'].get('timeoutMs'))
        客户端['cancel']({'sessionId':标识})
        return
    raise 会话快照错误(f'snapshot-harness：未知输入操作 {步骤!r}')

def sys_exc()->object:
    '返回当前异常实例'
    return __import__('sys').exc_info()[1]

def 等待工作区文件(工作目录:str,路径:str,超时毫秒:int|None=None):
    '等待证明外部动作到达就绪的 cwd 相对标记'
    if 超时毫秒 is None:
        超时毫秒=默认等待超时毫秒
    目标=os.path.join(工作目录,路径)
    def 检查():
        '文件必须出现'
        if not os.path.exists(目标):
            raise 会话快照错误(f'snapshot-harness：工作区文件 "{路径}" 在 {超时毫秒}ms 内没有出现')
    等待直到(检查,超时毫秒)

def 运行场景(输入:dict,选项:dict)->dict:
    '对新鲜 spawn 的子进程端到端运行场景'
    # 临时目录先备好。溢出根要等进入主路径才创建
    父=选项.get('workspaceParent') or tempfile.gettempdir()
    工作目录=tempfile.mkdtemp(prefix='acp-snap-cwd-',dir=父)
    别名=list({os.path.realpath(工作目录)})
    会话根=tempfile.mkdtemp(prefix='acp-snap-sessions-')
    溢出根=None#真实溢出目录（稍后分配）
    已启动=None
    会话标识=None
    会话日志=[]
    结果=None
    失败=None
    try:
        溢出根=tempfile.mkdtemp(prefix='acp-snap-spill-')
        if 选项.get('workspaceDir') and os.path.exists(选项['workspaceDir']):
            for 名 in os.listdir(选项['workspaceDir']):
                源=os.path.join(选项['workspaceDir'],名)
                目标=os.path.join(工作目录,名)
                if os.path.isdir(源):
                    shutil.copytree(源,目标)
                else:
                    shutil.copy2(源,目标)
        准备=选项.get('prepareWorkspace')
        if 准备 is not None:
            准备(工作目录)
        忽略根=['.agents','.pydsh','.pydsh-profile-patches','.pydsh-snapshot-stream-ready']
        初始工作区=捕获工作区快照(工作目录,{'ignoredRootEntries':忽略根})

        # 环境带上快照根和溢出根。权限答案按给出的顺序逐个消费
        环境={
            **(选项.get('env') or {}),
            **{名:None for 名 in ('http_proxy','HTTP_PROXY','https_proxy','HTTPS_PROXY','no_proxy','NO_PROXY','all_proxy','ALL_PROXY')},
            'DSH_SNAPSHOT':选项['mode'],
            'DSH_SNAPSHOT_FILE':选项['fixtureFile'],
            'DSH_SNAPSHOT_SESSIONS_ROOT':会话根,
            'DSH_SNAPSHOT_SPILL_ROOT':溢出根,
            'DSH_SNAPSHOT_SPILL_LOCATOR_ROOT':快照溢出根(选项['fixtureFile']),
            'PYDSH_HOME':os.path.join(工作目录,'.pydsh'),
            'DSH_AGENTS_HOME':os.path.join(工作目录,'.agents'),
        }
        if 选项.get('overrideFile'):
            环境['DSH_SNAPSHOT_OVERRIDE']=选项['overrideFile']
        if 选项.get('childFiles'):
            环境['DSH_SNAPSHOT_CHILD_FILES']=os.pathsep.join(选项['childFiles'])
        权限队列=list(输入.get('permissionAnswers') or [])
        脚本错误=None
        def 请求权限(参数:dict)->dict:
            'FIFO 消费权限答案'
            nonlocal 脚本错误
            if not 权限队列:
                return {'outcome':{'outcome':'cancelled'}}
            答案=权限队列.pop(0)
            选项列表=参数.get('options') or []
            命中=next((项 for 项 in 选项列表 if 项.get('kind')==答案.get('kind')),None)
            if 命中 is None:
                脚本错误=会话快照错误(
                    f"snapshot-harness：脚本给出的权限答案 {答案.get('kind')} 不在"
                    +f"提供的选项里 [{', '.join(项.get('kind','') for 项 in 选项列表)}]",
                )
                return {'outcome':{'outcome':'cancelled'}}
            return {'outcome':{'outcome':'selected','optionId':命中.get('optionId')}}
        启动选项={'agent':选项['agent'],'cwd':工作目录,'env':环境,'requestPermission':请求权限}
        if 选项.get('configPath'):
            启动选项['configPath']=选项['configPath']
        已启动=启动ACP测试智能体(启动选项)
        客户端=已启动['client']
        def 设标识(标识:object):
            '写入会话标识'
            nonlocal 会话标识
            会话标识=标识
        def 等回合开始(标识:str,超时:int|None=None,最小:int|None=None):
            '等待持久化打开回合'
            def 检查():
                '打开回合就绪'
                日志=next((项 for 项 in 收获会话日志(会话根) if 项['id']==标识),None)
                打开=None if 日志 is None else 最新打开回合(日志['content'])
                if 打开 is None or (最小 is not None and 打开<最小):
                    细节='turn/start' if 最小 is None else f'回合 {最小} 或更后的 turn/start'
                    raise 会话快照错误(f'snapshot-harness：会话 "{标识}" 在 {超时 or 默认等待超时毫秒}ms 内没有持久化 {细节}')
            等待直到(检查,超时 or 默认等待超时毫秒)
        def 等回合结束(标识:str,超时:int|None=None):
            '等待关闭回合'
            def 检查():
                '关闭回合就绪'
                日志=next((项 for 项 in 收获会话日志(会话根) if 项['id']==标识),None)
                if 日志 is None or not 最新回合已关闭(日志['content']):
                    raise 会话快照错误(f'snapshot-harness：会话 "{标识}" 在 {超时 or 默认等待超时毫秒}ms 内没有持久化 turn/end')
            等待直到(检查,超时 or 默认等待超时毫秒)
        def 等子回合结束(子:int,超时:int|None=None,最小:int=1):
            '等待第 N 个子会话关闭回合'
            消息=f'snapshot-harness：子智能体 #{子} 在 {超时 or 默认等待超时毫秒}ms 内没有持久化已关闭的回合 {最小 or 1}'
            def 检查():
                '子回合关闭'
                日志列表=收获会话日志(会话根)
                日志=日志列表[子] if 子<len(日志列表) else None
                if 日志 is None or not 最新回合已关闭(日志['content']) or not 描述符后有请求头(日志['content']) or not 有关闭回合(日志['content'],最小 or 1):
                    raise 会话快照错误(消息)
            try:
                等待直到(检查,超时 or 默认等待超时毫秒)
            except Exception as 原因:
                raise 会话快照错误(消息) from 原因
        def 等目标阶段(标识:str,阶段:object,超时:int|None=None):
            '等待目标阶段'
            def 检查():
                '阶段到达'
                内容=next((项['content'] for 项 in 收获会话日志(会话根) if 项['id']==标识),None)
                命中=False
                if 内容:
                    for 行 in 内容.split('\n'):
                        if not 行:
                            continue
                        事件=json.loads(行)
                        if 事件.get('type')=='goal/change' and ((事件.get('data') or {}).get('goal') or {}).get('phase')==阶段:
                            命中=True
                            break
                if not 命中:
                    raise 会话快照错误(f'snapshot-harness：会话 "{标识}" 在 {超时 or 默认等待超时毫秒}ms 内没有持久化目标阶段 "{阶段}"')
            等待直到(检查,超时 or 默认等待超时毫秒)
        def 等收件箱(标识:str,文本:str,超时:int|None=None):
            '等待收件箱文本'
            def 检查():
                '收件箱含文本'
                日志=next((项 for 项 in 收获会话日志(会话根) if 项['id']==标识),None)
                命中=False
                if 日志:
                    for 行 in 日志['content'].split('\n'):
                        if not 行:
                            continue
                        记录=json.loads(行)
                        if 记录.get('type')!='agent/inbox/spliced':
                            continue
                        for 消息 in (记录.get('data') or {}).get('inserted') or []:
                            for 块 in 消息.get('content') or []:
                                if 块.get('type')=='text' and isinstance(块.get('text'),str) and 文本 in 块['text']:
                                    命中=True
                if not 命中:
                    raise 会话快照错误(f'snapshot-harness：会话 "{标识}" 在 {超时 or 默认等待超时毫秒}ms 内没有持久化预期的收件箱消息')
            等待直到(检查,超时 or 默认等待超时毫秒)
        def 等标题(标识:str,超时:int|None=None):
            '等待标题跟在回合结束后'
            def 检查():
                '标题就绪'
                日志=next((项 for 项 in 收获会话日志(会话根) if 项['id']==标识),None)
                if 日志 is None or not 最新标题跟在回合结束后(日志['content']):
                    raise 会话快照错误(f'snapshot-harness：会话 "{标识}" 在 turn/end 之后 {超时 or 默认等待超时毫秒}ms 内没有持久化 session/title')
            等待直到(检查,超时 or 默认等待超时毫秒)
        def 等事件后(标识:str,类型:str,超时:int|None=None):
            '等待事件跟在回合结束后'
            def 检查():
                '事件就绪'
                日志=next((项 for 项 in 收获会话日志(会话根) if 项['id']==标识),None)
                if 日志 is None or not 最新事件跟在回合结束后(日志['content'],类型):
                    raise 会话快照错误(f'snapshot-harness：会话 "{标识}" 在 turn/end 之后 {超时 or 默认等待超时毫秒}ms 内没有持久化 {类型}')
            等待直到(检查,超时 or 默认等待超时毫秒)

        # 步骤走完后收获日志和工作区。脚本写错的权限答案在这里抛出
        for 步骤 in 输入.get('steps') or []:
            运行步骤(
                客户端,步骤,工作目录,已启动['waitForUpdate'],
                lambda:会话标识,设标识,等回合开始,等回合结束,等子回合结束,等目标阶段,等收件箱,等标题,等事件后,
            )
            if 脚本错误 is not None:
                raise 脚本错误
        已启动['close']()
        会话日志=收获会话日志(会话根)
        最终工作区=捕获工作区快照(工作目录,{'ignoredRootEntries':忽略根})
        结果={
            'rawStdout':已启动['rawStdout'](),
            'stderr':已启动['stderr'](),
            'cwd':工作目录,
            'cwdAliases':别名,
            'initialWorkspace':初始工作区,
            'finalWorkspace':最终工作区,
            'sessionLogs':会话日志,
        }
        if 会话标识 is not None:
            结果['sessionId']=会话标识

    # 失败时附上 stderr。临时目录无论成败都删掉
    except Exception as 错误:
        标准错=已启动['stderr']() if 已启动 else ''
        if 标准错:
            失败=会话快照错误(f'snapshot-harness：场景失败：{错误}\n智能体标准错误：\n{标准错}')
            失败.__cause__=错误#保留 cause
        else:
            失败=错误
    finally:
        if 已启动 is not None:
            try:
                已启动['close']('SIGKILL')
            except OSError:#进程已经退出，收尾失败不影响清理
                pass
        for 路径 in (工作目录,会话根,溢出根):
            if 路径 is None:#尚未分配溢出根
                continue
            shutil.rmtree(路径,ignore_errors=True)
    if 失败 is not None:
        raise 失败
    return 结果
