'经子进程能力做 git 工作树快照、树差异与忽略检查'
import os,re,shutil,tempfile,threading
from dataclasses import dataclass
from ..记录.行数统计 import 解析行数统计
from ..支撑.路径 import 规范路径,是否位于内,转斜杠路径
from ..异常 import 版本库错误
__all__=[
    '版本库运行器','版本库限额','定位版本库工作区','快照树','树团块','团块文本','差异树','链接路径集','忽略路径集',
]

终止宽限毫秒=2000
标准误尾字节=16*1024#诊断用stderr尾
非仓库模式=re.compile(r'not a git repository',re.I|re.ASCII)#rev-parse非仓库

@dataclass(frozen=True)
class 版本库限额:
    '每条 git 命令的墙钟与标准输出上限'
    超时毫秒:int
    输出最大字节:int

@dataclass(frozen=True)
class 版本库运行选项:
    '一次 git 调用的工作目录；环境、标准输入、输出上限可缺'
    工作目录:str
    环境:dict=None
    标准输入:str=None
    最大字节:int=None

@dataclass(frozen=True)
class 版本库运行结果:
    '一条 git 命令结束后的退出码与有界输出'
    退出码:object
    标准输出:str
    标准错误:str
    已截断:bool

@dataclass(frozen=True)
class 版本库工作区:
    '包围工作目录的仓库，以及只给快照写对象的私有目录'
    仓库根:str
    git目录:str
    草稿:str
    环境:dict
    排除表:list

@dataclass(frozen=True)
class 树团块信息:
    '快照树在某路径上的 blob'
    对象号:str
    大小:int

def 是否不存在错误(错误):
    '文件系统错误是否表示路径不存在'
    if isinstance(错误,FileNotFoundError):
        return True
    return isinstance(错误,OSError) and 错误.errno==2

def 须成功(结果,说明):
    '非零退出则带 stderr 抛错；否则原样返回'
    if 结果.退出码!=0:
        raise 版本库错误(说明+' failed: '+结果.标准错误.strip())
    return 结果

def 定位版本库工作区(git,工作目录,草稿工厂):
    '定位包围工作目录的仓库并准备私有对象目录；不在仓库内返回 None'
    找到=git.运行(['rev-parse','--show-toplevel','--absolute-git-dir','--git-path','objects'],版本库运行选项(工作目录))
    if 找到.退出码==128 and 非仓库模式.search(找到.标准错误) is not None:
        return None
    行表=[os.path.normpath(os.path.join(工作目录,行) if not os.path.isabs(行) else 行) for 行 in 须成功(找到,'git rev-parse').标准输出.rstrip('\n').split('\n')]
    根=行表[0]
    git目录=行表[1]
    仓库对象=行表[2]
    目录=规范路径(草稿工厂())
    对象目录=os.path.join(目录,'objects')
    os.makedirs(对象目录,exist_ok=True)
    排除表=[转斜杠路径(os.path.relpath(目录,根))] if 是否位于内(根,目录) else []
    环境={'GIT_OBJECT_DIRECTORY':对象目录,'GIT_ALTERNATE_OBJECT_DIRECTORIES':仓库对象}#读写分流
    return 版本库工作区(根,git目录,目录,环境,排除表)

def 快照树(git,工作区):
    '经私有 index 把工作树（含未跟踪、不含忽略）写成 tree；仓库自身不变'
    草稿=tempfile.mkdtemp(prefix='index-',dir=工作区.草稿)
    try:
        索引=os.path.join(草稿,'index')
        try:
            shutil.copyfile(os.path.join(工作区.git目录,'index'),索引)
        except OSError as 错误:#可能尚无index
            if not 是否不存在错误(错误):
                raise 错误
        环境=dict(工作区.环境)
        环境['GIT_INDEX_FILE']=索引
        路径规格=[] if len(工作区.排除表)==0 else ['--','.']+[(':(exclude)'+路径) for 路径 in 工作区.排除表]
        加入结果=git.运行(['add','--all','--ignore-errors']+路径规格,版本库运行选项(工作区.仓库根,环境))
        if 加入结果.退出码!=1:#非跳过不可读
            须成功(加入结果,'git add in '+工作区.仓库根)
        return 须成功(git.运行(['write-tree'],版本库运行选项(工作区.仓库根,环境)),'git write-tree').标准输出.strip()
    finally:
        shutil.rmtree(草稿,ignore_errors=True)

