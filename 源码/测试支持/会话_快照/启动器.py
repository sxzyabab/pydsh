from __future__ import annotations
lazy import json,os,sys,tempfile,threading,time
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.include import 读取配置文件,写出配置,快照配置名
lazy from ...启动.app启动 import 启动
lazy from ...acp.acp import 协议版本
lazy from .异常 import 会话快照错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['启动ACP测试智能体','物化配置档补丁']

def 读补丁文件(参数列表:list)->list:
    '把 --patch 后面的文件收成补丁对象'
    补丁=[]
    下标=0
    while 下标<len(参数列表):
        if 参数列表[下标]=='--patch':
            文档=读取配置文件(参数列表[下标+1])
            if isinstance(文档,list):
                补丁.extend(文档)
            下标+=2
        else:
            下标+=1
    return 补丁

def 回放补丁路径(源:str)->str:
    '推导仅回放兄弟补丁'
    基=os.path.basename(源)
    回放名=快照配置名(基)
    return os.path.join(os.path.dirname(源),回放名)

def 裸包名(说明符:str)->str|None:
    '把裸包或子路径说明符解析为包名'
    if 说明符.startswith('.') or 说明符.startswith('/') or ':' in 说明符:
        return None
    段=说明符.split('/')
    return f'{段[0]}/{段[1]}' if 说明符.startswith('@') and len(段)>=2 else 段[0]

def 物化配置档补丁(源:str,工作目录:str,目标目录:str,索引:int)->str:
    '把手写补丁拷进启动 cwd，并把相对插件名改成绝对'
    解析=读取配置文件(源)
    if not isinstance(解析,list):
        raise 会话快照错误(f'快照配置档补丁必须是顶层数组：{源}')
    基目录=os.path.dirname(源)
    def 解析名(值:str)->str:
        '相对路径转 file URL；裸包保留'
        if 值.startswith('./') or 值.startswith('../'):
            return 'file://'+os.path.abspath(os.path.join(基目录,值)).replace('\\','/')
        return 值
    def 访问条目(条目:object):
        '递归解析 name'
        if isinstance(条目,dict) and isinstance(条目.get('name'),str):
            条目['name']=解析名(条目['name'])
            if 条目.get('group') is True and isinstance(条目.get('config'),list):
                for 子 in 条目['config']:
                    访问条目(子)
    for 补丁 in 解析:
        if isinstance(补丁,dict):
            if isinstance(补丁.get('name'),str):
                补丁['name']=解析名(补丁['name'])
            for 条目 in 补丁.get('insert') or []:
                访问条目(条目)
    目标=os.path.join(目标目录,f'{索引}-{os.path.basename(源)}')
    文本=写出配置(解析,目标)
    with open(目标,'w',encoding='utf-8') as 句柄:
        句柄.write(文本 if 文本.endswith('\n') else 文本+'\n')
    return 目标

def 配置档参数(配置档:str,基础补丁:str,选定补丁:str,快照模式:object,工作目录:str)->list:
    '从基础与可选场景补丁构建一次 dsh 配置档调用'
    基础=os.path.abspath(os.path.join(工作目录,基础补丁))
    选定=os.path.abspath(os.path.join(工作目录,选定补丁))
    补丁列表=[基础,回放补丁路径(选定)] if 快照模式=='replay' else list(dict.fromkeys([基础,选定]))
    物化根=os.path.join(工作目录,'.pydsh-profile-patches')
    os.makedirs(物化根,exist_ok=True)
    物化目录=tempfile.mkdtemp(prefix='launch-',dir=物化根)
    物化=[物化配置档补丁(文件,工作目录,物化目录,索引) for 索引,文件 in enumerate(补丁列表)]
    参数=['--profile',配置档]
    for 文件 in 物化:
        参数.extend(['--patch',文件])
    return 参数

