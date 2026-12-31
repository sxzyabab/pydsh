'会话检出的本地变更：分叉点、一个范围的补丁、文件新侧文本，以及分支范围的规模'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....文件系统.文件系统 import 文件系统错误,文件过大,解析选项
lazy from .git import 创建目录内git,输出过大
lazy from .差异 import 解码文本,解析差异,解析行数统计,表示未跟踪文件
lazy from .解析 import 解析名称,排列远端顺序
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话

__all__=['查找分叉点','读取本地差异','读取本地文本','统计本地变更','计算领先数','差异过大','过滤器配置错误','没有分叉点']


class 差异过大(Exception):
    '补丁、文件列表或文件超过上限'
    def __init__(自身,消息:str):
        '记下说明'
        super().__init__(消息)
        自身.name='DiffTooLarge'


class 过滤器配置错误(Exception):
    '过滤器配置没读全，比较还没有开始'
    def __init__(自身,消息:str):
        '记下说明'
        super().__init__(消息)
        自身.name='FilterConfigError'


class 没有分叉点(Exception):
    '分支范围找不到分叉点'
    def __init__(自身,消息:str):
        '记下说明'
        super().__init__(消息)
        自身.name='NoForkPoint'


差异参数=(
    '-c','core.quotePath=false','diff','--no-ext-diff','--no-textconv','--submodule=short',
    '--ignore-submodules=dirty','--no-color','-M','--src-prefix=a/','--dst-prefix=b/',
)
二进制探测=8000


def 生成过滤器覆盖(git:可调用)->dict:
    '关掉已配置的 clean 和 process 过滤器。读不全就停止比较'
    try:
        过滤器输出=git('filters',['config','--null','--name-only','--get-regexp','^filter\\.'],(0,1))
    except Exception as 错误:
        raise 过滤器配置错误('无法读完 Git 过滤器配置；没有进行比较') from 错误
    覆盖={}
    for 配置键 in 过滤器输出['stdout'].split('\0'):
        if not 配置键.endswith('.clean') and not 配置键.endswith('.process'):
            continue
        驱动=配置键[:配置键.rfind('.')]
        覆盖[驱动+'.clean']=''
        覆盖[驱动+'.process']=''
        覆盖[驱动+'.required']='false'
    return 覆盖


def 查找分叉点(git:可调用,检查:dict,创建记录:dict|None)->dict|None:
    '会话创建的工作树用它的基准提交。否则按远端顺序找默认分支的合并基准'
    if 创建记录 is not None and 创建记录['path']==检查['checkout']['root']:
        标签=创建记录['from'] if 创建记录['from'] is not None else 创建记录['baseCommit'][:7]
        return {'commit':创建记录['baseCommit'],'label':标签}
    for 远端 in 排列远端顺序(检查['upstream'],检查['remotes']):
        头结果=git('remote-head',['symbolic-ref','--quiet','--short','refs/remotes/'+远端['name']+'/HEAD'],(0,1,128))
        基准=解析名称(头结果['stdout']) if 头结果['exitCode']==0 else None
        if 基准 is None:
            continue
        合并=git('merge-base',['merge-base','HEAD',基准],(0,1,128))
        提交=解析名称(合并['stdout']) if 合并['exitCode']==0 else None
        if 提交 is None:
            return None
        return {'commit':提交,'label':基准}
    return None


def 包住输出上限(动作:可调用)->object:
    '输出超限改写成差异过大'
    try:
        return 动作()
    except 输出过大 as 错误:
        raise 差异过大(str(错误)) from 错误


def 读取头或空树(git:可调用)->str:
    'HEAD。还没有提交时用空树'
    头结果=git('head',['rev-parse','--verify','--quiet','HEAD'],(0,1))
    if 头结果['exitCode']==0:
        return 'HEAD'
    空树结果=git('empty-tree',['hash-object','-t','tree','--stdin'])
    return 空树结果['stdout'].strip()


def 判断位于检出(路径:str)->bool:
    '相对路径，没有 NUL，也没有 .. 段'
    if len(路径)==0 or '\0' in 路径 or 路径.startswith('/'):
        return False
    if len(路径)>=2 and 路径[0].isalpha() and 路径[1]==':':
        return False
    for 路径段 in 路径.replace('\\','/').split('/'):
        if 路径段=='..':
            return False
    return True


def 读取检出文件(上下文:上下文,配置:dict,检出根:str,路径:str,信号:object)->bytes:
    '经文件系统读检出里的一个文件，不超过上限'
    目标=上下文.fs.解析(路径,解析选项(检出根))
    try:
        return 上下文.fs.读取字节(目标,配置['maxDiffBytes'])
    except 文件过大 as 错误:
        raise 差异过大(路径+' exceeds maxDiffBytes') from 错误
    except 文件系统错误:
        raise