def 树团块(git,工作区,树,路径):
    '快照树在路径上的 blob；无或非 blob 返回 None'
    #字面路径规格
    结果=须成功(git.运行(['ls-tree','-z','-l',树,'--',路径],版本库运行选项(
        工作区.仓库根,{**工作区.环境,'GIT_LITERAL_PATHSPECS':'1'})),'git ls-tree')
    条目=结果.标准输出.split('\0')[0]
    匹配=re.match(r'^\d+ (\S+) ([0-9a-f]+) +(\d+)\t',条目)#mode type oid size
    if 匹配 is None or 匹配.group(1)!='blob':
        return None
    return 树团块信息(匹配.group(2),int(匹配.group(3)))

def 团块文本(git,工作区,对象号,最大字节):
    '读出已确认未超限的 blob 文本（UTF-8）'
    结果=须成功(git.运行(['cat-file','blob',对象号],版本库运行选项(工作区.仓库根,工作区.环境,最大字节=最大字节)),'git cat-file')
    if 结果.已截断:
        raise 版本库错误('blob '+对象号+' exceeds '+str(最大字节)+' bytes')
    return 结果.标准输出

def 差异树(git,工作区,之前,之后):
    '两棵快照树之间的逐文件行数；同 id 返回空表'
    if 之前==之后:
        return []
    #带重命名
    结果=须成功(git.运行(['diff-tree','-r','-M','-z','--numstat',之前,之后],版本库运行选项(工作区.仓库根,工作区.环境)),'git diff-tree')
    if 结果.已截断:
        raise 版本库错误('git diff-tree 的输出超过了配置上限')
    return 解析行数统计(结果.标准输出)

def 链接路径集(git,工作区):
    'index 中记为 gitlink 的嵌套仓/submodule 路径集'
    结果=须成功(git.运行(['ls-files','-z','--stage'],版本库运行选项(工作区.仓库根,工作区.环境)),'git ls-files')
    链接=set()
    for 条目 in 结果.标准输出.split('\0'):
        if 条目.startswith('160000 '):#gitlink模式
            链接.add(条目[条目.find('\t')+1:])
    return 链接

def 忽略路径集(git,工作区,路径表):
    '路径表中被仓库忽略的成员；已跟踪文件不会报出'
    if len(路径表)==0:
        return set()
    结果=git.运行(['check-ignore','-z','--stdin'],版本库运行选项(工作区.仓库根,工作区.环境,标准输入='\0'.join(路径表)+'\0'))
    if 结果.退出码==1:#无一忽略
        return set()
    return set(路径 for 路径 in 须成功(结果,'git check-ignore').标准输出.split('\0') if 路径!='')

class 版本库运行器:
    '对已解析 git 可执行文件跑命令：净化环境、超时、有界输出'
    def __init__(自身,子进程,可执行,限额):
        自身.子进程=子进程
        自身.可执行=可执行
        自身.限额=限额

    def 运行(自身,参数表,选项):
        '同步跑 `git <参数表>` 至结束；超时或无法派生时抛错'
        #先叠净化环境，再按这次调用封住输出
        环境={'GIT_CONFIG_COUNT':'0','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','LC_ALL':'C'}#净化基
        if 选项.环境 is not None:
            环境.update(选项.环境)
        标准入='ignore'
        if 选项.标准输入 is not None:
            标准入={'data':选项.标准输入}
        最大字节=自身.限额.输出最大字节 if 选项.最大字节 is None else 选项.最大字节

        #在限额墙钟内等进程结束，派生失败原样抛出
        句柄=自身.子进程.启动({
            'argv':[自身.可执行]+list(参数表),
            'cwd':选项.工作目录,
            'stdio':{
                'stdin':标准入,
                'stdout':{'maxBytes':最大字节},
                'stderr':{'maxBytes':标准误尾字节},
            },
            'graceMs':终止宽限毫秒,
            'env':环境,
        })
        完成=threading.Event()
        盒子={}
        def 等结局():
            try:
                盒子['结局']=句柄.等待结局()
            except Exception as 错误:
                盒子['错误']=错误
            完成.set()
        threading.Thread(target=等结局,daemon=True).start()
        if not 完成.wait(自身.限额.超时毫秒/1000.0):
            raise 版本库错误('git '+' '.join(参数表)+' timed out after '+str(自身.限额.超时毫秒)+'ms')
        if '错误' in 盒子:
            raise 盒子['错误']

        #从有界读取器取回文本，丢了头就标截断
        结局=盒子['结局']
        收集=句柄.collected if 句柄.collected is not None else {}
        if 'stdout' in 收集:
            读出=收集['stdout'].自偏移读取(0)
            标准出文本=读出['text']
            截断=读出['lossy']
        else:
            标准出文本=''
            截断=False
        if 'stderr' in 收集:
            标准误文本=收集['stderr'].自偏移读取(0)['text']
        else:
            标准误文本=''
        return 版本库运行结果(结局['exitCode'],标准出文本,标准误文本,截断)
