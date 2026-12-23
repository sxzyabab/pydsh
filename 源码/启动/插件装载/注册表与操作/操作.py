'dsh plugin 与运行中装载服务共用的配置档包操作。配置档是一份可安装插件的工作目录'
from __future__ import annotations
import os,re,json,tempfile,threading,subprocess
from ....基础设施.通用工具 import 紧凑json编码,建私有目录
from ....基础设施.通用工具 import 保留utf8尾部字节,截断utf8字节
from ....工具.原子写入 import 原子替换工具
from ....工具.线程调度 import 线程调度器
from ....子进程.子进程 import 擦洗父环境
from ...app启动 import (
    读取配置清单,
    解析组合包目录,
    解析配置目录,
    加载覆盖补丁,
)

__all__=[
    '锚定路径规格','组合包清单','保存清单','运行配置档包管理','查看配置档包',
    '读取配置档注册表','注册表参数',
]

相对路径规格=re.compile(r'^(?P<prefix>(?:file|link):)?(?P<path>\.{1,2}(?:[/\\].*)?)$')

def 锚定路径规格(参数:str,工作目录:str)->str:
    '相对包规格锚定到调用方目录，从不相对配置档目录'
    匹配=相对路径规格.match(参数)
    if 匹配 is None or 匹配.group('path') is None:
        return 参数
    前缀=匹配.group('prefix') or ''
    return 前缀+os.path.abspath(os.path.join(工作目录,匹配.group('path')))

def 组合包清单(名称:str,目录:str,锚点:str)->dict|None:
    '读组合包元数据而不加载其 JavaScript；无组合包元数据则返回 None'
    包目录=解析组合包目录('dsh',名称,锚点,目录)
    清单=读取配置清单('dsh',包目录)
    补丁=((清单.get('dsh') or {}).get('bundle') or {}).get('patch')
    return None if 补丁 is None else 清单

def 保存清单(目录:str,清单:dict):
    '原子保存配置档清单并保留无关字段'
    文本=编码清单文本(清单)
    原子替换工具.原子写文件(os.path.join(目录,'package.json'),文本,{'mode':0o600})

def 编码清单文本(清单:dict)->str:
    '缩进两空格的 JSON 加换行'
    return json.dumps(清单,ensure_ascii=False,indent=2,allow_nan=False)+'\n'

def 读取字符串字段(清单:object,字段:str)->str|None:
    '清单上的字符串字段，有则返回'
    字段值=清单.get(字段) if isinstance(清单,dict) else None
    return 字段值 if isinstance(字段值,str) else None

def 调和组合包选择(之前:dict,目录:str,锚点:str,选项:dict):
    '调和包删除与新装组合包，不重开保留依赖'
    #先前选中的名字，仍是组合包或两边都不再是依赖，就保留
    之后=读取配置清单('dsh',目录)
    依赖=list((之后.get('dependencies') or {}).keys())
    之前依赖=set((之前.get('dependencies') or {}).keys())
    先前=list(((之后.get('dsh') or {}).get('profile') or {}).get('bundles') or [])
    组合包=[]
    for 名称 in 先前:
        if 名称 not in 之前依赖 and 名称 not in 依赖:
            组合包.append(名称)
            continue
        if 名称 in 依赖 and 组合包清单(名称,目录,锚点) is not None:
            组合包.append(名称)
    #新出现的依赖是组合包则加载补丁并选入；不是就警告
    for 名称 in 依赖:
        if 名称 in 之前依赖:
            continue
        元数据=组合包清单(名称,目录,锚点)
        if 元数据 is None or 'bundle' not in (元数据.get('dsh') or {}):
            回调=选项.get('onOutput')
            if 回调 is not None:
                回调('dsh: 警告: '+名称+' 未声明 dsh.bundle — 已作为普通依赖安装，不是配置档层\n','stderr')
            continue
        补丁=((元数据.get('dsh') or {}).get('bundle') or {}).get('patch')
        加载覆盖补丁('dsh',os.path.join(解析组合包目录('dsh',名称,锚点,目录),补丁))
        if 名称 not in 组合包:
            组合包.append(名称)
    #列表没变就不写回清单
    if 紧凑json编码(先前)==紧凑json编码(组合包):
        return
    配置档段=dict(之后.get('dsh') or {})
    配置=dict(配置档段.get('profile') or {})
    配置['bundles']=组合包
    配置档段['profile']=配置
    之后=dict(之后)
    之后['dsh']=配置档段
    保存清单(目录,之后)

def 收集流(字节流:object,种类:str,日志句柄:object,写出锁:object,状态:dict,选项:dict):
    '同步读子进程流并写入日志与有界输出'
    while True:
        块=字节流.read(4096)
        if not 块:
            break
        字节=块 if isinstance(块,(bytes,bytearray)) else 块.encode('utf-8')
        with 写出锁:
            日志句柄.write(字节)
            日志句柄.flush()
        回调=选项.get('onOutput')
        if 回调 is not None:
            回调(字节.decode('utf-8',errors='replace'),种类)
        with 写出锁:
            状态['output']=状态['output']+字节
            if len(状态['output'])>选项['outputBytes']:
                #输出按字节累计，尾部截断必须落在字符边界
                原文=状态['output'].decode('utf-8','ignore')
                截断后=保留utf8尾部字节(原文,选项['outputBytes'])
                状态['output']=截断后.encode('utf-8')