def 收集未跟踪文件(上下文:上下文,配置:dict,git:可调用,检出根:str,信号:object)->dict:
    'Git 不忽略的未跟踪文件，最多列出上限个。嵌套仓库和已经消失的文件不算'
    列出=包住输出上限(lambda:git('untracked',['ls-files','--others','--exclude-standard','-z']))
    路径表=[]
    for 路径 in 列出['stdout'].split('\0'):
        if len(路径)>0 and not 路径.endswith('/'):
            路径表.append(路径)
    文件=[]
    for 路径 in 路径表[:配置['maxUntrackedFiles']]:
        try:
            内容=读取检出文件(上下文,配置,检出根,路径,信号)
        except 差异过大:
            空白=表示未跟踪文件(路径,b'')
            空白['oversized']=True
            文件.append(空白)
            continue
        except 文件系统错误:
            continue
        文件.append(表示未跟踪文件(路径,内容))
    省略=len(路径表)-配置['maxUntrackedFiles']
    if 省略<0:
        省略=0
    return {'files':文件,'omitted':省略}


def 生成范围参数(git:可调用,范围:dict,分叉:dict|None)->list:
    '按范围拼 diff 的比较端'
    种类=范围['kind']
    if 种类=='branch':
        if 分叉 is None:
            raise 没有分叉点('这个检出没有可用来比较分支的分叉点')
        return [分叉['commit']]
    if 种类=='uncommitted':
        return [读取头或空树(git)]
    if 种类=='unstaged':
        return []
    if 种类=='staged':
        return ['--cached',读取头或空树(git)]
    raise RuntimeError('ForgeLocalScope.kind')


def 读取本地差异(上下文:上下文,配置:dict,会话:会话,检出根:str,分叉:dict|None,范围:dict,信号:object)->dict:
    '读一个范围的跟踪变更，暂存之外再附上未跟踪文件'
    限额=dict(配置)
    限额['maxOutputBytes']=配置['maxDiffBytes']
    git=创建目录内git(上下文,限额,会话,检出根,信号)
    参数=生成范围参数(git,范围,分叉)
    覆盖=生成过滤器覆盖(git)
    跟踪=解析差异(包住输出上限(lambda:git('diff',list(差异参数)+参数+['--'],None,覆盖))['stdout'])
    if 范围['kind']=='staged':
        return {'base':None,'files':跟踪,'omitted':0}
    未跟踪=收集未跟踪文件(上下文,配置,git,检出根,信号)
    基准=None
    if 分叉 is not None and 范围['kind']=='branch':
        基准=分叉['label']
    return {'base':基准,'files':跟踪+未跟踪['files'],'omitted':未跟踪['omitted']}


def 读取本地文本(上下文:上下文,配置:dict,会话:会话,检出根:str,范围:dict,路径:str,信号:object)->str:
    '读一个文件的新侧。已暂存从暂存区读，其余从工作树读'
    if not 判断位于检出(路径):
        raise RuntimeError('forge-panel：'+repr(路径)+' 不是检出内的路径')
    if 范围['kind']=='staged':
        限额=dict(配置)
        限额['maxOutputBytes']=配置['maxDiffBytes']
        git=创建目录内git(上下文,限额,会话,检出根,信号)
        所示=包住输出上限(lambda:git('show',['show',':'+路径]))['stdout']
        if '\0' in 所示[:二进制探测]:
            文本=None
        else:
            文本=所示
    else:
        文本=解码文本(读取检出文件(上下文,配置,检出根,路径,信号))
    if 文本 is None:
        raise RuntimeError('forge-panel: '+路径+' is binary')
    return 文本


def 统计本地变更(上下文:上下文,配置:dict,会话:会话,检查:dict,创建记录:dict|None,信号:object)->dict|None:
    '统计分支范围的规模。没有分叉点则 None'
    检出根=检查['checkout']['root']
    git=创建目录内git(上下文,配置,会话,检出根,信号)
    分叉=查找分叉点(git,检查,创建记录)
    if 分叉 is None:
        return None
    覆盖=生成过滤器覆盖(git)
    统计=git('numstat',list(差异参数)+['--numstat','-z',分叉['commit'],'--'],None,覆盖)
    限额=dict(配置)
    限额['maxOutputBytes']=配置['maxDiffBytes']
    列举=创建目录内git(上下文,限额,会话,检出根,信号)
    未跟踪=收集未跟踪文件(上下文,配置,列举,检出根,信号)
    文件=解析行数统计(统计['stdout'])
    for 未跟踪项 in 未跟踪['files']:
        文件.append({
            'path':未跟踪项['path'],'additions':未跟踪项['additions'],'deletions':0,'binary':未跟踪项['binary'],
        })
    return {'base':分叉['label'],'files':文件}


def 计算领先数(git:可调用,分支:str,提交:str)->int|None:
    '当前分支比变更请求的 head 多出的提交数。对不上则 None'
    头结果=git('symbolic-ref',['symbolic-ref','--quiet','--short','HEAD'],(0,1,128))
    if 头结果['exitCode']!=0 or 解析名称(头结果['stdout'])!=分支:
        return None
    存在=git('cat-file',['cat-file','-e',提交+'^{commit}'],(0,1,128))
    if 存在['exitCode']!=0:
        return None
    计数=git('rev-list',['rev-list','--count',提交+'..HEAD'])
    return int(计数['stdout'].strip())