def 启动ACP测试智能体(选项:dict)->dict:
    '在这个进程里挂上配置。ACP 报文走管道，不再另起 Node'
    # 进程还没启动时，先备好配置参数、管道和要换上的环境
    智能体=选项['agent']
    工作目录=选项['cwd']
    选定配置=选项.get('configPath') or 智能体['configPath']
    配置参数=(
        ['--config',选定配置] if 'profile' not in 智能体
        else 配置档参数(智能体['profile'],智能体['configPath'],选定配置,(选项.get('env') or {}).get('DSH_SNAPSHOT'),工作目录)
    )
    入读,入写=os.pipe()
    出读,出写=os.pipe()
    智能体入=open(入读,'r',encoding='utf-8')
    测试写=open(入写,'wb',buffering=0)
    测试读=open(出读,'rb',buffering=0)
    智能体出=open(出写,'w',encoding='utf-8',buffering=1)
    想要的环境={
        **(选项.get('env') or {}),
        'PYDSH_HOME':os.path.join(工作目录,'.pydsh'),
        'DSH_AGENTS_HOME':os.path.join(工作目录,'.agents'),
    }
    旧环境={键:os.environ.get(键) for 键 in 想要的环境}
    旧入,旧出,旧目录=sys.stdin,sys.stdout,os.getcwd()
    for 键,值 in 想要的环境.items():
        if 值 is None:
            os.environ.pop(键,None)
        else:
            os.environ[键]=值
    def 接上管道(_上下文:上下文):
        '插件加载前把标准流换成管道，ACP 会抓住这两个对象'
        sys.stdin=智能体入
        sys.stdout=智能体出

    # 插件加载那一刻换上管道，启动一返回就把环境和目录改回去
    os.chdir(工作目录)
    try:
        上下文=启动('acp-snapshot',os.path.abspath(选定配置),读补丁文件(配置参数),接上管道)
    finally:
        sys.stdin=旧入
        sys.stdout=旧出
        os.chdir(旧目录)
        for 键,值 in 旧环境.items():
            if 值 is None:
                os.environ.pop(键,None)
            else:
                os.environ[键]=值

    # 后台读管道。应答唤醒挂起请求，更新和权限在锁里分路
    子进程=type('管道端',(),{'stdin':测试写,'stdout':测试读,'stderr':None})()
    标准错块=[]
    原始缓冲=[]
    更新列表=[]
    更新等待者=[]
    更新流失败=None
    锁=threading.Lock()
    下一标识=[1]
    挂起={}
    def 读标准错():
        '收集 stderr'
        while True:
            块=子进程.stderr.read(4096) if 子进程.stderr else b''
            if not 块:
                break
            标准错块.append(块.decode('utf-8',errors='replace'))
    def 读标准出():
        '分流 stdout 到缓冲与 JSON-RPC'
        # 按行拆开 stdout。空行和坏 JSON 在进锁之前丢掉
        nonlocal 更新流失败
        缓冲=b''
        while True:
            块=子进程.stdout.read(4096) if 子进程.stdout else b''
            if not 块:
                break
            原始缓冲.append(块)
            缓冲+=块
            while b'\n' in 缓冲:
                行,缓冲=缓冲.split(b'\n',1)
                if 行.strip()==b'':
                    continue
                try:
                    帧=json.loads(行.decode('utf-8'))
                except Exception:
                    continue

                # 锁里分成三路：应答唤醒挂起，更新通知等待者，权限当场回写
                with 锁:
                    if 'id' in 帧 and 帧['id'] in 挂起:
                        事件,盒=挂起.pop(帧['id'])
                        盒['frame']=帧
                        事件.set()
                    elif 帧.get('method')=='session/update':
                        更新=帧.get('params',{}).get('update')
                        更新列表.append(更新)
                        for 索引 in range(len(更新等待者)-1,-1,-1):
                            等待=更新等待者[索引]
                            try:
                                命中=等待['match'](更新)
                            except Exception as 错误:
                                更新等待者.pop(索引)
                                等待['reject'](错误)
                                continue
                            if 命中:
                                更新等待者.pop(索引)
                                等待['resolve'](更新)
                    elif 帧.get('method')=='session/request_permission':
                        回调=选项.get('requestPermission') or (lambda _参数:{'outcome':{'outcome':'cancelled'}})
                        应答=回调(帧.get('params') or {})
                        响应={'jsonrpc':'2.0','id':帧.get('id'),'result':应答}
                        子进程.stdin.write((json.dumps(响应,ensure_ascii=False)+'\n').encode('utf-8'))
                        子进程.stdin.flush()

        # 流已经关掉、匹配的更新还没到时，还在等的一律拒绝
        with 锁:
            if 更新流失败 is None:
                更新流失败=会话快照错误('ACP 测试智能体的更新流在匹配的会话更新到达前就关闭了')
                for 等待 in 更新等待者[:]:
                    等待['reject'](更新流失败)
                更新等待者.clear()
    threading.Thread(target=读标准错,daemon=True).start()
    threading.Thread(target=读标准出,daemon=True).start()

    # 测试端从这里发请求、等更新，关闭时拆掉这棵插件树
    def 请求(方法:str,参数:object)->object:
        '发请求并等响应'
        事件=threading.Event()
        盒={}
        with 锁:
            标识=下一标识[0]
            下一标识[0]+=1
            挂起[标识]=(事件,盒)
        帧={'jsonrpc':'2.0','id':标识,'method':方法,'params':参数}
        子进程.stdin.write((json.dumps(帧,ensure_ascii=False)+'\n').encode('utf-8'))
        子进程.stdin.flush()
        事件.wait()
        响应=盒.get('frame') or {}
        if 'error' in 响应:
            raise 会话快照错误(json.dumps(响应['error'],ensure_ascii=False))
        return 响应.get('result')
    客户端={
        'initialize':lambda 参数:请求('initialize',参数),
        'newSession':lambda 参数:请求('session/new',参数),
        'listSessions':lambda 参数:请求('session/list',参数),
        'resumeSession':lambda 参数:请求('session/resume',参数),
        'closeSession':lambda 参数:请求('session/close',参数),
        'setSessionConfigOption':lambda 参数:请求('session/setConfigOption',参数),
        'prompt':lambda 参数:请求('session/prompt',参数),
    }
    def 等更新(匹配:可调用)->object:
        '未来某次会话更新匹配谓词时返回'
        if 更新流失败 is not None:
            raise 更新流失败
        事件=threading.Event()
        盒={}
        def 兑现(更新:object):
            '写入并放行'
            盒['update']=更新
            事件.set()
        def 拒绝(原因:object):
            '写入错误并放行'
            盒['error']=原因
            事件.set()
        with 锁:
            for 历史更新 in 更新列表:
                try:
                    if 匹配(历史更新):
                        return 历史更新
                except Exception as 错误:
                    raise 错误
            更新等待者.append({'match':匹配,'resolve':兑现,'reject':拒绝})
        事件.wait()
        if 'error' in 盒:
            raise 盒['error']
        return 盒['update']
    def 关闭(信号名:object=None):
        '关掉写入端并拆掉这棵插件树'
        try:
            测试写.close()
        except OSError:#写端已经关了，收尾失败不影响拆除
            pass
        上下文.纤程.拆除()
    return {
        'child':上下文,
        'spawned':True,
        'client':客户端,
        'updates':更新列表,
        'rawStdout':lambda:b''.join(原始缓冲).decode('utf-8',errors='replace'),
        'stderr':lambda:''.join(标准错块),
        'waitForUpdate':等更新,
        'close':关闭,
        'protocolVersion':协议版本,
    }