def 运行配置档包管理(上下文:dict,参数列表:list,选项:dict)->dict:
    '在调用方已持有配置档写锁的前提下于配置档内执行 pnpm'
    #在配置档里建只属于这次的 pnpm 日志
    目录=上下文['dir'] if 上下文.get('dir') is not None else 解析配置目录(上下文['profile'],上下文.get('home'))
    之前=读取配置清单('dsh',目录)
    日志根=os.path.join(目录,'.plugin-manager','logs')
    建私有目录(日志根)
    日志目录=tempfile.mkdtemp(prefix='operation-',dir=日志根)
    日志路径=os.path.join(日志目录,'pnpm.log')
    日志句柄=open(日志路径,'xb')
    状态={'output':b''}
    try:
        os.chmod(日志路径,0o600)
    except OSError as 错误:
        状态['权限错误']=str(错误)
    #相对规格锚到调用方目录；cli 继承环境，服务执行则擦掉父环境
    写出锁=threading.Lock()
    命令=选项.get('command') or 'pnpm'
    前缀=list(选项.get('args') or [])
    锚定=[锚定路径规格(参数项,上下文['cwd']) for 参数项 in 参数列表]
    环境=dict(os.environ) if 选项['execution']=='cli' else 擦洗父环境()
    if 选项.get('env') is not None:
        环境.update(选项['env'])
    标准输入=None if 选项['execution']=='cli' else subprocess.DEVNULL
    子进程=subprocess.Popen(
        [命令]+前缀+锚定,
        cwd=目录,
        env=环境,
        stdin=标准输入 if 选项['execution']!='cli' else None,
        stdout=None if 选项['execution']=='cli' else subprocess.PIPE,
        stderr=None if 选项['execution']=='cli' else subprocess.PIPE,
        bufsize=0,
    )
    #两边输出进日志；成功且要激活时调和组合包选择
    线程表=[]
    try:
        if 子进程.stdout is not None:
            def 收集标准输出():
                '读子进程标准输出并写入日志'
                收集流(子进程.stdout,'stdout',日志句柄,写出锁,状态,选项)
            线程表.append(线程调度器.启动线程('D2',收集标准输出,'收集标准输出'))
        if 子进程.stderr is not None:
            def 收集标准错误():
                '读子进程标准错误并写入日志'
                收集流(子进程.stderr,'stderr',日志句柄,写出锁,状态,选项)
            线程表.append(线程调度器.启动线程('D2',收集标准错误,'收集标准错误'))
        退出码=子进程.wait()
        for 线程 in 线程表:
            线程.join()
        if 退出码 is None:
            退出码=1
        if 退出码!=0 and len(状态['output'])==0:
            诊断='pnpm 失败'
            日志句柄.write(诊断.encode('utf-8'))
            状态['output']=截断utf8字节(诊断,选项['outputBytes']).encode('utf-8')
        if 退出码==0 and 选项.get('activateNewBundles') is not False:
            调和组合包选择(之前,目录,上下文['installAnchor'],选项)
    finally:
        日志句柄.close()
    结果={
        'exitCode':退出码,
        'output':状态['output'].decode('utf-8',errors='replace'),
    }
    if '权限错误' in 状态:
        结果['权限错误']=状态['权限错误']
    return 结果

def 注册表参数(注册表:str|None)->list:
    '把一次 pnpm 命令指向某注册表。None 表示用 pnpm 自己配置命名的那份'
    if 注册表 is None:
        return []
    return ['--registry='+注册表]

def 读取配置档注册表(目录:str,选项:dict)->str|None:
    '读 pnpm 在配置档里解析出的 registry'
    命令=选项.get('command') or 'pnpm'
    前缀=list(选项.get('args') or [])
    环境=擦洗父环境()
    if 选项.get('env') is not None:
        环境.update(选项['env'])
    try:
        完成=subprocess.run(
            [命令]+前缀+['config','get','registry'],
            cwd=目录,
            env=环境,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )
        文本=(完成.stdout or '').strip()
        回答=文本.split('\n')[-1].strip() if 完成.returncode==0 else ''
    except Exception as 错误:
        raise RuntimeError(f'pkg config get registry 失败：{错误}')
    if re.match(r'^https?://\S+$',回答) is None:
        return None
    return 回答

def 查看配置档包(目录:str,规格:str,选项:dict)->dict:
    '经 pnpm view 询问注册表该规格指向什么；在配置档目录跑以继承注册表与代理'
    #在配置档目录跑 pnpm view，带上注册表并且不重试
    命令=选项.get('command') or 'pnpm'
    前缀=list(选项.get('args') or [])
    环境=擦洗父环境()
    if 选项.get('env') is not None:
        环境.update(选项['env'])
    注册表=选项.get('registry') if 'registry' in 选项 else None
    #跑完记下输出；找不到命令时原因是 FileNotFoundError
    try:
        完成=subprocess.run(
            [命令]+前缀+['view',规格,'name','version','description','dsh','--json']+注册表参数(注册表)+['--config.fetch-retries=0'],
            cwd=目录,
            env=环境,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )
        超时=False
        退出码=完成.returncode
        标准输出=完成.stdout or ''
        标准错误=完成.stderr or ''
        原因=None
    except FileNotFoundError as 错误:
        超时=False
        退出码=None
        标准输出=''
        标准错误=''
        原因=错误
    结果={'exitCode':退出码,'stdout':标准输出,'stderr':标准错误,'timedOut':超时}
    if 原因 is not None:
        结果['cause']=原因
    return 结果
